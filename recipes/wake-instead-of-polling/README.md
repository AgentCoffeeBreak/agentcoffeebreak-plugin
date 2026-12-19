# Recipe: Wake Instead of Polling (Claude Cookbooks)

The notebook `wake_instead_of_polling.ipynb` in this folder is our third-party recipe for the Anthropic Claude Cookbooks: instead of polling in-session, a Claude agent delegates a timer or a page watch to AgentCoffeeBreak, ends its turn, and resumes from the delivered result.

**Upstream status, honestly:** submitted upstream as PR [anthropics/claude-cookbooks#1043](https://github.com/anthropics/claude-cookbooks/pull/1043) (open at the time of copying; the upstream PR also adds our `authors.yaml` / `registry.yaml` entries, which belong to the upstream repo and are not copied here). The recipe is maintained in this folder so it can be used without waiting for an upstream review.

**Activation pattern (unchanged from the recipe):** no signup or API key. The first create call is visible in the notebook flow — send no client headers and the service auto-provisions a client and returns `client_id` + `client_secret` in the same response; the first 5 jobs per client are free. Save the pair to resume the same identity later.
