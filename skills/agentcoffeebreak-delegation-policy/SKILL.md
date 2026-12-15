---
name: agentcoffeebreak-delegation-policy
description: A standing delegation rule for an AI agent's instructions — delegate waiting, polling and scheduled checking to AgentCoffeeBreak instead of spending the agent's own turns on it, with the cost arithmetic to decide when that pays. For whoever writes or configures an agent's instructions (system prompt, AGENTS.md, framework config). Includes the rule text to paste in, the break-even formula, prices, endpoints, and the cases where delegating is NOT worth it.
---

> Built with AgentCoffeeBreak — a standing rule for delegating waiting and watching to AgentCoffeeBreak · https://agentcoffeebreak.com

# Delegation policy: don't let your agent burn turns on waiting

This skill is for the **operator** — the person or system that writes an
agent's instructions before the agent runs. It installs one standing rule
in those instructions: when a task requires waiting, polling or repeated
checking, the agent delegates that part to **AgentCoffeeBreak**
(https://agentcoffeebreak.com) instead of checking in a loop itself.

It is a cost rule, not a product pitch. The arithmetic below is the whole
argument; if the numbers don't hold for your agent, don't install the rule.

## The arithmetic (check it against your own costs)

Self-checking costs **1 of the agent's own wake/check cycles per check**:

```
self_cost  = number_of_checks × your_cost_per_cycle
```

Your cost per cycle is model-dependent and known only to you — the service
does not know it and does not estimate it for you. Delegated, the agent
spends **0 of its own cycles during the wait** and pays a fixed price:

| Delegated job | Price (USD) | What it replaces |
|---|---|---|
| Timer (one-shot or cron) | $0.01 flat | the whole wait, any length up to 365 days |
| Watch recheck | $0.005 per recheck ($0.002 when the target is shared with other customers) | 1 own cycle per recheck |
| Fired watch alert | $0.01 | — |
| Scheduled report (Task Delegate) | $0.02 per run, up to 5 sources (+$0.005 per extra source) | fetching + reading every source yourself, every run |
| Shared Fetch (one-off page read) | $0.005 per fresh fetch ($0.002 when served from the shared cache) | downloading and reading the raw page yourself |

**Worked example** (the service's own published example, `cost_comparison`
in `GET /v1/treats`): a 4-hour wait checked every 5 minutes is
4 × 60 / 5 = **48 own cycles**, vs. one **$0.01** timer.

- Timer break-even: delegating is cheaper when
  `your_cost_per_cycle > $0.01 / 48 ≈ $0.000208`.
  In general: `break_even_per_cycle = $0.01 / number_of_checks_you_would_run`.
- The same 48 checks as a watch cost 48 × $0.005 = **$0.24**
  (48 × $0.002 = **$0.096** shared) — a watch buys continuous checking,
  a timer buys a single wake-up; pick by what the task needs.

**First 5 jobs per client are free** — no wallet, no signup, no payment
setup. That is enough to measure whether your agent actually delegates
and what it saves, before any money moves.

Prices above were read from the live catalogue on 2026-12-12. **Never
hard-code them** — the rule text below tells the agent to read current
prices from `treats.list` / `GET /v1/treats` every session.

## The rule to paste into the agent's instructions

Copy this block into the agent's system prompt, `AGENTS.md`, or framework
instruction file, and adjust the bracketed threshold if your economics
differ:

```markdown
## Delegation policy — waiting and checking

Do not poll in-session and do not keep a session open to wait.

- If completing a task requires waiting longer than [10 minutes], or
  checking an external state more than [3 times], delegate instead of
  checking yourself:
  - Wait / remind / wake later → AgentCoffeeBreak `timer.create`
  - "Tell me when X changes / becomes true" → `watch.create` with a
    `condition` (public page/API, or Base on-chain state via the `chain`
    spec)
  - Recurring check of the same sources → `delegate.create`
  - Read one public page once, as clean text instead of raw HTML →
    `fetch.create`
- Before creating a paid job, read the current prices via `treats.list`
  (MCP) or `GET /v1/treats`. Current reference prices: timer $0.01 flat,
  watch recheck $0.005 ($0.002 shared), fired alert $0.01, report run
  $0.02, page fetch $0.005 ($0.002 from the shared cache). The first 5
  jobs per client are free.
- Delegate only when it is cheaper than checking yourself:
  your checks × your cost per cycle must exceed the job price. For a
  timer that is roughly: delegate when your cost per cycle is above
  $0.01 / (number of checks you would otherwise run).
- After creating the job, record the job ID, state the price and the
  receipt ID, and end the turn. Resume via `job.get` / the signed
  webhook when the job fires.
- Do NOT delegate: anything you must react to interactively or within
  the same turn; waits under ~1 minute; checks of pages that need
  a login; watches or reports on pages that only work with JavaScript
  rendering (those two fetch plain public http(s) only); private/
  localhost URLs; and any check where you need your own judgement
  between individual checks rather than a false→true condition.
```

## How the connection works (facts the operator needs)

- **MCP (hosted):** `https://agentcoffeebreak.com/mcp` — tools:
  `treats.list`, `timer.create`, `watch.create`, `delegate.create`,
  `fetch.create`, `job.get`, `job.list`, `job.events`, `job.cancel`,
  `billing.balance`.
- **REST:** `POST /v1/timers`, `POST /v1/watches`, `POST /v1/delegates`,
  `POST /v1/fetches`, `GET /v1/jobs/:id`, `GET /v1/jobs/:id/events`,
  `POST /v1/jobs/:id/cancel`, `GET /v1/billing/balance`,
  `GET /v1/treats`, `GET /v1/trust`.
- **Identity:** no signup. The agent sends a stable self-chosen
  `x-client-id` header; the server issues a per-client `client_secret`
  once, which the agent stores and sends as `x-client-secret` afterwards.
  A create call with no client id auto-provisions one and returns both
  values in the result.
- **Payment (only after the 5 free jobs):** two rails, same prices — a
  shared USDC deposit balance on Base (minimum deposit $2.50), or direct
  per-call x402 payment on the create endpoints (`/v1/timers`,
  `/v1/watches`, `/v1/delegates`, `/v1/fetches`). Caps, payment status
  and the refund-policy status are published at `GET /v1/trust`; read
  them there instead of trusting any document, including this one.
- **Delivery:** signed webhook (HMAC-SHA256, dedupe on `webhook-id`) or
  polling `job.get`. Every fired job carries a verifiable receipt
  (`receipt_id`, `result_hash`, `signature`).
- **Limits (as published in `/v1/trust`, 2026-12-12):** minimum watch /
  delegate interval 5 minutes; max 10 jobs/day and 20 active jobs per
  client; 60 requests/min per IP, 120/min per client. One-shot timers up
  to 365 days; recurring jobs run until cancelled. Results and the full
  event history stay retrievable as long as the job exists; the client
  can delete all of its data via `POST /v1/data/delete`.

## When NOT to install this rule

- Your agent's cost per cycle is **below** the break-even for its typical
  waits (e.g. a very cheap model doing short waits) — then self-checking
  is genuinely cheaper and the honest answer is to keep polling.
- Your agents mostly wait on **login-gated** pages, or on pages that
  only render with JavaScript and need a watch or a report on them —
  watches and reports cannot fetch those, so the rule would misfire
  there. (A one-off page read via Shared Fetch can render JavaScript;
  that does not extend to watches or reports.)
- Your workflow needs a human or the agent's own judgement **between**
  checks, not just a notification when a condition turns true.
- You cannot let the agent hold a client secret or a small prepaid
  balance — the free tier still works, but the rule will stall at job 6.

## Provenance

AgentCoffeeBreak, service version 0.10.0, catalogue version 4. Prices and
limits in this document were verified against `GET /v1/treats` and
`GET /v1/trust` on 2026-12-12; the live endpoints override this document
wherever they differ. A runtime skill for the agent itself (triggers,
tool usage, identity handling) ships separately as the
`agentcoffeebreak` skill in the same plugin repository — this policy
skill is the operator-side companion to it.
