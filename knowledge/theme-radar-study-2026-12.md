# Theme radar study (THEME-RADAR, 2026-12-14)

Research only. None of these findings go into app copy (root CLAUDE.md § The app shows facts).
Source: owner's screenshots of an X article on how themes unfold (Martin Luk, Qullamaggie,
Minervini, Pradeep Bonde, Oliver Kell). Script: `scripts/analyze_theme_radar.py`; data builder:
`scripts/theme_radar.py`.

## What was tested

Per Finviz industry (136, ≤40 largest $1B+ names) and Finviz theme (40, after the 4+-theme
de-dup), every session of Yahoo daily bars. "2y" = 2 years of bars, but the first 160 sessions
are warm-up for the 150 EMA, so signals run **2025-08-06 → 2026-12-11 (~16 months)**. A
10-year rerun (signals 2017-08 → 2026-12) is further down.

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

## Follow-up 2026-12-14 (owner questions): tails, 10 years, coverage

### The testing gap the owner spotted

Everything above is **average forward return (pp) of a buy-and-hold over a fixed 5/10/20
sessions, no stop**. That is not how these traders trade, and it breaks working-agreement
rule 7 (judge on expectancy with the tail, don't penalise the tail) in a quieter way:

- no stop, so a loser counts in full while a real trader cuts it at about −1R;
- a fixed horizon cuts off the winners that run for months, which is where the tail is;
- the basket average dilutes the one hot stock a trader actually buys;
- the article's own numbers are R from Martin's managed trades (27 of 90 waves held and made
  +169.6R; 63 fizzled and cost little), so a pp test can't confirm or refute them.

### Tail-aware probe test (R)

Script kept in the session scratchpad and summarised here; porting it into `scripts/` is SPRINT
THEME-RADAR-TAILS. On a trigger day t, buy the **hottest name** (largest 3-day return among the
group's bursting names; for surge5, among its liquid surging names) at the **open of t+1**. Stop =
day t's low, clamped to 0.5–2 ATR below entry (exit at the stop, or at the open on a gap
through). Trail: exit on the first close below the 10 EMA (21 EMA as a variant), max 60
sessions. R charges 0.02 ATR slippage per side. Cooldown 10 sessions per group. Controls on the
same dates with the same rules: (A) a random bursting liquid stock from any group; (B) a random
liquid stock above its 21 EMA.

16 months (2025-08 → 2026-12), 10 EMA trail:

| Trigger | Trades | Win % | Avg win | Avg loss | Expectancy | ≥5R | Max | Pp view (mean ret) |
|---|---|---|---|---|---|---|---|---|
| **Fresh burst, hottest name** | 405 | 34% | 3.00R | −0.91R | **+0.42R** | 5.2% | 50.7R | +1.02% |
| control A: random bursting stock | 406 | 27% | 4.29R | −1.00R | +0.45R | 5.4% | 50.8R | +1.24% |
| control B: random liquid > 21EMA | 406 | 27% | 3.03R | −1.02R | +0.06R | 5.2% | 16.6R | +0.29% |
| Any burst day, hottest name | 2,209 | 27% | 2.52R | −0.96R | −0.03R | 3.3% | 50.7R | +0.07% |
| Surge 5+, hottest surging name | 399 | 32% | 2.23R | −0.87R | +0.12R | 3.5% | 23.1R | +0.69% |

- In R, **fresh bursts were the best trigger** and surge5 was middling. The pp study ranked them
  the other way round: the measuring method changed the winner.
- The edge sat in **the day** (a fresh burst somewhere) and **the stock bursting**, not in
  picking the hottest name *of that group*: control A did as well.
- 21 EMA trail: fresh burst +0.38R, A +0.47R, B +0.01R (same picture).
- First half (2025-08 → 2026-03) +0.95R, second half −0.11R. One market.

**10 years (2017-08 → 2026-12, today's members, survivorship):**

| Trigger | Trades | Win % | Expectancy | ≥10R trades |
|---|---|---|---|---|
| Fresh burst, hottest name | 2,627 | 30% | +0.07R | 20 |
| control A | 2,629 | 27% | +0.04R | 36 |
| control B | 2,629 | 27% | +0.06R | 43 |
| Any burst, hottest name | 9,874 | 27% | −0.01R | 84 |
| Surge 5+, hottest | 2,450 | 32% | +0.01R | 17 |

By year, fresh burst: 2017 +0.24, 2018 −0.25, 2019 +0.49, 2020 −0.29, 2021 +0.10, 2022 −0.26,
2023 +0.15, 2024 +0.10, 2025 +0.03, 2026 +0.46. As a **mechanical** rule (buy every fresh burst,
no discretion, no adds) it is roughly break-even over 10 years. Good years and bad years swing
about ±0.3R per trade.

**Picks in R** (same mechanical entry on every pick, 2y bars, 21,849 pick rows): all picks −0.38R
(buying every pick at the open with no setup trigger loses), group new wave −0.10R, group surge
5+ −0.25R, stock's own burst −0.46R. Relative order is the same as the pp split.

### Basket pp study over 10 years (signals 2017-08 → 2026-12)

10 sessions, pp vs the average group (member baskets): surge5 **+0.43** (up 0.36 / down 0.65),
burst_and_surge +0.34, burst8 +0.27, bonde3 +0.20, burst_day +0.10, fresh_burst −0.14,
slow_trigger −0.28, top5_r10 +0.24, random5 +0.14. 20 sessions: surge5 +0.83, top5_r10 +0.58.
Crowding at 20 sessions: 0–20% Leading **−0.75**, 80–100% **+0.54**, the reverse of the
Jun→Dec 2026 read. Over 10 years, crowded groups kept going on average.

So over 10 years: surge5 is still the best pp rule but about a third the size; everything else
is close to the random control.

### Why our tests may still be wrong about these traders (keep for the revisit)

1. **Theme definition.** The article uses hand-picked core baskets (~8 names: optics, EV,
   memory). Finviz industries hold 40 names, so 3 bursting names is a low bar there and
   "Semiconductors" mixes several themes. A narrow theme makes 3-of-8 a real event.
2. **Discretion.** Martin trades the hottest name *in the most in-play theme* with a setup, an
   intraday stop (1.24% median) and an exit read. We bought every trigger at the open.
3. **Probe, then add.** "Early entries stay cheap probes with tight stops… add exposure when the
   theme proves it has legs." We never pyramided, so the +R from adding to winners is missing.
4. **Holding time.** Kell: themes last 2–3+ months, the biggest a year. Our longest horizon is 20
   sessions (60 in the probe).
5. **Sample.** The 16-month window is one market; 10 years has survivorship (today's $1B+ members
   for 2017) and fewer names priced early on.
6. **Many rules.** ~14 rules × 3 horizons × 3 samples: the best one is partly luck.
7. **The article's sample.** Five hand-picked big waves (chosen after the fact) and one year of
   Martin's trades, with his skill inside the R.

### Coverage of the screenshots

| Concept | From | Built in app | Tested | Result | Status |
|---|---|---|---|---|---|
| Fast scan: 3+ liquid names +4% in 3 days above 21 EMA | Article author, on Martin's trades | ⚡ count, burst days on chart | pp + R | pp mixed; R fresh burst +0.42R (16 mo), +0.07R (10 y) | Built. Revisit with narrow themes + probe/add |
| Slow scan: 3+ names above 50 & 150 MA | Martin (Leading list) | L/M/G bar + lists | pp | ~flat (16 mo), −0.28pp (10 y) | Built as context, not a trigger (article agrees it's late) |
| Leading / Mediocre / Lagging lists, $500M+ leaders on top | Martin | Member chips by list, $500M+ bright, $ vol order | n/a | — | Built |
| Watchlist count rises, crowds at the peak, drains on rollover | Martin (optics), Qullamaggie (EV) | Leading count bars + "Leading peak" | pp (crowding bands) | Jun→Dec: crowded worse; 10 y: crowded better | Built. Drain-as-caution untested → revisit |
| Group broadening (2 → 4, 6, 7, 10 names) | Martin, Qullamaggie | Visible on the chart | No | — | Revisit: rate of broadening as a signal |
| Waves come in waves (wave 1, pause, wave 2) | Qullamaggie (EV) | Wave text ("burst days on N of M") | No | — | Revisit |
| How early the first burst comes | Article | No | Yes | 16 mo: 6 of 8 under 10% moved; 10 y: same, but "first burst after the trough" is early by construction | Noted |
| Bottom-up: several names in a group moving together | Minervini | The whole radar | via the counts | — | Built |
| 15% in 10 days, which industry dominates | Bonde | ★ count + sort | pp (3+ names) | +0.66 / +0.19 / −0.21 (16 mo), +0.20 (10 y) | Built. "Dominates" (rank by count) untested → revisit |
| Enormous volume across peers | Kell | ◆ count + sort | pp + R | best pp rule (+1.1 to +1.5 / 10 y +0.43); R +0.12 / +0.01 | Built |
| Themes last 2–3+ months | Kell | No | No | — | Revisit (longer holds) |
| Trade the hottest stock in the most in-play theme | Martin | No | R probe (every fresh-burst group, not the single most in-play) | no better than a random bursting stock | Revisit: rank themes, take only the top one |
| Cheap probes, tight stops, add when the theme proves itself | Article | No | No | — | **Revisit first** |
| Four lists (Longs/Shorts/Focus/Tracking) | Martin | No | n/a | — | Not taken (long-only; Picks/Watch/Positions) |
| Short playbook when the list drains | Martin, Qullamaggie | No | No | — | Not taken (long-only) |
| 0.2–0.3% risk per trade, 1.24% median stop | Martin | No | partly (stop size) | — | Not in app (no sizing advice) |
| Back off when trades stop following through; own stop rate as feedback | Martin | No | No | — | Revisit: a facts line from Positions |
| In-play themes + heavy liquidity beat pretty charts in cold groups | Martin | via Picks split | pp + R | new-wave picks +2.06pp / +0.28R vs all picks | Evidence for THEME-RADAR-PICKS |
| Premarket gaps check | Martin | Morning tab exists | n/a | — | Not taken |
| NH/NL 52-week breadth on/off (video header) | Article | No | No | — | Revisit |

### Decisions taken without the owner (and confidence)

| Decision | Article said | We did | Confidence |
|---|---|---|---|
| Theme baskets | hand-picked core names | Finviz industries (≤40 largest $1B+) + Finviz themes (stocks in 4+ themes dropped) | Low: biggest deviation |
| "$100M a day" | per stock | 20-session average of close × volume | Medium |
| "+4% within 3 days" | any 3-day jump | close vs the close 3 sessions earlier ≥ 4% | Medium (could be intraday or any window) |
| "21-day MA" | text MA, caption 21 EMA | close above the 21 EMA | High |
| Trigger de-dup | 90 triggers a year (rule not given) | burst day = 3+ names that day; fresh = after 20 quiet sessions; wave = burst days < 20 sessions apart; new wave = started ≤ 5 sessions ago | Low (our invention) |
| Slow scan | 3+ names above 50 & 150 MA | ≥ 50% of the group crossing (3 of 40 is always true) | Low |
| Leading/Lagging | 50 & 150 MA (Martin: EMA) | close vs 50 & 150 EMA; needs 150 bars, else "too new" | High |
| Bonde | which industry dominates his 15%/10d list | 3+ names in the group up ≥ 15% in 10 sessions | Low |
| Kell "enormous volume" | no number | up close on ≥ 2× the 50-day average volume (today excluded); 3/5/8 names | Low; 5+ picked after looking at 3/5/8 |
| Groups shown | — | hide groups with < 3 priced names (`MIN_BASKET_NAMES`, lowered from 5 so small industries show) | Medium |
| Outcome | Martin's R over 20 days | pp vs the average group at 5/10/20; then the R probe | See the testing gap |
| How early | basket multiple from trough | basket relative to the average basket (absolute was dominated by the April 2025 bottom) | Medium |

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
| R-based probe test in `scripts/`, with narrow themes, probe-then-add and 60+ session holds | The revisit list above | SPRINT THEME-RADAR-TAILS |
| Tab intro, trader attribution on every metric, a "by trader" filter | Owner ask 2026-12-14 | SPRINT THEME-RADAR-INTRO |
| Radar as its own top-level tab | Owner decision | SPRINT THEME-RADAR-TAB |
