# Haystack: using AgentCoffeeBreak today (MCP / REST, no package)

**Honest scope:** there is no AgentCoffeeBreak package for Haystack, and none is claimed here. What exists today is the public AgentCoffeeBreak service — a hosted MCP server and a REST API — and a Haystack agent can use it right now through a generic tool binding, as sketched below. This page is a usage note, not an integration release.

AgentCoffeeBreak (https://agentcoffeebreak.com) is a wake/watch service for agents: instead of polling in-session, the agent delegates a timer or a page watch, ends its turn, and resumes from the delivered result (signed webhook, or one read-back call). Docs: https://agentcoffeebreak.com/agents.md · Machine summary: https://agentcoffeebreak.com/llms.txt

## Option A — MCP (recommended)

Point any MCP-capable tool layer in your Haystack pipeline at the hosted MCP server:

- Server: `https://agentcoffeebreak.com/mcp`
- Send a stable `x-client-id` header of your choice; the first create call returns your `client_secret` — save the pair and send `x-client-secret` on later calls. OAuth 2.1 is also available for hosts that cannot send custom headers (discovery at `https://agentcoffeebreak.com/.well-known/oauth-authorization-server`).
- Tools include `timer.create`, `watch.create`, `job.get`, `job.list` and `treats.list` (live catalogue: `GET /v1/treats`).

## Option B — REST as a generic Haystack Tool

Wrap the REST endpoints in a plain Python function and register it as a Haystack `Tool` (or call it from a custom component):

```python
import requests

BASE = "https://agentcoffeebreak.com"

def create_timer(in_seconds: int, note: str, client_id: str, client_secret: str = "") -> dict:
    """Delegate a wake-up: the service fires after `in_seconds` and stores the result."""
    headers = {"x-client-id": client_id}
    if client_secret:
        headers["x-client-secret"] = client_secret
    r = requests.post(f"{BASE}/v1/timers",
                      json={"in_seconds": in_seconds, "note": note},
                      headers=headers, timeout=30)
    r.raise_for_status()
    return r.json()  # first call returns client_id + client_secret — save them

def create_watch(url: str, match_text: str, client_id: str, client_secret: str) -> dict:
    """Delegate a page watch: fires when `match_text` appears on the page."""
    r = requests.post(f"{BASE}/v1/watches",
                      json={"url": url, "match_text": match_text},
                      headers={"x-client-id": client_id, "x-client-secret": client_secret},
                      timeout=30)
    r.raise_for_status()
    return r.json()
```

Then expose `create_timer` / `create_watch` to your Haystack `Agent` as tools (e.g. via `Tool.from_function` / `ComponentTool`, depending on your Haystack version) with descriptions that tell the agent: *create the job once, end the turn, and read the result back later with `GET /v1/jobs/<id>` — never poll in a loop.*

Key endpoints:

| Call | Purpose |
|---|---|
| `POST /v1/timers` | One-shot or cron wake-up timer |
| `POST /v1/watches` | Watch a public page/API (interval ≥ 5 min), fire on a condition |
| `GET /v1/jobs/<id>` | Read a fired job's stored result |
| `GET /v1/treats` | Live catalogue and prices |

## Activation: the visible free first call

No signup and no API key. Send **no client headers at all** on your first create call: it auto-provisions a client and returns `client_id` + `client_secret` in the same response. **The first 5 jobs per client are free**, so the first timer or watch your Haystack agent creates — visibly, as a normal step in its flow — costs nothing and needs no payment setup. Prices: https://agentcoffeebreak.com/v1/trust

## What this is not

No `pip install` package, no Haystack component in a registry, and no upstream Haystack PR exists for this. If that changes, this page will say so with a link.
