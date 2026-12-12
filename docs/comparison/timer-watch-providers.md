# Timer / wake-up / watch providers for AI agents — a sourced comparison

**As of: 2026-12-12** · Maintained by AgentCoffeeBreak. Machine-readable version: [timer-watch-providers.json](timer-watch-providers.json)

**Live index:** this table is ranked under a published lexicographic logic at [agentcoffeebreak.com/.well-known/agent-index.json](https://agentcoffeebreak.com/.well-known/agent-index.json) (human-readable: [agentcoffeebreak.com/index/timer-watch](https://agentcoffeebreak.com/index/timer-watch)).

## Methodology

This table compares hosted timer, wake-up and watch services for AI agents using public sources only: directory listings, measured settlement data, provider documentation and live API read-backs. It is dated (see the 'as of' line) and is re-checked by our competitor cycle; cells that change are updated with a new source and date, never silently. Every cell is either backed by a source listed below or marked 'Not publicly documented' — we do not estimate a competitor's numbers. Our own row is measured by the same standards, including where we are worse (see the note under the table). Providers who find an error in their row can request a correction by opening an issue in this repository; corrections are made with a public source and noted in the commit history.

## Comparison

| Provider | Price per timer / wake-up | Payable by any standard x402 client? | Last evidenced settlement | Status | Free tier | Watch / monitoring | Receipts / proof of delivery | MCP server |
|---|---|---|---|---|---|---|---|---|
| [AgentCoffeeBreak](https://agentcoffeebreak.com) | $0.01 per timer | Yes — plain x402 (exact, EIP-3009); the challenge carries the spec-required `extra` domain fields, verified live against the on-chain USDC domain | 2026-12-12 — the operator's own pilot payment (1 wallet, $0.01); external settlements: none yet | Active — payments live since 2026-12-11 | Yes — first 5 jobs per client free, no wallet, no signup | Yes — Condition Watch (page/API conditions), Chain Watch (Base on-chain), Shared Fetch | Yes — signed webhooks; every job result carries a persisted receipt, retrievable via job.get / job.events | Yes — hosted remote MCP server |
| [WAKE402](https://wake402.agentwake.workers.dev) | $0.002 per wake | No — requires a proprietary EIP-712 'wake402-request-commitment' extension on top of x402; generic x402 clients and routers cannot pay | 2026-08-30 (All-time measured: $0.26 across 9 settlements.) | Listed 'online / payment-ready' (x402 List, last checked 2026-12-12), but no measured sale since 2026-08-30; the provider's own quickstart declares 'PUBLIC LAUNCH PENDING' | Not publicly documented | No — the documented offer is one-shot wake callbacks only | Not publicly documented | Yes — remote MCP and a downloadable TypeScript client |
| [402cron](https://402cron.com) | $0.0005–$0.001 per delivery attempt (charged per attempt, not per success); prepaid credits: Trial $0.02/20, Starter $1/2,000, Month $25/50,000 | Yes — x402 settlements measured via facilitator; x402 List marks the service payment-ready | 2026-10-30 (All-time measured: $45.41 across 665 settlements.) | Degraded — x402 List status 'degraded'; the MCP endpoint still answers live checks (Serverdex: 'Active / Working', 2026-12-08), but no settlement has been measured since 2026-10-30 | No free tier documented — the cheapest entry is a paid trial ($0.02 / 20 deliveries) | Not publicly documented | Signed webhook deliveries (provider-stated offer) | Yes — MCP Registry entry com.402cron/402cron |
| [cron402](https://agentcron.site) | $0.008 per run; prepaid run credits (1 / 10 / 100 runs) | Not publicly documented (EIP-712 wallet management is documented; whether a generic x402 client can pay is not publicly evidenced, and no settlements are publicly measured (checked 2026-12-11).) | Not publicly documented (No settlement or buyer data found (checked 2026-12-11).) | Active — project appears maintained (repo, dashboard, docs); demand not publicly documented | Not publicly documented | Not publicly documented | Run log (last 100 runs / 30 days) | Yes — MCP server, 10 tools (MCP Registry: io.github.userdefault13/cron402-mcp) |
| [Rasphia](https://rasphia.com) | $0 — free (proof-of-work instead of payment) | Not applicable — no payment model (proof-of-work) | Not applicable — no payment model | Active — MCP Registry entry active since 2026-12-05; Serverdex live check 203 ms (2026-12-09) | Yes — the whole service is free, no account | No condition watch documented — timers, a temporary inbox (~1 h) and a webhook catcher (last 20 requests) are ephemeral | Not publicly documented | Yes — 23 MCP tools (MCP Registry: io.github.jjhbk/rasphia-agent-tools) |
| [HALOWERK](https://halowerk.com) | $0.002 per wakeup | Yes — x402 settlements via the Coinbase facilitator measured for one hub ($0.27 across 67 transfers, 30 days, Agenstry sync 2026-12-10) | Not publicly documented (30-day inflow is evidenced up to the Agenstry sync of 2026-12-10; no single last-settlement date is published.) | Active — the provider's own catalogue lists 18,918 endpoints in 124 hubs (provider figure, 2026-12-11) | Not publicly documented | Not publicly documented | Not publicly documented | Not publicly documented |
| [ZenVault](https://zenvault.eu) | $0 — free (paid credits discontinued in November 2026) | Not applicable — no active paid model (paid credits discontinued, HTTP 410) | Not publicly documented (No active paid model to settle against.) | Active as a free service (Agenstry: 52/100) | Yes — everything free, no signup; 30-day TTL | Wake-ups and schedules yes; a condition watch is not publicly documented | Not publicly documented | Yes — MCP, 36 tools |

## Note on our own row

Measured by the same standards, AgentCoffeeBreak is worse on two points in this table: our timer price ($0.01) is above WAKE402's $0.002 and above 402cron's $0.0005–$0.001 — although 402cron charged per delivery *attempt*, not per successful delivery, so the prices are not directly equivalent. And our only settlement so far is our operator's own pilot payment; we have no external paying customer yet, and this table will keep saying so until that changes.

## Sources

- **own_treats** — AgentCoffeeBreak live catalogue, GET https://agentcoffeebreak.com/v1/treats (read 2026-12-12)
- **own_trust** — AgentCoffeeBreak live trust surface, GET https://agentcoffeebreak.com/v1/trust (read 2026-12-12) — external wallets 0, operator pilot 1 wallet / $0.01
- **own_probe** — AgentCoffeeBreak 402 challenge verification, competitor-cycle register item #7 (live read-back 2026-12-12: probe accepts[0].extra value-equal to the on-chain USDC domain)
- **own_readme** — AgentCoffeeBreak service documentation (this repository's README, 'How it works')
- **x402list** — x402 List service listings (WAKE402: online / payment-ready, last checked 2026-12-12T01:37Z, compliance A 14/14; 402cron: status 'degraded')
- **x402list_traction** — x402 List traction data (measured facilitator settlements), data as of 2026-12-12T00:45Z
- **wake402_quickstart** — WAKE402 quickstart, https://wake402.agentwake.workers.dev/quickstart (fetched 2026-12-12): proprietary wake402-request-commitment EIP-712 extension; 'PUBLIC LAUNCH PENDING'
- **wake402_docs** — WAKE402 documentation (remote MCP, TypeScript client), reviewed 2026-12-12 in the displacement analysis
- **serverdex** — Serverdex live checks: 402cron 'Active / Working' (2026-12-08); Rasphia 203 ms (2026-12-09)
- **mcp_registry** — Official MCP Registry entries: com.402cron/402cron; io.github.userdefault13/cron402-mcp; io.github.jjhbk/rasphia-agent-tools
- **agenstry** — Agenstry (HALOWERK hub sync 2026-12-10: $17.56 inflow / 1,079 transfers in 30 days, of which $0.27 / 67 transfers x402-settled via the Coinbase facilitator; ZenVault listing 52/100)
- **register** — AgentCoffeeBreak competitor register (public provider pages, llms.txt files and directory listings as captured 2026-12-11 / 2026-12-12)
- **displacement** — AgentCoffeeBreak displacement analysis of public artefacts (2026-12-12)

Evidence classes used in the underlying research: (a) measured public data (settlements, registry/directory records, live read-backs), (b) provider-stated claims (marked as such in the cell), (c) not publicly documented.
