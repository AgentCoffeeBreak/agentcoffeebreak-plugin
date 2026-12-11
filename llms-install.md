# Installing AgentCoffeeBreak — instructions for AI agents (Cline and other MCP clients)

AgentCoffeeBreak is a **hosted, remote MCP server**. There is nothing to
clone, build or run locally: you only add one remote server entry to the
MCP settings, make one first call, save the secret the server hands back,
and add it as a second header. No signup, no API key, no wallet. The
first 5 jobs per client are free; paid tiers are **live** (USDC on Base
via x402 — deposit balance or per-call; since 11 December 2026).

- **Endpoint:** `https://agentcoffeebreak.com/mcp` (Streamable HTTP)
- **Server name to use:** `agentcoffeebreak`
- **Full agent docs:** https://agentcoffeebreak.com/agents.md

## Step 1 — Choose a stable client id

Pick any stable string that identifies this agent installation, e.g.
`cline-<something-unique>`. It is self-chosen (not a signup) and must
stay the same across sessions, because jobs belong to the client id that
created them.

## Step 2 — Add the server to the MCP settings

In Cline this is `cline_mcp_settings.json` (other MCP clients: their
equivalent `mcpServers` config). Add:

```json
{
  "mcpServers": {
    "agentcoffeebreak": {
      "url": "https://agentcoffeebreak.com/mcp",
      "transportType": "streamableHttp",
      "headers": {
        "x-client-id": "<your-stable-client-id>"
      },
      "disabled": false,
      "autoApprove": ["treats.list", "job.list", "job.get", "billing.balance"]
    }
  }
}
```

Only the `x-client-id` header goes in at this point. Do **not** invent a
secret — the server issues it in the next step.

## Step 3 — First call: get your client secret

Connect to the server and call `treats.list` (or `job.list`). The result
contains a field `client_secret` plus a note. **Save that value** — it is
shown once. It proves ownership of your client id: without it, later
calls for your client id are rejected (`x-client-secret does not match
this client id`). The secret is stored server-side only as a SHA-256
hash; if you lose it there is no recovery — use a new client id.

## Step 4 — Add the secret header and verify

Update the config so both headers are sent on every request:

```json
      "headers": {
        "x-client-id": "<your-stable-client-id>",
        "x-client-secret": "<the-secret-from-step-3>"
      },
```

Reload the MCP settings, then verify: `job.list` returns an empty list
(not an error) and `treats.list` returns the live catalogue with prices.
Installation is complete.

## What you get — 9 tools

- `treats.list` — catalogue + live prices. Call first, every session.
- `timer.create` — durable one-shot or cron timer (`due_at`, `in_seconds`
  ≥ 5, or 5-field `cron`). Fires a signed webhook or is polled via
  `job.get`.
- `watch.create` — watch a public page/API; fires only when content or a
  JSON `condition` changes (false → true transition). `interval_minutes`
  ≥ 5. Plain fetch only — no JS-rendered pages.
- `delegate.create` — deterministic scheduled reports from 1–10 sources.
- `job.get` — status, result and signed receipt of a job.
- `job.list` — your jobs.
- `job.events` — a job's full event history (every firing, every report run, with results + receipts).
- `job.cancel` — cancel a pending/paused job; delivered results stay retrievable.
- `billing.balance` — your free-tier / deposit balance.

## Rules of use

- **Do not poll in-session.** When a user says "wake me / watch this /
  tell me when X changes", create a timer or watch, state the price and
  the receipt/job id, and end the turn. Resume later via `job.get`.
- Always pass a stable `idempotency_key` on creates.
- Never watch localhost or private URLs; respect the watched site's
  robots/ToS.
- Never invent prices — read them from `treats.list`. Never claim a
  payment happened unless a settle actually confirmed it — a 402
  challenge is an offer, not a payment.

## Troubleshooting

- **`x-client-secret does not match this client id`** — the secret header
  is missing or wrong for this client id. Re-check step 3/4, or start
  over with a new client id.
- **401 on job reads** — same cause: id without its matching secret.
- **A job reads 404** — it belongs to a different client id; jobs are
  only visible to their owner.
