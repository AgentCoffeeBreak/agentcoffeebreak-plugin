#!/usr/bin/env python3
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
"""Offline smoke test for the AutoGen example — stdlib only.

Runs the tool functions against a fake transport (no network, no
AutoGen install, no live jobs) and checks the wiring surface.

    python smoke_test.py
"""
import json
import os
import py_compile
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import example  # noqa: E402

FAILURES = []
CHECKS = [0]
ADDRESS = "0x" + "cd" * 20


def check(name, fn):
    CHECKS[0] += 1
    try:
        fn()
    except Exception as exc:
        FAILURES.append((name, exc))
        print(f"FAIL {name}: {exc}")
    else:
        print(f"ok   {name}")


class FakeTransport:
    def __init__(self):
        self.posts = []
        self.gets = []

    def post(self, path, body):
        self.posts.append((path, body))
        if path == "/v1/timers":
            return {"job": {"id": "job_fake_timer"},
                    "client_secret": "sec_fake_456"}
        if path == "/v1/watches":
            return {"job": {"id": "job_fake_watch"}}
        raise AssertionError(path)

    def get(self, path):
        self.gets.append(path)
        return {"job": {"id": path.rsplit("/", 1)[1],
                        "status": "fired", "result": {"value": "0.18"}}}


check("example.py compiles",
      lambda: py_compile.compile(os.path.join(HERE, "example.py"),
                                 doraise=True))

check("module imports without AutoGen installed",
      lambda: example.AcbTools("template-mcp-any-client-autogen-smoke"))


def _tools_flow():
    fake = FakeTransport()
    tools = example.AcbTools("template-mcp-any-client-autogen-smoke",
                             post=fake.post, get=fake.get)
    out = json.loads(tools.create_wake_timer(3600, "wake me"))
    assert out["job"]["id"] == "job_fake_timer"
    assert fake.posts[0] == ("/v1/timers", {"in_seconds": 3600,
                                            "message": "wake me"})
    assert tools.client_secret == "sec_fake_456"
    out = json.loads(tools.create_hl_margin_watch(ADDRESS))
    assert out["job"]["id"] == "job_fake_watch"
    assert fake.posts[1] == ("/v1/watches",
                             example.margin_watch_body(ADDRESS))
    body = fake.posts[1][1]
    assert body["chain"]["kind"] == "margin"
    assert isinstance(body["chain"]["value"], str)  # never a float
    out = json.loads(tools.get_job_result("job_fake_watch"))
    assert out["job"]["status"] == "fired"
    assert fake.gets == ["/v1/jobs/job_fake_watch"]


check("create timer + margin watch + resume via fake transport",
      _tools_flow)


def _docstrings_present():
    # AutoGen builds tool descriptions from these — they are the API.
    for fn in (example.AcbTools.create_wake_timer,
               example.AcbTools.create_hl_margin_watch,
               example.AcbTools.get_job_result):
        assert fn.__doc__ and len(fn.__doc__) > 80, fn.__name__


check("tool docstrings carry real descriptions", _docstrings_present)


def _wiring_surface():
    src = open(os.path.join(HERE, "example.py"), encoding="utf-8").read()
    assert "from autogen_core.tools import FunctionTool" in src
    assert "template-mcp-any-client-autogen-" in src
    try:
        example.as_autogen_tools(
            example.AcbTools("template-mcp-any-client-autogen-smoke"))
    except ImportError as exc:
        assert "pip install autogen-agentchat" in str(exc)


check("AutoGen wiring present; clean install hint without it",
      _wiring_surface)


def _dry_run():
    env = dict(os.environ, ACB_WATCH_ADDRESS=ADDRESS)
    proc = subprocess.run([sys.executable,
                           os.path.join(HERE, "example.py"), "--dry-run"],
                          capture_output=True, text=True, timeout=30,
                          env=env)
    assert proc.returncode == 0, proc.stderr
    assert "create_wake_timer" in proc.stdout
    assert "create_hl_margin_watch" in proc.stdout
    assert "nothing was created" in proc.stdout


check("dry-run prints the plan and creates nothing", _dry_run)

print(f"\n{CHECKS[0] - len(FAILURES)}/{CHECKS[0]} checks passed")
if FAILURES:
    sys.exit(1)
