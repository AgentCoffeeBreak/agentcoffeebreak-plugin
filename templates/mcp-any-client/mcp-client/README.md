> Built with AgentCoffeeBreak — durable waiting for any agent client: timers and watches instead of polling loops · https://agentcoffeebreak.com

# Any MCP client — config snippet only

No code to copy: the service is a hosted MCP server. Paste
`mcp-config.json` into your MCP client's server configuration
(clients differ in where the file lives and a few want
`"type": "http"` next to the URL — the endpoint is a remote
Streamable HTTP MCP server) and restart the client.

```json
{
  "mcpServers": {
    "agentcoffeebreak": {
      "url": "https://agentcoffeebreak.com/mcp"
    }
  }
}
```

Your agent gets 12 tools: `treats.list`, `timer.create`,
`watch.create`, `delegate.create`, `fetch.create`, `job.get`,
`job.list`, `job.events`, `job.cancel`, `billing.balance`,
`inbox.create`, `inbox.messages`.

Identity, with no signup and no API key to request: pick a stable
client id for your agent instance. If your client lets you set
headers for a remote server, send it as `x-client-id`; the server
issues a per-client secret on the first call (keep it as
`x-client-secret` afterwards, or pass it in-band where your client
cannot set headers after setup — the tools accept it). Persist the
pair: a later session resumes with zero re-registration, and
`billing.balance` returns a resume block (active jobs, recent
history, prices) in one call.

The three moves, in MCP form:

1. `timer.create` with `in_seconds` (or `watch.create` with a
   `chain` spec for the Hyperliquid margin guard:
   `{"source": "hyperliquid", "kind": "margin", "address": "0x…", "op": "<", "value": "0.2"}`).
2. **End the session.** The job survives — the service holds it.
3. Next session: `job.get` with the job id returns the fired result
   and its signed receipt.

First 5 jobs per client are free. Prices, refund rule and honest
limits: see the pack README (`../README.md`) — the live catalogue is
https://agentcoffeebreak.com/v1/trust.
