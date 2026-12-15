#!/usr/bin/env python3
# Built with AgentCoffeeBreak — watches Hyperliquid perps (price, funding, margin) and wakes the agent on alerts · https://agentcoffeebreak.com
"""Offline smoke test for the Hyperliquid Watcher blueprint.

Stdlib only. Runs the real agent logic (config validation, watch-body
construction, setup, fire -> notify -> execution slot) against a fake
backend — no network, no adapter install, no live jobs.
"""

import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import agent  # noqa: E402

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


def expect_value_error(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected ValueError, none raised")


class FakeBackend:
    """Same seam as AdapterBackend: create_watch(body) / get_job(id)."""

    def __init__(self):
        self.created = []
        self.jobs = {}
        self.get_calls = 0
        self._n = 0

    def create_watch(self, body):
        self._n += 1
        jid = f"job_fake_{self._n}"
        self.created.append(copy.deepcopy(body))
        self.jobs[jid] = {"job": {"id": jid, "status": "pending",
                                  "result": None}}
        return {"job": {"id": jid, "status": "pending"}}

    def get_job(self, job_id):
        self.get_calls += 1
        return self.jobs[job_id]

    def fire(self, job_id, result):
        self.jobs[job_id]["job"]["status"] = "fired"
        self.jobs[job_id]["job"]["result"] = result
        self.jobs[job_id]["job"]["fired_at"] = "2026-12-15T00:00:00Z"


def base_target(**over):
    target = {
        "label": "BTC price",
        "chain": {"source": "hyperliquid", "kind": "price",
                  "asset": "BTC", "op": ">=", "value": "100000"},
        "interval_minutes": 15,
        "enabled": True,
    }
    target.update(over)
    return target


def example_config():
    with open(os.path.join(HERE, "config.example.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


def with_state(fn):
    """Run fn(cfg, backend, state) with agent.STATE_PATH in a temp dir."""
    tmp = tempfile.mkdtemp()
    old = agent.STATE_PATH
    agent.STATE_PATH = os.path.join(tmp, "state.json")
    try:
        return fn()
    finally:
        agent.STATE_PATH = old
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------ validation

check("shipped example config validates",
      lambda: agent.load_config(os.path.join(HERE, "config.example.json")))

check("float threshold rejected (funding as JSON number)",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "funding",
                 "asset": "ETH", "op": ">", "value": 0.0005}))))

check("negative price threshold rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "price",
                 "asset": "BTC", "op": ">", "value": "-1"}))))

check("negative funding threshold accepted",
      lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "funding",
                 "asset": "ETH", "op": "<", "value": "-0.0001"})))

check("19 decimal places rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "funding",
                 "asset": "ETH", "op": ">", "value": "0.0000000000000000001"}))))

check("bad margin address rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "margin",
                 "address": "0x123", "op": "<", "value": "0.2"}))))

check("unknown kind rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "open_interest",
                 "asset": "BTC", "op": ">", "value": "1"}))))

check("non-hyperliquid source rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"kind": "price", "asset": "ETH", "op": "<", "value": "3000"}))))

check("flat fast rejected for chain watches",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          billing={"mode": "flat", "tier": "fast"}))))

check("flat standard interval floor 15 enforced",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          interval_minutes=10, billing={"mode": "flat", "tier": "standard"}))))

check("metered interval below 5 rejected",
      lambda: expect_value_error(lambda: agent.validate_target(
          base_target(interval_minutes=3))))

check("invalid op rejected",
      lambda: expect_value_error(lambda: agent.validate_target(base_target(
          chain={"source": "hyperliquid", "kind": "price",
                 "asset": "BTC", "op": "!=", "value": "1"}))))


# ------------------------------------------------------------ bodies

def _body_exact():
    body = agent.watch_body(base_target())
    assert body == {"chain": {"source": "hyperliquid", "kind": "price",
                              "asset": "BTC", "op": ">=", "value": "100000"},
                    "interval_minutes": 15}, body


check("watch body construction is exact", _body_exact)


# ------------------------------------------------------------ setup

def _setup_creates_enabled_only():
    def run():
        cfg = example_config()
        backend = FakeBackend()
        state = {"client_id": "blueprint-hyperliquid-watcher-test",
                 "jobs": {}}
        created = agent.setup(cfg, backend, state)
        assert sorted(created) == ["BTC mark price at or above 100000",
                                   "ETH funding rate above 0.05%/h"], created
        assert len(backend.created) == 2, backend.created
        kinds = sorted(b["chain"]["kind"] for b in backend.created)
        assert kinds == ["funding", "price"], kinds
        for body in backend.created:
            assert body["chain"]["source"] == "hyperliquid"
        # idempotent: a second setup creates nothing
        again = agent.setup(cfg, backend, state)
        assert again == [] and len(backend.created) == 2
    with_state(run)


check("setup creates enabled targets only, idempotent",
      _setup_creates_enabled_only)


def _setup_flat_body():
    def run():
        cfg = example_config()
        for target in cfg["targets"]:
            if target["chain"]["kind"] == "margin":
                target["enabled"] = True
        backend = FakeBackend()
        state = {"client_id": "blueprint-hyperliquid-watcher-test",
                 "jobs": {}}
        agent.setup(cfg, backend, state)
        margin = [b for b in backend.created
                  if b["chain"]["kind"] == "margin"]
        assert len(margin) == 1, backend.created
        assert margin[0]["billing"] == {"mode": "flat", "tier": "standard"}
    with_state(run)


check("flat margin target carries its billing block", _setup_flat_body)


# ------------------------------------------------------------ fire flow

def _fire_flow(rearm):
    def run():
        cfg = example_config()
        cfg["rearm"] = rearm
        backend = FakeBackend()
        state = {"client_id": "blueprint-hyperliquid-watcher-test",
                 "jobs": {}}
        agent.setup(cfg, backend, state)
        price_job = state["jobs"]["BTC mark price at or above 100000"]["job_id"]
        backend.fire(price_job, {
            "kind": "chain", "source": "hyperliquid",
            "chain_kind": "price", "asset": "BTC",
            "value": "100123.5", "threshold": "100000",
        })
        slot_calls = []
        original_slot = agent.execution_slot

        def recording_slot(alert):
            before = (len(backend.created), backend.get_calls)
            out = original_slot(alert)
            after = (len(backend.created), backend.get_calls)
            assert before == after, "execution slot touched the backend"
            assert out is None
            slot_calls.append(alert)

        agent.execution_slot = recording_slot
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                alerts = agent.poll_once(cfg, backend, state)
        finally:
            agent.execution_slot = original_slot
        assert len(alerts) == 1, alerts
        assert alerts[0]["observed"]["value"] == "100123.5"
        assert len(slot_calls) == 1
        assert "ALERT" in out.getvalue()
        # exactly once: a second pass fires nothing new
        with contextlib.redirect_stdout(io.StringIO()):
            assert agent.poll_once(cfg, backend, state) == []
        creates_after = len(backend.created)
        if rearm:
            assert creates_after == 3, backend.created
            record = state["jobs"]["BTC mark price at or above 100000"]
            assert record["job_id"] != price_job
            assert record["notified"] is False
        else:
            assert creates_after == 2, backend.created
    with_state(run)


check("fire -> notify exactly once, empty slot, no rearm",
      lambda: _fire_flow(False))
check("fire with rearm creates exactly one new watch",
      lambda: _fire_flow(True))


def _pending_never_notifies():
    def run():
        cfg = example_config()
        backend = FakeBackend()
        state = {"client_id": "blueprint-hyperliquid-watcher-test",
                 "jobs": {}}
        agent.setup(cfg, backend, state)
        with contextlib.redirect_stdout(io.StringIO()):
            assert agent.poll_once(cfg, backend, state) == []
    with_state(run)


check("pending watches never notify", _pending_never_notifies)


# ------------------------------------------------------------ dry run

def _dry_run():
    tmp = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(HERE, "agent.py"), tmp)
        cfg = example_config()
        for target in cfg["targets"]:  # enable all three kinds for the plan
            target["enabled"] = True
        with open(os.path.join(tmp, "config.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(cfg, fh)
        proc = subprocess.run(
            [sys.executable, "agent.py", "--dry-run"],
            cwd=tmp, capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.count("hyperliquid") >= 3, proc.stdout
        assert "margin" in proc.stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


check("dry-run prints all three watch kinds offline", _dry_run)


# ------------------------------------------------------------ README

def _readme_disclosures():
    with open(os.path.join(HERE, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    low = " ".join(text.lower().split())  # collapse line wraps
    for needle in ("never trades", "execution slot", "first 5 jobs",
                   "refund", "$2.99", "$0.005",
                   "listed in langchain's python integration directory."):
        assert needle in low, f"README missing: {needle}"


check("README carries the full disclosure block", _readme_disclosures)


print(f"\n{CHECKS[0] - len(FAILURES)}/{CHECKS[0]} checks passed")
if FAILURES:
    sys.exit(1)
