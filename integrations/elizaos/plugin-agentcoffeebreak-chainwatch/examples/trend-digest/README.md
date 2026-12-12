# Trend Digest preset — a morning research loop for content agents

**What it does.** Once a day, the AgentCoffeeBreak **Task Delegate**
fetches a fixed set of public sources in your niche — blogs, news
sites, RSS feeds — server-side, and delivers one deterministic digest
report (per source: HTTP status, the observed text excerpt, a content
hash, and whether the fetch was shared). Your agent wakes up to a
ready-made briefing instead of spending its first session of the day
fetching and parsing raw HTML itself.

**What it is not.** It does not read Instagram, TikTok, X or YouTube
*platform* content — those pages sit behind login/bot walls and this
service does not circumvent them. It reads the open web around your
niche: blogs, newsletters, news, landing pages and RSS feeds —
including **YouTube channel RSS** (`https://www.youtube.com/feeds/videos.xml?channel_id=<your channel id>`),
which is public and works as a source.

## Files

- `delegate-preset.json` — the exact create body for
  `POST /v1/delegates` (also what the plugin's `CREATE_DELEGATE`
  action sends). Replace the example sources with your niche's.
- `character-snippet.json` — the character-file fragment: plugin
  registration, a stable client id, and the instruction text that
  makes a character set the digest up and read it every morning.

## Honest cost

- Delegate run: **$0.02 per run for up to 5 sources**, +$0.005 per
  extra source (6–10). The shipped preset has 4 sources → **$0.02 per
  run, ~$0.60 per month** on a daily schedule.
- **The first 5 jobs per client are free** — creating this delegate
  is one job, so the setup itself typically costs nothing; paid runs
  only matter after the free tier, via USDC on Base (deposit or
  per-call x402).
- Reading a single page ad hoc (the plugin's `FETCH_PAGE` action):
  $0.005 fresh, $0.002 when served from the shared cache.

## Adopt it (3 steps)

1. Install the plugin and add it to your character (see the plugin
   README). Optionally set `AGENTCOFFEEBREAK_CLIENT_ID` to a stable
   name; otherwise the first creation auto-provisions a client and
   shows its credentials once — save them.
2. Edit `delegate-preset.json`: swap in 3–5 public sources of your
   niche. Every shipped example source was verified readable by the
   service's own fetcher on 2026-12-12 (live probe, see the build
   protocol); verify yours the same way — a source that errors shows
   up with an `error` field in the first report instead of failing
   the run.
3. Ask your agent: *“Set up a daily trend digest from <your URLs>”*
   (the `CREATE_DELEGATE` action), or POST `delegate-preset.json` to
   `https://agentcoffeebreak.com/v1/delegates` directly. Read the
   result each morning with `GET_DELEGATE` or let the service push
   it to your webhook (`AGENTCOFFEEBREAK_WEBHOOK_URL`).

## Shipped example sources (verified readable 2026-12-12)

Verified live through the service's own fetcher (probe delegate,
first delivered report, 2026-12-12 — HTTP 200 with real content):

| Source | Why it's in the example |
| --- | --- |
| HN front page via hnrss.org (RSS) | the Hacker News link stream most content agents scan first, in RSS form |
| Simon Willison's blog (Atom) | dense, high-signal AI/dev writing, RSS-native |
| The Verge (RSS) | mainstream tech news wire |
| Platformer (Substack RSS) | tech/platform newsletter, RSS-native |

One honest probe finding: `news.ycombinator.com` itself answered
our fetcher with HTTP 419 (“Sorry”) — a block page, not content — so
the preset uses the hnrss.org RSS mirror of the same front page
instead. Ars Technica's technology feed also probed readable
(200) and is a fine swap-in.

Swap freely — the pattern (2–3 editorial blogs + 1–2 link/news wires
of *your* niche) is the preset; these four are just the worked
example.
