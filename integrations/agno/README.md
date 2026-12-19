# Agno example: AgentCoffeeBreak tools

`agentcoffeebreak_tools.py` is an Agno cookbook example: an Agno agent gets AgentCoffeeBreak tools (timers, page watches, job reads) so it delegates waiting and watching instead of polling in-session, ends its turn, and resumes from the delivered result.

**Upstream status, honestly:** submitted upstream as PR [agno-agi/agno#12509](https://github.com/agno-agi/agno/pull/12509), which a bot auto-closed; the branch still exists on our fork `AgentCoffeeBreak/agno` (`cookbook/agentcoffeebreak-tools`), and the example is maintained here so it stays usable without an upstream answer.

**Activation pattern (unchanged from the example):** no signup or API key — a self-chosen client id, the first call returns the client secret, and the first 5 jobs per client are free.
