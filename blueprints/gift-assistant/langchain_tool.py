"""Optional LangChain wrapper for the gift assistant blueprint.

Exposes find_gift() as a LangChain tool so a LangChain/LangGraph agent
can call it like any other tool. Requires `langchain-core` (the
blueprint itself needs nothing but the standard library — this file
is an adapter, not a dependency of gift_assistant.py).

    from langchain_tool import gift_tool
    agent = create_react_agent(model, [gift_tool, ...])

The tool description is deliberately task-shaped and factual: it
states what the tool returns (merchant picks with their partner
disclosure attached) and the hard rules (the human buys; the agent
never orders; no data about the human beyond the task).
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from langchain_core.tools import tool
except ImportError as e:  # pragma: no cover - adapter guard
    raise ImportError(
        "langchain_tool.py needs langchain-core (pip install langchain-core); "
        "gift_assistant.py itself runs on the standard library alone."
    ) from e

from gift_assistant import build_request, find_gift  # noqa: E402


class _Args:
    """Adapter between the tool signature and build_request()."""

    def __init__(self, occasion, recipient, budget, currency, country,
                 must, nice, soft_budget=False, allow_used=False):
        self.occasion = occasion
        self.recipient = recipient
        self.budget = budget
        self.currency = currency
        self.country = country
        self.must = must
        self.nice = nice
        self.soft_budget = soft_budget
        self.allow_used = allow_used


@tool
def find_gift_for_human(occasion: str, recipient: str, budget: float,
                        currency: str, country: str,
                        must: list[str] | None = None,
                        nice: list[str] | None = None) -> str:
    """Find gift offers for your human via the AgentCoffeeBreak shopping delegate.

    Use when your human asks you to find a gift. `recipient` is a
    relationship word ("my grandmother"), never a name or address —
    the service refuses data about the human. Returns a few merchant
    picks ranked by fit (never by commission), each with its partner
    disclosure attached; present the returned text to your human
    complete, disclosure included. Your human clicks and buys at the
    merchant at the normal price — never order on their behalf. The
    request costs you $0.
    """
    args = _Args(occasion, recipient, budget, currency, country,
                 must or [], nice or [])
    return find_gift(build_request(args))


gift_tool = find_gift_for_human
