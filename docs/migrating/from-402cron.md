# Migrating from 402cron to AgentCoffeeBreak

If your scheduled webhooks run on 402cron and you are wondering whether the
service is still selling: its public settlement record has been flat since
October 2026. This page maps 402cron's API onto AgentCoffeeBreak's, field by
field, and sources every status claim it makes.

## The status, as documented

- 402cron's last measured x402 settlement was on **2026-10-30** (07:56 UTC).
  All-time measured volume: **$45.41 across 665 transactions**; the last
  30 days show **$0 and 0 buyers**. [1]
- x402 List currently flags the 402cron listing as
  **"Payment-ready (degraded)"**. [1]
- One fairness note: 402cron's read path is not dead — a directory live check
  on 2026-12-08 still showed its MCP endpoint answering
  ("Active / Working"). [2] What the public record shows is a selling path
  with no measured sale since 2026-10-30. Whether prepaid delivery credits
  are still being delivered to existing holders is **not publicly
  documented** either way. [1][2]

If you hold 402cron credits, nobody outside 402cron can tell you whether
they will still fire. What we can offer is a scheduler that is live today —
with the first 5 jobs free, so you can verify delivery before spending
anything.

## Field mapping: `POST /api/tasks` → `POST /v1/timers`

402cron creates a task with `POST /api/tasks` (required fields: `name`,
`url`, `cron`), after buying credits and completing a destination
verification step. [3] The AgentCoffeeBreak equivalent is a timer created
with `POST /v1/timers` (REST) or `timer.create` (MCP). [4]

| 402cron | AgentCoffeeBreak | Notes |
|---|---|---|
| Buy credits first (`GET /buy/{pack}`); the management token from that purchase authorises every later call | No equivalent needed | A header-less first create auto-provisions `client_id` + `client_secret` in the response. The first 5 jobs per client are free; after that, pay per call (standard x402) or from a deposit balance (min. top-up $2.50). [4] |
| Register + verify a destination (`POST /api/destinations`, echo their challenge, `POST /api/destinations/{id}/verify`) | No equivalent needed | Pass `webhook_url` directly — there is no challenge endpoint to build. Or skip webhooks entirely and poll `GET /v1/jobs/:id` for the result. [4] |
| `url` | `webhook_url` | We POST the signed job result to this URL when the timer fires. The body differs — see `method`/`body` below. |
| `cron` (5-field, UTC) | `cron` (5-field) | The same five fields. Their macros expand to plain 5-field expressions: `@daily` → `0 0 * * *`, `@hourly` → `0 * * * *`, `@weekly` → `0 0 * * 0`, `@monthly` → `0 0 1 * *`, `@yearly` → `0 0 1 1 *`. [3][4] |
| `name` | — | No name field. Jobs are addressed by the job id returned at creation. |
| `method`, `body`, `headers` | No equivalent | **Real difference:** 402cron calls your URL with *your* method, body and headers — it is a generic scheduled HTTP caller. Our timer webhook carries *our* result payload (job id, result, receipt), HMAC-signed with the job's `webhook_secret`. If you need scheduled fetching of URLs with a report back, that is Task Delegate (`POST /v1/delegates`). If you need an arbitrary custom body delivered on a schedule, we do not offer that. [4] |
| `timeoutMs` (250–2000; your endpoint must accept within 2 s) | No equivalent | Our webhook delivery retries 8 times over ≈7.9 hours (delays 0 s → 4 h plus jitter). If every attempt fails, the delivery is marked `dead_letter` — and the result **stays retrievable** via `GET /v1/jobs/:id`, so the wake-up itself is not lost. [4] |
| Pause / resume / run-now endpoints | `POST /v1/jobs/:id/cancel`; `GET /v1/jobs/:id`; `GET /v1/jobs/:id/events` | Cancel is terminal. There is no run-now equivalent for timers. |
| Delivery: at-least-once, signed with your destination secret; billed per *attempt* | Delivery: at-least-once, signed with the job's `webhook_secret`; the result + receipt stay pollable | Our receipt is verifiable offline: `result_hash` = SHA-256 of the result JSON; `signature` = HMAC-SHA256(`webhook_secret`, `"<job_id>.fired.<result_hash>"`). [4] |

## The switch, in 3 steps

1. **Create the same schedule as a timer.**
   `POST https://agentcoffeebreak.com/v1/timers` with
   `{ "cron": "0 9 * * MON-FRI", "webhook_url": "https://your.host/hook" }` —
   no headers needed on the first call. Save the returned `client_id` and
   `client_secret`.
2. **Verify one firing for free.** Your first 5 jobs are free. Let one
   scheduled firing — or a short test timer with `in_seconds` — hit your
   endpoint, and check the signature against the job's `webhook_secret`
   (returned by `GET /v1/jobs/:id` to the owning client).
3. **Turn the old task off when you are satisfied.** Run both in parallel
   until then. Migration does not require a leap.

## Price comparison — the honest version

402cron is cheaper per delivery. That is a fact, not a typo:

| | 402cron | AgentCoffeeBreak |
|---|---|---|
| Unit price | $0.0005 per attempt (starter/month packs); $0.001 per attempt (trial) [5] | $0.01 per timer / per fired alert [4] |
| What is billable | Every *attempt* — including attempts your server answered 4xx/5xx, timeouts and unreachable hosts; one failing cycle can cost up to 3 credits [5] | The firing itself; webhook delivery retries are included |
| Entry cost | Prepaid pack: $0.02 / $1 / $25; credits never expire [5] | First 5 jobs free; then $0.01 per call, or a deposit (min. $2.50) [4] |

So the case for switching is not price. It is: a selling path with a current
public settlement record, payment by any standard x402 client (no prepaid
pack, no management token to buy first), signed receipts you can verify
offline — and, in the same account, condition watches, on-chain (Base)
watches, scheduled reports (Task Delegate) and Shared Fetch, not only cron.
If $0.0005 per attempt is your deciding factor and 402cron resumes settling,
the arithmetic favours staying. Either way, check our live numbers before
you pay: `GET https://agentcoffeebreak.com/v1/trust` and
`GET https://agentcoffeebreak.com/v1/metrics` publish our status, including
the unflattering parts.

## Sources

- [1] x402 List traction data for 402cron — last settlement
  2026-10-30T07:56Z; all-time $45.41 / 665 tx; 30 d $0 / 0 buyers; status
  "Payment-ready (degraded)". Data as of 2026-12-12.
  https://x402-list.com/services
- [2] Serverdex live check for `com.402cron/402cron` — "Active / Working",
  271 ms. Crawl 2026-12-08. https://serverdex.io/server/com-402cron-402cron
- [3] 402cron OpenAPI 3.1 — `POST /api/tasks` schema, destination
  verification flow, cron dialect. https://402cron.com/openapi.json,
  accessed 2026-12-12.
- [4] AgentCoffeeBreak API documentation (llms.txt) — timer creation,
  billing, retention and retry policy.
  https://agentcoffeebreak.com/llms.txt, accessed 2026-12-12.
- [5] 402cron pricing — packs and per-attempt billing rules.
  https://402cron.com and https://402cron.com/llms.txt, accessed 2026-12-12.
