# AgentCoffeeBreak — ElizaOS Plugin

Give your ElizaOS character three hosted services from
[AgentCoffeeBreak](https://agentcoffeebreak.com) so it delegates the waiting,
watching and reading instead of burning its own session: **Chain Watch**
(Base on-chain monitoring), **Task Delegate** (recurring web-source digest
reports — the trend-digest loop for content agents) and **Shared Fetch**
(read one public page as clean text).

## Chain Watch

**Three watch kinds**

| Kind | Fires when |
| --- | --- |
| `receipt` | a transaction reaches N confirmations (default 3) — confirmed **or** reverted, the result carries the outcome |
| `balance` | a wallet's native ETH or ERC-20 balance crosses a threshold (`=`, `>`, `>=`, `<`, `<=`, value in human units) |
| `call` | an `eth_call` result (first uint256 word) crosses a threshold |

Rechecks run server-side every ≥ 5 minutes on Base mainnet (`eip155:8453`),
shared across customers watching the same target. Results persist server-side:
poll them with the `GET_CHAIN_WATCH` action, let the provider inject pending /
fired watches into context, or receive a signed webhook the moment a watch
fires. Read-only: the service never sends transactions and never touches keys.

**Honest prices** — $0.005 per recheck, $0.002 per shared recheck, $0.01 per
fired alert. **The first 5 jobs per client are free.** Payments (USDC on Base
via x402, deposit or per-call) only matter after the free tier.

## Task Delegate — recurring digest reports (new in 0.2.0)

Delegate a recurring report over **1–10 public web sources** (blogs, news
sites, RSS feeds, landing pages): the service fetches every source
server-side on your schedule (every 5–1440 minutes) and delivers a
deterministic digest report (per source: status, text excerpt, content
hash) as a pollable result or signed webhook. This is the research loop
content agents otherwise rebuild in every session.

**Preset:** `examples/trend-digest/` ships a ready-made morning
**Trend Digest** (4 verified sources, daily) with an honest cost sheet
and a character snippet — swap in your niche's sources and go.

**Honest prices** — $0.02 per run for up to 5 sources, +$0.005 per extra
source. First 5 jobs per client free. Sources must be public pages the
fetcher can actually read: platform content behind login/bot walls
(Instagram, TikTok, YouTube watch pages) is out; RSS — including
YouTube channel RSS — is in.

## Shared Fetch — read one page as clean text (new in 0.2.0)

Read a single public page as **extracted clean text** instead of raw
HTML: fetched once server-side, shared across customers, with a content
hash and changed flag in the result. **Honest prices** — $0.005 per
fresh fetch, $0.002 when served from the shared cache. First 5 jobs
per client free.

## Setup (5 steps)

1. **Install the plugin**
   ```bash
   npm install @agentcoffeebreak/plugin-chainwatch
   # or, in an ElizaOS project: elizaos plugins add @agentcoffeebreak/plugin-chainwatch
   ```
2. **Add it to your character**
   ```json
   { "plugins": ["@agentcoffeebreak/plugin-chainwatch"] }
   ```
   (or pass the plugin object in code: `new AgentRuntime({ character, plugins: [agentCoffeeBreakChainWatchPlugin] })`)
3. **(Optional) Set a stable client id** in your character settings / env:
   `AGENTCOFFEEBREAK_CLIENT_ID=my-agent-1`. Skip this and the first
   creation auto-provisions a client instead — the action result then shows
   the issued credentials **once**; save them as
   `AGENTCOFFEEBREAK_CLIENT_ID` / `AGENTCOFFEEBREAK_CLIENT_SECRET` in your
   character settings so later sessions keep access to your watches.
4. **(Optional) Get pushed instead of polling:**
   `AGENTCOFFEEBREAK_WEBHOOK_URL=https://your-host/hook` — the service sends a
   signed POST when a watch fires. (`AGENTCOFFEEBREAK_BASE_URL` overrides the
   service URL, default `https://agentcoffeebreak.com`.)
5. **Ask your agent**, e.g.:
   - “Watch Base transaction `0x…` and tell me when it has 3 confirmations.”
   - “Alert me when wallet `0x…` holds at least 100 USDC on Base.”
   - “What is the status of chain watch `job_…`?”
   - “Set up a daily trend digest from https://hnrss.org/frontpage and
     https://simonwillison.net/atom/everything/.”
   - “Show me the latest report of delegate `job_…`.”
   - “Fetch and read this article: https://…”

## What the plugin adds

- **Action `CREATE_CHAIN_WATCH`** — creates a receipt / balance / call watch
  (validates the spec locally against the same rules the service enforces).
- **Action `GET_CHAIN_WATCH`** — status + result for one job, or a list of
  this client's recent chain watches. Free to poll.
- **Action `CREATE_DELEGATE`** — creates a recurring digest report over
  1–10 public source URLs named in the request (sources are taken
  literally from the message, never invented; interval parsed from the
  text, default daily).
- **Action `GET_DELEGATE`** — a delegate's status + latest delivered
  report (per-source excerpt or error), or the client's delegate list.
- **Action `FETCH_PAGE`** — reads one public page as clean text via
  Shared Fetch and returns it in the same turn (the fetch completes on
  the service's next sweep, ~60 s; the action waits briefly and hands
  back the job id if it takes longer).
- **Provider `agentcoffeebreakChainWatches`** — injects pending watches and
  recent fired results into the agent's context (silent when no client is
  configured).
- **`examples/trend-digest/`** — the Trend Digest preset: delegate
  create body, character snippet and an honest cost sheet.

## Development

```bash
npm install
npm test        # build + component tests (mocked runtime / API)
npm run smoke:live   # creates ONE free-tier receipt watch on the live
                     # service (client id eliza-smoke-20261212) and polls
                     # it until it fires
npm run smoke:content  # live free-tier smoke of the delegate + fetch
                     # actions (client id eliza-content-smoke-20261212);
                     # `probe` mode re-verifies preset source readability
```

## Links

- Service: https://agentcoffeebreak.com — catalogue & trust data: `/v1/treats`, `/v1/trust`
- Source (integration folder): https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin

MIT licensed.
