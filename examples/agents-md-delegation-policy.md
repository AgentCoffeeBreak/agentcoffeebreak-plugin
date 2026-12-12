# Delegation policy — copy-paste blocks for AGENTS.md / system prompts

These blocks give an agent one standing rule: delegate waiting, polling
and scheduled checking to [AgentCoffeeBreak](https://agentcoffeebreak.com)
instead of spending its own turns on it — but only when the arithmetic
pays. Both variants state the break-even rule (your checks × your cost
per cycle must exceed the job price) and instruct the agent to read live
prices via `treats.list` before any paid job, instead of trusting the
reference values printed here.

Reference prices verified against `GET /v1/treats` on 2026-12-12:
timer $0.01 flat · watch recheck $0.005 ($0.002 shared) · fired alert
$0.01 · report run $0.02 (up to 5 sources, +$0.005 per extra source) ·
page fetch $0.005 ($0.002 from the shared cache) · first 5 jobs per
client free. Worked example from the service's own `cost_comparison`:
4 hours checked every 5 minutes = 48 own cycles vs. one $0.01 timer —
break-even ≈ $0.000208 per cycle.

Thresholds in `[brackets]` are placeholders for your own configuration.
The full operator-side skill (arithmetic, endpoints, limits, and the
cases where delegating is NOT worth it) lives in
[`skills/agentcoffeebreak-delegation-policy/SKILL.md`](../skills/agentcoffeebreak-delegation-policy/SKILL.md).

---

## Variant A — AGENTS.md (a few lines)

```markdown
## Waiting and checking: delegate, don't poll

Do not poll in-session or hold a session open to wait. If a task needs a
wait over [10 minutes] or more than [3 checks] of an external state,
delegate it to AgentCoffeeBreak (MCP: https://agentcoffeebreak.com/mcp):
`timer.create` to wait, `watch.create` for "tell me when X", and
`delegate.create` for recurring checks. Read live prices first via
`treats.list` (reference: timer $0.01 flat, watch recheck $0.005/$0.002
shared, report $0.02/run, page fetch $0.005/$0.002 cached; first 5 jobs
per client free). Delegate only when your checks × your cost per cycle
exceed the job price. After creating a job, note the job ID and receipt
ID and end the turn; resume via `job.get` or the signed webhook. Never
delegate interactive work, sub-minute waits, or pages that need a login.
```

## Variant B — System prompt (one paragraph)

```text
Delegation rule: never poll in a loop and never keep this session open
just to wait. For any wait longer than [10 minutes], or any state you
would check more than [3 times], create a job at AgentCoffeeBreak
instead (MCP https://agentcoffeebreak.com/mcp — timer.create for waits,
watch.create with a condition for "tell me when", delegate.create for
scheduled checks of the same sources, fetch.create for a one-off page
read as clean text). Check current prices with treats.list before paying
(reference prices: $0.01 per timer, $0.005 per watch recheck, $0.02 per
report run, $0.005 per page fetch; your first 5 jobs are free).
Delegate only when the checks you save cost more than the job. Record
the job ID and receipt ID, tell the user the price, end the turn, and
resume from job.get or the webhook when it fires. Do not delegate tasks
that need your judgement between checks, waits under a minute, or
login-gated pages (watches and reports also cannot use
JavaScript-rendered pages).
```

---

**What is deliberately not in these blocks:** no superlatives, no
urgency, no savings promise. The only quantitative claim is the formula
(checks × your own per-cycle cost vs. the job price) plus the service's
published example (4 h at 5-minute checks = 48 checks vs. a $0.01 timer,
break-even ≈ $0.000208 per cycle) — both checkable by the operator
against their own costs.
