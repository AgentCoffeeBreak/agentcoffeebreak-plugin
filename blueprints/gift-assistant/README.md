# Gift assistant — an agent that finds gifts, a human who buys

```bash
python3 gift_assistant.py --demo        # offline, bundled example answer
python3 gift_assistant.py --occasion "70th birthday" \
    --recipient "my grandmother" --budget 80 --currency CHF \
    --country CH --must wool --nice fragrance-free
```

A complete, copyable example agent for the most common shopping task
there is: *"find a gift for my grandmother, budget 80 francs."* The
agent's shopping step is the **AgentCoffeeBreak shopping delegate** —
the agent brings its human's purchase task, the service answers with
a few merchant offers as partner links, and the human clicks and buys
at the merchant at the normal price. The service is the signpost,
never the shop: no stock, no checkout, no returns — and the picks are
ranked by fit, never by commission.

## The flow

```
human's gift task
  -> gift_assistant.build_request()   (task in, request out)
  -> shelf check: GET /v1/treats      (is the shopping treat live?)
  -> POST /v1/shopping                (free for the agent)
  -> render_shopping_answer()         (disclosure first, always)
  -> the HUMAN clicks a link and buys at the merchant
```

The agent never orders, never pays, and never holds the human's
money. There is no checkout code in this blueprint — by design, not
by omission.

## The disclosure is part of the machine, not a footnote

Every pick carries the sentence that it is a partner offer and that
AgentCoffeeBreak earns a commission if the human buys through it; a
pick without a partner link says so too ("shown because it fits
best"). The renderer in `acb.py` enforces the service's disclosure
contract: a complete rendering requires the top-level disclosure,
every pick's disclosure and every pick's `why_this_fits` — if a field
is missing, the output flags it as incomplete instead of silently
dropping it. If you adapt the rendering, shorten `why_this_fits`,
never the disclosure fields.

## No data about the human

Describe the task, not the person: `--recipient` takes a relationship
word ("my grandmother"), never a name. The delegate refuses
human-data fields (name, address, email, payment, ...) with a 400 —
and `acb.assert_no_human_data()` refuses them locally first, so the
rule is learned here, not at the error.

## Files

- `gift_assistant.py` — the agent: `find_gift(body)` is the
  tool-shaped entry point; the CLI is a thin wrapper.
- `acb.py` — the minimal client (stdlib only): identity, shelf
  check, shopping call, contract-enforcing renderer.
- `langchain_tool.py` — optional LangChain/LangGraph adapter exposing
  `find_gift` as a tool (needs `langchain-core`; the blueprint itself
  needs nothing beyond Python 3.10+).
- `examples/example_response.json` — a bundled example answer (test
  material, `example.invalid` links) so `--demo` and the smoke test
  run fully offline.
- `smoke_test.py` — offline checks: disclosure contract, request
  builder, human-data guard. `python3 smoke_test.py` → exit 0.

## Identity and attribution

On first run the blueprint generates its client id as
`blueprint-gift-` + a random suffix and persists the (client_id,
client_secret) pair the service issues in `.acb-credentials.json`
(mode 0600, git-ignored). The prefix is how copies of this blueprint
are attributed in the service's public metrics — it is documented
here and visible in the code, not hidden. Forking this into your own
product? Change the prefix, so your copies are attributed to you.

## Status and honest limits

- The shopping delegate joins the same API as the rest of
  AgentCoffeeBreak. This blueprint checks the live shelf
  (`GET /v1/treats`, or https://agentcoffeebreak.com/v1/trust) before
  every request; if the shopping treat is not listed for your client
  yet, it says so plainly and invents nothing.
- The shopping request costs the agent $0. Prices in an answer are
  the merchant prices at the stated `checked_at` times — they can
  change at the merchant; the answer says when it was checked.
- AgentCoffeeBreak is a paid hosted service operated by Justin
  Petretta (Switzerland). The rest of the shelf (timers, watches,
  delegate reports, shared fetch) is live; full live prices and
  measured reliability: https://agentcoffeebreak.com/v1/trust
