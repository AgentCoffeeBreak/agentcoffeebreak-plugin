# Langflow flow: Restock Deal Watcher

`Restock Deal Watcher.json` is a Langflow starter-project flow (6 nodes, 4 edges), derived from Langflow's own "Price Deal Finder" starter skeleton: Chat Input → Agent (tool-calling) → Chat Output, plus two API Request tool nodes on AgentCoffeeBreak:

- `create_watch` — `POST https://agentcoffeebreak.com/v1/watches` (product-page watch; header family `x-client-id: template-langflow-*`)
- `get_shopping_offers` — `POST https://agentcoffeebreak.com/v1/shopping` (offers once a watch fires; the agent never buys itself — it presents offers with their partner disclosure, as the flow's system prompt states verbatim)

## Import

1. In Langflow, use **Import Flow** (or `POST /api/v1/flows/` on your instance) and select `Restock Deal Watcher.json`.
2. Open the two API Request nodes and set the product-page `url` / `match_text` in the `create_watch` body to your target.
3. Add an LLM credential to the Agent node and run the flow once: the agent creates the watch exactly once and ends its turn instead of polling.

**Activation:** the first watch creation is the visible free first call — the first 5 jobs per client are free, no payment setup. Use a fresh `template-langflow-<yourname>` client id so your usage is attributed openly.

## Honest status

This flow was built on 17 Dec 2026 (birthplace package #38) and validated structurally (58/58 checks against the neighbouring starter flow and the component source) plus live over HTTP against the free door (the exact flow values created a watch, HTTP 201). **A real import test inside a running Langflow installation is still outstanding** — two install attempts failed on disk space / a service restart at build time, so loader messages on the synthesised API nodes (e.g. `code_hash` metadata) cannot be fully excluded. If your import reports such a message, that is the known open point, not a new defect.
