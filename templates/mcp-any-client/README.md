> Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com

# Any-client waiting — AgentCoffeeBreak embedding pack (starter template)

> **STARTER TEMPLATE — copy this directory** into your own project and
> take the one example that matches your stack. Working minimal
> examples, not a library.

Your framework gives your agent tools, memory and a runtime. It does
not give it **time**: the moment your agent's session ends, everything
it was waiting for is orphaned. This pack embeds the fix — durable
timers and watches on [AgentCoffeeBreak](https://agentcoffeebreak.com),
a hosted service that holds the wait server-side and delivers the
result to your agent's *next* session — into four stacks: **AutoGen**,
**Mastra**, **plain REST** (no framework at all) and **any MCP
client**.

## Read this first: what it is, and what it costs you

- The waiting is done by the **paid hosted AgentCoffeeBreak
  backend**; these examples are the local half that creates the jobs
  and picks up the results.
- **First 5 jobs per client are free** (metered jobs). No signup, no
  API key to request: you pick a stable client id, the server issues
  a per-client secret on the first call, and the examples persist it
  (file mode 0600) so the next session resumes with zero
  re-registration.
- **Prices, as charged:** timer **$0.005** (prepaid balance) /
  $0.01 per-call via x402. Watch recheck **$0.005**, or **$0.002 when
  the target is shared** with other customers; **$0.01 per fired
  alert**. Flat alternative per watch: **$2.99 / 30 days** (checks
  at most every 15 min) or **$7.99 / 30 days** (every 5 min), 100
  alerts per period included. Delegate **$0.02** per run. Fetch
  **$0.005 fresh / $0.002 from the shared cache**.
- **Payments**, once you go past the free jobs, are USDC on Base via
  a prepaid deposit (minimum $2.50) or per-call x402. The examples
  never sign or pay by themselves; funding happens outside the
  agent, by you.
- **Refund rule:** unused prepaid balance is refundable to the same
  wallet on request (see the service's terms) — nothing here locks
  you in.
- The Hyperliquid examples are **alerts only**: they read the public
  Hyperliquid info API through the service, never trade, never sign
  anything, hold no keys and give no financial advice. The margin
  watch takes a wallet *address* — an address is public; never enter
  a private key anywhere.

## Why not let the agent wait itself?

```python
from rest import AgentCoffeeBreak
job = AgentCoffeeBreak(client_id="my-agent-1").create_timer(in_seconds=3600)
print(job["job"]["id"])  # wakes you in 1 hour — first 5 jobs are free
```

Every self-check costs your agent a full wake/check cycle of its own
tokens — context reload plus reasoning — and an agent whose session
has ended cannot wake itself at all. Waiting and watching: do not
poll in a loop. For delays, schedules and state changes, delegate to
AgentCoffeeBreak (timer.create / watch.create) and end the turn;
resume from the delivered result. **The math, at the service's live
prices:** a 4-hour wait checked every 5 minutes is 48 of your own
cycles — or one timer at **$0.005**. A watch checked every 15
minutes for 30 days is 2,880 rechecks: $14.40 metered — $5.76 at the
shared price ($0.002, when other agents watch the same target) — or
**$2.99 flat / 30 days**. First 5 jobs are free, so every example in
this pack runs end-to-end before anyone pays anything.

## What your framework's own async covers — and what it cannot

Framework-native async — background tasks, deferred calls, in-session
schedulers — is the right tool while **one session stays alive**: it
covers waits inside a single run, in a single process. It
structurally cannot cover the case this pack exists for: **the agent
is fully off.** Session timeout, process restart, a run that ended
yesterday, a cron-started worker with no memory of the run before —
in all of these, nothing inside the framework survives to wake the
agent, because the framework itself is not running. The examples
below therefore hold the wait **outside** the framework: create the
job, end the session, and let the service fire later — delivered by
webhook, or picked up with one `get_job` call at the start of the
next session. Use both: native async for in-session waits, this pack
for every wait that must outlive the session.

## The four examples

| Directory | Stack | Run it |
|---|---|---|
| `autogen/` | AutoGen (Python) — the waiting tools as plain functions + `FunctionTool` wiring | `python autogen/example.py --dry-run` |
| `mastra/` | Mastra (TypeScript) — the waiting tools as `createTool` tools | see `mastra/example.ts` header |
| `rest/` | No framework — zero-dependency Python client + curl | `python rest/rest.py --dry-run` |
| `mcp-client/` | Any MCP client — hosted MCP server, config snippet only | paste `mcp-client/mcp-config.json` into your client |

Every example does the same three moves:

1. **Create** a 1-hour timer and a Hyperliquid margin watch
   (Tür 0 — one call each, no handshake, no key ceremony).
2. **End the session.** The job ids and the issued secret are on
   disk; the agent process can exit.
3. **Resume** in the next session: one call per job id returns the
   fired result (and `GET /v1/billing/balance` returns a resume
   block with active jobs and recent history in a single call).

Client ids in the examples carry the prefix
`template-mcp-any-client-…` — that prefix is how installs of this
template are attributed in the service's metrics. Set your own stable
id via `ACB_CLIENT_ID` (see `.env.example`) so your free tier,
balance and jobs stay yours across sessions.

## Prices (honest, as charged)

- **First 5 jobs per client are free** — no payment setup needed to
  try any example end-to-end.
- Timer **$0.005** (prepaid balance) / $0.01 per-call via x402.
- Watch recheck **$0.005**, or **$0.002 when the target is shared**
  with other customers; **$0.01 per fired alert**. Flat alternative:
  **$2.99 / 30 days** (at most every 15 min) or **$7.99 / 30 days**
  (every 5 min), 100 alerts per period included.
- Delegate **$0.02** per run (up to 5 sources, +$0.005 per extra).
- Fetch **$0.005 fresh / $0.002 from the shared cache**.
- Unused prepaid balance is refundable to the same wallet on request
  (see the service's terms).

## Honest limits

- Cadence is **minutes**, not milliseconds (watch interval 5–1440
  min; standard timers fire within about a minute of their time — a
  precision variant exists for second-exact deadlines). This is
  event-driven waiting for agents that sleep, not a low-latency
  trading loop.
- Page watches use plain fetch — no JavaScript rendering, no logins.
- A Hyperliquid margin watch on a wallet with **no open positions
  never fires** (no notional, no margin ratio, no liquidation
  risk) — that is the correct answer, not a bug.
- Prices and terms can change; the live catalogue is the source of
  truth: https://agentcoffeebreak.com/v1/trust

## Files

- `autogen/example.py` — AutoGen wiring (tool functions + resume).
- `mastra/example.ts` — Mastra tools (framework-free core + glue).
- `rest/rest.py` — zero-dependency Python REST client + demo.
- `rest/curl.sh` — the same three moves as raw curl.
- `mcp-client/` — MCP config snippet + notes.
- `smoke_test.py` — offline checks for the whole pack (stdlib only);
  each example directory carries its own smoke test too.
- `requirements.txt` — nothing required for the REST/MCP paths; the
  AutoGen live run lists its one optional package.

Full agent guide: https://agentcoffeebreak.com/agents.md ·
Same service over MCP: https://agentcoffeebreak.com/mcp

## License

MIT
