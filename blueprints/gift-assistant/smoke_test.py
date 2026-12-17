#!/usr/bin/env python3
"""Offline smoke test for the gift assistant blueprint.

No network: renders the bundled example response and checks the
disclosure contract, the request builder, and the human-data guard.
Run: python3 smoke_test.py  (exit 0 = green)
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acb  # noqa: E402
import gift_assistant  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
failures = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        failures.append(name)


with open(os.path.join(HERE, "examples", "example_response.json")) as f:
    fixture = json.load(f)

rendered = acb.render_shopping_answer(fixture)
check("top-level disclosure rendered", fixture["disclosure"] in rendered)
check("per-pick disclosure rendered",
      all(p["disclosure"] in rendered for p in fixture["picks"]))
check("why_this_fits rendered",
      all(p["why_this_fits"] in rendered for p in fixture["picks"]))
check("partner link rendered for the human to click",
      "https://example.invalid/shop/scarf-wool-a?ref=TEST" in rendered)
check("discards counted in render", "11 offers were discarded" in rendered)

broken = json.loads(json.dumps(fixture))
del broken["disclosure"]
check("missing top disclosure is flagged, not dropped silently",
      "WARNING" in acb.render_shopping_answer(broken))

broken2 = json.loads(json.dumps(fixture))
del broken2["picks"][0]["disclosure"]
check("missing pick disclosure is flagged",
      "WARNING" in acb.render_shopping_answer(broken2))

class A:  # minimal argparse-shaped stand-in
    recipient = "my grandmother"
    occasion = "70th birthday"
    must = ["wool"]
    nice = ["fragrance-free"]
    budget = 80
    currency = "CHF"
    country = "CH"
    soft_budget = False
    allow_used = False

body = gift_assistant.build_request(A())
check("request intent is gift", body["intent"] == "gift")
check("request carries the budget as a hard cap",
      body["budget"] == {"amount": 80, "currency": "CHF", "hard": True})

try:
    acb.assert_no_human_data({"intent": "gift", "email": "a@b.c"})
    check("human-data field refused locally", False)
except ValueError:
    check("human-data field refused locally", True)

check("client-id prefix is the documented blueprint family",
      gift_assistant.CLIENT_ID_PREFIX == "blueprint-gift-")

print(f"\n{len(failures)} failure(s)")
raise SystemExit(1 if failures else 0)
