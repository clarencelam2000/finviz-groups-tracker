# Watchlist v2: Focus / Ready / Later lists (WATCH-TIERS)

Owner ask, 2026-12-20: "Revamp watchlist and related features … sub watchlists — focus (might go
today), ready (setting up well, might take this week), later (needs more time … maybe this coming
month) … day, week, month. We also have a marked state from flipper." Built the same day, autonomously
(owner asleep). Owner merge tier: touches `worker-positions/`.

## Problem

The watchlist was a flat P0 list from Sept 2026: every name looked the same whether it might go today
or in a month, all expired after 10 mornings, and cards were tall (levels, gauge, chart, ticket), so a
15-name list was a long scroll. The chart flipper's ★ marks (the owner's favourite feature) cleared at
midnight with no way to keep a name except tapping "+ Watch" one by one in other tabs.

## What shipped

| Piece | Where | What you see |
|---|---|---|
| Three lists | Worker `watchlist.meta.tier` (no migration) | Focus (today) · Ready (this week) · Later (this month). Later names stay 21 mornings, the others 10; moving a name restarts its count. |
| Compact rows | Morning → Watchlist | Ticker, today's read, list buttons, price/day %/% since added vs SPY/RS/TT/ext21 on one line, note, mornings left. Full old card under Details. |
| List tools | Each list header | Count, median % since added, Flip deck, Copy (TradingView format), Finviz charts. Copy all at the top. |
| Flipper keys | Chart flipper | "Watch on" row + keys 1/2/3; grid: "Watch all marked on [list]". |
| Today strip | Today | Focus list names with their read and day %; Flip. |
| Note | "+ Watch" panel | Why you're watching, 140 characters, shown on the row and in the flipper. |
| Trade link | "I took it →" from a watch card | Position gets `meta.from_watch {tier, added_date, note}`. |

## User stories (owner = momentum swing trader)

1. As the owner, when I flip charts at night, I press 1/2/3 to file a chart on Focus/Ready/Later
   without leaving the flipper. *Done when:* one key = one PATCH/POST, the row lights.
2. When I have marked 8 charts, I put all of them on Ready in one tap. *Done:* one request per name,
   "✓ 8 on Ready" or "k of n saved — try again".
3. In the morning I open Watchlist and see Focus first, with today's read on each row, without
   scrolling past levels and charts. *Done:* rows ≤ ~4 lines; Details opens the full card.
4. I see how a name has done since I added it, against SPY, so I know if my list is working.
5. A Later name stays long enough to mature (a month), and doesn't vanish after 10 mornings.
6. I can paste a list straight into TradingView.
7. I write why I'm watching, so a week later I remember the idea.
8. Today shows my Focus names, so I don't have to open Morning to see them.

## Goals (SMART) and KPIs

No analytics in the app (by design: private, no tracking). Every KPI below is countable from D1
(`watchlist.meta`, `positions.meta.from_watch`) with one query, or from the PWA by hand.

| # | Goal | Measure | Target | By |
|---|---|---|---|---|
| G1 | Lists get used | % of active watch names on a list (header "k on a list") | ≥ 80% | 2027-01-10 (3 weeks) |
| G2 | Watchlist feeds trades | Positions logged from a watch card (`meta.from_watch` not null) ÷ all positions | Baseline in 3 weeks, then track | 2027-01-10 |
| G3 | Lists mean what they say | Of trades with `from_watch`, share from Focus ≥ share from Later | Focus > Ready > Later | 2027-02-01 |
| G4 | Less churn | Names that expire untouched (expired with no list change or renew) per week | Down vs the pre-v2 rate | 2027-01-31 |
| G5 | Faster morning scan | Names fully visible on a 390×844 phone screen, 10-name test list | 6 (was 3); row 92 px vs card 229–251 px | measured 2026-12-20 |

Query sketch (owner-run, read-only):

```sql
SELECT json_extract(meta,'$.tier') AS tier, status, COUNT(*) FROM watchlist GROUP BY 1,2;
SELECT json_extract(meta,'$.from_watch.tier') AS tier, COUNT(*) FROM positions
 WHERE state != 'voided' GROUP BY 1;
```

## Decisions made without the owner (say if any is wrong)

- **Since 2026-12-29 (owner): Later = 42 mornings, Focus/Ready = 20.** Before: 21 and 10. "This month" ≈ 21 sessions. Changing a list restarts
  the count, so moving Later → Focus gives 10 fresh mornings.
- **Tapping the lit list un-sorts the name** (back to "Not sorted"), rather than doing nothing.
- **No auto-moving between lists.** The app never promotes or demotes a name (facts only, no
  verdicts). A name on Focus whose read says Invalidated stays on Focus until the owner moves it.
- **"Since added" is from bars**, the close on the add date (works for names added before v2, via
  `created_at`), vs SPY over the same span. No price is stored at add time.
- **Marks still clear at midnight.** Putting a name on a list is how you keep it.

## Not done (tracked in `.session/SPRINT.md`)

- WATCH-TIERS-PUSH: a push when a Focus name triggers in the 10:05 read (needs the morning job to call
  the worker; owner call on noise).
- WATCH-TIERS-RECORD: Positions → Closed record split by `from_watch.tier` (needs a few weeks of trades).
- WATCH-TIERS-AGE: show how long a name has sat on its current list (needs a `tier_since` in meta).
- QW-LOOKUP-FLAKE: `test_lookup_ticker_result_has_working_watch_button` fails ~1 in 4 runs locally,
  before and after this change.
