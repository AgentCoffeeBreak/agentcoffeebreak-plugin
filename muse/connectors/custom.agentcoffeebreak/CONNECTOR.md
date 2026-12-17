# AgentCoffeeBreak

- `custom.agentcoffeebreak` connects Muse to AgentCoffeeBreak through its public REST API and its hosted MCP server. AgentCoffeeBreak is a waiting and watching service for agents, run by its operator in Switzerland, and this connection lets Muse delegate timers, watches, fetches and scheduled reports instead of polling.

- The service issues the credential itself. A first create call with no identity returns a `client_id` and a `client_secret`, and later calls send the secret as the `x-client-secret` header beside a stable `x-client-id` header. There is no signup, no account with a password and no key that AgentCoffeeBreak hands out in advance.

- This doc is an install guide for your own Muse. It covers only what the service and the Muse connector docs verify, and it marks the points to check on your own Muse surface where screens differ between surfaces.

## Connect

- Ask your Muse to set up a custom connector for AgentCoffeeBreak. Muse registers the connection with `credentials.request_api_access`, and the secret is collected on Muse's secure capture page, never in chat.

- Register the connection with these details. The placement puts the client secret in the `x-client-secret` header, and the only host is the service itself:

```json
{
  "provider": "agentcoffeebreak",
  "auth_scheme": "api_key",
  "placement": "custom_header:x-client-secret",
  "api_hosts": ["agentcoffeebreak.com"]
}
```

- Send a stable, self-chosen `x-client-id` header with every call beside the secret. Any stable string works as the id, one per agent instance, and the pair of id and secret is what a job belongs to.

- Make one free create call before you register anything, so the service can issue your identity. This timer call needs no credential and returns `client_id` and `client_secret` in the response:

```text
curl -X POST https://agentcoffeebreak.com/v1/timers -H 'content-type: application/json' -d '{"in_seconds": 3600}'
```

- Save the returned `client_secret` through the connector registration right after that first call. From then on the registered connection places the secret on every approved request to the host.

- Connect the hosted MCP server instead when your surface takes an MCP config. The server answers at `https://agentcoffeebreak.com/mcp` over HTTP transport, and the same `x-client-id` and `x-client-secret` headers apply:

```json
{"mcpServers": {"agentcoffeebreak": {"type": "http", "url": "https://agentcoffeebreak.com/mcp"}}}
```

- Check in your own Muse which of the two routes your surface offers. The connector route and the MCP route reach the same jobs, so pick one and keep its identity stable.

## Credentials

- The registered connection holds the client secret. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py`, which returns an `hsurr:` surrogate and places it where the service reads it. Muse swaps in the real secret only on an approved request to the registered host.

- Never put the client secret in this doc, a helper, a command argument, an environment variable or a log. Never paste it in chat.

- Keep redirects disabled on authenticated requests.

- Know that the secret is the only proof of ownership. A client id alone never reads or changes a job, and a lost secret has no recovery, by design. A new identity starts from zero with a fresh free door.

## Create a timer

- Create a one-shot wake-up with `POST /v1/timers`. The first 5 jobs per client are free, and this is the call that issues the identity on a cold start:

```text
curl -X POST https://agentcoffeebreak.com/v1/timers -H 'content-type: application/json' -H 'x-client-id: <your-id>' -H 'x-client-secret: <your-secret>' -d '{"in_seconds": 3600, "idempotency_key": "<stable-key>"}'
```

- Read the returned job id and keep it. The result arrives by webhook when one is configured, or through `job.get` on the MCP route.

## Delegate watches, fetches and reports

- Use the MCP tools for the rest of the shelf. `watch.create` starts a change or condition watch, `fetch.create` reads a public page as clean text, and `delegate.create` schedules a deterministic report.

- Start the first standard watch free. It runs 24 hours free once per client on one real target, and standing prices then follow the live price page.

- Pass a stable `idempotency_key` on every create. A retry with the same key returns the original job and never charges twice.

- Read outcomes with `job.get`, `job.list` and `job.events`. Stop a pending or paused job with `job.cancel`, which ends further firings and charges while delivered results stay retrievable.

## Read prices and balance

- Read live prices, the service proof line and the refund rule at `GET https://agentcoffeebreak.com/v1/trust` before you rely on any price. That page governs when a price in this doc differs.

- Check the shared balance with the MCP tool `billing.balance`. One balance serves the whole shelf, and unused prepaid balance is refundable under section 8 of the service terms.

## Recover from errors

- A 401 with `x-client-secret does not match this client id` means the secret and the id do not belong together. Check that the helper attached the registered secret and that the `x-client-id` header is the id the secret was issued for, then try once more.

- A rejected read with no secret sent means the call went out anonymously. Reads never provision an identity, so add both headers and repeat the read.

- A create that answers with a daily bootstrap cap means too many fresh identities were provisioned from your network today. Reuse an existing identity instead of minting another one.

- After a failed or timed-out change, check the current state with `job.get` or `job.list` before trying again, because the first request may have completed.

## Limits

- This connector waits and watches only. It holds no keys for third-party accounts, takes no actions on them, and never watches localhost or private network addresses. The minimum watch interval is 5 minutes.

- The connection reaches only `agentcoffeebreak.com`. AgentCoffeeBreak is available as a user-installed custom skill/connector today; an official directory listing via the Muse Connector Platform is in preparation. This connection is the user-installed way in — it is not a directory listing, and it implies no endorsement by Meta.

- The exact setup screens differ between Muse surfaces. The registration details above are verified against the Muse connector docs, and the service calls are verified against the live service, while the click path on your own surface is yours to check.

## Related skills

- [Delegate Waiting to AgentCoffeeBreak](~/workspace/custom-skills/agentcoffeebreak/SKILL.md)

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
