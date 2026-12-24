# The two older rule searches, with a fair luck test (NOISE-LINE-FAIR, 2026-12-24)

**One idea in the 10-year search beats luck: the undercut and rally of the 50-day. No filter on top of it does, and nothing in the picks search
does.** The two results the app shows (off-list reclaims, #1 in its industry on Top 30 undercuts) hold under the same test.

## 10 years: 1.6M trades entered within 20 sessions of an industry burst

| Exit | Rules tried | Pass | What they are |
|---|---|---|---|
| Close under the 21EMA | 3,693 | 8 | 50-day undercuts, +0.07 to +0.09R (6 versions); any undercut near the 10-day, +0.01 to +0.02R (2) |
| Close under the 50-day | 3,693 | 0 | Nearest: any undercut and rally, +0.05 vs −0.08R for the same days' other trades, luck 8% |
| Inside 21EMA undercuts, either exit | 3,269 | 0 | |
| Inside 50-day undercuts, either exit | 3,152 | 0 | |

- **50-day undercut and rally, 21EMA exit:** +0.08R on 93,753 trades, −0.02R for the same days' other trades, +0.06 / +0.11R by half (split at
  the median trade date), luck under 1%. Every liquid stock, not the Top 30 list, so the size isn't comparable with the Top 30 rows.
- **Bigger averages that are inside luck** with the 50-day exit: a wide daily range, a high industry rank, an industry bursting often. They ride a
  few good stretches of the market (2020 and 2025), which is what the month and quarter shuffles pick up.

## Our own picks, 2026: 100 setup and exit pairs

None has a rule that makes money in both halves at luck ≤ 5% (200 shuffles). 48 dates of 5-minute trades are too few to pick a filter from.
The old search also needed 15 dates per rule; this one only needs 60 trades.

## What the app already shows

| Result | Gap 2018–26 | Worst luck | Gap 2022–26 | Worst luck |
|---|---|---|---|---|
| Off-list reclaims minus the same day's other off-list stocks, at the close | +0.17R | 1.1% | +0.17R | 3.3% |
| Same, bought at the next open | +0.25R | under 0.05% | +0.26R | 0.1% |
| Top 30 21EMA undercuts, #1 in its industry minus the rest | +1.06R | 0.4% | +1.31R | 1.7% |

One comparison each. #1 was found among 165 features, so the luck figure of that search (`winners-losers-2026-12.md`) is the harder one.

## How it is tested

- A rule's edge in each half = its R per trade minus all trades of that half, divided by how much it moves when results are shuffled. Its score
  is the worse half. Luck = share of shuffled runs in which **any** rule scores as high, so every rule tried is paid for.
- **What is shuffled:** the sign of whole blocks, one way at a time: a stock's quarter, a stock's whole history, a month, a quarter. The worst
  luck counts. (Picks: stock, day, week. App results: stock, stock and quarter, week, month.)
- **Two wrong turns, worth knowing.** Sliding results along the calendar let one stock triggering ten days running count ten times. Flipping weeks
  still passed dozens of rules, because trades that run for months win and lose together: the PR review caught it. **Blocks must be as long as the
  trades.** `luck()` in `analyze_reclaim_watch.py` slides, so read its close calls with care.
- **Limits.** 100 shuffles on the 10-year table, so a luck of 5% could be 3 to 7. Few quarters (about 19 a half) make that test strict. Today's
  members and industries, so names that died are missing.

## Worth another look, with the luck test off (REVISIT-LIST, 2026-12-24)

Owner: "if we reduce strictness, what can we mark as something to revisit and have potential to actually have alpha?" The same rules on 21EMA and
50-day undercuts, scored on R only (`entries_exits/rule_shortlist.md`): +0.15R over the same day's others and ahead in 7+ years, above zero in
both halves and with months counted equally. 327 of about 12,800 pass, some of them repeats of one rule and most versions of a few ideas.
`rule_shortlist_check.md` then reads each idea on **never searched** trades (weeks with no industry burst: same stocks and years, so a second look,
not proof) and on the app's **Top 30, which is not fresh evidence**: most of those trades were in the search too. Idea against the rest of its pool:

| Order | Idea | Exit | Searched | Never searched | On the Top 30 |
|---|---|---|---|---|---|
| 1 | 21EMA undercut in a stock trading $1B+ a day | 50-day | +0.20 vs +0.05R | +0.27 vs +0.03R | +1.19 vs +0.20R; app's exits **+0.60 vs +0.14R** (564 trades) |
| 2 | 50-day undercut in a wide mover (ADR 4.5%+; 4.6%+ on the Top 30) | 50-day | +0.43 vs +0.07R | +0.37 vs +0.05R | +0.58 vs +0.16R (1,129); level since 2022 (+0.36 vs +0.40R) |
| 3 | 21EMA undercut in a wide mover (ADR 4.6%+) | 50-day | +0.25 vs +0.01R | +0.35 vs 0.00R, ahead 9 of 10 years | +0.33 vs +0.24R; behind since 2022 (+0.12 vs +0.81R) |
| 4 | Idea 2 in an industry with 4+ burst days in 20 | 50-day | +0.58 vs +0.08R | can't be tested there | not read |
| 5 | 50-day undercut, stop within 0.36 ATR, behind its group | 21EMA | +0.48 vs +0.07R | +0.15 vs +0.04R | not read |
| Drop | 50-day undercut with a tight stop alone | 21EMA | +0.21 vs +0.05R | −0.02 vs +0.06R | not read |

**Idea 1 up close** (Top 30, app's exits): ahead of the rest in 8 of 9 years (all but 2019; 2026 so far −0.15 vs −0.37R). With the 21EMA exit it misses
the bar in the searched trades (+0.09 vs +0.03R, 5 of 10 years). 504 of the 564 trades were in the search; the 52 known to be outside it made
+1.17 vs +0.33R. One trade per stock per week +0.42 vs +0.13R; without SMCI (7 trades, +137R) +0.36R. More volume isn't steadily better:
$500M to $1B +0.10R, $1B to $2B +1.03R, $2B+ +0.23R. Off the list it adds nothing.

**Correction, same day:** the app's exits here still had the two-close rule dropped on 2026-12-23; live rules give +0.90 vs +0.20R. The follow-up
(`rank-volume-study-2026-12.md`) leaves idea 1 unproven on undercuts and finds $1B+ works on breakouts.

Next test for 1 (done, see there): other entries, the cutoff (the steps above are uneven), and beside #1 in its industry.

## Where each finding goes

| Finding | Passes the bar? | Where it goes | Why | Told the owner |
|---|---|---|---|---|
| 50-day undercut and rally beats the same days' other trades, +0.08 vs −0.02R | Yes, luck under 1% | Ledger 218; already an app setup | Confirms it | 2026-12-24 |
| Wide movers, industry rank and frequent bursts add nothing sure | No | `knowledge/` only | Inside luck once months count together | 2026-12-24 |
| $1B+ a day on Top 30 21EMA undercuts, +0.60 vs +0.14R | Not yet: 564 trades, mostly seen in the search, no luck test | `rank-volume-study-2026-12.md` | Tested: not proven on undercuts, holds on breakouts | 2026-12-24 |
| Picks filters | No | `knowledge/` only | 48 dates | 2026-12-24 |
| Off-list reclaims and #1 in industry pass the stricter test | Yes | Already on Today and Picks | Confirms them | 2026-12-24 |

## Rerun

The shortlist: `python3 scripts/shortlist_rules.py --trades /tmp/stages.pkl --md knowledge/entries_exits/rule_shortlist.md` (several minutes), then with
`--check --app /tmp/ee_app/top30/trades.pkl --md knowledge/entries_exits/rule_shortlist_check.md` (~5 s; check figure: +0.60R on 564).

```bash
python3 scripts/analyze_radar_stages.py --bars-cache /tmp/bars10y --trades-out /tmp/stages.pkl
python3 scripts/recheck_rule_search.py stages --trades /tmp/stages.pkl --md knowledge/entries_exits/rule_search_stages.md   # ~8 min
python3 scripts/analyze_r_expectancy.py                                                               # picks trades, ~19 min of Yahoo fetches
python3 scripts/recheck_rule_search.py picks --md knowledge/entries_exits/rule_search_picks.md        # ~1 min
python3 scripts/recheck_rule_search.py shipped --cache /tmp/bars10y --trades /tmp/ee_app/top30/trades.pkl --md knowledge/entries_exits/rule_search_shipped.md   # ~20 s
```

The third table's trades come from `analyze_entries_exits.py build --app-list` (`reclaim-study-2026-12.md`). Check figures: 1,625,347
burst-window trades with the 21EMA exit; the 50-day undercut +0.08R on 93,753. Picks: 11,820 prior-day-high breaks on 102 dates, but Yahoo keeps
5-minute bars about 60 days, so a later rerun covers other dates. Numbers from the main loop; the month and quarter blocks were proposed and first
run by the PR reviewer (Sonnet subagent, review-only prompt) and rerun here.
