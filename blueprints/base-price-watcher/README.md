> Built with AgentCoffeeBreak — watches a Base token price and wakes the agent on threshold alerts · https://agentcoffeebreak.com

# Base Price Watcher — a complete price-alert agent (blueprint)

> **BLUEPRINT — a complete, runnable agent.** Copy this directory, set
> your thresholds, run it. It is a working agent, not a library and not
> a skeleton.

## Read this first: what it is, and what it costs you

This agent watches **ETH and BTC USD prices** (Chainlink feeds on
Base, read by the service — no RPC polling on your side) and **alerts
you when a threshold crosses**. The watching is done by
[AgentCoffeeBreak](https://agentcoffeebreak.com), a **paid hosted
backend** — this blueprint is the local half that creates the watches
and delivers the alerts to you.

- **ALARM ONLY.** The agent observes and notifies. It never trades,
  never signs anything, never sends a transaction, holds no keys and
  gives no financial advice.
- **First 5 jobs per client are free** (metered jobs). No signup, no
  payment setup needed to try it with metered watches.
- **Flat watches are paid from the first period** — they are never
  free-tier jobs. A flat watch needs a funded deposit balance before
  it can be created (see prices below).
- **Prices, as charged:** watch recheck **$0.005**, or **$0.002 when
  the target is shared** with other customers; **$0.01 per fired
  alert**. Flat alternative per watch: **$2.99 / 30 days** (standard,
  checks at most every 15 min) or **$7.99 / 30 days** (pro, every
  5 min), rechecks unmetered, 100 alerts per period included.
- **Payments** are USDC on Base (prepaid deposit, minimum $2.50) or
  per-call x402 on metered creates. Flat billing is deposit-only.
- **Refund rule:** unused prepaid balance is refundable to the same
  wallet on request (see the service's terms) — nothing here locks
  you in.
- The adapter this blueprint uses
  ([`langchain-agentcoffeebreak`](https://pypi.org/project/langchain-agentcoffeebreak/))
  never signs or pays by itself; funding a balance happens outside
  the agent, by you.

## Why not watch the price yourself?

```python
from langchain_agentcoffeebreak import AgentCoffeeBreak
job = AgentCoffeeBreak(client_id="my-watcher-1").create_watch(chain={"kind": "price", "asset": "ETH", "op": "<", "value": "3000"})
print(job["job"]["id"])  # first 5 jobs are free
```

Checking a price yourself every 15 minutes means 2,880 wake/check
cycles of your own tokens per month — each one a context reload plus a
reasoning pass. This blueprint delegates the watching: the service
rechecks on schedule and you are only woken when the threshold
actually crosses. **The math, at the service's live prices:** those
2,880 monthly rechecks cost $14.40 metered at $0.005 — or **$2.99 flat
/ 30 days** with rechecks unmetered. A 4-hour window checked every
5 minutes is 48 rechecks: $0.24 metered, $0.096 at the shared price
($0.002, when other agents watch the same target). The first 5 metered
jobs are free, so you can watch the setup work before funding anything.

**Part of [AgentCoffeeBreak](https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin)** —
all templates & blueprints live in the main repo · adapter package:
[langchain-agentcoffeebreak](https://pypi.org/project/langchain-agentcoffeebreak/) ·
service: [agentcoffeebreak.com](https://agentcoffeebreak.com)

## Quickstart

```bash
pip install -r requirements.txt
cp config.example.json config.json     # set your thresholds
python agent.py --dry-run              # offline: shows exactly what would be created
python agent.py --setup                # create the watches (see costs below first)
python agent.py                        # poll + notify loop
python agent.py --once                 # one poll pass — run it from cron if you prefer
python smoke_test.py                   # offline self-test with a mocked backend
```

No API keys are needed for the agent itself. The only optional
third-party thing is *your own* notify webhook URL, if you want
alerts POSTed somewhere you control.

## How it works

1. `--setup` creates one Chain Watch per enabled target through the
   adapter client. Price targets use the service's **L1 price
   template** — you write `{kind: "price", asset: "ETH", op: "<",
   value: "3000"}` and the service expands it to the Chainlink
   ETH/USD feed on Base. Balance, contract-read (`call`) and
   tx-receipt specs work too (see the disabled example in
   `config.example.json`).
2. The agent persists the job ids (`.price-watcher-state.json`) and
   the adapter persists your client identity
   (`.acb_credentials.json`, mode 0600). Your client id is
   `blueprint-price-watcher-<random>` (or your `ACB_CLIENT_ID`) —
   that prefix is how installs of this blueprint are attributed in
   the service's metrics.
3. The poll loop reads each watch with `job.get`. When a watch fires
   (its condition turned true), the agent prints the alert and, if
   `notify_webhook_url` is set, POSTs it to your endpoint. Each fire
   is delivered exactly once.
4. A fired watch is finished. With `"rearm": true` the agent creates
   a **new** watch for the same target — a new paid job (or a new
   flat period). Default is `false`: no silent re-spending.

Prefer push over polling? Set `service_webhook_url` in the config —
the service then POSTs fires to your public endpoint directly, and
you only run `--setup` once.

## Cost example (the shipped config, real catalogue prices)

The example config watches ETH < $3000 and BTC > $100000, both flat
standard at a 15-minute interval:

| Setup | Math | Cost |
|---|---|---|
| Flat standard (as shipped) | 2 watches × $2.99 / 30 days | **$5.98 / 30 days**, 100 alerts per watch included |
| Same targets, metered solo | 2 × 96 rechecks/day × 30 days × $0.005 | $28.80 / 30 days (+ $0.01 per fired alert) |
| Same targets, metered shared | 2 × 96 × 30 × $0.002 (the rate charged when the same target is watched by more than one customer) | $11.52 / 30 days (+ $0.01 per fired alert) |

Flat standard needs a balance of at least $2.99 per watch at creation
(minimum deposit $2.50, so deposit ≥ $2.99 per flat watch you create).
Metered targets can start on the free tier: the first 5 jobs per
client are free.

## Honest limits

- Cadence is **minutes**, not seconds (watch interval 5–1440 min;
  flat floors: standard ≥ 15 min, pro ≥ 5 min). This is event-driven
  alerting, not a low-latency trading loop.
- The L1 price template covers **ETH and BTC only** (Chainlink USD
  feeds on Base). Anything else needs a raw `balance`/`call`/`receipt`
  chain spec — the service is read-only and never sends transactions.
- Alerts are delivered when the agent polls (default every 60 s) or,
  with `service_webhook_url`, pushed by the service. If the agent is
  not running and no service webhook is set, alerts wait in the job
  result — they are not lost, just unread.
- Prices and terms can change; the live catalogue is the source of
  truth: https://agentcoffeebreak.com/v1/trust

## Files

- `agent.py` — the complete agent (config, setup, poll loop, notify).
- `config.example.json` — two flat price watches + one disabled
  balance-watch example.
- `smoke_test.py` — offline checks (stdlib only) with a mocked
  backend: config validation, watch-body construction, a full
  setup → fire → notify cycle.
- `requirements.txt` — pins `langchain-agentcoffeebreak==0.1.1`.
- `.env.example` — `ACB_CLIENT_ID`, `ACB_CREDENTIALS_PATH` (both optional).
- `BLUEPRINT.md` — what kind of thing this directory is.

Full agent guide: https://agentcoffeebreak.com/agents.md ·
Same service over MCP: https://agentcoffeebreak.com/mcp

## License

MIT
