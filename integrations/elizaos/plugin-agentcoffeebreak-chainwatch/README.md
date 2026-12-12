# AgentCoffeeBreak Chain Watch — ElizaOS Plugin

Give your ElizaOS character a hosted on-chain watcher on **Base**: instead of
burning its own session on RPC polling, the agent delegates the waiting to
[AgentCoffeeBreak](https://agentcoffeebreak.com) and gets woken when the chain
fact happens.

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
   `AGENTCOFFEEBREAK_CLIENT_ID=my-agent-1`. Skip this and the first watch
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

## What the plugin adds

- **Action `CREATE_CHAIN_WATCH`** — creates a receipt / balance / call watch
  (validates the spec locally against the same rules the service enforces).
- **Action `GET_CHAIN_WATCH`** — status + result for one job, or a list of
  this client's recent chain watches. Free to poll.
- **Provider `agentcoffeebreakChainWatches`** — injects pending watches and
  recent fired results into the agent's context (silent when no client is
  configured).

## Development

```bash
npm install
npm test        # build + component tests (mocked runtime / API)
npm run smoke:live   # creates ONE free-tier receipt watch on the live
                     # service (client id eliza-smoke-20261212) and polls
                     # it until it fires
```

## Links

- Service: https://agentcoffeebreak.com — catalogue & trust data: `/v1/treats`, `/v1/trust`
- Source (integration folder): https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin

MIT licensed.
