#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches a Base token price and wakes the agent on threshold alerts · https://agentcoffeebreak.com
"""Offline smoke test for this blueprint — stdlib only, no network,
no third-party packages required.

The AgentCoffeeBreak backend is replaced by a fake client returning
canned (mocked) responses, and the blueprint's REAL logic runs against
it: config validation, watch-body construction (L1 price template +
flat billing), setup, and a poll pass in which a watch fires and the
owner notification is produced exactly once.

Checks:
  1. all blueprint files are present;
  2. agent.py compiles;
  3. requirements.txt pins the published adapter version;
  4. the example config validates; an out-of-template asset is rejected;
  5. watch bodies carry the exact L1 price spec and flat billing;
  6. mocked end-to-end: setup creates the watches, a fired watch
     notifies once (log + owner webhook), a second pass stays silent;
  7. the README carries the honest disclosure (paid backend, prices,
     refund rule, alarm-only) and agent.py the attribution prefix.

    python smoke_test.py
"""
import importlib.util
import json
import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("price_watcher_agent", HERE / "agent.py")
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)

REQUIRED_FILES = [
    "README.md", "BLUEPRINT.md", "requirements.txt", ".env.example",
    "agent.py", "smoke_test.py", "config.example.json",
]

failures = []


def check(label, ok):
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


# ---------------------------------------------------------------- fake backend
class FakeClient:
    """Mocked AgentCoffeeBreak backend: canned responses, no network."""

    def __init__(self):
        self.created = []          # (path, body) pairs, in order
        self.jobs = {}             # job_id -> job dict
        self._n = 0

    def _request(self, method, path, body=None):
        assert method == "POST" and path == "/v1/watches", f"unexpected call {method} {path}"
        self._n += 1
        job_id = f"job_fake_{self._n}"
        self.created.append((path, body))
        self.jobs[job_id] = {"id": job_id, "status": "pending", "result": None}
        return {"id": job_id, "status": "pending"}

    def get_job(self, job_id):
        return self.jobs[job_id]

    def balance(self):
        return {"free_jobs_remaining": 3, "balance_cents": 0}


# 1. files present
for name in REQUIRED_FILES:
    check(f"file present: {name}", (HERE / name).is_file())

# 2. compiles
try:
    py_compile.compile(str(HERE / "agent.py"), doraise=True)
    check("compiles: agent.py", True)
except py_compile.PyCompileError as exc:
    check(f"compiles: agent.py ({exc})", False)

# 3. pinned adapter
req = (HERE / "requirements.txt").read_text()
check("requirements pins langchain-agentcoffeebreak==0.1.1",
      "langchain-agentcoffeebreak==0.1.1" in req)

# 4. config validation
cfg = agent.load_config(HERE / "config.example.json")
check("example config loads (3 targets, 2 enabled)",
      len(cfg["targets"]) == 3 and sum(1 for t in cfg["targets"] if t.get("enabled", True)) == 2)
try:
    agent.validate_target({"label": "x", "chain": {"kind": "price", "asset": "SOL", "op": "<", "value": "100"}})
    check("non-template asset SOL rejected", False)
except ValueError:
    check("non-template asset SOL rejected", True)
try:
    agent.validate_target({"label": "x", "chain": {"kind": "price", "asset": "ETH", "op": "<", "value": "3000"},
                           "interval_minutes": 5, "billing": {"mode": "flat", "tier": "standard"}})
    check("flat standard with 5-min interval rejected", False)
except ValueError:
    check("flat standard with 5-min interval rejected", True)

# 5. watch bodies
eth = next(t for t in cfg["targets"] if t["label"].startswith("ETH"))
body = agent.build_watch_body(eth, None)
check("L1 price spec passes through exactly",
      body["chain"] == {"kind": "price", "asset": "ETH", "op": "<", "value": "3000"})
check("flat billing attached", body.get("billing") == {"mode": "flat", "tier": "standard"})
check("interval attached", body.get("interval_minutes") == 15)

# 6. mocked end-to-end
fake = FakeClient()
state = {"jobs": {}, "notified": []}
cfg2 = dict(cfg)
cfg2["notify_webhook_url"] = "https://owner.invalid/notify"
state = agent.setup_watches(fake, cfg2, state)
check("setup created 2 watches (disabled target skipped)", len(fake.created) == 2 and len(state["jobs"]) == 2)
state = agent.setup_watches(fake, cfg2, state)  # idempotent
check("setup is idempotent", len(fake.created) == 2)

posted = []
eth_job = state["jobs"]["ETH drops below 3000"]
fake.jobs[eth_job] = {"id": eth_job, "status": "fired",
                      "result": {"observed_value": "2987.41"}}
alerts = agent.poll_once(fake, cfg2, state, poster=lambda url, payload: posted.append((url, payload)))
check("fired watch produced exactly one alert", len(alerts) == 1)
check("alert names the threshold and observed value",
      "ETH" in alerts[0] and "3000" in alerts[0] and "2987.41" in alerts[0])
check("alert states alarm-only", "Alarm only" in alerts[0])
check("owner webhook received the alert", len(posted) == 1 and posted[0][0] == "https://owner.invalid/notify")
alerts2 = agent.poll_once(fake, cfg2, state, poster=lambda url, payload: posted.append((url, payload)))
check("second poll does not re-notify", alerts2 == [] and len(posted) == 1)

# 7. honest disclosure + attribution
readme = (HERE / "README.md").read_text()
for needle in ["paid", "First 5 jobs", "$2.99", "refund", "ALARM ONLY", "never trades"]:
    check(f"README discloses: {needle}", needle in readme)
check("attribution prefix in agent.py", "blueprint-price-watcher-" in (HERE / "agent.py").read_text())
check("attribution prefix constant matches", agent.ATTRIBUTION_PREFIX == "blueprint-price-watcher-")

print()
if failures:
    print(f"SMOKE FAIL - {len(failures)} check(s) failed")
    sys.exit(1)
print("SMOKE PASS - all checks green (offline, mocked backend; no jobs were created)")
