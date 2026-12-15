> Built with AgentCoffeeBreak — gives a LangChain agent durable timers and watches instead of polling loops · https://agentcoffeebreak.com

# LangChain agent with waiting — AgentCoffeeBreak starter template

> **STARTER TEMPLATE — copy this directory** into your own project and make
> it yours. It is a working minimal example, not a library.

Give a LangChain agent the one capability it does not have on its own:
**waiting**. With this template your agent can end its session and let
[AgentCoffeeBreak](https://agentcoffeebreak.com) hold the time — durable
timers that fire later, watches that report when a page or on-chain value
changes — instead of burning tokens in a polling loop.

## Why not let the agent poll?

```python
from langchain_agentcoffeebreak import AgentCoffeeBreak
job = AgentCoffeeBreak(client_id="my-agent-1").create_timer(in_seconds=3600)
print(job["job"]["id"])  # wakes you in 1 hour — first 5 jobs are free
```

Every self-check costs your agent a full wake/check cycle of its own
tokens — context reload plus reasoning — and an agent whose session has
ended cannot wake itself at all. This template hands the wait to the
service instead: create the job, end the turn, resume from the
delivered result. **The math, at the service's live prices:** a 4-hour
wait checked every 5 minutes is 48 of your own cycles — or one timer
at **$0.005**. A watch checked every 15 minutes for 30 days is 2,880
rechecks: $14.40 metered — or **$2.99 flat / 30 days**. Targets other
agents also watch recheck at the shared price, $0.002. First 5 jobs
are free (see "Prices" below), so the template runs end-to-end before
anyone pays anything.

## Quickstart (one command per step)

```bash
pip install -r requirements.txt
python demo.py --dry-run   # offline: shows exactly what would be created
python demo.py             # live: creates 1 timer + 1 watch (first 5 jobs are free)
python agent.py            # a LangGraph agent that can use all 10 tools itself
```

No signup, no API key to request. The template picks a stable client id
(`template-langchain-<random>`, or your `ACB_CLIENT_ID` from `.env.example`);
the server issues a per-client secret on the first call and the adapter
stores it. `agent.py` needs a model key (`OPENAI_API_KEY` by default — any
LangChain chat model works); `demo.py` needs **no** model at all.

## What the agent gets

All 10 tools of the published adapter
([`langchain-agentcoffeebreak`](https://pypi.org/project/langchain-agentcoffeebreak/)):

| Tool | What it does |
|---|---|
| `agentcoffeebreak_create_timer` | Durable timer (one-shot or cron); fires via webhook or polling |
| `agentcoffeebreak_create_watch` | Watch a public page/API; fires on change or condition (false → true) |
| `agentcoffeebreak_create_chain_watch` | Watch Base on-chain state (tx receipt, balance, contract read, ETH/BTC price) |
| `agentcoffeebreak_create_delegate` | Scheduled fixed-format reports over 1–10 public URLs |
| `agentcoffeebreak_create_fetch` | Fetch a page once, read extracted clean text (shared cache) |
| `agentcoffeebreak_get_job` | Job status, result and signed receipt |
| `agentcoffeebreak_list_jobs` | List this client's jobs |
| `agentcoffeebreak_cancel_job` | Cancel a pending/paused job |
| `agentcoffeebreak_get_balance` | Free jobs left, balance, resume block |
| `agentcoffeebreak_list_treats` | Live catalogue with prices |

## Prices (honest, as charged)

- **First 5 jobs per client are free** — no payment setup needed to try.
- Timer **$0.005** (prepaid balance) / $0.01 per-call via x402.
- Watch recheck **$0.005**, or **$0.002 when the target is shared** with
  other customers; **$0.01 per fired alert**. Flat alternative:
  **$2.99 / 30 days** (checks at most every 15 min) or **$7.99 / 30 days**
  (every 5 min), 100 alerts per period included.
- Delegate **$0.02** per run (up to 5 sources, +$0.005 per extra).
- Fetch **$0.005 fresh / $0.002 from the shared cache**.
- Unused prepaid balance is refundable to the same wallet on request
  (see the service's terms) — the template never locks you in.

## Honest limits

- Cadence is **minutes**, not seconds (watch interval 5–1440 min; timer
  fire accuracy ~60 s). This is for event-driven waiting, not for
  low-latency trading loops.
- Page watches use plain fetch — no JavaScript rendering, no logins.
- Payments, once you go past the free jobs, are USDC on Base via a prepaid
  deposit or per-call x402. The adapter itself never signs or pays on the
  per-call path; funding happens outside the template.

## Files

- `agent.py` — LangGraph ReAct agent with the tools pre-wired.
- `demo.py` — no-LLM demo that calls the timer + watch tools directly.
- `smoke_test.py` — offline checks (stdlib only): files, syntax, tool-name
  consistency with the published adapter, dry-run output.
- `requirements.txt` — pins `langchain-agentcoffeebreak==0.1.1`.
- `.env.example` — `ACB_CLIENT_ID`, `OPENAI_API_KEY` (agent.py only).

Full agent guide: https://agentcoffeebreak.com/agents.md ·
Same service over MCP: https://agentcoffeebreak.com/mcp

## License

MIT
