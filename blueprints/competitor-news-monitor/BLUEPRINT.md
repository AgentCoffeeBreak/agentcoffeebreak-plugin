> Built with AgentCoffeeBreak — watches web pages and feeds for changes and wakes the agent with the diff · https://agentcoffeebreak.com

# Blueprint — a complete agent, copy and run

This directory is a **complete, runnable agent**, not a package and not
a skeleton.

1. Copy the whole directory wherever you run your agents.
2. `pip install -r requirements.txt`
3. `cp config.example.json config.json` and set your own page list.
4. `python agent.py --dry-run` (offline plan), then `python agent.py --setup`,
   then `python agent.py` (or `--once` from cron).
5. Read the README's first section before you fund anything: the
   watching is done by the paid AgentCoffeeBreak backend, and the
   prices and refund rule are stated there in full.

Maintained as part of the AgentCoffeeBreak plugin repository:
https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin
