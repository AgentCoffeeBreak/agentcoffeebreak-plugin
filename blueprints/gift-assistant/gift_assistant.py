#!/usr/bin/env python3
"""gift_assistant.py — a gift-finding agent whose shopping step is the
AgentCoffeeBreak shopping delegate.

The pattern (the whole point of this blueprint):

    human's gift task -> this agent -> shopping delegate request
    -> a few merchant picks, each with its partner disclosure attached
    -> the HUMAN clicks and buys at the merchant, at the normal price

The agent never orders, never pays, and never receives data about the
human beyond the task itself (occasion, taste, budget, country). The
shopping delegate refuses human-data fields (name, address, email,
payment, ...) — and so does this blueprint, locally, before sending.

The shopping request costs the agent $0. The service is the signpost,
never the shop: picks are ranked by fit, never by commission, and the
disclosure sentence travels with every pick (see render in acb.py —
a rendering that drops a disclosure field is visibly incomplete).

Live-status honesty: the shopping delegate joins the same API as the
rest of AgentCoffeeBreak. This blueprint checks the live shelf
(GET /v1/treats) before asking; if the shopping treat is not listed
yet, it says so plainly and stops instead of inventing offers.

Run the offline demo (no network, bundled example response):

    python3 gift_assistant.py --demo

Run a real request (needs the shopping treat on the live shelf):

    python3 gift_assistant.py --occasion "70th birthday" \
        --recipient "my grandmother" --budget 80 --currency CHF \
        --country CH --must wool --nice fragrance-free

`--recipient` is a relationship word ("my grandmother"), never a name
or an address — the query describes the task, not the person.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acb  # noqa: E402

CLIENT_ID_PREFIX = "blueprint-gift-"
HERE = os.path.dirname(os.path.abspath(__file__))
IDENTITY_PATH = os.path.join(HERE, ".acb-credentials.json")


def build_request(args) -> dict:
    """Turn the human's gift task into a shopping-delegate request."""
    query_parts = [f"gift for {args.recipient}", f"occasion: {args.occasion}"]
    if args.must:
        query_parts.append("must have: " + ", ".join(args.must))
    if args.nice:
        query_parts.append("nice to have: " + ", ".join(args.nice))
    body = {
        "intent": "gift",
        "query": "; ".join(query_parts),
        "budget": {"amount": args.budget, "currency": args.currency,
                   "hard": not args.soft_budget},
        "must": args.must or [],
        "nice": args.nice or [],
        "country": args.country,
    }
    if args.allow_used:
        body["exclude_used"] = False
    acb.assert_no_human_data(body)
    return body


def find_gift(body: dict, client: acb.Client | None = None) -> str:
    """The tool-shaped entry point: one task in, one rendered answer out.

    Agent frameworks call this; the CLI below is a thin wrapper. The
    returned text is the complete answer for the human — disclosure
    included, by construction (see acb.render_shopping_answer).
    """
    client = client or acb.load_identity(CLIENT_ID_PREFIX, IDENTITY_PATH)
    shelf = client.treats()
    if acb.find_shelf_treat(shelf, "shopping") is None:
        return (
            "The shopping delegate is not on AgentCoffeeBreak's live shelf "
            "yet (checked just now against GET /v1/treats). The rest of the "
            "service is live; this blueprint's buying step activates as "
            "soon as the shelf lists it. No offers were invented in the "
            "meantime."
        )
    resp = client.shopping(body)
    acb.save_identity(client, IDENTITY_PATH)
    return acb.render_shopping_answer(resp)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--demo", action="store_true",
                        help="render the bundled example response offline")
    parser.add_argument("--occasion", default="birthday")
    parser.add_argument("--recipient", default="my grandmother",
                        help="relationship word, never a name or address")
    parser.add_argument("--budget", type=float, default=80)
    parser.add_argument("--currency", default="CHF")
    parser.add_argument("--country", default="CH")
    parser.add_argument("--must", action="append", default=[])
    parser.add_argument("--nice", action="append", default=[])
    parser.add_argument("--soft-budget", action="store_true",
                        help="allow one marked pick up to 15%% over budget")
    parser.add_argument("--allow-used", action="store_true")
    args = parser.parse_args(argv)

    if args.demo:
        with open(os.path.join(HERE, "examples", "example_response.json")) as f:
            fixture = json.load(f)
        print("OFFLINE DEMO — bundled example response (test material, "
              "example.invalid links), rendered exactly as a live answer "
              "would be:\n")
        print(acb.render_shopping_answer(fixture))
        return 0

    body = build_request(args)
    try:
        print(find_gift(body))
    except acb.ACBError as e:
        print(f"The service answered HTTP {e.status}: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
