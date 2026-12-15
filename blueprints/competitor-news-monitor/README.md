> Built with AgentCoffeeBreak — watches web pages and feeds for changes and wakes the agent with the diff · https://agentcoffeebreak.com

# Competitor & News Monitor — a complete page-monitoring agent (blueprint)

> **BLUEPRINT — a complete, runnable agent.** Copy this directory, set
> your page list, run it. It is a working agent, not a library and not
> a skeleton.

## Read this first: what it is, and what it costs you

This agent **monitors a list of public web pages** for you —
competitor pricing pages, news pages, changelogs, release pages — and
tells you when they change, plus sends a scheduled digest. The
watching is done by [AgentCoffeeBreak](https://agentcoffeebreak.com),
a **paid hosted backend** — this blueprint is the local half that
creates the jobs and delivers the summaries to you.

- **First 5 jobs per client are free** — no signup, no payment setup
  needed to try it.
- **Prices, as charged:** page-watch recheck **$0.005**, or **$0.002
  when the target is shared** with other customers; **$0.01 per fired
  alert**. Flat alternative per watch: **$2.99 / 30 days** (checks at
  most every 15 min) or **$7.99 / 30 days** (every 5 min), rechecks
  unmetered, 100 alerts per period included (flat is paid from the
  first period, never a free-tier job). Digest (Task Delegate)
  **$0.02 per run** for up to 5 sources, +$0.005 per extra source.
  Change-confirmation fetch **$0.005 fresh / $0.002 from the shared
  cache**.
- **Payments** are USDC on Base (prepaid deposit, minimum $2.50) or
  per-call x402 on metered creates.
- **Refund rule:** unused prepaid balance is refundable to the same
  wallet on request (see the service's terms) — nothing here locks
  you in.
- **No AI is involved in the reading.** The service does NOT summarise
  pages with an AI model (no LLM anywhere in the chain): it fetches
  plain HTML, extracts readable text deterministically, and reports
  status, hashes and excerpts. The summaries this agent sends are
  those excerpts, formatted — never paraphrased, never invented.
- The adapter this blueprint uses
  ([`langchain-agentcoffeebreak`](https://pypi.org/project/langchain-agentcoffeebreak/))
  never signs or pays by itself; funding a balance happens outside
  the agent, by you.

## Why not check the pages yourself?

```python
from langchain_agentcoffeebreak import AgentCoffeeBreak
job = AgentCoffeeBreak(client_id="my-monitor-1").create_watch(url="https://example.com/pricing", interval_minutes=60)
print(job["job"]["id"])  # first 5 jobs are free
```

Reading a page yourself costs input tokens every time — raw HTML is
mostly markup (a third-party measurement on one Wikipedia article:
221,622 raw tokens vs 30,988 as clean text — your pages differ, the
shape does not). Checking a list of pages every morning, yourself, is
that cost multiplied by every page and every day. This blueprint
delegates it: watches recheck at **$0.005** ($0.002 shared), a page
watched every 15 minutes for 30 days costs $14.40 metered — or
**$2.99 flat / 30 days** — and the digest run that reads the sources
for you costs **$0.02** flat. First 5 jobs are free.

**Part of [AgentCoffeeBreak](https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin)** —
all templates & blueprints live in the main repo · adapter package:
[langchain-agentcoffeebreak](https://pypi.org/project/langchain-agentcoffeebreak/) ·
service: [agentcoffeebreak.com](https://agentcoffeebreak.com)

## Quickstart

```bash
pip install -r requirements.txt
cp config.example.json config.json     # set your page list
python agent.py --dry-run              # offline: shows exactly what would be created
python agent.py --setup                # create the watches + the digest delegate
python agent.py                        # poll + notify loop
python agent.py --once                 # one poll pass — run it from cron if you prefer
python smoke_test.py                   # offline self-test with a mocked backend
```

No API keys are needed for the agent itself. The only optional
third-party thing is *your own* notify webhook URL, if you want
summaries POSTed somewhere you control.

## How it works

1. `--setup` creates, through the adapter client:
   - one **watch** per page (the service also answers to "monitor a
     web page" for this — same job), firing when the page's content
     **hash changes**, at `watch_interval_minutes`;
   - one **Task Delegate** over all pages, producing the fixed-format
     digest (`daily-digest-v1`) every `delegate_interval_minutes`.
2. The agent persists job ids (`.news-monitor-state.json`) and the
   adapter persists your client identity (`.acb_credentials.json`,
   mode 0600). Your client id is `blueprint-news-monitor-<random>`
   (or your `ACB_CLIENT_ID`) — that prefix is how installs of this
   blueprint are attributed in the service's metrics.
3. When a page watch fires, the agent reads the new version through
   **Shared Fetch** and notifies you: page, old → new hash, HTTP
   status, and the first ~300 characters of the current text. With
   `"rearm_watches": true` (default) it then creates a replacement
   watch so monitoring continues — a new metered watch at the same
   per-recheck rate you already had, stated here so it never
   surprises you. Set it to `false` to stop after the first change.
4. When a new delegate digest exists, the agent formats it — per
   page: status, whether the page's condition matched, first ~200
   characters — and notifies you. Each run is delivered exactly once.
5. Notifications are log lines, plus a POST to `notify_webhook_url`
   if you set one. Prefer push from the service itself? Set
   `service_webhook_url` — watch fires and digest deliveries are then
   POSTed by the service directly (the agent's own fetch-summary step
   still needs the poll loop).

## Cost example (the shipped config, real catalogue prices)

The example config monitors 3 pages: watches every 60 minutes,
digest every 6 hours.

| Part | Math | Cost |
|---|---|---|
| Page watches, metered solo | 3 pages × 24 rechecks/day × $0.005 | $0.36/day = **$10.80 / 30 days** (+ $0.01 per fired alert) |
| Page watches, metered shared | same at $0.002 (rate when the same page is watched by more than one customer) | **$4.32 / 30 days** (+ alerts) |
| Page watches, flat standard | 3 × $2.99 / 30 days | **$8.97 / 30 days**, 100 alerts per watch included |
| Digest delegate | 4 runs/day × $0.02 (3 sources — up to 5 included) | $0.08/day = **$2.40 / 30 days** |
| Change fetch | per change: $0.005 fresh / $0.002 shared | depends on how often your pages actually change |

Typical total for the shipped config: **$13.20 / 30 days** metered
solo, or **$11.37 / 30 days** with flat watches — plus a few cents of
change fetches. The first 5 jobs are free, so the first days of a
metered setup cost nothing.

## Honest limits

- Cadence is **minutes**, not seconds (intervals 5–1440 min; flat
  floors: standard ≥ 15 min, pro ≥ 5 min).
- Fetches are **plain HTML — no JavaScript rendering, no logins**.
  Pages that only render in a browser will be seen as their raw
  HTML/text; a page behind a login cannot be monitored at all.
- The digest template is fixed-format (`daily-digest-v1`): status,
  excerpt, hash, condition flag. There is no run-over-run diffing or
  prose summary — the change summaries come from the watch + fetch
  path, the digest is a standing snapshot.
- Hash-changed fires on *any* content change, including rotating
  banners or timestamps on noisy pages. Use `selector` in the config
  to watch just the part of the page you care about.
- Prices and terms can change; the live catalogue is the source of
  truth: https://agentcoffeebreak.com/v1/trust

## Files

- `agent.py` — the complete agent (config, setup, poll loop, notify).
- `config.example.json` — three example pages (two real, one marked
  REPLACE ME), hourly watches, 6-hourly digest.
- `smoke_test.py` — offline checks (stdlib only) with a mocked
  backend: config validation, job construction, a full
  fire → fetch → summary → re-arm cycle and the digest path.
- `requirements.txt` — pins `langchain-agentcoffeebreak==0.1.1`.
- `.env.example` — `ACB_CLIENT_ID`, `ACB_CREDENTIALS_PATH` (both optional).
- `BLUEPRINT.md` — what kind of thing this directory is.

Full agent guide: https://agentcoffeebreak.com/agents.md ·
Same service over MCP: https://agentcoffeebreak.com/mcp

## License

MIT
