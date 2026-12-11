# Registration changes for coinbase/agentkit (Python)

The AgentCoffeeBreak action provider registers in two existing files of the
`coinbase-agentkit` package. Both changes are additive and alphabetical,
mirroring how every other provider (e.g. Pyth, Superfluid) is registered.

## 1. python/coinbase-agentkit/coinbase_agentkit/action_providers/__init__.py

Add the import (after the `aave` import, before `action_decorator`):

```python
from .agentcoffeebreak.agentcoffeebreak_action_provider import (
    AgentCoffeeBreakActionProvider,
    agentcoffeebreak_action_provider,
)
```

Add to `__all__` (alphabetical positions):

```python
    "AgentCoffeeBreakActionProvider",   # after "AaveActionProvider"
    "agentcoffeebreak_action_provider", # after "aave_action_provider"
```

## 2. python/coinbase-agentkit/coinbase_agentkit/__init__.py

Add to the `from .action_providers import (...)` list (after
`aave_action_provider`):

```python
    agentcoffeebreak_action_provider,
```

Add to `__all__` (alphabetical position, after `"aave_action_provider"`):

```python
    "agentcoffeebreak_action_provider",
```

## 3. Changelog

Copy `../python/coinbase-agentkit/changelog.d/+agentcoffeebreak.feature.md`
into `python/coinbase-agentkit/changelog.d/` in the agentkit repo. Per
CONTRIBUTING-PYTHON.md, once the upstream PR number is known the fragment
can be renamed to `<PR-number>.feature.md`.
