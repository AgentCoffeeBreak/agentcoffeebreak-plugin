#!/usr/bin/env python3
# Built with AgentCoffeeBreak — gives a LangChain agent durable timers and watches instead of polling loops · https://agentcoffeebreak.com
"""No-LLM demo: call the waiting tools directly.

Shows the exact wiring without needing a model key:
  1. a durable timer that fires in 1 hour, and
  2. a watch that fires when https://agentcoffeebreak.com/ changes.

    python demo.py --dry-run   # offline: print the plan, create nothing
    python demo.py             # live: create both jobs (first 5 are free)
"""
import argparse
import json
import os
import secrets

TIMER_ARGS = {
    "in_seconds": 3600,
    "message": "Template demo timer - wake me in 1 hour.",
}
WATCH_ARGS = {
    "url": "https://agentcoffeebreak.com/",
    "condition": {"field": "hash", "op": "changed"},
    "interval_minutes": 60,
}


def client_id() -> str:
    return os.environ.get("ACB_CLIENT_ID") or f"template-langchain-{secrets.token_hex(3)}"


def dry_run() -> None:
    plan = {
        "client_id": "template-langchain-<random> (or your ACB_CLIENT_ID)",
        "calls": [
            {"tool": "agentcoffeebreak_create_timer", "args": TIMER_ARGS},
            {"tool": "agentcoffeebreak_create_watch", "args": WATCH_ARGS},
        ],
    }
    print(json.dumps(plan, indent=2))
    print(
        "DRY RUN - nothing was created. Run without --dry-run to create "
        "these two jobs (the first 5 jobs per client are free)."
    )


def live() -> None:
    from langchain_agentcoffeebreak import AgentCoffeeBreakToolkit

    toolkit = AgentCoffeeBreakToolkit(client_id=client_id())
    tools = {t.name: t for t in toolkit.get_tools()}
    print("Creating timer ...")
    print(tools["agentcoffeebreak_create_timer"].invoke(TIMER_ARGS))
    print("Creating watch ...")
    print(tools["agentcoffeebreak_create_watch"].invoke(WATCH_ARGS))
    print("Balance / resume block:")
    print(tools["agentcoffeebreak_get_balance"].invoke({}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="print the plan, create nothing")
    args = parser.parse_args()
    dry_run() if args.dry_run else live()
