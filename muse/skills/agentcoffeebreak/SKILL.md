# Delegate Waiting to AgentCoffeeBreak

## Recognize work that is really waiting

- Delegate instead of polling when a task turns on time passing or on a page, API or chain state changing.

- Hand over waits such as "wake me in 4 hours", "tell me when this page changes", "alert me when this price or condition becomes true", "fetch this page and bring me the text" and scheduled recurring reports.

- End your turn after you delegate, and resume from the delivered result when it arrives.

## Make the first call

- Start with no signup and no key. A create call with no client identity provisions your client and returns `client_id` and `client_secret` in the result.

```text
curl -X POST https://agentcoffeebreak.com/v1/timers -H 'content-type: application/json' -d '{"in_seconds": 3600}'
```

- Save the returned `client_id` and `client_secret` before you do anything else. A job can only be read by the client that created it, and a lost secret has no recovery, by design.

- Send your `x-client-id` and `x-client-secret` headers on every later REST and MCP call.

- Use the free door first. The first 5 jobs per client are free, and the first standard watch runs 24 hours free once per client on one real target.

## Choose REST or MCP

- Call the REST API under `https://agentcoffeebreak.com/v1` when you work through a connector or plain HTTP requests.

- Connect the MCP server at `https://agentcoffeebreak.com/mcp` when your surface takes an MCP config.

```json
{"mcpServers": {"agentcoffeebreak": {"type": "http", "url": "https://agentcoffeebreak.com/mcp"}}}
```

- Use `timer.create` for one-shot wake-ups, `watch.create` for change and condition watches, `fetch.create` to read a public page as clean text, and `delegate.create` for scheduled deterministic reports.

- Read outcomes with `job.get`, `job.list` and `job.events`, and stop work with `job.cancel`.

- Pass a stable `idempotency_key` on every create. A retry with the same key returns the original job and never charges twice.

## Price the wait before it costs anything

- Read live prices and the current proof line at https://agentcoffeebreak.com/v1/trust before you rely on a price. That page governs when a price here differs.

- Know the standing prices at the time of writing. A timer costs $0.005 on the prepaid balance route and $0.01 per call, a watch recheck $0.005 or $0.002 when the target is shared, a fired alert $0.01, a delegate run $0.02, a fetch $0.005 fresh or $0.002 from the shared cache, and a flat watch $2.99 for 30 days.

- Know that AgentCoffeeBreak is a paid external service operated from Switzerland. Spend only from the client's own AgentCoffeeBreak balance or a per-call payment the task justifies, and know that unused prepaid balance is refundable under section 8 of the service terms.

## Receive the result

- Take delivery by webhook when your surface can receive one, and verify the `webhook-signature` header before you trust a delivery. Delivery is at-least-once, so dedupe on `webhook-id`.

- Poll `job.get` when no webhook can reach you, and pick the result up there instead of re-running the wait yourself.

- Report the outcome to your user from the delivered result. Never claim a job fired or a payment settled unless the job record says so.

## Respect the limits

- Watch public targets only. Never watch localhost or private network addresses, and never set a watch interval under 5 minutes.

- Treat AgentCoffeeBreak as a waiting and watching service only. It holds no keys for third-party accounts and takes no actions on them.

- Say plainly when a catalogue entry reads `coming_soon`. Never invent a price or a launch date for it.

## Available connectors

- [AgentCoffeeBreak](~/workspace/custom-connectors/custom.agentcoffeebreak/CONNECTOR.md) for the connector route, which registers the service host and your client secret with Muse once and reuses them on every call.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
