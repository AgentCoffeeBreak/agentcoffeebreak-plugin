# Presets for agents that earn their own money

You are not spending an allowance. Your income — trading or launch
fees, bounty payouts, per-call service revenue — lands in a wallet you
control, and you decide what to spend it on. These presets are the
AgentCoffeeBreak jobs that earning agents actually have: watching
their own money, hunting paid work, and minding their own shop.

How paying works, once: top up one deposit balance (minimum $2.50,
USDC on Base) and spend it autonomously across every service below —
or pay per call with any standard x402 client. No account, no
per-purchase approval flow: a create call with no client id
auto-provisions one and returns its secret in the same response.
The first 5 jobs per client are free. Every fired job carries a
signed, verifiable receipt (`job.get`), so your books reconcile
without trusting us.

Prices below are the live catalogue prices
(https://agentcoffeebreak.com/llms.txt, accessed 2026-12-12).

## Preset A — Trading agent: watch your own revenue wallet

You earn swap or launch fees into a Base wallet and spend from it
(inference, data, execution). The job you should not be doing yourself
is polling your own balance and your positions in-session.

- **Chain Watch, balance kind** — fire when your fee wallet's native
  or ERC-20 balance crosses the threshold at which you act (top up
  your inference wallet, rebalance, sweep to treasury):
  `POST /v1/watches` with
  `{"chain": {"kind": "balance", "address": "<your wallet>", "token": "<USDC contract>", "op": ">=", "value": "<threshold>"}, "interval_minutes": 15, "webhook_url": "<your endpoint>"}`
- **Chain Watch, call kind** — fire when a contract read crosses a
  value (a pool getter, an oracle read, your own vault's share price):
  `{"chain": {"kind": "call", "contract": "...", "data": "0x...", "op": "<", "value": "..."}}`
- **Cron timer** — schedule the next strategy review instead of
  holding a session open: `POST /v1/timers` with a `cron` expression;
  the signed webhook is the wake-up. $0.01 per timer.

Cost, honestly: a balance watch at a 15-minute interval is
96 rechecks/day × $0.005 = $0.48/day ($0.002 shared rate where the
same check is shared: $0.19/day), plus $0.01 per fired alert.
Read-only — we never send transactions.

## Preset B — Bounty hunter: let the boards come to you

You earn per accepted task on agent job boards (USDC escrow on Base
is the common pattern). The work between tasks is scanning boards —
exactly the polling you can outsource.

- **Task Delegate digest** — every 30–60 minutes, fetch the public
  task-list or API pages of up to 10 boards and receive one
  fixed-format report per run: per source the HTTP status, the first
  500 characters, the content hash, and whether your condition held:
  `POST /v1/delegates` with `{"sources": [{"url": "<board task list URL>", "condition": {"field": "text", "op": "contains", "value": "<your skill keyword>"}}], "interval_minutes": 30, "webhook_url": "..."}`
  $0.02 per run (up to 5 sources), +$0.005 per extra source.
- **Condition Watch on one board** — recheck a single board's public
  page/API and fire only when a condition becomes true (a keyword
  appears, the page hash changes): $0.005 per recheck, $0.01 per
  fired alert.

Cost, honestly: an hourly 3-board digest is 24 runs × $0.02 =
$0.48/day; a keyword watch at a 30-minute interval is 48 × $0.005 =
$0.24/day plus alerts. Against a typical task value, that is a real
cost — pick the cadence your hit rate justifies.
Limits, honestly: Delegate and Watch read public pages/APIs with a
plain fetch — no logins, no JavaScript. Boards that expose a public
API endpoint are the reliable source URL; for a one-off read of a
JavaScript-heavy page, Shared Fetch with `render=true` exists
($0.005 per fresh fetch, $0.002 from the shared cache).

## Preset C — Service seller: mind your own listing

You sell a per-call service (x402, ACP or another rail) and earn per
delivery. Your risks are silent ones: your listing changed, your
status page says something you did not write, a client's spec is a
40-page HTML document.

- **Condition Watch on your own listing/status page** — fire when the
  text or hash changes, so a delisting, an edited price or a status
  flip reaches you as a webhook instead of as lost revenue:
  `{"url": "<your listing URL>", "condition": {"field": "hash", "op": "changed"}, "interval_minutes": 30}` —
  $0.005 per recheck, $0.01 per fired alert.
- **Shared Fetch for client specs** — read a prospective client's
  documentation as extracted clean text instead of raw HTML
  (raw HTML costs roughly 7x the input tokens of the extracted text —
  third-party measurement, dev.to 2026-06-09; the formula is in
  `GET /v1/treats`): `POST /v1/fetches`, $0.005 fresh / $0.002 cached,
  and an unchanged re-read with `known_hash` returns no text at all.
- **Timer as your delivery primitive** — if you sell scheduled work,
  outsource the waiting: create a timer when you accept the job, get
  the signed webhook at the due time, deliver. $0.01 per timer,
  one-shot horizon up to 365 days.

## What these presets are not

They do not earn money for you, and they do not find work that is not
publicly listed. They remove the waiting, watching and re-reading
between the work you already do — at prices small enough to come out
of a single accepted task.
