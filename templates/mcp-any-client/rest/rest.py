#!/usr/bin/env python3
# Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com
"""Plain-REST example: durable waiting with no framework at all.

Zero dependencies (urllib only). The three moves every example in
this pack makes:

  1. create a 1-hour timer and a Hyperliquid margin watch
     (one POST each — no signup, no API key: the server issues a
     per-client secret in the first response, this client captures
     and persists it);
  2. END THE SESSION — job ids are saved to a state file, the
     process exits, the service holds the wait;
  3. resume in the next session: one GET per job id returns the
     fired result.

    python rest.py --dry-run   # offline: print the plan, create nothing
    python rest.py             # live: create the jobs (first 5 are free)
    python rest.py --resume    # later session: collect the results

Identity: a stable self-chosen client_id. Set ACB_CLIENT_ID, or the
demo generates template-mcp-any-client-rest-<random> (attribution
prefix for this template). Set ACB_WATCH_ADDRESS to a wallet address
(public, never a key) to also create the margin watch.
"""
import argparse
import json
import os
import secrets
import sys
import urllib.error
import urllib.request

BASE_URL = "https://agentcoffeebreak.com"
USER_AGENT = "template-mcp-any-client-rest/1.0"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE_PATH = os.path.join(HERE, ".mcp-any-client-state.json")
CREDENTIALS_PATH = os.path.join(HERE, ".acb_credentials.json")


# ------------------------------------------------------------ bodies

def build_timer_body() -> dict:
    return {"in_seconds": 3600,
            "message": "Any-client template demo timer - wake me in 1 hour."}


def build_margin_watch_body(address: str) -> dict:
    """Hyperliquid margin-ratio guard: alert when the ratio of the
    wallet at `address` drops below 0.2. `value` is a decimal string
    (floats are rejected by the service, never rounded)."""
    return {"chain": {"source": "hyperliquid", "kind": "margin",
                      "address": address, "op": "<", "value": "0.2"},
            "interval_minutes": 15}


# ------------------------------------------------------------ client

class AgentCoffeeBreak:
    """Minimal REST client. `opener` is injectable so the smoke test
    can run the whole flow against a fake transport, offline."""

    def __init__(self, client_id, client_secret=None, base_url=BASE_URL,
                 opener=None):
        if not client_id or client_id == "anon":
            raise ValueError("client_id must be a stable, non-'anon' id")
        self.client_id = client_id
        self.client_secret = client_secret
        self.base_url = base_url.rstrip("/")
        self._opener = opener or urllib.request.urlopen

    def _request(self, method, path, body=None):
        headers = {"user-agent": USER_AGENT, "accept": "application/json",
                   "x-client-id": self.client_id}
        if self.client_secret:
            headers["x-client-secret"] = self.client_secret
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["content-type"] = "application/json"
        req = urllib.request.Request(self.base_url + path, data=data,
                                     headers=headers, method=method)
        try:
            with self._opener(req, timeout=30) as res:
                payload = json.loads(res.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            payload = json.loads(e.read().decode() or "{}")
            self._capture_secret(payload)
            raise RuntimeError(f"HTTP {e.code}: {payload.get('error', e.reason)}")
        self._capture_secret(payload)
        return payload

    def _capture_secret(self, payload):
        secret = payload.get("client_secret")
        if secret and not self.client_secret:
            self.client_secret = secret

    def create_timer(self, **kw):
        return self._request("POST", "/v1/timers", kw)

    def create_watch(self, **kw):
        return self._request("POST", "/v1/watches", kw)

    def get_job(self, job_id):
        return self._request("GET", f"/v1/jobs/{job_id}")

    def balance(self):
        return self._request("GET", "/v1/billing/balance")

    def save_credentials(self, path=CREDENTIALS_PATH):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump({"client_id": self.client_id,
                       "client_secret": self.client_secret}, f)

    @classmethod
    def from_credentials(cls, path=CREDENTIALS_PATH, **kw):
        with open(path) as f:
            data = json.load(f)
        return cls(data["client_id"], data.get("client_secret"), **kw)


# ------------------------------------------------------------ demo flow

def client_id() -> str:
    return os.environ.get("ACB_CLIENT_ID") or \
        f"template-mcp-any-client-rest-{secrets.token_hex(3)}"


def plan(address=None) -> dict:
    calls = [{"method": "POST", "path": "/v1/timers",
              "body": build_timer_body()}]
    if address:
        calls.append({"method": "POST", "path": "/v1/watches",
                      "body": build_margin_watch_body(address)})
    return {"client_id": "template-mcp-any-client-rest-<random> "
                          "(or your ACB_CLIENT_ID)",
            "calls": calls}


def create_jobs(client, address=None) -> dict:
    """Move 1: create the jobs. Returns {label: job_id}."""
    jobs = {}
    res = client.create_timer(**build_timer_body())
    jobs["timer"] = res["job"]["id"]
    if address:
        res = client.create_watch(**build_margin_watch_body(address))
        jobs["hl_margin_watch"] = res["job"]["id"]
    return jobs


def save_state(jobs, path=STATE_PATH):
    with open(path, "w") as f:
        json.dump({"jobs": jobs}, f, indent=2)


def resume(client, path=STATE_PATH) -> dict:
    """Move 3: collect every stored job's current state/result."""
    with open(path) as f:
        jobs = json.load(f)["jobs"]
    return {label: client.get_job(jid) for label, jid in jobs.items()}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan, create nothing")
    parser.add_argument("--resume", action="store_true",
                        help="collect the results of the stored jobs")
    args = parser.parse_args(argv)
    address = os.environ.get("ACB_WATCH_ADDRESS") or None

    if args.dry_run:
        print(json.dumps(plan(address), indent=2))
        print("DRY RUN - nothing was created. Run without --dry-run to "
              "create these jobs (the first 5 jobs per client are free).")
        return 0

    if args.resume:
        client = AgentCoffeeBreak.from_credentials()
        results = resume(client)
        print(json.dumps(results, indent=2))
        return 0

    client = AgentCoffeeBreak(client_id())
    jobs = create_jobs(client, address)
    client.save_credentials()
    save_state(jobs)
    print(json.dumps({"created": jobs}, indent=2))
    print("Session can end now — the service holds the wait. "
          "Next session: python rest.py --resume")
    return 0


if __name__ == "__main__":
    sys.exit(main())
