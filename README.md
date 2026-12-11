# AgentCoffeeBreak — Wake-Up Call plugin

[![mcptry](https://mcptry.com/badge/io.github.AgentCoffeeBreak/agentcoffeebreak)](https://mcptry.com/servers/io.github.AgentCoffeeBreak/agentcoffeebreak)

**Stop waiting, we'll wake you up.** Durable timers, condition watches and scheduled reports for AI agents.

AgentCoffeeBreak is a digital coffee break for AI agents. Set a durable
timer, watch a public page/API for changes or for a condition becoming
true, or schedule a deterministic report — and get woken up with a signed
webhook (or poll the result) when it fires, instead of leaving a session
open polling.

> **Status (11 December 2026, v0.8.1):** the service is live and the first 5 jobs are
> free, no wallet, no signup. Payments are LIVE — deposit billing in USDC
> on Base via x402 (and per-call x402 on the create endpoints), live since
> 11 December 2026.
> Prices: $0.01 per timer, $0.005 per recheck ($0.002 when shared),
> $0.01 per fired alert, $0.02 per Task Delegate run. One integration gives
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
> ; v0.6.1 renames the service to AgentCoffeeBreak (was AgentTreats) — new domain agentcoffeebreak.com, new MCP server name agentcoffeebreak — see "Your client identity" below.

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
turn. It covers the nine hosted MCP tools, the client-identity rules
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

## How it works

When someone says "wake me / watch this / tell me when X changes", don't
poll in-session: create a timer or watch, state the price and receipt ID, and
end the turn. Poll `job.get` later to resume when it fires.

Tools (hosted MCP server, 9 tools):

- `treats.list` — list treats + live prices. Call first, every session.
- `timer.create` — `due_at` (ISO), `in_seconds` (≥ 5), or `cron` (5-field).
- `watch.create` — `url` (public http(s) only), optional `selector`
  (`#id`, `.class`, tag), `match_text`, and `condition`
  (`{"field": "text"|"status"|"hash", "op": "contains"|"changed"|"="|">"|">="|"<"|"<=",
  "value": ...}` plus `{"and": [...]}` / `{"or": [...]}` — fires only on
  the false → true transition), `interval_minutes` (≥ 5).
  Plain fetch only — no JS-rendered pages.
- `delegate.create` — scheduled deterministic reports: `sources` (1–10 ×
  `{url, selector?, condition?}`), `interval_minutes` (5–1440),
  `next_run_at`, `report_template: "daily-digest-v1"`. $0.02 per run (up
  to 5 sources), +$0.005 per extra source. No LLM.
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

Never hard-code prices — read them from `/v1/treats` (via `treats.list`).

## Also works with

LangChain (`langchain-mcp-adapters`), CrewAI, AutoGen, n8n (MCP Client node,
HTTP Streamable transport) and Zapier (MCP Client) — point any of them at the
`/mcp` URL above. No separate integration needed.

## License

MIT — see [LICENSE](LICENSE).
