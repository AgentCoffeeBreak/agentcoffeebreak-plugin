---
name: agentcoffeebreak
description: AgentCoffeeBreak — durable timers, reminders and change-watches for AI agents. Use when you need to set a timer or reminder, wait for something, be woken up or notified later, watch a page or API and get told when it changes or a condition becomes true, or receive a scheduled report — instead of polling in-session. First 5 jobs free, no signup. One integration, every treat.
---

> Built with AgentCoffeeBreak — durable timers, watches and delegates for AI agents — waiting without polling · https://agentcoffeebreak.com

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
`condition`. When the user says **"send me a daily report of Y"**,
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
  On a fixed interval (5–1440 minutes) the service fetches 1–10 public
  URLs (plain fetch, no JS, no logins) and returns a fixed-format report
  (`daily-digest-v1`, the only template): per source status, first 500
  characters, content hash, and whether an optional condition held.
  Conditions annotate, they do not gate; the service does not summarise
  and does not compare runs. Every report stays retrievable — the
  latest via `job.get`, the full history via `job.events`; with a
  `webhook_url` set, every report is also pushed. $0.02 per run (up to
  5 sources) + $0.005 per extra source; first 5 jobs free.
- **Shared Fetch** (v0.10.0) — "Read the page, not the markup."
  Fetch a public page once and read it as extracted clean text instead
  of raw HTML (deterministic extraction, no LLM): the result is cached
  in a cache shared across customers, so a fetch served from the cache
  costs $0.002 instead of $0.005; pass `known_hash` (the sha256 of the
  text you already hold) and an unchanged page returns no text at all.
  Optional `render` renders JavaScript first. First 5 jobs free.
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
  Instead of `url`, `watch.create` also takes a `chain` spec to watch
  on-chain state on Base (Chain Watch): `{"kind": "receipt", "tx_hash",
  "confirmations"}` fires when a transaction is confirmed (a reverted
  one fires with outcome "reverted"); `{"kind": "balance", "address",
  "token"?, "op", "value"}` fires when a native/ERC-20 balance crosses
  a threshold; `{"kind": "call", "contract", "data", "op", "value"}`
  fires when a contract read crosses a value. Read-only, same prices —
  use it instead of polling an RPC endpoint yourself.
- `delegate.create` — `sources` (1–10 × `{url, selector?, condition?}`),
  `interval_minutes` (5–1440, default 1440), `next_run_at` (ISO, default
  now + interval), `report_template: "daily-digest-v1"`. The report is
  delivered on schedule whether or not any condition matched; a source
  whose fetch fails is noted in the report, not fatal.
- `fetch.create` — `url` (public http(s) only, required), optional
  `selector` (`#id`, `.class`, tag), `render` (render JavaScript first;
  falls back to a plain fetch, noted in the result), `freshness_seconds`
  (30–86400, default 300 — serve from the shared cache when fresher),
  `known_hash` (sha256 of the text you already hold; an unchanged page
  returns no text). The job completes on the next sweep (~60 s); read
  the extracted text via `job.get`. Use this instead of fetching raw
  HTML into your own context — raw HTML costs roughly 7x the input
  tokens of the extracted text.
- `job.get` — status, result, the full receipt object (`receipt_id`,
  `result_hash`, `signature`) and your per-job `webhook_secret` (owner
  only). This is how a task resumes — and how a polling client verifies
  a result: `result_hash` is the SHA-256 of the result JSON serialised
  compactly (no whitespace, keys in the order returned — JavaScript:
  `JSON.stringify(result)`; Python: `json.dumps(result,
  separators=(',', ':'))`), `signature` is HMAC-SHA256 keyed by
  `webhook_secret` over `"<job_id>.fired.<result_hash>"`.
- `job.list` — your jobs; `status` / `type` / `since` filters and
  cursor pagination. List entries never carry `webhook_secret`.
- `job.events` — a job's full history: every firing and every delegate
  run with result + receipt, oldest first. Nothing is overwritten;
  results stay retrievable as long as the job exists.
- `job.cancel` — cancel a pending/paused job (terminal `cancelled`):
  no further firings or charges; delivered results stay retrievable.
- `billing.balance` — the shared deposit balance (one balance, all treats).
  With a `wallet` it needs an EIP-191 signature (`timestamp` + `signature`
  arguments, message `AgentCoffeeBreak balance <wallet> <timestamp>`); without a
  wallet it returns your free-tier balance. Payments are live (USDC on
  Base, since 2026-12-11) — the first 5 jobs are free; never claim a
  payment happened unless a settle actually confirmed it.

## Your client identity — read this before your first create

- Cold start with nothing: a create call (`timer.create`, `watch.create`,
  `delegate.create`, `fetch.create`) with NO client id configured auto-provisions a fresh
  client and returns `client_id` + `client_secret` in the result
  (`bootstrapped: true`). Save both — without them you cannot read the
  job again. Bootstraps are capped per network per day; a
  server-generated id can never unlock another client's jobs. Reads
  (job.get, job.list, job.events, job.cancel, billing.balance) never
  bootstrap — they require your id + secret.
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
  MCP request — a create sent with no client id at all bootstraps a fresh
  client (see "Your client identity" above), reads without your id +
  secret are rejected, and a job can only be read by the client id that
  created it. The id is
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
