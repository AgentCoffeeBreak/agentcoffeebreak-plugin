#!/usr/bin/env python3
# Built with AgentCoffeeBreak — gives a LangChain agent durable timers and watches instead of polling loops · https://agentcoffeebreak.com
"""Offline smoke test for this template — stdlib only, no network,
no third-party packages required.

Checks:
  1. all template files are present;
  2. the Python files compile;
  3. requirements.txt pins the published adapter version;
  4. the tool names the template relies on match the published adapter
     (langchain-agentcoffeebreak 0.1.1);
  5. demo.py --dry-run prints the expected plan and creates nothing;
  6. the README carries the honest prices and the template marker.

    python smoke_test.py
"""
import py_compile
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

EXPECTED_TOOLS = [
    "agentcoffeebreak_create_timer",
    "agentcoffeebreak_create_watch",
    "agentcoffeebreak_create_chain_watch",
    "agentcoffeebreak_create_delegate",
    "agentcoffeebreak_create_fetch",
    "agentcoffeebreak_get_job",
    "agentcoffeebreak_list_jobs",
    "agentcoffeebreak_cancel_job",
    "agentcoffeebreak_get_balance",
    "agentcoffeebreak_list_treats",
]

REQUIRED_FILES = [
    "README.md",
    "TEMPLATE.md",
    "requirements.txt",
    ".env.example",
    "agent.py",
    "demo.py",
    "smoke_test.py",
]

failures = []


def check(label, ok):
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        failures.append(label)


# 1. files present
for name in REQUIRED_FILES:
    check(f"file present: {name}", (HERE / name).is_file())

# 2. python files compile
for name in ["agent.py", "demo.py", "smoke_test.py"]:
    try:
        py_compile.compile(str(HERE / name), doraise=True)
        check(f"compiles: {name}", True)
    except py_compile.PyCompileError as exc:
        check(f"compiles: {name} ({exc})", False)

# 3. pinned adapter version
req = (HERE / "requirements.txt").read_text()
check("requirements pins langchain-agentcoffeebreak==0.1.1",
      "langchain-agentcoffeebreak==0.1.1" in req)

# 4. tool-name consistency with the published adapter
readme = (HERE / "README.md").read_text()
agent_src = (HERE / "agent.py").read_text()
demo_src = (HERE / "demo.py").read_text()
for tool in EXPECTED_TOOLS:
    check(f"tool documented: {tool}", tool in readme)
check("agent.py uses AgentCoffeeBreakToolkit", "AgentCoffeeBreakToolkit" in agent_src)
check("demo.py calls create_timer", "agentcoffeebreak_create_timer" in demo_src)
check("demo.py calls create_watch", "agentcoffeebreak_create_watch" in demo_src)
check("client-id attribution prefix", "template-langchain-" in agent_src and "template-langchain-" in demo_src)

# 5. dry run
out = subprocess.run(
    [sys.executable, str(HERE / "demo.py"), "--dry-run"],
    capture_output=True, text=True, timeout=30,
)
check("demo.py --dry-run exits 0", out.returncode == 0)
check("dry-run names the timer tool", "agentcoffeebreak_create_timer" in out.stdout)
check("dry-run names the watch tool", "agentcoffeebreak_create_watch" in out.stdout)
check("dry-run states nothing was created", "nothing was created" in out.stdout)

# 6. honest prices + template marker in README
for needle in ["$0.005", "$0.002", "First 5 jobs per client are free", "STARTER TEMPLATE"]:
    check(f"README contains: {needle}", needle in readme)

print()
if failures:
    print(f"SMOKE FAIL - {len(failures)} check(s) failed")
    sys.exit(1)
print("SMOKE PASS - all checks green (offline; no jobs were created)")
