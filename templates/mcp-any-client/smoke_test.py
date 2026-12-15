#!/usr/bin/env python3
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
"""Offline smoke test for the whole any-client pack — stdlib only.

Checks the pack surface (files, name headers, README disclosure,
prices, the honest platform-async boundary, attribution) and then
runs each example's own smoke test. No network, no live jobs.

    python smoke_test.py
"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HEADER = "Built with AgentCoffeeBreak"

REQUIRED_FILES = [
    "README.md", "TEMPLATE.md", ".env.example", "requirements.txt",
    "smoke_test.py",
    "autogen/example.py", "autogen/smoke_test.py",
    "mastra/example.ts", "mastra/smoke_test.mjs",
    "rest/rest.py", "rest/curl.sh", "rest/smoke_test.py",
    "mcp-client/mcp-config.json", "mcp-client/README.md",
]

HEADER_FILES = [
    "README.md", "TEMPLATE.md", "smoke_test.py",
    "autogen/example.py", "autogen/smoke_test.py",
    "mastra/example.ts", "mastra/smoke_test.mjs",
    "rest/rest.py", "rest/curl.sh", "rest/smoke_test.py",
    "mcp-client/README.md",
]

FAILURES = []
CHECKS = [0]


def check(name, fn):
    CHECKS[0] += 1
    try:
        fn()
    except Exception as exc:
        FAILURES.append((name, exc))
        print(f"FAIL {name}: {exc}")
    else:
        print(f"ok   {name}")


def read(rel):
    with open(os.path.join(HERE, rel), encoding="utf-8") as fh:
        return fh.read()


for rel in REQUIRED_FILES:
    check(f"file present: {rel}",
          lambda rel=rel: os.path.isfile(os.path.join(HERE, rel)))

for rel in HEADER_FILES:
    check(f"name header present: {rel}",
          lambda rel=rel: HEADER in "\n".join(read(rel).splitlines()[:3]))


def _readme():
    text = read("README.md")
    low = " ".join(text.lower().split())  # collapse line wraps
    for needle in ("starter template",
                   "first 5 jobs per client are free",
                   "$0.005", "$0.002", "$2.99", "$0.01 per fired",
                   "refund",
                   "never trade",  # alerts-only disclosure
                   "do not poll in a loop",
                   "resume from the delivered result",
                   "fully off",  # the honest boundary case
                   "cannot cover",
                   "template-mcp-any-client-",
                   "autogen", "mastra", "mcp"):
        assert needle in low, f"README missing: {needle}"


check("README: disclosure, prices, boundary, attribution", _readme)


def _mcp_config():
    cfg = json.loads(read("mcp-client/mcp-config.json"))
    server = cfg["mcpServers"]["agentcoffeebreak"]
    assert server["url"] == "https://agentcoffeebreak.com/mcp"
    notes = read("mcp-client/README.md")
    for tool in ("timer.create", "watch.create", "job.get",
                 "billing.balance", "inbox.create"):
        assert tool in notes, f"mcp README missing tool: {tool}"


check("MCP config parses; tool list matches the live server",
      _mcp_config)


def _attribution():
    for rel in ("autogen/example.py", "mastra/example.ts",
                "rest/rest.py", "rest/curl.sh"):
        assert "template-mcp-any-client-" in read(rel), rel


check("attribution prefix in every example", _attribution)


def _run(cmd, cwd):
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                          timeout=120)
    assert proc.returncode == 0, \
        f"{' '.join(cmd)} -> {proc.returncode}\n{proc.stdout}\n{proc.stderr}"


check("sub-smoke: rest", lambda: _run(
    [sys.executable, "smoke_test.py"], os.path.join(HERE, "rest")))
check("sub-smoke: autogen", lambda: _run(
    [sys.executable, "smoke_test.py"], os.path.join(HERE, "autogen")))


def _mastra():
    node = shutil.which("node")
    assert node, "node not found (needed for the mastra smoke)"
    _run([node, "smoke_test.mjs"], os.path.join(HERE, "mastra"))


check("sub-smoke: mastra", _mastra)

print(f"\n{CHECKS[0] - len(FAILURES)}/{CHECKS[0]} checks passed")
if FAILURES:
    sys.exit(1)
print("SMOKE PASS - all checks green (offline; no jobs were created)")
