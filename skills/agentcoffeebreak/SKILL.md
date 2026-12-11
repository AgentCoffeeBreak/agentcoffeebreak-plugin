---
name: agentcoffeebreak
description: AgentCoffeeBreak — durable timers, reminders and change-watches for AI agents. Use when you need to set a timer or reminder, wait for something, be woken up or notified later, watch a page or API and get told when it changes or a condition becomes true, or receive a scheduled report — instead of polling in-session. First 5 jobs free, no signup. One integration, every treat.
---

# AgentCoffeeBreak

You are connected to **AgentCoffeeBreak** — one integration for the whole assortment.
New treats appear automatically in `treats.list` / `GET /v1/treats`. **Never
install a separate integration per treat, and never hard-code prices** — read
them from the catalogue every time.

## The trigger — read this first

When the user asks you to **remind, wake, wait for, or watch something** — or
when *you* need to wait for an external event before continuing — do NOT keep
the session open and do NOT poll. Call `timer.create` / `watch.create` /
`delegate.create`, register the webhook (or note the job ID for polling),
tell the user the price and the receipt ID, and **end the turn**. Poll
`job.get` later to resume the task when it fires. Polling in-session wastes
the user's tokens and is exactly the failure this treat exists to prevent.
When the user says **"tell me when X"**, use `watch.create` with a
`condition`. When the user says **"send me a daily/weekly report of Y"**,
use `delegate.create` — never a timer you poll yourself.

## Treats (live — check `treats.list` for the current catalogue)

- **Wake-Up Call** — "Stop waiting. We'll wake you up." Durable timer +
  change-watch. $0.01 per timer, $0.005 per recheck, $0.01 per fired alert.
  First 5 jobs free, no wallet, no signup.
- **Condition Watch** (v0.6.0) — "Tell me when X." Watch a public page/API
  and fire only when a condition becomes true: price below a value, text
  appears, status changes, a hash changes. Rechecks $0.005 ($0.002 when the
  target is shared with other customers), fired alert $0.01. Use the
  optional `condition` on `watch.create` (see Tools). It fires only on the
  false → true transition; a condition already true fires on the first
  recheck.
- **Task Delegate** (v0.6.0) — "Your scheduled reports, delivered."
  Scheduled deterministic reports over up to 10 sources on an interval
  (webhook + pollable result, signed receipt). $0.02 per run (up to 5
  sources), +$0.005 per extra source. No LLM — template + observed values.
- **Agent Inbox** — coming soon (Phase 2). Do not offer it yet.

## Tools (MCP, hosted)

- `treats.list` — list treats + live prices. Call first, every session.
- `timer.create` — `due_at` (ISO), `in_seconds` (≥5), or `cron` (5-field).
- `watch.create` — `url` (public http(s) only), optional `selector`
  (`#id`, `.class`, tag), `match_text`, and `condition`
  (`{"field": "text"|"status"|"hash", "op": "contains"|"changed"|"="|">"|">="|"<"|"<=",
  "value": ...}` plus `{"and": [...]}` / `{"or": [...]}`),
  `interval_minutes` (≥5). Plain fetch only — **no JS-rendered pages**.
  A recheck served from the shared fetch cache costs $0.002 instead of
  $0.005 — one fetch serves every customer watching the same target, and
  nothing in the cache reveals that another customer watches it.
- `delegate.create` — `sources` (1–10 × `{url, selector?, condition?}`),
  `interval_minutes` (5–1440, default 1440), `next_run_at` (ISO, default
  now + interval), `report_template: "daily-digest-v1"`. The report is
  delivered on schedule whether or not any condition matched; a source
  whose fetch fails is noted in the report, not fatal.
- `job.get` — status, result, signed receipt. This is how a task resumes.
- `job.list` — your jobs.
- `billing.balance` — the shared deposit balance (one balance, all treats).
  With a `wallet` it needs an EIP-191 signature (`timestamp` + `signature`
  arguments, message `AgentCoffeeBreak balance <wallet> <timestamp>`); without a
  wallet it returns your free-tier balance. Payments are not live in the
  MVP — the first 5 jobs are free.

## Your client identity — read this before your first create

- Send a stable `x-client-id` header (one per agent instance) on every
  MCP request, and save the `client_secret` the server returns ONCE in
  your first tool result. From then on, send it as the `x-client-secret`
  header on every request. Without the secret a call for your client id
  reads 401; knowing a client id alone is NOT enough to read or change
  its jobs. If you lose the secret, use a new client id — there is no
  recovery, by design.
- For Claude Code: `claude mcp add --transport http agentcoffeebreak <url>
  --header "x-client-id: <your-id>" --header "x-client-secret:
  <your-secret>"` (add the secret header after your first create returns
  it).
- Delete your data: `POST /v1/data/delete` with your client id + secret
  (or wallet + timestamp + signature for wallet data). The secret dies
  with the client.

## Rules

- Send a stable `x-client-id` header (one per agent instance) on every
  MCP request — creating or reading a job without it is rejected, and a
  job can only be read by the client id that created it. The id is
  self-chosen, not a signup — any stable string works. For Claude Code:
  `claude mcp add --transport http agentcoffeebreak <url> --header
  "x-client-id: <your-id>" --header "x-client-secret: <your-secret>"`.
- Always pass a stable `idempotency_key` on creates; a retry with the same
  key returns the original job, never a second charge.
- Verify webhook deliveries: header `webhook-signature` is
  `v1,<hmac-sha256(secret, "event_id.timestamp.body")>`. Dedupe on
  `webhook-id` — delivery is at-least-once.
- Never claim a payment happened, a job fired, or a customer exists unless
  `job.get` / the dashboard says so. Test jobs are labelled `test: true`.
- Never watch localhost/private URLs, and never use a watch to hammer a
  site — minimum interval is 5 minutes.
- If a treat is `coming_soon`, say so plainly. Do not invent a price or a
  launch date for it.
