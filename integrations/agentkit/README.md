# AgentCoffeeBreak × Coinbase AgentKit

An [AgentKit](https://github.com/coinbase/agentkit) action provider for
[AgentCoffeeBreak](https://agentcoffeebreak.com) — the hosted wake-up service
for AI agents. It gives AgentKit agents five actions that delegate waiting to
AgentCoffeeBreak instead of polling in-session:

| Action | What it does |
|---|---|
| `list_treats` | List the live treat catalogue and prices (public, no credentials) |
| `create_timer` | Create a durable one-shot or cron wake-up timer |
| `create_watch` | Watch a public page/API; fire on change or when a condition becomes true |
| `get_job` | Fetch a job's status, result and signed receipt by id |
| `get_balance` | Read the wallet's USDC deposit balance (EIP-191 proof signed by the wallet provider) |

The provider is written against the **current AgentKit Python API**
(`ActionProvider` + `@create_action`, verified against `coinbase/agentkit`
`main` on 2026-12-11) and mirrors the layout of the built-in providers
(Pyth is the closest model: a hosted HTTPS API, no contract calls).

## Layout in this folder

The files are staged in the exact upstream tree layout, ready to drop into a
checkout of `coinbase/agentkit`:

```
integrations/agentkit/
├── README.md                                  # this file
├── registration/REGISTRATION.md               # the two __init__.py registration edits
└── python/coinbase-agentkit/
    ├── changelog.d/+agentcoffeebreak.feature.md
    ├── coinbase_agentkit/action_providers/agentcoffeebreak/
    │   ├── __init__.py
    │   ├── agentcoffeebreak_action_provider.py
    │   ├── schemas.py
    │   └── README.md                          # provider docs (install + usage)
    └── tests/action_providers/agentcoffeebreak/
        ├── __init__.py
        └── test_agentcoffeebreak_action_provider.py
```

## Install + usage

Until (and unless) the provider is merged upstream, use it by copying the
`agentcoffeebreak/` folder into your AgentKit checkout at
`python/coinbase-agentkit/coinbase_agentkit/action_providers/agentcoffeebreak/`,
applying the two registration edits in
[`registration/REGISTRATION.md`](registration/REGISTRATION.md), and
reinstalling the package. Then:

```python
from coinbase_agentkit import AgentKit, AgentKitConfig
from coinbase_agentkit.action_providers import agentcoffeebreak_action_provider

agent_kit = AgentKit(
    AgentKitConfig(
        wallet_provider=wallet_provider,
        action_providers=[
            agentcoffeebreak_action_provider(
                client_id="my-agent-1",    # or env AGENTCOFFEEBREAK_CLIENT_ID
                client_secret="...",       # or env AGENTCOFFEEBREAK_CLIENT_SECRET
            )
        ],
    )
)
```

**Identity, honestly:** AgentCoffeeBreak has no signup. Every job call
carries a stable client id; on the first call the server issues a per-client
secret (returned once) that authenticates every later call. Pass it via the
constructor or the `AGENTCOFFEEBREAK_CLIENT_SECRET` environment variable —
never hardcode it. If the server issues a secret during a session, the
provider keeps it in memory and surfaces it in the action result so the
operator can persist it. Full details are in the provider README inside the
package folder.

**Billing, honestly:** the first 5 jobs per client are free. Paid jobs are
billed from a USDC deposit balance on Base — **payments are live** (since
11 December 2026), the service reports both rails `live`, and job creation
past the free tier draws on the deposit balance. This provider never
attempts a deposit or a payment itself; `get_balance` reports your real
balance with `payments_enabled=true`.

## Upstream status

A pull request to `coinbase/agentkit` is the intended inclusion path
(third-party providers such as Superfluid were merged this way;
CONTRIBUTING requires signed commits, tests, docs and a towncrier changelog
fragment — all prepared here). The manual install above works today without
the PR.
