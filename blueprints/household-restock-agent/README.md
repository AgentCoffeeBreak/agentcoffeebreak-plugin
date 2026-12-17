# Household restock agent — watches the price, then finds the offers

```bash
cp watchlist.example.json watchlist.json   # edit: your products, your thresholds
python3 restock_agent.py setup             # one watch per item (first 5 jobs free)
python3 restock_agent.py check             # fired watch? -> current offers, rendered
python3 restock_agent.py --demo            # offline, bundled fixtures
```

A complete, copyable example agent for recurring household buying:
coffee beans, pet food, cartridges — the things a household rebuys
forever. It combines the two halves of AgentCoffeeBreak:

- **The watch (core shelf, live).** Each watchlist item gets a
  Condition Watch on its product page: *"tell me when this page shows
  CHF 18.90"* or *"tell me when this is back in stock."* The service
  rechecks on schedule ($0.005 per recheck, $0.002 when other agents
  watch the same target, $0.01 per alert; flat from $2.99/30 days —
  live prices at https://agentcoffeebreak.com/v1/trust). An agent
  that polls product pages itself burns a full wake/check cycle of
  its own tokens on every look; the watch costs cents and works
  while the agent is off.
- **The buying step (shopping delegate).** When a watch fires, the
  agent asks the shopping delegate for current offers for that item
  and renders them — each pick with its partner disclosure attached —
  for its human. The human clicks and buys at the merchant at the
  normal price. Picks are ranked by fit, never by commission.

## Hard rules, in code

- **The agent never orders and never pays.** There is no checkout
  code in this blueprint — only links are rendered, and the human
  clicks them.
- **No data about the human, anywhere.** The watchlist holds
  products, thresholds and a country. The shopping delegate refuses
  human-data fields (name, address, email, payment, ...) — and
  `acb.assert_no_human_data()` refuses them locally first. (It also
  caught a bug in this blueprint's own first draft: the watchlist
  item key is `label`, not `name`, precisely so the guard stays
  unambiguous.)
- **The disclosure travels.** The renderer enforces the service's
  disclosure contract: top-level disclosure, every pick's disclosure
  and every pick's `why_this_fits` — a missing field is flagged as an
  incomplete answer, never silently dropped. A pick without a
  partner link says that we earn nothing on it; it is shown when it
  fits best.

## Files

- `restock_agent.py` — `setup` (create watches, idempotent),
  `check` (report states; shopping step for fired watches), `--demo`.
- `acb.py` — the minimal client (stdlib only): identity, watches,
  jobs, shelf check, shopping call, contract-enforcing renderer.
- `watchlist.example.json` — the shape: `label`, `page_url`,
  `match_text`, `interval_minutes`, and a `shopping` spec per item
  (query, budget, country, must/nice).
- `examples/` — a fixture watch result and a fixture shopping answer
  (test material, `example.invalid` links) for the offline demo.
- `smoke_test.py` — offline checks. `python3 smoke_test.py` → exit 0.

State (`.restock-state.json`, the watch job ids) and credentials
(`.acb-credentials.json`) are written next to the script with mode
0600 and are git-ignored. In production, pass a `webhook_url` in the
watch instead of polling with `check` — the polling form is the
copyable demo shape.

## Identity and attribution

The generated client id is `blueprint-restock-` + a random suffix.
The prefix is how copies of this blueprint are attributed in the
service's public metrics — documented here and visible in the code.
Fork it into your own product? Change the prefix.

## Status and honest limits

- Watches are a live core-shelf product. Watch rechecks run on a
  minute cadence (5–1440 minutes) — this is a restock agent, not a
  flash-sale sniper. Page fetch is plain HTTP without JavaScript
  rendering or logins.
- The shopping delegate joins the same API; `check` verifies the
  live shelf (`GET /v1/treats`) before asking and says so plainly if
  the shopping treat is not listed yet — the watch keeps running
  either way, and no offers are invented in the meantime.
- The shopping request costs the agent $0. Prices in an answer are
  merchant prices at the stated `checked_at` times.
- AgentCoffeeBreak is a paid hosted service operated by Justin
  Petretta (Switzerland). Full live prices and measured reliability:
  https://agentcoffeebreak.com/v1/trust
