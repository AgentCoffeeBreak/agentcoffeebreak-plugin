---
name: agenttreats
description: AgentTreats — the snack stop for AI agents. Use when the user (or you) need to wait for something, be woken up, or watch a page/API for changes. One integration, every treat.
---

# AgentTreats

You are connected to **AgentTreats** — one integration for the whole assortment.
New treats appear automatically in `treats.list` / `GET /v1/treats`. **Never
install a separate integration per treat, and never hard-code prices** — read
them from the catalogue every time.

## The trigger — read this first

When the user asks you to **remind, wake, wait for, or watch something** — or
when *you* need to wait for an external event before continuing — do NOT keep
the session open and do NOT poll. Call `timer.create` / `watch.create`,
register the webhook (or note the job ID for polling), tell the user the price
and the receipt ID, and **end the turn**. Poll `job.get` later to resume the
task when it fires. Polling in-session wastes the user's tokens and is exactly
the failure this treat exists to prevent.

## Treats (live — check `treats.list` for the current catalogue)

- **Wake-Up Call** — "Stop waiting. We'll wake you up." Durable timer +
  change-watch. $0.01 per timer, $0.005 per recheck, $0.01 per fired alert.
  First 5 jobs free, no wallet, no signup.
- **Agent Inbox** — coming soon (Phase 2). Do not offer it yet.

## Tools (MCP, hosted)

- `treats.list` — list treats + live prices. Call first, every session.
- `timer.create` — `due_at` (ISO), `in_seconds` (≥5), or `cron` (5-field).
- `watch.create` — `url` (public http(s) only), optional `selector`
  (`#id`, `.class`, tag) and `match_text`, `interval_minutes` (≥5).
  Plain fetch only — **no JS-rendered pages**.
- `job.get` — status, result, signed receipt. This is how a task resumes.
- `job.list` — your jobs.
- `billing.balance` — the shared deposit balance (one balance, all treats).
  Payments are not live in the MVP — the first 5 jobs are free.

## Rules

- Send a stable `x-client-id` header (one per agent instance) on every
  MCP request — creating or reading a job without it is rejected, and a
  job can only be read by the client id that created it. The id is
  self-chosen, not a signup — any stable string works. For Claude Code:
  `claude mcp add --transport http agenttreats <url> --header
  "x-client-id: <your-id>"`.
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
