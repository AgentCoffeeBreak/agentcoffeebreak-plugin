#!/usr/bin/env python3
"""restock_agent.py — a household restock agent: price/stock watches on
the core shelf, buying through the shopping delegate.

The pattern (the whole point of this blueprint):

    watchlist (things the household rebuys: coffee beans, pet food,
    printer cartridges) -> a Condition Watch on each product page
    (AgentCoffeeBreak core shelf, live) -> when the watch fires
    (price reached / back in stock), the agent asks the shopping
    delegate for current offers -> picks with their partner
    disclosure attached -> the HUMAN clicks and buys at the merchant

Two shelves, one agent:
- The WATCH is a core-shelf product and live: $0.005 per recheck,
  $0.002 when other agents watch the same target, $0.01 per alert —
  or flat from $2.99/30 days. First 5 jobs per client are free.
  Live prices: https://agentcoffeebreak.com/v1/trust
- The BUYING step is the shopping delegate: free for the agent,
  ranked by fit (never by commission), disclosure inseparable from
  every pick. It joins the same API — this blueprint checks the live
  shelf (GET /v1/treats) before asking and says so plainly if the
  shopping treat is not listed yet.

Hard rules, in code, not just in prose:
- The agent NEVER orders and NEVER pays on the human's behalf. There
  is no checkout code in this file — only links are rendered, and the
  human clicks them.
- No data about the human is sent anywhere: the watchlist holds
  products, thresholds and a country — never names, addresses or
  payment data (the delegate refuses such fields; so does acb.py,
  locally, before sending).

Commands:

    python3 restock_agent.py setup    # create one watch per item
    python3 restock_agent.py check    # report watch states; for any
                                      # watch that fired, fetch and
                                      # render current shopping picks
    python3 restock_agent.py --demo   # offline: fixture watch result +
                                      # fixture shopping answer

Copy watchlist.example.json to watchlist.json and edit it first.
In production you would pass webhook_url in the watch instead of
polling with `check`; the polling form is the copyable demo shape.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acb  # noqa: E402

CLIENT_ID_PREFIX = "blueprint-restock-"
HERE = os.path.dirname(os.path.abspath(__file__))
IDENTITY_PATH = os.path.join(HERE, ".acb-credentials.json")
STATE_PATH = os.path.join(HERE, ".restock-state.json")


def load_watchlist(path: str) -> list[dict]:
    with open(path) as f:
        data = json.load(f)
    items = data["items"] if isinstance(data, dict) else data
    for item in items:
        acb.assert_no_human_data(item)
    return items


def load_state() -> dict:
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            return json.load(f)
    return {"watches": {}}


def save_state(state: dict) -> None:
    fd = os.open(STATE_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(state, f, indent=2)


def setup(client: acb.Client, items: list[dict]) -> dict:
    """Create one Condition Watch per watchlist item (idempotent)."""
    state = load_state()
    for item in items:
        key = item["label"]
        if key in state["watches"]:
            print(f"= {key}: watch already exists ({state['watches'][key]})")
            continue
        job = client.create_watch(
            url=item["page_url"],
            match_text=item.get("match_text"),
            interval_minutes=item.get("interval_minutes", 60),
            idempotency_key=f"restock-{key}",
        )
        job_id = (job.get("job") or {}).get("id") or job.get("id")
        state["watches"][key] = job_id
        print(f"+ {key}: watch created ({job_id}) — "
              f"every {item.get('interval_minutes', 60)} min, "
              f"fires on: {item.get('match_text')!r}")
    save_state(state)
    acb.save_identity(client, IDENTITY_PATH)
    return state


def watch_fired(job_payload: dict) -> bool:
    """Did this watch job deliver a change/price event?

    Tolerant read of the job object: a fired watch shows a delivered
    result (change_detected / matched) or a fired status.
    """
    job = job_payload.get("job") or job_payload
    result = job.get("result") or {}
    status = str(job.get("status", "")).lower()
    return bool(
        result.get("change_detected")
        or result.get("matched")
        or job.get("last_fired_at")
        or status in {"fired", "delivered", "triggered"}
    )


def shopping_step(client: acb.Client, item: dict) -> str:
    """Ask the shopping delegate for current offers for one item."""
    shelf = client.treats()
    if acb.find_shelf_treat(shelf, "shopping") is None:
        return (
            f"[{item['label']}] The watch fired, but the shopping delegate "
            "is not on AgentCoffeeBreak's live shelf yet (checked just now "
            "against GET /v1/treats) — no offers were invented. The watch "
            "keeps running; the buying step activates as soon as the shelf "
            "lists the shopping treat."
        )
    spec = item["shopping"]
    body = {
        "intent": spec.get("intent", "restock"),
        "query": spec["query"],
        "budget": spec["budget"],
        "must": spec.get("must", []),
        "nice": spec.get("nice", []),
        "country": spec["country"],
    }
    resp = client.shopping(body)
    return f"[{item['label']}] Current offers:\n" + acb.render_shopping_answer(resp)


def check(client: acb.Client, items: list[dict]) -> int:
    state = load_state()
    by_name = {item["label"]: item for item in items}
    fired = 0
    for name, job_id in state["watches"].items():
        payload = client.get_job(job_id)
        job = payload.get("job") or payload
        if watch_fired(payload):
            fired += 1
            print(f"! {name}: watch fired (status: {job.get('status')})")
            print(shopping_step(client, by_name[label]))
        else:
            print(f"  {name}: still watching (status: {job.get('status')}, "
                  f"next check: {job.get('next_check_at')})")
    acb.save_identity(client, IDENTITY_PATH)
    return fired


def demo() -> int:
    with open(os.path.join(HERE, "examples", "example_watch_result.json")) as f:
        job = json.load(f)
    with open(os.path.join(HERE, "examples", "example_shopping_response.json")) as f:
        resp = json.load(f)
    print("OFFLINE DEMO — fixture watch result + fixture shopping answer "
          "(test material, example.invalid links):\n")
    print(f"watch_fired(fixture) -> {watch_fired(job)}")
    print("\n[coffee beans, 1 kg] Current offers:")
    print(acb.render_shopping_answer(resp))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", nargs="?", choices=["setup", "check"])
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--watchlist", default=os.path.join(HERE, "watchlist.json"))
    args = parser.parse_args(argv)

    if args.demo:
        return demo()
    if not args.command:
        parser.print_help()
        return 2
    if not os.path.exists(args.watchlist):
        print(f"No watchlist at {args.watchlist} — copy watchlist.example.json "
              "to watchlist.json and edit it first.", file=sys.stderr)
        return 2
    items = load_watchlist(args.watchlist)
    client = acb.load_identity(CLIENT_ID_PREFIX, IDENTITY_PATH)
    try:
        if args.command == "setup":
            setup(client, items)
        else:
            check(client, items)
    except acb.ACBError as e:
        print(f"The service answered HTTP {e.status}: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
