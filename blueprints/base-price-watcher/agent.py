#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches a Base token price and wakes the agent on threshold alerts · https://agentcoffeebreak.com
"""Base Price Watcher — a complete, runnable price-alert agent.

What it does: it registers one AgentCoffeeBreak Chain Watch per target
in your config (ETH/BTC USD price thresholds via the service's L1 price
template — a Chainlink feed read on Base — or any other chain spec the
service supports: wallet balance, contract read, tx receipt) and tells
you when a threshold is crossed.

ALARM ONLY. This agent observes and notifies. It never trades, never
signs, never sends a transaction, holds no keys and gives no financial
advice. Acting on an alert is entirely your business.

The watching itself is done by the hosted AgentCoffeeBreak service
(paid backend — first 5 jobs per client are free; see README.md for
the full price disclosure). This agent is the thin local half: it
creates the watches once, then polls their status and notifies you
(log line, plus an optional POST to your own notify webhook). If you
would rather be pushed to, set "service_webhook_url" in the config and
the service delivers directly — then this agent only needs to run once
for setup.

Run:
    pip install -r requirements.txt
    cp config.example.json config.json   # edit thresholds
    python agent.py --setup              # create the watches once
    python agent.py                      # poll + notify loop
    python agent.py --once               # a single poll pass (cron-friendly)
    python agent.py --dry-run            # offline: print the plan, create nothing
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATTRIBUTION_PREFIX = "blueprint-price-watcher-"

DEFAULTS = {
    "poll_seconds": 60,
    "notify_webhook_url": None,   # YOUR endpoint; the agent POSTs alerts there
    "service_webhook_url": None,  # if set, the service pushes fires here directly
    "rearm": False,               # fired watches end; re-arming creates a NEW paid watch
    "targets": [],
}


# ---------------------------------------------------------------- config
def load_config(path: str | Path) -> dict:
    """Load config.json (or fall back to the example), validate targets."""
    path = Path(path)
    if not path.is_file():
        example = HERE / "config.example.json"
        if path.name == "config.json" and example.is_file():
            raise SystemExit(
                "config.json not found — copy config.example.json to config.json and edit it."
            )
        raise SystemExit(f"config file not found: {path}")
    cfg = {**DEFAULTS, **json.loads(path.read_text())}
    targets = cfg.get("targets") or []
    if not targets:
        raise SystemExit("config has no targets — nothing to watch.")
    for t in targets:
        validate_target(t)
    cfg["targets"] = targets
    return cfg


def validate_target(t: dict) -> None:
    if not isinstance(t.get("label"), str) or not t["label"]:
        raise ValueError("each target needs a non-empty 'label'")
    chain = t.get("chain")
    if not isinstance(chain, dict) or not chain.get("kind"):
        raise ValueError(f"target {t.get('label')!r}: 'chain' must be an object with a 'kind'")
    if chain["kind"] == "price":
        if str(chain.get("asset", "")).upper() not in ("ETH", "BTC"):
            raise ValueError(
                f"target {t['label']!r}: the L1 price template covers ETH and BTC "
                "(Chainlink USD feeds on Base) — other assets need a 'call'/'balance' spec"
            )
        if chain.get("op") not in ("=", ">", ">=", "<", "<="):
            raise ValueError(f"target {t['label']!r}: chain.op must be one of = > >= < <=")
        if not isinstance(chain.get("value"), str) or not chain["value"]:
            raise ValueError(f"target {t['label']!r}: chain.value must be a decimal string, e.g. \"3000\"")
    interval = t.get("interval_minutes", 15)
    if not isinstance(interval, int) or interval < 5 or interval > 1440:
        raise ValueError(f"target {t['label']!r}: interval_minutes must be 5..1440")
    billing = t.get("billing")
    if billing is not None:
        if billing.get("mode") != "flat" or billing.get("tier") not in ("standard", "pro", "fast"):
            raise ValueError(f"target {t['label']!r}: billing must be {{\"mode\": \"flat\", \"tier\": \"standard|pro|fast\"}}")
        if billing["tier"] == "fast":
            raise ValueError(
                f"target {t['label']!r}: the flat 'fast' tier is for URL watches only — "
                "chain watches use standard or pro"
            )
        tier_min = {"standard": 15, "pro": 5}[billing["tier"]]
        if interval < tier_min:
            raise ValueError(
                f"target {t['label']!r}: flat tier {billing['tier']} needs interval_minutes >= {tier_min}"
            )


def build_watch_body(target: dict, service_webhook_url: str | None) -> dict:
    """The exact POST /v1/watches body for one target."""
    body: dict = {"chain": target["chain"], "interval_minutes": target.get("interval_minutes", 15)}
    if target.get("billing"):
        body["billing"] = target["billing"]
    if service_webhook_url:
        body["webhook_url"] = service_webhook_url
    return body


# ---------------------------------------------------------------- client
def client_id() -> str:
    return os.environ.get("ACB_CLIENT_ID") or f"{ATTRIBUTION_PREFIX}{secrets.token_hex(3)}"


def credentials_path() -> Path:
    return Path(os.environ.get("ACB_CREDENTIALS_PATH", HERE / ".acb_credentials.json"))


def make_client():
    """Build the published adapter client, resuming saved credentials.

    The client id is stable per install: the credentials file the
    adapter writes on first use (client id + issued secret, mode 0600)
    is picked up again on the next run, so the free tier, balance and
    blueprint attribution all stay attached to this install.
    """
    from langchain_agentcoffeebreak import AgentCoffeeBreak  # published adapter (PyPI)

    path = credentials_path()
    if path.is_file():
        return AgentCoffeeBreak.from_credentials(str(path))
    client = AgentCoffeeBreak(client_id())
    return client


def post_watch(client, body: dict) -> dict:
    """Create a watch from a full body dict.

    The pinned adapter client's create_watch() covers the metered
    fields; flat billing needs the complete body, so creation goes
    through the client's own transport (same pinned package).
    """
    return client._request("POST", "/v1/watches", body)


# ---------------------------------------------------------------- state
def load_state(path: Path) -> dict:
    if path.is_file():
        return json.loads(path.read_text())
    return {"jobs": {}, "notified": []}


def save_state(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=2))


# ---------------------------------------------------------------- notify
def notify(cfg: dict, text: str, poster=None) -> None:
    """Tell the owner: always a log line; optionally a POST to their
    own notify webhook (their endpoint, their infrastructure)."""
    print(f"[base-price-watcher] {text}", flush=True)
    url = cfg.get("notify_webhook_url")
    if not url:
        return
    poster = poster or _post_json
    try:
        poster(url, {"source": "base-price-watcher", "text": text})
    except Exception as exc:  # a dead notify endpoint must not kill the watcher
        print(f"[base-price-watcher] notify webhook failed: {exc}", file=sys.stderr)


def _post_json(url: str, payload: dict) -> None:
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"content-type": "application/json", "user-agent": "base-price-watcher/1.0"},
    )
    with urllib.request.urlopen(req, timeout=15):
        pass


# ---------------------------------------------------------------- core
def setup_watches(client, cfg: dict, state: dict) -> dict:
    """Create one watch per enabled target that has none yet."""
    for target in cfg["targets"]:
        if not target.get("enabled", True):
            continue
        label = target["label"]
        if label in state["jobs"]:
            continue
        job = post_watch(client, build_watch_body(target, cfg.get("service_webhook_url")))
        state["jobs"][label] = job["id"]
        print(f"watch created: {label} -> {job['id']}")
    return state


def describe_fire(target: dict, job: dict) -> str:
    chain = target["chain"]
    if chain["kind"] == "price":
        what = f"{str(chain['asset']).upper()} price {chain['op']} {chain['value']} USD"
    elif chain["kind"] == "balance":
        what = f"balance of {chain.get('address')} {chain.get('op')} {chain.get('value')}"
    else:
        what = f"chain condition ({chain['kind']})"
    result = job.get("result") or {}
    observed = result.get("observed_value") or result.get("value")
    suffix = f" (observed: {observed})" if observed is not None else ""
    return f"ALERT '{target['label']}': {what} became true{suffix}. Alarm only — no action was taken."


def poll_once(client, cfg: dict, state: dict, poster=None) -> list[str]:
    """One pass over all watches; notify for each newly fired one."""
    alerts: list[str] = []
    targets = {t["label"]: t for t in cfg["targets"]}
    for label, job_id in list(state["jobs"].items()):
        if job_id in state["notified"]:
            continue
        job = client.get_job(job_id)
        if job.get("status") == "fired":
            text = describe_fire(targets.get(label, {"label": label, "chain": {}}), job)
            notify(cfg, text, poster=poster)
            state["notified"].append(job_id)
            alerts.append(text)
            if cfg.get("rearm"):
                # A fired watch is finished. Re-arming creates a NEW
                # watch (a new paid job / a new flat period) — only on
                # explicit config opt-in.
                del state["jobs"][label]
    return alerts


def dry_run(cfg: dict) -> None:
    plan = {
        "client_id": f"{ATTRIBUTION_PREFIX}<random> (or your ACB_CLIENT_ID)",
        "creates": [
            {"target": t["label"], "body": build_watch_body(t, cfg.get("service_webhook_url"))}
            for t in cfg["targets"] if t.get("enabled", True)
        ],
    }
    print(json.dumps(plan, indent=2))
    print("DRY RUN - nothing was created. Metered jobs: the first 5 per client are free. "
          "Flat watches are paid from the first period and need a funded balance.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(HERE / "config.json"))
    parser.add_argument("--setup", action="store_true", help="create watches, then exit")
    parser.add_argument("--once", action="store_true", help="setup (if needed) + one poll pass")
    parser.add_argument("--dry-run", action="store_true", help="print the plan, create nothing")
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.dry_run:
        dry_run(cfg)
        return 0

    state_path = HERE / ".price-watcher-state.json"
    state = load_state(state_path)
    client = make_client()
    state = setup_watches(client, cfg, state)
    save_state(state_path, state)
    creds = credentials_path()
    if getattr(client, "client_secret", None):
        client.save_credentials(str(creds))
    if args.setup:
        print(f"setup done: {len(state['jobs'])} watch(es) active. Balance:")
        print(json.dumps(client.balance(), indent=2))
        return 0
    if args.once:
        poll_once(client, cfg, state)
        save_state(state_path, state)
        return 0
    print(f"watching {len(state['jobs'])} target(s); poll every {cfg['poll_seconds']}s. Ctrl-C to stop.")
    while True:
        try:
            poll_once(client, cfg, state)
            save_state(state_path, state)
        except KeyboardInterrupt:
            return 0
        except Exception as exc:  # keep the watcher alive across transient errors
            print(f"[base-price-watcher] poll error: {exc}", file=sys.stderr)
        time.sleep(cfg["poll_seconds"])


if __name__ == "__main__":
    raise SystemExit(main())
