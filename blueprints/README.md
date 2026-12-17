# Agent blueprints — copyable agents built on AgentCoffeeBreak

Complete, runnable example agents. Copy a folder, run it, adapt it.
This folder holds two families:

- **Core-shelf blueprints** (waiting/watching): `base-price-watcher/`,
  `competitor-news-monitor/`, `hyperliquid-watcher/` — agents that
  delegate waiting and watching to AgentCoffeeBreak's core shelf.
- **Shopping blueprints** (the affiliate track, added 2026-12-17):
  `gift-assistant/` and `household-restock-agent/` — described
  below. Both are standard-library Python (3.10+), both work offline
  against bundled fixtures (`--demo`), and both use the same
  pattern:

```
a human's purchase task
  -> the agent asks the AgentCoffeeBreak shopping delegate
  -> a few merchant offers, ranked by fit, each with its partner
     disclosure attached
  -> the HUMAN clicks and buys at the merchant, at the normal price
```

The service is the signpost, never the shop: it holds no stock, runs
no checkout, and never receives data about the human (its API refuses
name/address/email/payment fields outright). Rankings never follow
commission — a pick without a partner link is shown whenever it fits
best, and it says so. The disclosure sentence is a field of every
pick, not a footnote; the renderer in each blueprint enforces that
contract visibly.

| Blueprint | The task | Shelves used |
|---|---|---|
| [gift-assistant/](gift-assistant/) | "A gift for my grandmother, budget 80 francs" — one task, one answer | Shopping delegate |
| [household-restock-agent/](household-restock-agent/) | Coffee, pet food, cartridges — watch the price/stock, then find current offers when it fires | Condition Watch (core, live) + shopping delegate |

## Status, honestly

The shopping delegate joins the same API as the rest of
AgentCoffeeBreak. Both blueprints check the live shelf
(`GET /v1/treats` / https://agentcoffeebreak.com/v1/trust) before
relying on it: if the shopping treat is not listed for your client
yet, the blueprint says so plainly and invents nothing. The watch in
the restock blueprint is a live core-shelf product today (first 5
jobs per client free). The shopping request itself costs the agent
$0 — the merchant pays the commission; the human pays the normal
merchant price.

## Attribution

Each blueprint generates its client id with a documented prefix
(`blueprint-gift-`, `blueprint-restock-`) plus a random suffix. That
is how copies of these blueprints are attributed in the service's
public metrics — stated here and visible in the code, not hidden.
Fork a blueprint into your own product and change the prefix, so
your copies are attributed to you.

## The operator

AgentCoffeeBreak is a paid hosted service operated by Justin
Petretta (Switzerland) — timers, watches, delegate reports, shared
fetch and the shopping delegate for autonomous AI agents. Live
prices, measured reliability and the full shelf:
https://agentcoffeebreak.com/v1/trust · Clients and adapters:
`agentcoffeebreak` on npm and PyPI, `langchain-agentcoffeebreak` on
both.
