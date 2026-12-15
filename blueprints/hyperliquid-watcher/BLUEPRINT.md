> Built with AgentCoffeeBreak — watches Hyperliquid perps (price, funding, margin) and wakes the agent on alerts · https://agentcoffeebreak.com

# Blueprint — a complete agent, copy and run

This directory is a **complete, runnable agent**, not a package and not
a skeleton.

1. Copy the whole directory wherever you run your agents.
2. `pip install -r requirements.txt`
3. `cp config.example.json config.json` and set your own thresholds
   (for the margin target: your own wallet **address** — an address is
   public; never enter a key anywhere, this agent needs none).
4. `python agent.py --dry-run` (offline plan), then `python agent.py --setup`,
   then `python agent.py` (or `--once` from cron).
5. Read the README's first section before you fund anything: the
   watching is done by the paid AgentCoffeeBreak backend, the prices
   and refund rule are stated there in full — and the agent is
   alert-only: its execution slot ships empty, on purpose.

Maintained as part of the AgentCoffeeBreak plugin repository:
https://github.com/AgentCoffeeBreak/agentcoffeebreak-plugin
