# Theme radar study (THEME-RADAR, 2026-12-14)

Research only. None of these findings go into app copy (root CLAUDE.md § The app shows facts).
Source: owner's screenshots of an X article on how themes unfold (Martin Luk, Qullamaggie,
Minervini, Pradeep Bonde, Oliver Kell). Script: `scripts/analyze_theme_radar.py`; data builder:
`scripts/theme_radar.py`.

## What was tested

Per Finviz industry (136, ≤40 largest $1B+ names) and Finviz theme (40, after the 4+-theme
de-dup), every session over ~2 years of Yahoo daily bars:

| Rule | Definition |
|---|---|
| `burst_day` | 3+ names that trade $100M+/day, up ≥4% over 3 sessions, closing above their 21 EMA (the article's "fast scan") |
| `fresh_burst` | a burst day after 20 sessions without one |
| `slow_trigger` | share of names above both 50 & 150 EMA crosses 50% after 20 sessions below (Martin's Leading list, the "slow scan") |
| `bonde3` | 3+ names up ≥15% in 10 sessions (Bonde) |
| `surge3` / `surge5` / `surge8` | 3+/5+/8+ names closing up on ≥2× their 50-day average volume (Kell) |
| `burst_and_surge` | burst day and surge3 the same session |
| `top5_r10` | single-variable baseline: the 5 baskets with the best 10-session return |
| `random5` | control: 5 random baskets per date |
| `crowd_a-b` | share of names on the Leading list in a band (crowding curve) |

Outcome: equal-weight basket log return from the close of t+1 over 5/10/20 sessions, minus the
mean of all baskets that date, averaged per date first, then across dates. Regime = SPY above its
50-day SMA. Three samples: member baskets over 2 years, the same since June 2026, and Finviz's
own industry returns (`snapshots.csv`, 130 sessions, point-in-time, no survivorship).

**Survivorship:** member baskets use today's members for every past date, so they flatter
anything that picks today's winners. The Finviz-industry column is the check against that.

## Results: basket level, 10 sessions, pp vs the average group

| Rule | Members 2y | Members Jun→Dec | Finviz industries |
|---|---|---|---|
| burst_day | +0.37 | −0.20 | −0.57 |
| fresh_burst | +0.11 | −0.15 | +0.32 |
| slow_trigger | −0.17 | +0.32 | +0.11 |
| bonde3 | +0.66 | +0.19 | −0.21 |
| surge3 | +0.98 | +0.60 | +0.21 |
| **surge5** | **+1.45** | **+1.38** | **+1.13** |
| burst_and_surge | +1.43 | +0.72 | +0.33 |
| top5_r10 (baseline) | +0.30 | −0.89 | −0.67 |
| random5 (control) | −0.13 | −0.22 | −0.10 |

- `surge5` at 20 sessions: +2.68 / +2.08 / +1.84. Positive in both regimes, and for themes too
  (10 sessions: +1.44 over 2y, +3.69 since June).
- The article's own fast scan (`burst_day`) fires on ~15 industries per session in our universe
  and does not beat the baseline out of sample, matching the article's "70% fizzle". Fresh bursts
  are rarer (~1 per session) and mixed.
- The slow scan is late, as the article says: about flat for industries, −0.81 at 10 sessions
  for themes.
- Crowding (20 sessions, since June, industries): 0–20% on the Leading list +0.88, 60–80%
  −1.23, 80–100% −1.44. Over the full 2y, themes at 80–100% were +3.45, so crowding is
  regime-dependent; not a rule.

## How early does the first burst come?

Relative index (basket vs the average basket, so a market bottom doesn't count). For the 8
biggest trough→peak industry runs, the first burst day came with <10% of the move done in 6 of 8
(e.g. Semiconductor Equipment: 3.8% of the move done, 3.46× left; Communication Equipment:
1.5%, 3.13× left). Matches the article's "<15% gone" claim; the catch is that the same signal
also fires on many runs that never happen (above).

## Results: our own Picks, split by their group's radar state that day

`python scripts/analyze_theme_radar.py --bars-cache DIR --picks`. 21,400 pick-rows, 89 dates
(2026-06-25 → 12-11). Stock forward log return from the close of t+1 minus the mean of that
day's picks, per date then across dates.

| Bucket | Dates | 5 sessions | 10 sessions | 10s up / down regime |
|---|---|---|---|---|
| all picks | 89 | 0.00 | 0.00 | 0.00 / 0.00 |
| **group new burst wave (started ≤5 sessions ago)** | 43 | **+1.19** | **+2.06** (67% of dates > 0) | +1.91 (32) / +2.52 (11) |
| group surge 5+ | 8 | +1.11 | +1.98 | +2.11 (5) / +1.77 (3) |
| group surge 3+ | 25 | +0.66 | +0.69 | +0.48 / +1.05 |
| stock surge + group surge 3+ | 24 | +1.38 | +1.58 | +2.48 / +0.10 |
| group burst day (any) | 86 | −0.20 | −0.21 | −0.34 / +0.30 |
| stock's own burst | 88 | −0.56 | −0.63 | −0.65 / −0.56 |
| stock on Leading list | 89 | +0.03 | +0.03 | +0.12 / −0.27 |

Read: among picks, the ones whose group just started a burst wave did better over the next two
weeks in both regimes; a group that is merely bursting (an old wave) and a stock that has itself
just burst did worse. The Leading list adds nothing to picks (most picks are on it already).
Caveats: 89 dates, overlapping 10-session windows, one market (Jun–Dec 2026), survivorship in
the member lists. Surge 5+ is 8 dates.

## What shipped

- `data/themes/radar_recent.json` daily (step in `theme_breadth.yml`).
- Strength → Radar view: per group the counts (⚡ bursts, ◆ volume surges, ★ 15% runs), the
  Leading/Mediocre/Lagging split, a chart, members by list, and a "New burst waves" strip.
  Facts only: no verdicts.
- Lookup "Inside <industry>" shows the radar counts and the stock's own list.

## Deferred (decided not to take up now)

| Idea | Why not now | Tracked |
|---|---|---|
| Martin Luk's 4-list workflow (Longs/Shorts/Focus/Tracking) | Long-only; Picks Focus + Watchlist + Positions already cover Focus/Tracking/Longs | not taken up |
| Shorts list / short setups | Owner is long-only | not taken up |
| 0.2–0.3% risk per trade, tight-stop sizing | Sizing advice is banned in app copy | not taken up |
| Picks chip / Focus boost for "group new wave" | Needs owner's yes (taste + scoring change) | SPRINT THEME-RADAR-PICKS |
| Feed radar facts to the AI brief | Next after the owner sees the view | SPRINT THEME-RADAR-AI |
| Add `radar_recent.json` to the agent feed + `validate_data.py` | Small follow-up | SPRINT THEME-RADAR-FEED |
| Point-in-time membership (no survivorship) | Needs dated member snapshots; starts accruing weekly now | SPRINT THEME-RADAR-PIT |
