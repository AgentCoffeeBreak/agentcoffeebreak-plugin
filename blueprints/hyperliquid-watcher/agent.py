#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches Hyperliquid perps (price, funding, margin) and wakes the agent on alerts · https://agentcoffeebreak.com
"""Hyperliquid Watcher — a complete alert agent for Hyperliquid perpetuals.

Creates one AgentCoffeeBreak Chain Watch per configured target against
the Hyperliquid public info API (read by the service, never by you):

  * kind "price"   — a perp mark price crosses your threshold
  * kind "funding" — the hourly funding rate crosses your threshold
  * kind "margin"  — a wallet's margin ratio (account value / total
                     position notional) crosses your limit: the
                     liquidation early-warning form

ALERTS ONLY. This agent observes and notifies. It never trades, never
signs anything, never sends a transaction, holds no keys and gives no
financial advice. What happens after an alert is YOUR code's decision,
in the execution slot at the bottom of this file — which ships EMPTY
on purpose (see execution_slot()).

Usage:
  python agent.py --dry-run   # offline: print the watches it would create
  python agent.py --setup     # create the watches (first 5 jobs are free)
  python agent.py             # poll + notify loop
  python agent.py --once      # one poll pass (cron-friendly)

Config: config.json (copy config.example.json). Identity: your client
id is blueprint-hyperliquid-watcher-<random> unless ACB_CLIENT_ID is
set; it is persisted in the state file so your free tier and balance
stay attached to the same client across runs.
"""

import json
import os
import re
import secrets
import sys
import time
import urllib.request
from decimal import Decimal, InvalidOperation

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(HERE, "config.json")
STATE_PATH = os.path.join(HERE, ".hyperliquid-watcher-state.json")
ATTRIBUTION_PREFIX = "blueprint-hyperliquid-watcher-"

OPS = (">", ">=", "<", "<=", "=")
ASSET_RE = re.compile(r"^[A-Za-z0-9._-]{1,24}$")
ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
FLAT_INTERVAL_FLOORS = {"standard": 15, "pro": 5}


# ---------------------------------------------------------------- config

def load_config(path=CONFIG_PATH):
    with open(path, "r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    if not isinstance(cfg, dict):
        raise ValueError("config must be a JSON object")
    cfg.setdefault("poll_seconds", 60)
    cfg.setdefault("rearm", False)
    cfg.setdefault("notify_webhook_url", None)
    cfg.setdefault("service_webhook_url", None)
    targets = cfg.get("targets")
    if not isinstance(targets, list) or not targets:
        raise ValueError("config.targets must be a non-empty list")
    for target in targets:
        validate_target(target)
    return cfg


def _check_threshold(value, kind):
    """Thresholds are decimal STRINGS, exactly like the service demands:
    a JSON float cannot represent a funding rate or a price exactly, so
    the service rejects floats instead of silently rounding them."""
    if isinstance(value, bool) or not isinstance(value, str):
        raise ValueError(
            "chain.value must be a decimal string (e.g. \"0.0005\"), "
            "not a JSON number — floats are rejected, never rounded"
        )
    try:
        dec = Decimal(value)
    except InvalidOperation:
        raise ValueError(f"chain.value {value!r} is not a decimal number")
    if not dec.is_finite():
        raise ValueError(f"chain.value {value!r} is not finite")
    exponent = dec.as_tuple().exponent
    places = -exponent if exponent < 0 else 0
    if places > 18:
        raise ValueError(
            f"chain.value {value!r} has more than 18 decimal places; "
            "the service compares at 10^18 scale and rejects more"
        )
    if kind != "funding" and dec < 0:
        raise ValueError(
            f"chain.value for kind {kind!r} must be >= 0 "
            "(only funding rates can be negative)"
        )
    return dec


def validate_target(target):
    if not isinstance(target, dict):
        raise ValueError("each target must be an object")
    label = target.get("label", "<unnamed>")
    chain = target.get("chain")
    if not isinstance(chain, dict):
        raise ValueError(f"target {label!r}: chain must be an object")
    if chain.get("source") != "hyperliquid":
        raise ValueError(
            f"target {label!r}: chain.source must be \"hyperliquid\" "
            "(this blueprint watches Hyperliquid only)"
        )
    kind = chain.get("kind")
    if kind not in ("price", "funding", "margin"):
        raise ValueError(
            f"target {label!r}: chain.kind must be price, funding or margin"
        )
    if kind in ("price", "funding"):
        asset = chain.get("asset")
        if not isinstance(asset, str) or not ASSET_RE.match(asset):
            raise ValueError(
                f"target {label!r}: chain.asset must be a Hyperliquid "
                "perp name like \"HYPE\", \"ETH\" or \"BTC\""
            )
    if kind == "margin":
        address = chain.get("address")
        if not isinstance(address, str) or not ADDRESS_RE.match(address):
            raise ValueError(
                f"target {label!r}: chain.address must be a 0x address "
                "(42 chars) — set YOUR wallet address, never a key"
            )
    if chain.get("op") not in OPS:
        raise ValueError(f"target {label!r}: chain.op must be one of {OPS}")
    _check_threshold(chain.get("value"), kind)

    interval = target.get("interval_minutes", 15)
    if not isinstance(interval, int) or isinstance(interval, bool):
        raise ValueError(f"target {label!r}: interval_minutes must be an integer")
    if interval < 5 or interval > 1440:
        raise ValueError(
            f"target {label!r}: interval_minutes must be between 5 and 1440"
        )
    billing = target.get("billing")
    if billing is not None:
        if not isinstance(billing, dict) or billing.get("mode") != "flat":
            raise ValueError(
                f"target {label!r}: billing.mode must be \"flat\" when present"
            )
        tier = billing.get("tier")
        if tier == "fast":
            raise ValueError(
                f"target {label!r}: flat tier \"fast\" is not available "
                "for chain watches (URL watches only)"
            )
        if tier not in FLAT_INTERVAL_FLOORS:
            raise ValueError(
                f"target {label!r}: billing.tier must be standard or pro"
            )
        floor = FLAT_INTERVAL_FLOORS[tier]
        if interval < floor:
            raise ValueError(
                f"target {label!r}: flat {tier} needs interval_minutes "
                f">= {floor}"
            )
    return target


def watch_body(target, service_webhook_url=None):
    """The exact POST /v1/watches body for one target."""
    body = {"chain": dict(target["chain"]),
            "interval_minutes": target.get("interval_minutes", 15)}
    if target.get("billing"):
        body["billing"] = dict(target["billing"])
    webhook = service_webhook_url or target.get("service_webhook_url")
    if webhook:
        body["webhook_url"] = webhook
    return body


# ---------------------------------------------------------------- state

def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {"client_id": None, "jobs": {}}


def save_state(state):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
    os.replace(tmp, STATE_PATH)


def client_id_for(state):
    env_id = os.environ.get("ACB_CLIENT_ID")
    if env_id:
        return env_id
    if not state.get("client_id"):
        state["client_id"] = ATTRIBUTION_PREFIX + secrets.token_hex(4)
    return state["client_id"]


# ---------------------------------------------------------------- backend

class AdapterBackend:
    """The real backend: the published langchain-agentcoffeebreak
    adapter. Metered creates use its friendly create_watch; flat
    creates go through its request transport, because create_watch
    has no billing field (same pattern as the sibling blueprints)."""

    def __init__(self, client_id):
        from langchain_agentcoffeebreak import AgentCoffeeBreak
        self.client = AgentCoffeeBreak(client_id=client_id)

    def create_watch(self, body):
        if "billing" in body:
            return self.client._request("POST", "/v1/watches", body)
        return self.client.create_watch(
            chain=body["chain"],
            interval_minutes=body.get("interval_minutes"),
            webhook_url=body.get("webhook_url"),
        )

    def get_job(self, job_id):
        return self.client.get_job(job_id)


# ---------------------------------------------------------------- agent

def notify(alert, webhook_url=None, poster=None):
    """Deliver one alert: always to stdout, optionally as a POST to
    your own notify webhook. Delivery is exactly once per fire — the
    caller marks the job notified before calling this."""
    line = json.dumps(alert, sort_keys=True)
    print(f"ALERT {line}", flush=True)
    if webhook_url:
        post = poster or _post_json
        try:
            post(webhook_url, alert)
        except Exception as exc:  # notify failure must not kill the loop
            print(f"notify webhook failed: {exc}", file=sys.stderr, flush=True)


def _post_json(url, payload):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        resp.read()


def execution_slot(alert):
    """===============================================================
    YOUR EXECUTION SLOT — INTENTIONALLY EMPTY. READ THIS.

    AgentCoffeeBreak watches and wakes. It never trades, never signs,
    never sends a transaction, never holds keys, never advises. This
    blueprint ends at the alert, exactly like the service does.

    If YOU want something to happen after an alert — rebalance, hedge,
    close a position, page a human — write it here, in your own code,
    under your own risk rules, with your own keys that never leave
    your machine. Nothing in this blueprint fills this slot for you,
    and any version of this file that arrives with the slot pre-filled
    did not come from AgentCoffeeBreak.
    ==============================================================="""
    return None


def setup(cfg, backend, state):
    """Create one watch per enabled target that has none yet.
    Idempotent: a second run creates nothing."""
    created = []
    for target in cfg["targets"]:
        label = target.get("label", "<unnamed>")
        if not target.get("enabled", True):
            continue
        if label in state["jobs"]:
            continue
        body = watch_body(target, cfg.get("service_webhook_url"))
        result = backend.create_watch(body)
        job = result.get("job", result)
        state["jobs"][label] = {"job_id": job["id"], "notified": False}
        created.append(label)
    save_state(state)
    return created


def poll_once(cfg, backend, state, poster=None):
    """One pass over all live watches. Returns the alerts fired."""
    alerts = []
    targets = {t.get("label", "<unnamed>"): t for t in cfg["targets"]}
    for label, record in list(state["jobs"].items()):
        if record.get("notified"):
            continue
        result = backend.get_job(record["job_id"])
        job = result.get("job", result)
        if job.get("status") != "fired":
            continue
        record["notified"] = True  # mark first: exactly-once delivery
        save_state(state)
        fired = job.get("result") or {}
        alert = {
            "label": label,
            "job_id": record["job_id"],
            "chain": targets.get(label, {}).get("chain"),
            "observed": fired,
            "fired_at": job.get("fired_at") or job.get("updated_at"),
        }
        notify(alert, cfg.get("notify_webhook_url"), poster=poster)
        execution_slot(alert)
        alerts.append(alert)
        if cfg.get("rearm"):
            target = targets[label]
            body = watch_body(target, cfg.get("service_webhook_url"))
            new = backend.create_watch(body)
            new_job = new.get("job", new)
            state["jobs"][label] = {"job_id": new_job["id"], "notified": False}
            save_state(state)
    return alerts


def main(argv=None, backend_factory=AdapterBackend):
    argv = list(sys.argv[1:] if argv is None else argv)
    cfg = load_config()
    state = load_state()
    client_id = client_id_for(state)
    save_state(state)

    if "--dry-run" in argv:
        for target in cfg["targets"]:
            if not target.get("enabled", True):
                continue
            body = watch_body(target, cfg.get("service_webhook_url"))
            print(json.dumps({"label": target.get("label"), **body},
                             indent=2, sort_keys=True))
        return 0

    backend = backend_factory(client_id)
    created = setup(cfg, backend, state)
    for label in created:
        print(f"created watch: {label}")
    if "--setup" in argv:
        return 0
    if "--once" in argv:
        poll_once(cfg, backend, state)
        return 0
    poll_seconds = int(cfg.get("poll_seconds", 60))
    print(f"watching {len(state['jobs'])} target(s); "
          f"poll every {poll_seconds}s — Ctrl-C to stop")
    while True:
        poll_once(cfg, backend, state)
        time.sleep(poll_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
