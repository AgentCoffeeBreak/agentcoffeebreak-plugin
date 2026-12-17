#!/usr/bin/env python3
"""Offline smoke test for the household restock blueprint.

No network: checks the watch-fired detection on the fixture job, the
rendered shopping answer (disclosure contract), the watchlist loader
and the human-data guard. Run: python3 smoke_test.py (exit 0 = green)
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acb  # noqa: E402
import restock_agent  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
failures = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name)


with open(os.path.join(HERE, "examples", "example_watch_result.json")) as f:
    job = json.load(f)
with open(os.path.join(HERE, "examples", "example_shopping_response.json")) as f:
    resp = json.load(f)

check("fixture watch is detected as fired", restock_agent.watch_fired(job) is True)
check("unfired watch is not detected as fired",
      restock_agent.watch_fired({"job": {"status": "active", "result": {}}}) is False)

rendered = acb.render_shopping_answer(resp)
check("top-level disclosure rendered", resp["disclosure"] in rendered)
check("linked pick disclosure rendered",
      resp["picks"][0]["disclosure"] in rendered)
check("unlinked pick disclosure rendered (earns-nothing honesty)",
      resp["picks"][1]["disclosure"] in rendered)
check("no buy link invented for the unlinked pick",
      rendered.count("Buy (the human clicks") == 1)

items = restock_agent.load_watchlist(os.path.join(HERE, "watchlist.example.json"))
check("example watchlist loads (2 items)", len(items) == 2)
check("watchlist items carry a shopping spec",
      all("shopping" in it and "page_url" in it for it in items))

try:
    acb.assert_no_human_data({"items": [{"label": "x", "address": "Main St 1"}]})
    check("human-data field in a watchlist is refused locally", False)
except ValueError:
    check("human-data field in a watchlist is refused locally", True)

check("client-id prefix is the documented blueprint family",
      restock_agent.CLIENT_ID_PREFIX == "blueprint-restock-")
_src = open(os.path.join(HERE, "restock_agent.py")).read()
check("blueprint contains no checkout/order call",
      "/v1/orders" not in _src and "def checkout" not in _src
      and ".checkout(" not in _src)

print(f"\n{len(failures)} failure(s)")
raise SystemExit(1 if failures else 0)
