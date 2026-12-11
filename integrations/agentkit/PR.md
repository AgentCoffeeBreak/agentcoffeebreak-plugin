# Upstream PR to coinbase/agentkit — prepared content

**Status:** the automation token (fine-grained PAT, scoped to the
AgentCoffeeBreak repos) cannot fork third-party repositories — GitHub
returns `403 Resource not accessible by personal access token` on
`POST /repos/coinbase/agentkit/forks`. The PR therefore needs one manual
founder pass (about 10 minutes, steps below). Everything else — code,
tests, docs, registration edits, changelog fragment — is prepared in this
folder.

## Founder steps

1. Open https://github.com/coinbase/agentkit and click **Fork** (top right)
   → create the fork under the `AgentCoffeeBreak` account.
2. In the fork, create a branch named `add-agentcoffeebreak-action-provider`
   (GitHub web UI: branch dropdown → type the name → "Create branch"), or
   clone the fork and work locally.
3. Copy the files from this folder's `python/coinbase-agentkit/` tree into
   the fork at the same paths (the tree mirrors the upstream layout), and
   apply the two registration edits from `registration/REGISTRATION.md`.
   Locally this is: `cp -r python/coinbase-agentkit/* <fork>/python/coinbase-agentkit/`
   plus the two `__init__.py` edits.
   **Commits must be signed** (AgentKit requirement) — if you push from your
   machine, enable commit signing (GPG or SSH signing) first; commits made
   through the GitHub web UI are signed by GitHub automatically.
4. Open the pull request against `coinbase/agentkit:main` and paste the PR
   body below. After the PR exists, rename
   `changelog.d/+agentcoffeebreak.feature.md` to
   `changelog.d/<PR-number>.feature.md` in a follow-up commit (towncrier
   convention from CONTRIBUTING-PYTHON.md).
5. In the PR, the maintainers ask for chatbot test evidence (see the Tests
   section of the body) — the unit tests in this package mock HTTP; a live
   chatbot run against https://agentcoffeebreak.com (free tier, no payment)
   strengthens the PR. Prompts used for the manual smoke test are listed in
   the body below.

## PR title

```
feat: add AgentCoffeeBreak action provider (Python)
```

## PR body (paste verbatim)

## Description

Adds a new Python action provider, **AgentCoffeeBreak**, to
`coinbase_agentkit.action_providers`.

[AgentCoffeeBreak](https://agentcoffeebreak.com) is a hosted service that
lets an agent delegate waiting instead of polling in-session: durable
timers, change-watches and condition watches on public pages/APIs,
delivered as a signed webhook or a pollable job result with a signed
receipt. The provider wraps its public REST API (the Pyth provider is the
structural model: a hosted HTTPS API, no contract calls) with five actions:

- `list_treats` — list the live treat catalogue and prices (public)
- `create_timer` — create a durable one-shot or cron wake-up timer
- `create_watch` — watch a public page/API; fire on change or when a
  condition becomes true
- `get_job` — fetch a job's status, result and signed receipt
- `get_balance` — read the wallet's USDC deposit balance, authenticated
  with an EIP-191 proof signed by the agent's wallet provider

Identity: the service has no signup. Calls carry a stable client id; the
server issues a per-client secret once, which the provider takes from
constructor arguments or the `AGENTCOFFEEBREAK_CLIENT_ID` /
`AGENTCOFFEEBREAK_CLIENT_SECRET` environment variables (never hardcoded),
captures in memory if issued during a session, and surfaces in the action
result so the operator can persist it.

Billing honesty: the first 5 jobs per client are free. Paid jobs are
billed from a USDC deposit balance on Base, but **payments are not live
yet** (the service reports `prepared_not_live`); past the free tier the
service returns an honest 402, the provider explains that, and it never
attempts a deposit or a payment.

Registration in `action_providers/__init__.py` and
`coinbase_agentkit/__init__.py`, a provider README, unit tests under
`tests/action_providers/agentcoffeebreak/`, and a towncrier changelog
fragment are included.

## Tests

Unit tests (HTTP mocked with `unittest.mock`, mirroring the Pyth provider
tests) cover: catalogue listing, timer creation including capture of the
once-issued client secret and its use on the next call, the local
schedule-required validation, the free-tier 402 path, watch creation with
a condition object, the 401 hint, the balance proof's message format and
request parameters, and network support.

```
cd python/coinbase-agentkit
# tests/action_providers/agentcoffeebreak/test_agentcoffeebreak_action_provider.py
pytest tests/action_providers/agentcoffeebreak -q
```

The provider was additionally smoke-tested live against
https://agentcoffeebreak.com on the free tier (no payment involved):

```
Chatbot: direct provider calls (Python, coinbase-agentkit 0.7.4 base classes)
Network: n/a (hosted HTTPS service; balance proof is an EIP-191 message signature)
Setup: fresh client id, free tier

Prompt: list the treats
AgentCoffeeBreakActionProvider_list_treats returned the live catalogue
(catalog_version 2, Wake-Up Call live at $0.01/timer, 5 free jobs per client).

Prompt: create a timer in 600 seconds with message "wake me"
AgentCoffeeBreakActionProvider_create_timer returned a pending job
(job_1e457e917e4c2f7028a428f2, billed as free tier, charged 0) with a
receipt hint and the once-issued client_secret, which the provider captured
and sent on the following get_job call, returning the same job.
```

## Checklist

- [x] Added documentation to all relevant README.md files
- [x] Added a changelog entry
