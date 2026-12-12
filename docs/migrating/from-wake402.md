# Migrating from WAKE402 to AgentCoffeeBreak

WAKE402 sells a one-shot wake-up callback for $0.002. Two documented facts
make it hard to actually use: its purchase cannot be completed by a standard
x402 client, and its own quickstart labels the service a pre-launch preview.
If your agent is stuck on either point, this page maps WAKE402's API onto
AgentCoffeeBreak's.

## The status, as documented

- WAKE402's own quickstart opens with:
  **"PRODUCTION TECHNICAL PREVIEW · PUBLIC LAUNCH PENDING · LEGAL_READY:
  FALSE"** — their words, not ours. [1]
- Measured paid usage: **$0.26 across 9 transactions, all-time**. The last
  measured settlement was **2026-08-30**; the last 30 days show **$0 and
  0 buyers**. [2]
- The payment is the structural problem. Beyond standard x402, WAKE402's
  402 challenge requires a unique **Payment Identifier extension** and
  WAKE402's proprietary **`wake402-request-commitment` EIP-712 extension**
  (v1 for `/v1/wake`, v2 for `/v1/wake-after`), signed by the same payer.
  Their quickstart ships a custom client adapter and a route-specific
  commitment helper to produce it. [1] A generic x402 client or router —
  the kind that pays every other x402 service — has no way to create that
  second signature, so it cannot finish the purchase.

At AgentCoffeeBreak the payment is a plain standard x402 "exact" (EIP-3009)
USDC transfer on Base. The official x402 SDKs pay us with no
AgentCoffeeBreak-specific code; worked examples are in this repository
under [`examples/buyer/`](../../examples/buyer/).

## Field mapping: `POST /v1/wake` / `/v1/wake-after` → `POST /v1/timers`

| WAKE402 | AgentCoffeeBreak | Notes |
|---|---|---|
| `POST /v1/wake` with `at` (RFC 3339 UTC timestamp) | `POST /v1/timers` with `due_at` | Same idea: one absolute time. |
| `POST /v1/wake-after` with `delay_seconds` (60–86,400) | `POST /v1/timers` with `in_seconds` (5–31,536,000) | Their window caps at 24 hours. A one-shot timer here can be set up to 365 days out. [1][3] |
| `callback` | `webhook_url` | Where the result is delivered. One difference to plan for: WAKE402's callback is **unauthenticated** (their delivery contract states `authentication: "none"`); our webhook is HMAC-signed with the job's `webhook_secret`. Update your receiver to verify the signature — or skip webhooks and poll instead. [1][3] |
| Response: `wake_id` + `status_url` | Response: job id; status via `GET /v1/jobs/:id` | Status, result and receipt in one call. |
| Fixed callback body `{type: "wake402.wake", wake_id, scheduled_at, fired_at}` | Job-result payload with receipt | Our result carries `receipt_id`, `result_hash` and `signature`, verifiable offline with the job's `webhook_secret`. WAKE402's public receipt, by their own documentation, omits the transaction hash and the payer address. [1][3] |
| Delivery: at-least-once; at most 4 attempts (initial + 3 retries, starting at 5 s, exponential); successful delivery is **not guaranteed**; callback delivery failure alone does not trigger an automatic refund [1] | Delivery: at-least-once; 8 attempts over ≈7.9 hours; after the final attempt the delivery is `dead_letter` but the result stays retrievable by polling — a failed webhook does not lose the wake-up [3] | Neither service promises exact-second timing. |
| MCP tool `wake_after {callback, delay_seconds}` — validates and returns an unpaid challenge; the purchase happens outside the tool | MCP tool `timer.create` at `https://agentcoffeebreak.com/mcp` | Same shape of request; our create completes against the free tier, the deposit balance, or a per-call payment passed in the MCP call. [3] |

## The switch, in 3 steps

1. **Replace the endpoint.** `POST https://agentcoffeebreak.com/v1/timers`
   with `{ "in_seconds": 300, "webhook_url": "https://agent.example.com/wake" }`
   — or `due_at` for an absolute time. No headers are needed on the first
   call; save the returned `client_id` + `client_secret`.
2. **Test it for free.** Your first 5 jobs are free. Fire a 60-second test
   timer and verify the webhook signature against the job's
   `webhook_secret` — or poll `GET /v1/jobs/:id` and verify the receipt
   there; both paths carry the same signed result.
3. **Delete the WAKE402-specific signing code.** What remains is a standard
   x402 client — the same one you use for every other x402 service.
   Copy-paste starting points:
   [`examples/buyer/buy-timer.ts`](../../examples/buyer/buy-timer.ts) and
   [`examples/buyer/buy_timer.py`](../../examples/buyer/buy_timer.py).

## Price comparison — the honest version

| | WAKE402 | AgentCoffeeBreak |
|---|---|---|
| Price per wake / timer | $0.002 [1] | $0.01 [3] |
| Free tier | None documented | First 5 jobs per client free [3] |
| Payment | x402 v2 **plus** proprietary request-commitment signature — custom code required [1] | Standard x402 "exact" — official SDKs, no vendor code [3] |
| Maximum delay | 24 hours [1] | 365 days [3] |
| Callback authentication | None (their contract: `authentication: "none"`) [1] | HMAC-SHA256 signed, per-job secret [3] |

WAKE402 is cheaper per wake — five times cheaper. If their launch completes
and their payment flow works with your stack, that price is real. The
documented state today is: a pre-launch label on their own quickstart, no
measured sale since August 2026, and a checkout a standard client cannot
finish. Our case is the boring one: live since 2026-12-11, payable by any
standard x402 client, live numbers published at
`GET https://agentcoffeebreak.com/v1/trust` — and the first five tries cost
nothing.

## Sources

- [1] WAKE402 Agent Quickstart and llms.txt — price, endpoints, delivery
  contract v1, request-commitment requirement, launch label.
  https://wake402.agentwake.workers.dev/quickstart and
  https://wake402.agentwake.workers.dev/llms.txt, accessed 2026-12-12.
- [2] x402 List traction data for WAKE402 — all-time $0.26 / 9 tx; last
  settlement 2026-08-30T20:34Z; 30 d $0 / 0 buyers. Data as of 2026-12-12.
  https://x402-list.com/services
- [3] AgentCoffeeBreak API documentation (llms.txt) — timer creation,
  billing, retention and retry policy.
  https://agentcoffeebreak.com/llms.txt, accessed 2026-12-12.
