#!/usr/bin/env python3
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
"""AutoGen example: durable waiting tools for an AutoGen agent.

AutoGen's own async covers waits inside one living run. This example
adds the case it cannot cover — the agent is fully off — by giving
the agent three tools that hold the wait on the AgentCoffeeBreak
service instead:

  create_wake_timer        a durable timer (fires in N seconds)
  create_hl_margin_watch   a Hyperliquid margin-ratio guard (alerts
                           only — it never trades and holds no keys)
  get_job_result           the resume call: one GET per job id, in
                           whatever session comes next

The tool functions are plain Python with docstrings (that is all
AutoGen needs); `as_autogen_tools()` wraps them as FunctionTools.
The wiring import is lazy — this file, and its smoke test, run
without AutoGen installed.

    python example.py --dry-run   # offline: print the plan
    python example.py             # live: create both jobs, print ids
    python example.py --resume    # later session: collect results

Identity: a stable self-chosen client_id (ACB_CLIENT_ID, or
template-mcp-any-client-autogen-<random>). No signup, no API key:
the server issues a per-client secret in the first response; it is
persisted next to this file (mode 0600) and reused on resume.
Set ACB_WATCH_ADDRESS to a wallet address (public, never a key) to
also create the margin watch.
"""
import argparse
import json
import os
import secrets
import sys
import urllib.request

BASE_URL = "https://agentcoffeebreak.com"
USER_AGENT = "template-mcp-any-client-autogen/1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
CREDENTIALS_PATH = os.path.join(HERE, ".acb_credentials.json")
STATE_PATH = os.path.join(HERE, ".mcp-any-client-state.json")


def client_id() -> str:
    return os.environ.get("ACB_CLIENT_ID") or \
        f"template-mcp-any-client-autogen-{secrets.token_hex(3)}"


def margin_watch_body(address: str) -> dict:
    """The exact watch body for a Hyperliquid margin guard.
    `value` is a decimal string — floats are rejected, never rounded."""
    return {"chain": {"source": "hyperliquid", "kind": "margin",
                      "address": address, "op": "<", "value": "0.2"},
            "interval_minutes": 15}


class AcbTools:
    """The three waiting tools, transport-injectable for testing.

    `post(path, body)` / `get(path)` return the decoded JSON
    response; the defaults below speak plain HTTPS via urllib.
    """

    def __init__(self, cid, post=None, get=None):
        self.client_id = cid
        self.client_secret = None
        self._post = post or self._default_post
        self._get = get or self._default_get

    # -- transport -------------------------------------------------
    def _headers(self):
        headers = {"user-agent": USER_AGENT, "accept": "application/json",
                   "x-client-id": self.client_id}
        if self.client_secret:
            headers["x-client-secret"] = self.client_secret
        return headers

    def _capture(self, payload):
        secret = payload.get("client_secret")
        if secret and not self.client_secret:
            self.client_secret = secret

    def _default_post(self, path, body):
        req = urllib.request.Request(
            BASE_URL + path, data=json.dumps(body).encode(),
            headers={**self._headers(), "content-type": "application/json"},
            method="POST")
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode() or "{}")

    def _default_get(self, path):
        req = urllib.request.Request(BASE_URL + path,
                                     headers=self._headers(), method="GET")
        with urllib.request.urlopen(req, timeout=30) as res:
            return json.loads(res.read().decode() or "{}")

    # -- the tools ---------------------------------------------------
    def create_wake_timer(self, in_seconds: int,
                          message: str = "Wake me.") -> str:
        """Create a durable wake-up timer that fires in `in_seconds`
        seconds. The timer is held by the AgentCoffeeBreak service,
        so the agent session may end immediately after this call;
        collect the fired result later with get_job_result.
        First 5 jobs per client are free; a timer costs $0.005."""
        payload = self._post("/v1/timers", {"in_seconds": in_seconds,
                                            "message": message})
        self._capture(payload)
        return json.dumps(payload)

    def create_hl_margin_watch(self, address: str) -> str:
        """Create a Hyperliquid margin guard for the wallet at
        `address` (a public address, never a private key): fires
        when the wallet's margin ratio drops below 0.2, checked
        every 15 minutes. Alerts only — it never trades.
        Rechecks cost $0.005 ($0.002 when the target is shared);
        a fired alert costs $0.01. First 5 jobs per client are free."""
        payload = self._post("/v1/watches", margin_watch_body(address))
        self._capture(payload)
        return json.dumps(payload)

    def get_job_result(self, job_id: str) -> str:
        """Get one job's current state and, once fired, its result
        and signed receipt. This is the resume call: use it at the
        start of a new session for every job id a previous session
        created. Free to call."""
        payload = self._get(f"/v1/jobs/{job_id}")
        self._capture(payload)
        return json.dumps(payload)

    # -- identity persistence ----------------------------------------
    def save_credentials(self, path=CREDENTIALS_PATH):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"client_id": self.client_id,
                       "client_secret": self.client_secret}, f)

    def load_credentials(self, path=CREDENTIALS_PATH):
        with open(path) as f:
            data = json.load(f)
        self.client_id = data["client_id"]
        self.client_secret = data.get("client_secret")


def as_autogen_tools(tools: AcbTools) -> list:
    """Wrap the three functions as AutoGen FunctionTools.

    Register the returned tools on your agent (autogen_agentchat:
    `AssistantAgent(..., tools=as_autogen_tools(tools))`; AG2: pass
    them where your version registers function tools). AutoGen is
    imported here, lazily, so the rest of this file runs without it.
    """
    try:
        from autogen_core.tools import FunctionTool
    except ImportError as exc:
        raise ImportError(
            "AutoGen not installed — the live agent run needs it: "
            "pip install autogen-agentchat (the tool functions in "
            "this file work without it)") from exc
    return [
        FunctionTool(tools.create_wake_timer,
                     description="Durable wake-up timer (service-held)"),
        FunctionTool(tools.create_hl_margin_watch,
                     description="Hyperliquid margin guard (alerts only)"),
        FunctionTool(tools.get_job_result,
                     description="Resume: get a job's state and result"),
    ]


# ------------------------------------------------------------ demo flow

def plan(address=None) -> dict:
    calls = [{"tool": "create_wake_timer",
              "args": {"in_seconds": 3600,
                       "message": "Any-client template demo timer - "
                                  "wake me in 1 hour."}}]
    if address:
        calls.append({"tool": "create_hl_margin_watch",
                      "args": {"address": address},
                      "body": margin_watch_body(address)})
    return {"client_id": "template-mcp-any-client-autogen-<random> "
                         "(or your ACB_CLIENT_ID)", "calls": calls}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    address = os.environ.get("ACB_WATCH_ADDRESS") or None

    if args.dry_run:
        print(json.dumps(plan(address), indent=2))
        print("DRY RUN - nothing was created. Run without --dry-run to "
              "create these jobs (the first 5 jobs per client are free).")
        return 0

    tools = AcbTools(client_id())
    if args.resume:
        tools.load_credentials()
        with open(STATE_PATH) as f:
            jobs = json.load(f)["jobs"]
        for label, jid in jobs.items():
            print(label, tools.get_job_result(jid))
        return 0

    timer = json.loads(tools.create_wake_timer(
        3600, "Any-client template demo timer - wake me in 1 hour."))
    jobs = {"timer": timer["job"]["id"]}
    if address:
        watch = json.loads(tools.create_hl_margin_watch(address))
        jobs["hl_margin_watch"] = watch["job"]["id"]
    tools.save_credentials()
    with open(STATE_PATH, "w") as f:
        json.dump({"jobs": jobs}, f, indent=2)
    print(json.dumps({"created": jobs}, indent=2))
    print("Session can end now — the service holds the wait. "
          "Next session: python example.py --resume")
    return 0


if __name__ == "__main__":
    sys.exit(main())
