#!/usr/bin/env python3
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
"""Offline smoke test for the plain-REST example — stdlib only.

Runs the real client logic (body construction, secret capture,
create -> end session -> resume) against a fake transport: no
network, no live jobs.

    python smoke_test.py
"""
import json
import os
import py_compile
import stat
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rest  # noqa: E402

FAILURES = []
CHECKS = [0]
ADDRESS = "0x" + "ab" * 20


def check(name, fn):
    CHECKS[0] += 1
    try:
        fn()
    except Exception as exc:
        FAILURES.append((name, exc))
        print(f"FAIL {name}: {exc}")
    else:
        print(f"ok   {name}")


class FakeResponse:
    def __init__(self, payload):
        self._bytes = json.dumps(payload).encode()

    def read(self):
        return self._bytes

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    """Records every request; answers like the service would."""

    def __init__(self):
        self.requests = []

    def __call__(self, req, timeout=None):
        body = json.loads(req.data.decode()) if req.data else None
        headers = {k.lower(): v for k, v in req.header_items()}
        self.requests.append({"url": req.full_url,
                              "method": req.get_method(),
                              "headers": headers, "body": body})
        path = req.full_url[len(rest.BASE_URL):]
        if path == "/v1/timers":
            return FakeResponse({"job": {"id": "job_fake_timer"},
                                 "client_secret": "sec_fake_123"})
        if path == "/v1/watches":
            return FakeResponse({"job": {"id": "job_fake_watch"}})
        if path.startswith("/v1/jobs/"):
            return FakeResponse({"job": {
                "id": path.rsplit("/", 1)[1], "status": "fired",
                "result": {"message": "wake up"}}})
        raise AssertionError(f"unexpected path {path}")


check("files present: rest.py + curl.sh",
      lambda: (os.path.isfile(os.path.join(HERE, "rest.py")),
               os.path.isfile(os.path.join(HERE, "curl.sh"))))

check("rest.py compiles",
      lambda: py_compile.compile(os.path.join(HERE, "rest.py"),
                                 doraise=True))


def _bodies_exact():
    assert rest.build_timer_body() == {
        "in_seconds": 3600,
        "message": "Any-client template demo timer - wake me in 1 hour."}
    assert rest.build_margin_watch_body(ADDRESS) == {
        "chain": {"source": "hyperliquid", "kind": "margin",
                  "address": ADDRESS, "op": "<", "value": "0.2"},
        "interval_minutes": 15}


check("request bodies are exact", _bodies_exact)


def _full_flow():
    opener = FakeOpener()
    client = rest.AgentCoffeeBreak("template-mcp-any-client-rest-smoke",
                                   opener=opener)
    jobs = rest.create_jobs(client, ADDRESS)
    assert jobs == {"timer": "job_fake_timer",
                    "hl_margin_watch": "job_fake_watch"}, jobs
    assert len(opener.requests) == 2
    first, second = opener.requests
    assert first["url"].endswith("/v1/timers")
    assert first["headers"]["x-client-id"] == \
        "template-mcp-any-client-rest-smoke"
    assert "x-client-secret" not in first["headers"]
    assert first["body"] == rest.build_timer_body()
    # the secret issued in the first response rides from then on
    assert client.client_secret == "sec_fake_123"
    assert second["headers"]["x-client-secret"] == "sec_fake_123"
    assert second["body"] == rest.build_margin_watch_body(ADDRESS)

    tmp = tempfile.mkdtemp()
    creds = os.path.join(tmp, "creds.json")
    state = os.path.join(tmp, "state.json")
    client.save_credentials(creds)
    assert stat.S_IMODE(os.stat(creds).st_mode) == 0o600
    rest.save_state(jobs, state)

    # next session: a fresh client object, credentials from disk
    client2 = rest.AgentCoffeeBreak.from_credentials(creds, opener=opener)
    results = rest.resume(client2, state)
    assert results["timer"]["job"]["status"] == "fired"
    assert results["hl_margin_watch"]["job"]["id"] == "job_fake_watch"


check("create -> secret capture -> resume, all against the fake",
      _full_flow)


def _dry_run():
    env = dict(os.environ, ACB_WATCH_ADDRESS=ADDRESS)
    proc = subprocess.run([sys.executable, os.path.join(HERE, "rest.py"),
                           "--dry-run"],
                          capture_output=True, text=True, timeout=30,
                          env=env)
    assert proc.returncode == 0, proc.stderr
    assert "/v1/timers" in proc.stdout and "/v1/watches" in proc.stdout
    assert "nothing was created" in proc.stdout
    assert "hyperliquid" in proc.stdout and "margin" in proc.stdout


check("dry-run prints both calls and creates nothing", _dry_run)


def _curl_static():
    with open(os.path.join(HERE, "curl.sh"), encoding="utf-8") as fh:
        text = fh.read()
    for needle in ("/v1/timers", "/v1/watches", "x-client-id",
                   "x-client-secret", "hyperliquid", '\\"kind\\": \\"margin\\"',
                   "/v1/jobs/", "/v1/billing/balance"):
        assert needle in text, f"curl.sh missing: {needle}"


check("curl.sh carries the same three moves", _curl_static)

print(f"\n{CHECKS[0] - len(FAILURES)}/{CHECKS[0]} checks passed")
if FAILURES:
    sys.exit(1)
