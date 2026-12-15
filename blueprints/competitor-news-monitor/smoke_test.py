#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches web pages and feeds for changes and wakes the agent with the diff · https://agentcoffeebreak.com
"""Offline smoke test for this blueprint — stdlib only, no network,
no third-party packages required.

The AgentCoffeeBreak backend is replaced by a fake client returning
canned (mocked) responses, and the blueprint's REAL logic runs against
it: config validation, watch/delegate construction, a poll pass in
which one page watch fires (change summary via a mocked Shared Fetch,
watch re-armed), and a delegate digest that is delivered exactly once.

Checks:
  1. all blueprint files are present;
  2. agent.py compiles;
  3. requirements.txt pins the published adapter version;
  4. the example config validates; a non-http(s) page is rejected;
  5. watch args use the hash-changed condition; delegate sources match;
  6. mocked end-to-end: setup creates 3 watches + 1 delegate; a fired
     watch produces a change summary (label, hashes, excerpt) and is
     re-armed; the digest is formatted and delivered once; a second
     poll pass stays silent;
  7. the README carries the honest disclosure (paid backend, prices,
     refund rule, no-LLM honesty) and agent.py the attribution prefix.

    python smoke_test.py
"""
import importlib.util
import py_compile
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("news_monitor_agent", HERE / "agent.py")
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
        self.watches = []      # kwargs of every create_watch call
        self.jobs = {}         # job_id -> job dict
        self._n = 0

    def _new_id(self, kind):
        self._n += 1
        return f"job_{kind}_{self._n}"

    def create_watch(self, **kwargs):
        job_id = self._new_id("watch")
        self.watches.append(kwargs)
        self.jobs[job_id] = {"id": job_id, "status": "pending", "result": None}
        return {"id": job_id, "status": "pending"}

    def create_delegate(self, sources, interval_minutes=None, **kwargs):
        job_id = self._new_id("delegate")
        self.jobs[job_id] = {"id": job_id, "status": "pending", "result": None}
        return {"id": job_id, "status": "pending"}

    def create_fetch(self, url, **kwargs):
        job_id = self._new_id("fetch")
        self.jobs[job_id] = {
            "id": job_id, "status": "fired",
            "result": {"status": 200, "hash": "abcdef0123456789", "previous_hash": "9876543210fedcba",
                       "text": "Big news: version 2.0 of the thing everyone watches is out today."},
        }
        return {"id": job_id, "status": "fired"}

    def get_job(self, job_id):
        return self.jobs[job_id]

    def balance(self):
        return {"free_jobs_remaining": 1, "balance_cents": 0}


NO_SLEEP = lambda *_: None  # noqa: E731 — fetch returns fired immediately anyway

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
check("example config loads (3 pages)", len(cfg["pages"]) == 3)
try:
    agent.validate_page({"label": "x", "url": "ftp://example.com/file"})
    check("non-http(s) page rejected", False)
except ValueError:
    check("non-http(s) page rejected", True)

# 5. construction
page = cfg["pages"][0]
wargs = agent.watch_args(page, cfg)
check("watch condition is hash-changed", wargs["condition"] == {"field": "hash", "op": "changed"})
check("watch interval from config", wargs["interval_minutes"] == 60)
srcs = agent.delegate_sources(cfg)
check("delegate sources match pages", [s["url"] for s in srcs] == [p["url"] for p in cfg["pages"]])

# 6. mocked end-to-end
fake = FakeClient()
state = {"watches": {}, "delegate_id": None, "notified_fires": [], "last_delegate_run": 0}
state = agent.setup_jobs(fake, cfg, state)
check("setup created 3 watches + 1 delegate",
      len(state["watches"]) == 3 and state["delegate_id"] is not None and len(fake.watches) == 3)
state = agent.setup_jobs(fake, cfg, state)  # idempotent
check("setup is idempotent", len(fake.watches) == 3)

hn_label = "Hacker News front page (headlines)"
hn_job = state["watches"][hn_label]
fake.jobs[hn_job] = {"id": hn_job, "status": "fired", "result": {"changed": True}}
fake.jobs[state["delegate_id"]] = {
    "id": state["delegate_id"], "status": "pending",
    "result": {"template": "daily-digest-v1", "run": 1, "generated_at": "2026-12-14T06:00:00Z",
               "sources": [
                   {"url": "https://news.ycombinator.com/", "status": 200,
                    "value": "1. Big news story  2. Another headline", "hash": "aa",
                    "condition_matched": None, "error": None},
                   {"url": "https://example.com/pricing", "status": 200,
                    "value": "Plans: Starter $10, Pro $25", "hash": "bb",
                    "condition_matched": True, "error": None},
               ]},
}
posted = []
notes = agent.poll_once(fake, cfg, state,
                        poster=lambda url, payload: posted.append(payload), sleeper=NO_SLEEP)
check("poll produced change summary + digest", len(notes) == 2)
change = next((n for n in notes if n.startswith("CHANGE")), "")
check("change summary names the page", hn_label in change)
check("change summary carries old -> new hash", "9876543210fe" in change and "abcdef012345" in change)
check("change summary excerpts the new text", "version 2.0" in change)
check("fired watch was re-armed", state["watches"][hn_label] != hn_job and len(fake.watches) == 4)
digest = next((n for n in notes if n.startswith("DIGEST")), "")
check("digest names run and pages", "run #1" in digest and "REPLACE ME" in digest)
check("digest shows per-source excerpt", "Pro $25" in digest)
notes2 = agent.poll_once(fake, cfg, state,
                         poster=lambda url, payload: posted.append(payload), sleeper=NO_SLEEP)
check("second poll does not re-notify", notes2 == [])

# 7. honest disclosure + attribution
readme = (HERE / "README.md").read_text()
for needle in ["paid", "First 5 jobs", "$0.02", "refund", "no LLM", "does NOT summarise"]:
    check(f"README discloses: {needle}", needle in readme)
check("attribution prefix in agent.py", "blueprint-news-monitor-" in (HERE / "agent.py").read_text())
check("attribution prefix constant matches", agent.ATTRIBUTION_PREFIX == "blueprint-news-monitor-")

print()
if failures:
    print(f"SMOKE FAIL - {len(failures)} check(s) failed")
    sys.exit(1)
print("SMOKE PASS - all checks green (offline, mocked backend; no jobs were created)")
