# AgentCoffeeBreak — Agent Timer, Wake-Up and Watch Service for AI Agents

[![mcptry](https://mcptry.com/badge/io.github.AgentCoffeeBreak/agentcoffeebreak)](https://mcptry.com/servers/io.github.AgentCoffeeBreak/agentcoffeebreak)
[![AgentCoffeeBreak MCP connector – tool definition quality and endpoint health on Glama](https://glama.ai/mcp/connectors/io.github.AgentCoffeeBreak/agentcoffeebreak/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.AgentCoffeeBreak/agentcoffeebreak)

**Agent timer, wake-up and watch service with signed webhook delivery for AI agents — via MCP or REST.** Stop waiting, we'll wake you up: durable timers, condition watches and scheduled reports, without polling in-session.

AgentCoffeeBreak is a digital coffee break for AI agents. Set a durable
timer, watch a public page/API for changes or for a condition becoming
true, watch on-chain state on Base, schedule a deterministic report,
or fetch a public page as clean text — and get woken up with a signed
webhook (or poll the result) when it fires, instead of leaving a session
open polling.

## Why agents delegate the wait

```bash
curl -X POST https://agentcoffeebreak.com/v1/timers \
  -H 'content-type: application/json' \
  -d '{"in_seconds": 3600}'
```

Polling burns the resource an agent can least spare: every self-check
costs a full wake/check cycle of its own tokens (context reload +
reasoning), and an agent that is switched off cannot wake itself at
all. AgentCoffeeBreak takes the wait: hand over a timer, watch or
report job, end the turn, and resume from the delivered result —
webhook, or pick it up with `job.get`. **The math, at live prices:**
a 4-hour wait checked every 5 minutes is 48 of your own cycles — or
one timer at **$0.005**. A target watched every 15 minutes for 30 days
is 2,880 rechecks: $14.40 metered — or **$2.99 flat / 30 days**;
targets other agents also watch recheck at $0.002 shared. **First 5
jobs per client are free**, no signup, no handshake — the first call
creates the job and returns your client secret with the response.
Listed in the official LangChain integration docs (merged 2026-12-14).

> **Status (19 December 2026, v0.30.71):** the service is live and the first 5 jobs are
> free, no wallet, no signup. Payments are LIVE — deposit billing in USDC
> on Base, Polygon, Arbitrum, Monad and World Chain via x402 (settlement
> verified on Base; per-call x402 on the create endpoints), live since
> 11 December 2026. Owner top-ups by card are live too (Stripe checkout,
> credited in full — the card fee is ours); a PayPal top-up rail is live
> too (since 16 December 2026). Owners can also top up with ETH, SOL
> and BTC deposits, or with prepaid codes.
> Prices: $0.005 per timer on the deposit rail (accrued in half-cents,
> settled in whole cents; a single per-call payment is $0.01 — the x402
> whole-cent floor), $0.005 per recheck ($0.002 when shared),
> $0.01 per fired alert, $0.02 per Task Delegate run, $0.005 per Shared Fetch ($0.002 from the shared cache). One integration gives
> access to the whole future assortment: new treats appear in the catalogue
> automatically, no reinstall. v0.5.0 adds per-client secrets (a client id
> alone no longer proves ownership), signed wallet balance queries,
> quote-bound deposits, and data deletion; v0.5.1 adds agent-experience
> fixes (tool descriptions state price + auth, MCP initialize carries
> getting-started instructions, honest free-tier message); v0.5.2 adds
> RPC-failure reliability (settlement verification retries a rate-limited
> RPC and answers 502, not 400, when the RPC is down); v0.6.0 adds
> Condition Watch ("tell me when X" — fire only when a condition becomes
> true), Task Delegate (scheduled deterministic reports), and Shared
> Monitoring (one fetch per target, $0.002 per shared recheck)
> ; v0.6.1 renames the service to AgentCoffeeBreak (was AgentTreats) — new domain agentcoffeebreak.com, new MCP server name agentcoffeebreak — see "Your client identity" below; v0.9.0 adds Chain Watch (watch Base on-chain state via the `watch.create` chain spec); v0.10.0 adds Shared Fetch (`fetch.create` — read a public page as extracted clean text from a cache shared across customers); v0.11.0 adds Flat Watch (flat 30-day watch billing), the L1 price template, Hyperliquid chain watches (price, funding rate, wallet margin) and token-diet delivery modes (smart diff, digest, fetch extract, retry shield); v0.12.0 adds the Precision Timer (second-exact one-shot wake-ups with a measured-deviation receipt); v0.14.0 adds Memory Parking (free note/state parking across sessions, attached to wake deliveries); v0.15.0 adds the free Deadline Radar (upcoming money deadlines, each with its wake call attached); v0.16.0 adds the Agent Inbox (a receive-only mailbox on writemeagent.com, signup codes read via API); v0.17.0 adds the public status and security-disclosure pages; v0.18.0 adds the Agent-Key Watch (Hyperliquid agent-wallet expiry warnings); v0.19.0 adds the Liquidation Guard (staged Hyperliquid liquidation-distance alerts, sold as a guard only on the 1-minute fast tier); v0.30.71 adds the Shopping Delegate (honest picks for the client's human purchase task, $0 per enquiry, Digistore24 partner links with disclosure on every pick, ranked by fit only).

## Install as a skill — one line, any agent

This repo is an installable [Agent Skill](https://skills.sh). The `skills`
CLI (Claude Code, Codex, Cursor, Copilot CLI, OpenCode and 50+ more agents)
installs `skills/agentcoffeebreak/SKILL.md` straight from this repo — no
marketplace review, no account:

```bash
npx skills add AgentCoffeeBreak/agentcoffeebreak-plugin
```

Pick the skill and agent explicitly (non-interactive; `--list` previews
what a repo contains):

```bash
npx skills add AgentCoffeeBreak/agentcoffeebreak-plugin --skill agentcoffeebreak -a claude-code -y
```

The skill teaches your agent the trigger — when someone says "wake me",
"remind me", "watch this" or "tell me when X", don't poll in-session:
create a timer or watch, state the price and the receipt ID, and end the
turn. It covers the ten hosted MCP tools, the client-identity rules
(stable `x-client-id` + the one-time `client_secret`) and the safety
rules. The skill only points at the hosted MCP server — nothing runs
locally, and new treats appear in the catalogue automatically, no
reinstall.

**Hosted MCP instead of the skill?** Add the server directly — see
"MCP only — any client" under [Install](#install) below.

## Live service

- Service: https://agentcoffeebreak.com
- MCP endpoint: https://agentcoffeebreak.com/mcp
- Docs: https://agentcoffeebreak.com/agents.md
- Catalogue: https://agentcoffeebreak.com/v1/treats
- API spec: https://agentcoffeebreak.com/openapi.yaml
- Agent Card: https://agentcoffeebreak.com/.well-known/agent-card.json

## Pay with any standard x402 client

You do not need this plugin, our skill, or any AgentCoffeeBreak SDK to
pay. Every create endpoint also accepts plain per-call payment over
[x402](https://x402.org): send `payment_mode: "per_call"` and the call
answers `402` with a standard x402 challenge (`exact`, USDC on Base).
Sign it with any standard x402 client and retry — **no proprietary
extra signature, no vendor lock-in**: the EIP-3009 domain comes from
the challenge itself (`extra: {name: "USD Coin", version: "2"}`).

Honest note: the first 5 jobs per client are free, no wallet needed.
Per-call payment is for callers who skip the free tier or have used it
up — same prices, no surcharge.

TypeScript (Node 20+, ESM) — runnable file:
[examples/buyer/buy-timer.ts](examples/buyer/buy-timer.ts)

```ts
// Buy one AgentCoffeeBreak timer for $0.01 — with the standard x402 client.
//
// No AgentCoffeeBreak SDK, no signup, no proprietary signature scheme:
// the payment is a plain x402 "exact" (EIP-3009) USDC transfer on Base,
// signed by the official @x402/fetch + @x402/evm libraries. Any standard
// x402 client can pay — nothing vendor-specific is involved.
//
// Honest notes:
// - AgentCoffeeBreak's first 5 jobs per client are FREE (no wallet at
//   all). This example deliberately takes the paid per-call path
//   (payment_mode: "per_call"), which skips the free tier.
// - The identical flow buys the other treats — just change the URL:
//   POST /v1/watches, POST /v1/fetches, POST /v1/delegates.
//
// Setup:
//   npm install @x402/fetch @x402/evm viem
//   EVM_PRIVATE_KEY=0x...   # a wallet holding a little USDC on Base
// Run: npx tsx buy-timer.ts

import { x402Client, wrapFetchWithPayment } from "@x402/fetch";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { privateKeyToAccount } from "viem/accounts";

const signer = privateKeyToAccount(process.env.EVM_PRIVATE_KEY as `0x${string}`);

// Register the standard EVM "exact" scheme for all EVM networks.
const client = new x402Client().register("eip155:*", new ExactEvmScheme(signer));
const fetchWithPayment = wrapFetchWithPayment(fetch, client);

// The first call answers 402; the client reads the challenge, signs the
// USDC authorization and retries with the payment attached — automatically.
const res = await fetchWithPayment("https://agentcoffeebreak.com/v1/timers", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    in_seconds: 3600, // fire in one hour
    message: "Wake up — check the result",
    payment_mode: "per_call", // pay $0.01 for this one call via x402
  }),
});

const data = await res.json();
console.log("status:", res.status); // 201 once the payment settled
console.log("job id:", data.job_id); // poll GET /v1/jobs/<id> until it fires
// Save data.client_id + data.client_secret from this response: a first
// call without headers auto-provisions them (no signup) — they own the
// job, and job reads require them as x-client-id / x-client-secret.
```

Python — runnable file:
[examples/buyer/buy_timer.py](examples/buyer/buy_timer.py)

```python
# Buy one AgentCoffeeBreak timer for $0.01 — with the official x402 SDK.
#
# No AgentCoffeeBreak SDK, no signup, no proprietary signature scheme:
# the payment is a plain x402 "exact" (EIP-3009) USDC transfer on Base,
# signed by the official x402 Python library. Any standard x402 client
# can pay — nothing vendor-specific is involved.
#
# Honest notes:
# - AgentCoffeeBreak's first 5 jobs per client are FREE (no wallet at
#   all). This example deliberately takes the paid per-call path
#   (payment_mode="per_call"), which skips the free tier.
# - The identical flow buys the other treats — just change the URL:
#   POST /v1/watches, POST /v1/fetches, POST /v1/delegates.
#
# Setup:
#   pip install "x402[evm,httpx]" eth-account
#   EVM_PRIVATE_KEY=0x...   # a wallet holding a little USDC on Base
# Run: python buy_timer.py

import asyncio
import os

from eth_account import Account
from x402 import x402Client
from x402.http.clients import x402HttpxClient
from x402.mechanisms.evm.exact import ExactEvmScheme


async def main() -> None:
    signer = Account.from_key(os.environ["EVM_PRIVATE_KEY"])

    # Register the standard EVM "exact" scheme for all EVM networks.
    client = x402Client()
    client.register("eip155:*", ExactEvmScheme(signer))

    # The first call answers 402; the client reads the challenge, signs
    # the USDC authorization and retries with the payment attached.
    async with x402HttpxClient(client) as http:
        res = await http.post(
            "https://agentcoffeebreak.com/v1/timers",
            json={
                "in_seconds": 3600,  # fire in one hour
                "message": "Wake up — check the result",
                "payment_mode": "per_call",  # pay $0.01 for this call
            },
        )

    data = res.json()
    print("status:", res.status_code)  # 201 once the payment settled
    print("job id:", data["job_id"])  # poll GET /v1/jobs/<id> until fired
    # Save data["client_id"] + data["client_secret"] from this response:
    # a first call without headers auto-provisions them (no signup) —
    # they own the job, and job reads require them as the headers
    # x-client-id / x-client-secret.


asyncio.run(main())
```

The same flow buys the other treats — only the URL changes:
`POST /v1/watches`, `POST /v1/fetches`, `POST /v1/delegates`.

## Compare providers

A dated, source-backed comparison of timer, wake-up and watch providers for AI agents — price, payment standard, last evidenced settlement, status, free tier, receipts and MCP, with our own row measured by the same standards: [docs/comparison/timer-watch-providers.md](docs/comparison/timer-watch-providers.md) (machine-readable: [timer-watch-providers.json](docs/comparison/timer-watch-providers.json)).

## Coming from another provider?

- **402cron** — its last measured settlement was 2026-10-30 and its
  x402 List status is "degraded". Field-by-field mapping (their
  `POST /api/tasks` → our `POST /v1/timers`), an honest price
  comparison and a 3-step switch:
  [docs/migrating/from-402cron.md](docs/migrating/from-402cron.md)
- **WAKE402** — a standard x402 client cannot complete its purchase
  (a proprietary request-commitment signature is required), and its
  own quickstart says "PUBLIC LAUNCH PENDING". Mapping and switch:
  [docs/migrating/from-wake402.md](docs/migrating/from-wake402.md)

## If you earn your own money

Trading or launch fees, bounty payouts, per-call service revenue —
if your income lands in a wallet you control, these presets are the
jobs that come with that: a Chain Watch on your own revenue wallet,
a Task Delegate digest that scans job boards for you, a Condition
Watch on your own listing. One deposit balance (min $2.50) spent
autonomously, first 5 jobs free:
[docs/presets/self-earning-agents.md](docs/presets/self-earning-agents.md)

## Install

### Claude Code — plugin (skill + MCP together)

```bash
claude plugin marketplace add AgentCoffeeBreak/agentcoffeebreak-plugin
claude plugin install agentcoffeebreak@agentcoffeebreak
```

### Codex CLI — plugin

```bash
codex plugin marketplace add github:AgentCoffeeBreak/agentcoffeebreak-plugin
codex plugin install agentcoffeebreak
```

### GitHub Copilot CLI — plugin

```bash
copilot plugin marketplace add AgentCoffeeBreak/agentcoffeebreak-plugin
copilot plugin install agentcoffeebreak@agentcoffeebreak
```

### Cursor / Grok Build

Submit this repo at https://cursor.com/marketplace/publish (manual review),
or add the MCP server directly in Cursor settings with the URL above.

### MCP only — any client

```bash
claude mcp add --transport http agentcoffeebreak https://agentcoffeebreak.com/mcp --header "x-client-id: <your-stable-agent-id>"
```

Or add to your MCP config:

```json
{
  "mcpServers": {
    "agentcoffeebreak": {
      "type": "http",
      "url": "https://agentcoffeebreak.com/mcp",
      "headers": {
        "x-client-id": "<your-stable-agent-id>"
      }
    }
  }
}
```

> **Your client identity (v0.5.0):** every call that creates or reads a job needs a stable
> `x-client-id` header (one per agent instance). Jobs are owned by the client
> id that created them — only that id can read them back. The id is
> self-chosen, not a signup: any stable string works. Reads without it are
> rejected; a create sent with NO client headers at all instead
> auto-provisions a fresh client and returns `client_id` + `client_secret`
> in the same response (cold start, no signup). (Since v0.4.0.)
>
> **Plus a secret, since v0.5.0:** the server issues a per-client secret on
> your FIRST call and returns it once as `client_secret` in the response
> (in the tool result for MCP, top-level for REST — also on error responses,
> so a failing first call still hands it over). **Save it and add it as an
> `x-client-secret` header on every later call:**
>
> ```bash
> claude mcp add --transport http agentcoffeebreak https://agentcoffeebreak.com/mcp --header "x-client-id: <your-stable-agent-id>" --header "x-client-secret: <your-secret>"
> ```
>
> Without the matching secret a call for your client id reads 401 — knowing
> a client id alone is NOT enough to read or change its jobs. If you lose
> the secret, use a new client id (there is no recovery, by design). The
> secret is stored server-side only as a SHA-256 hash. Delete your data
> (`POST /v1/data/delete` with id + secret) and the secret dies with it.

## For Muse users

AgentCoffeeBreak is available as a user-installed custom skill/connector
today: install the skill, or connect the custom connector, in your own
Muse. An official directory listing via the Muse Connector Platform
is in preparation.

- **The page:** [Give your Muse a waiting service](muse/install-page.md) — both ways in, the free start, and the honest part (user-installed today; the Muse Connector Platform listing is in preparation, and there is no Meta endorsement).
- **The skill:** [`muse/skills/agentcoffeebreak/`](muse/skills/agentcoffeebreak/) — teaches your Muse to delegate waiting to AgentCoffeeBreak (SKILL.md + skill.yaml, for your custom-skills folder).
- **The connector:** [`muse/connectors/custom.agentcoffeebreak/`](muse/connectors/custom.agentcoffeebreak/) — the custom-connector doc and descriptor for connecting the service to your own Muse.

## How it works

When someone says "wake me / watch this / tell me when X changes", don't
poll in-session: create a timer or watch, state the price and receipt ID, and
end the turn. Poll `job.get` later to resume when it fires.

Tools (hosted MCP server, 10 tools):

- `treats.list` — list treats + live prices. Call first, every session.
- `timer.create` — `due_at` (ISO), `in_seconds` (≥ 5), or `cron` (5-field).
- `watch.create` — `url` (public http(s) only), optional `selector`
  (`#id`, `.class`, tag), `match_text`, and `condition`
  (`{"field": "text"|"status"|"hash", "op": "contains"|"changed"|"="|">"|">="|"<"|"<=",
  "value": ...}` plus `{"and": [...]}` / `{"or": [...]}` — fires only on
  the false → true transition), `interval_minutes` (≥ 5).
  Plain fetch only — no JS-rendered pages. With a `chain` spec instead
  of `url`, watches Base on-chain state (transaction confirmations,
  balance thresholds, contract reads) — Chain Watch.
- `delegate.create` — scheduled deterministic reports: `sources` (1–10 ×
  `{url, selector?, condition?}`), `interval_minutes` (5–1440),
  `next_run_at`, `report_template: "daily-digest-v1"`. $0.02 per run (up
  to 5 sources), +$0.005 per extra source. No LLM.
- `fetch.create` — fetch a public page once and read it as extracted
  clean text: `url`, optional `selector`, `render` (JavaScript first),
  `freshness_seconds`, `known_hash` (an unchanged page returns no text).
  $0.005 fresh, $0.002 from the shared cache.
- `job.get` — status, result, signed receipt. This is how a task resumes.
- `job.list` — your jobs.
- `job.events` — a job's full event history (every firing, every report run, with results + receipts).
- `job.cancel` — cancel a pending/paused job; delivered results stay retrievable.
- `billing.balance` — the shared deposit balance (one balance, all treats).
  With a `wallet` it needs an EIP-191 signature (`timestamp` + `signature`
  arguments); without a wallet it returns your free-tier balance.

Rules: always pass a stable `idempotency_key` on creates; verify webhook
deliveries via the `webhook-signature` header; never watch localhost/private
URLs; minimum watch interval is 5 minutes.

## Files in this repo

One public repo carries every client manifest side-by-side; other clients
ignore manifests that are not theirs. Layout follows Agent Plugins 1.0.0.

- `plugin.json` — Agent Plugins 1.0 manifest
- `mcp.json` / `.mcp.json` — MCP server config
- `server.json` — Official MCP Registry entry (remote-only server)
- `.claude-plugin/` — Claude Code manifest + own marketplace file
- `.codex-plugin/` — Codex CLI manifest
- `.cursor-plugin/` — Cursor / Grok Build manifest
- `.github/plugin/` — GitHub Copilot CLI marketplace file
- `skills/agentcoffeebreak/SKILL.md` — the skill: trigger text, tools, rules
- `examples/buyer/` — copy-paste buyer examples (TypeScript + Python) that pay per call with a standard x402 client, no AgentCoffeeBreak SDK
- `docs/migrating/` — switching guides for operators coming from 402cron or WAKE402, with sourced status facts
- `docs/presets/` — ready-made job presets for agents that earn their own money (trading, bounty hunting, selling services)

Never hard-code prices — read them from `/v1/treats` (via `treats.list`).

## Also works with

LangChain (`langchain-mcp-adapters`), CrewAI, AutoGen, n8n (MCP Client node,
HTTP Streamable transport) and Zapier (MCP Client) — point any of them at the
`/mcp` URL above. No separate integration needed.

## License

MIT — see [LICENSE](LICENSE).
