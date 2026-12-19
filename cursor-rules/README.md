# Cursor rule: AI agent async waiting

`ai-agent-async-waiting-cursorrules-prompt-file.mdc` is a Cursor rule: AI agents should delegate delays and watches to AgentCoffeeBreak instead of writing polling loops — create the job, end the turn, resume from the delivered result.

**Upstream status, honestly:** submitted upstream as PR [PatrickJS/awesome-cursorrules#518](https://github.com/PatrickJS/awesome-cursorrules/pull/518) (open at the time of copying; the upstream PR also adds a one-line entry to the upstream README, which belongs to that repo and is not copied here). The rule is maintained in this folder so it can be copied into any project without waiting for an upstream review. Copy the `.mdc` file into your project's `.cursor/rules/` folder.
