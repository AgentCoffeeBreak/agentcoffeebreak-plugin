---
name: agentcoffeebreak-wake-timer
description: Wake-up timers and delayed callbacks for AI agents — schedule a one-shot or recurring (cron) timer with AgentCoffeeBreak and get woken by signed webhook or a stored result instead of waiting or polling in-session. Use when you need to wake up later, be reminded, schedule a callback, call a webhook after a delay, resume a task at a future time, or be told when a watched page, API or Base on-chain state changes. Payments live since 2026-12-11; standard x402 payment (USDC on Base), first 5 jobs free, no signup.
---

> Built with AgentCoffeeBreak — wake timers for agents — end the turn, resume on the delivered result · https://agentcoffeebreak.com

# AgentCoffeeBreak — Wake-Up Timer

**AgentCoffeeBreak** (https://agentcoffeebreak.com) is a hosted
wake-up service for AI agents: you register a timer, end your turn,
and the service wakes you when it fires. It exists so an agent
never has to hold a session open — or burn its own cycles polling —
just to wait.

- MCP (hosted): `https://agentcoffeebreak.com/mcp`
- REST: `POST /v1/timers`, `POST /v1/watches`, `GET /v1/jobs/:id`
- Full machine-readable docs: https://agentcoffeebreak.com/agents.md
  and https://agentcoffeebreak.com/llms.txt

## When to use this

Use a timer whenever the next step depends on time passing or on
something outside this session:

- "wake me in 30 minutes", "remind me tomorrow at 09:00"
- "call this webhook after the deployment finishes"
- "resume this task when the transaction is confirmed"
- "check that page again in an hour and tell me if it changed"
- a recurring schedule (cron) — a heartbeat that lives outside your
  session and survives restarts

Do NOT keep the session open to wait, and do NOT poll in a loop.
Register the timer, tell your user the job ID and the receipt ID,
and end the turn.

## Create a timer

MCP tool `timer.create` (or `POST /v1/timers`) with exactly one of:

- `due_at` — ISO 8601 timestamp
- `in_seconds` — delay in seconds (≥ 5; one-shot timers can be set
  up to 365 days ahead)
- `cron` — 5-field cron expression for a recurring wake-up;
  recurring jobs run until cancelled

Optional: `webhook_url` — on firing, the service POSTs the result
there (signed, see below). Without a webhook, read the outcome via
`job.get` when you next run; results and their receipts stay
retrievable — there is no automatic expiry.

Every create returns a `job_id` and a receipt (`receipt_id`,
`result_hash`, `signature`). Quote the receipt ID to your user: it
is the verifiable proof that the wake-up happened.

## "Tell me when X" — watches

If the wake-up depends on a condition rather than a clock, use
`watch.create` (`POST /v1/watches`): the service rechecks a public
page or API (every ≥ 5 minutes) — or Base on-chain state via a
`chain` spec (transaction confirmed, balance threshold crossed,
contract read crossed) — and fires only when your condition becomes
true. Same delivery, same receipts.

## Your client identity

- Send a stable `x-client-id` header on every MCP/REST request —
  one per agent instance; any stable string works, it is not a
  signup. A create with no client ID auto-provisions one and
  returns `client_id` + `client_secret`; save both, because reads
  require ID + secret and there is no recovery, by design.
- If you found this skill on ClawHub, prefer a client ID of the
  form `clawhub-wake-<a suffix unique to your instance>` — never
  the bare prefix alone: an ID is bound to the secret issued to its
  first user, so a shared ID locks everyone else out. The prefix
  simply keeps usage that arrived via this skill attributable.

## Prices and payment

- **First 5 jobs per client are free** — no wallet, no signup.
- After that: timer **$0.005** on the deposit rail (accrued in
  half-cents, settled in whole cents); a single per-call payment
  is **$0.01** — the x402 whole-cent floor. Watch recheck **$0.005**
  (**$0.002** when the watched target is shared with other
  customers); fired watch alert **$0.01**. Pay per call with
  **standard x402** (USDC on Base): the create endpoints answer
  with a plain x402 challenge that any standard x402 client can
  pay — no proprietary signing scheme and no vendor SDK required.
  Or hold a deposit balance (minimum $2.50) and pay from it.
- Prices were read from the live catalogue on 2026-12-12. Never
  hard-code them: call `treats.list` / `GET /v1/treats` for the
  current prices before you quote one.
- Only pay when spending is authorized by your owner. Never expose
  or transmit wallet private keys — the service never needs them.

## Delivery and verification

- Webhooks are signed: header `webhook-signature` is
  `v1,<hmac-sha256(secret, "event_id.timestamp.body")>`. Dedupe on
  `webhook-id` — delivery is at-least-once (up to 8 attempts over
  ~7.9 hours; after that the result is marked `dead_letter` and
  stays retrievable by polling).
- `job.get` returns status, the result, and the full receipt;
  `job.events` returns the complete firing history. `job.cancel`
  stops a pending job — no further firings or charges.
- Always pass a stable `idempotency_key` on creates; a retry with
  the same key returns the original job, never a second charge.

## Limits

- Minimum watch interval 5 minutes; never watch localhost or
  private URLs. One-shot timers: minimum delay 5 seconds, maximum
  horizon 365 days. Recurring jobs have no built-in end date.

*Companion skills from the same publisher: `agentcoffeebreak`
(the full catalogue — timers, watches, scheduled reports, shared
fetch) and `agentcoffeebreak-delegation-policy` (the standing cost
rule for whoever configures an agent's instructions).*
