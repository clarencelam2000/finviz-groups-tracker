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
  and does not beat the baseline out of sample on this pp measure (see § Follow-up: in R it does), matching the article's "70% fizzle". Fresh bursts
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

### Ported script: every burst name, tail rates, tail capture (`scripts/analyze_radar_tails.py`)

The probe's first step ported into `scripts/` with tests (SPRINT THEME-RADAR-TAILS). It uses a
different design from the probe, so the two complement each other:

- **Every** name the scan points at (not the hottest one), bought at the **close** of t+1.
- **Stop: the low of the entry session, unclamped** (`lod`, the main result). A 1-ATR stop
  (`atr`) is the variant.
- Exit at the stop (at the open on a gap through), on a close below the 21 EMA, or at 60
  sessions. 0.02 ATR slippage per side, R uncapped.
- Baseline: the same number of liquid names (59/day) ranked by 10-session return. Control: 59
  random liquid names.

`python scripts/analyze_radar_tails.py --bars-cache DIR [--picks] [--since YYYY-MM-DD]`.

**Tight stops are kept as real trades (owner, 2026-12-14).** About 30% of low-of-day stops are
under 0.25 ATR, because the name closed near its low. That is the probe-with-a-tight-stop the
traders describe, and the big R it produces is the point, not an artefact (working agreement,
rule 7). Two things are worth knowing about them:
1. The result depends on the 0.02-ATR slippage charge. A stop a few cents under the entry is the
   case where real slippage matters most.
2. Every selection gets them, the random control too. So the edge is a scan's tail rate
   **against the control's**, not the absolute 10R+ count.

The first version of this section treated those R as "fake tails" and led with the 1-ATR stop.
The owner corrected that, and with the low-of-day stop as the main read the fast-scan verdict
changes (below).

16 months (2025-08 → 2026-12), low-of-day stop:

| Selection | Trades | Exp. R | 5R+ | 10R+ (trades / dates) | Up / down tape | Exp. R, 1-ATR stop |
|---|---|---|---|---|---|---|
| burst names, group burst day (fast scan) | 27,742 | −0.29 | 5.1% | 2.9% (809 / 201) | −0.20 / −0.58 | +0.01 |
| burst names, group **fresh** burst | 1,239 | **+0.50** | **7.1%** | **4.3%** (53 / 28) | +0.57 / +0.33 | +0.21 |
| burst names, group new wave (≤5 sessions) | 3,422 | +0.02 | 6.1% | 3.2% (110 / 51) | +0.06 / −0.08 | +0.15 |
| burst names, group NOT bursting | 15,052 | −0.35 | 4.5% | 2.3% (349 / 180) | −0.27 / −0.59 | −0.13 |
| leading names, group slow trigger | 2,491 | +0.19 | 5.5% | 3.2% (79 / 35) | +0.52 / −0.97 | +0.03 |
| surge names, group surge 5+ | 2,146 | −0.31 | 4.7% | 1.7% (37 / 21) | −0.18 / −0.55 | −0.02 |
| surge names, group surge 3+ | 5,178 | −0.02 | 5.3% | 2.4% (123 / 73) | +0.10 / −0.30 | +0.07 |
| baseline: top 59 by 10d return | 20,001 | −0.27 | 4.9% | 2.6% (515 / 189) | −0.19 / −0.50 | −0.06 |
| control: 59 random liquid | 19,999 | −0.08 | 4.7% | 2.4% (480 / 196) | −0.06 / −0.15 | −0.03 |

**Same dates, group vs alone** (per date: mean R of burst names whose group is bursting minus
burst names whose group isn't, averaged over dates):

| Stop | Group burst day vs alone | Fresh burst vs alone |
|---|---|---|
| low of day | +0.08R, 10R+ 3.0% vs 2.4% | **+0.28R, 10R+ 3.4% vs 2.6%** |
| 1 ATR | +0.17R, 10R+ 1.6% vs 0.9% | +0.05R, 10R+ 1.0% vs 1.0% |

In every cell the median date difference is about 0 and only 40–51% of dates are positive. Any
edge comes from the tail on a minority of dates, which is how a tail edge should look, and is
also why it is fragile.

Read, low-of-day stop:
- **The plain fast scan (any group burst day) is no better than the baseline (−0.29R vs −0.27R)
  and worse than random names (−0.08R).** Its 10R+ rate (2.9%) is only a little above random
  (2.4%). With the 1-ATR stop it looked better than the baseline. Its verdict depends on the
  stop, so don't lean on it.
- **The fresh burst holds up under both stops and in both tapes:** +0.50R, 4.3% at 10R+ (1.8×
  random). On the same dates it beats a lone burst by +0.28R with the tight stop. Its 10R+
  trades come from 28 dates, and its per-date expectancy is +0.04R, so a handful of waves carry it.
- The slow trigger is +0.52R in an up tape and −0.97R in a down tape. It is a regime read.
- Volume-surge clusters show no extra tail under either stop.
- Since June every selection is negative. Fresh burst is the exception: +0.63R, 10R+ 4.5%
  (22 trades on 12 dates). The fast scan is −0.83R against −0.79R for the baseline.

**Group tail capture** (stop-independent). A big run is a basket beating the average basket by
25%+ trough to peak (non-overlapping).
- Recall: share of runs where the scan fired from 20 sessions before the trough until a quarter
  of the run was done.
- Lift: share of fires landing in that early window ÷ the share of all basket-days that do.

| Scan (industries, 68 runs) | Fires / session | Recall | Lift |
|---|---|---|---|
| burst day | 14.9 | 52% | 0.78 |
| fresh burst | 1.0 | 34% | **1.21** (1.20 since June) |
| slow trigger | 0.8 | 29% | 1.33 |
| surge 5+ | 0.9 | 19% | 1.31 |
| bonde 3+ | 12.8 | 47% | 0.96 |
| baseline: top 5 by 10d return | 5.0 | 31% | 0.69 |

**Picks** (`--picks`, 22,296 pick-days, 93 dates):

| Picks | Exp. R (low of day) | 5R+ | 10R+ (trades / dates) | Up / down | Exp. R (1 ATR) |
|---|---|---|---|---|---|
| all | −0.62 | 3.4% | 1.6% (348 / 74) | −0.59 / −0.73 | −0.33 |
| group new wave | **−0.21** | **5.5%** | **2.4%** (15 / 9) | −0.51 / +0.15 | −0.04 |
| group surge 5+ | −0.88 | 1.0% | 0.3% (1 / 1) | −1.33 / −0.36 | −0.37 |
| stock's own burst | −1.16 | 2.2% | 1.0% (38 / 24) | −1.16 / −1.16 | −0.49 |

Buying every pick at the close is a yardstick, not the owner's entry. Within it, picks in a group's
new wave lose least under both stops and have the highest tail rates. The tail sits on 9 dates,
and the bucket's sign flips between tapes depending on the stop. "Group new wave" has support on
pp, the probe and this test; "surge 5+" on pp only. The 10-year pp rerun flips the new-wave pick
split's sign in 2018, 2020 and 2022 (PR #540 review), so it stays a fact on the card and is not a
scoring input.

Still open from the revisit list: narrow hand-picked themes, top-1 most in-play theme only,
probe-then-add, holds past 60 sessions, and a 10-year run of this script.

### Basket pp study over 10 years (signals 2017-08 → 2026-12)

10 sessions, pp vs the average group (member baskets): surge5 **+0.43** (up 0.36 / down 0.65),
burst_and_surge +0.34, burst8 +0.27, bonde3 +0.20, burst_day +0.10, fresh_burst −0.14,
slow_trigger −0.28, top5_r10 +0.24, random5 +0.14. 20 sessions: surge5 +0.83, top5_r10 +0.58.
Crowding at 20 sessions: 0–20% Leading **−0.75**, 80–100% **+0.54**, the reverse of the
Jun→Dec 2026 read. Over 10 years, crowded groups kept going on average.

So over 10 years: surge5 is still the best pp rule but about a third the size; everything else
is close to the random control.

### Three-stage study over 10 years (`scripts/analyze_radar_stages.py`, THEME-RADAR-STAGES)

Owner framing (2026-12-14): a group flag is **where to look**, not an entry. The money is in
**which stock** inside the group and **when to get on**. So three questions, one trade table:
2.2M trades, 2,307 member names (today's Finviz industry lists, so survivorship), 2017-08 → 2026-12,
names with $50M+/day. Every trigger is its own trade (adding lots, no cooldown). Stop always on,
exits on a close below the 10 EMA / 21 EMA / 50 SMA, or after 120 sessions. Uncapped R, 0.02 ATR
slippage per side. Full numbers: run the script with `--json`.

**Stage 1. Where to look: does a flag point at groups where more members go on to give a big
trade?** Share of a group's members with a 3R+ / 5R+ trade entered within 20 sessions after the
flag, minus the same share in groups with no flag in the prior 20 sessions on that date.

| Flag | 3R+ flagged vs unflagged | diff | 5R+ diff | Years the 3R+ diff is positive |
|---|---|---|---|---|
| burst day (3+ bursting) | 19.6% vs 14.8% | **+4.8pp** | +3.2pp | **10 of 10** (+1.3 in 2021 to +9.0 in 2017) |
| fresh burst | 18.5% vs 14.9% | **+3.6pp** | +2.7pp | **10 of 10** (+0.9 in 2020 to +11.8) |
| 5+ volume surges | 15.6% vs 14.8% | +0.8pp | +0.1pp | 5 of 10 (−5.8 in 2021, +8.1 in 2026) |
| slow trigger (Leading > 50%) | 14.8% vs 14.2% | +0.6pp | +0.4pp | 5 of 10 |
| Bonde 3+ (15% in 10) | 14.9% vs 14.7% | +0.2pp | −0.1pp | 5 of 10 (positive only 2022+) |

The burst flags hold as a "where to look" read every single year. Surge, slow trigger and Bonde
only show it in 2025–2026, which is the window the earlier 2-year studies saw.

**Stage 3. When to get on (setups).** Expectancy and tail per setup, 21 EMA exit:

| Setup | inside a burst-day window: exp / 5R+ / 10R+ | unflagged groups: exp / 5R+ / 10R+ |
|---|---|---|
| prior-day-high break (stop prior low) | −0.09R / 3.3% / 1.0% | −0.08R / 3.0% / 0.9% |
| undercut & rally of prior-day low | −0.02R / 3.9% / 1.8% | 0.00R / 3.5% / 1.5% |
| U&R 10 EMA | 0.00R / 4.4% / 1.9% | +0.02R / 4.3% / 1.8% |
| U&R 21 EMA | +0.04R / 4.8% / 2.0% | +0.04R / 4.9% / 2.0% |
| U&R 50 SMA | +0.07R / 4.4% / 1.9% | +0.03R / 4.1% / 1.5% |
| buy the close the session after the flag (old test) | −0.03R / 5.4% / 2.9% | n/a |

So: **inside a flagged group, the average trade is no better than outside it.** The flag raises
how many members give a big trade (stage 1) but does not make a random entry better. U&R setups
carry about 1.5–2× the 10R+ rate of a prior-day-high break, flagged or not. Every setup swings by
year: 2018 and 2022 negative everywhere (−0.2 to −0.45R), 2017/2019 strongly positive, 2025 mixed,
2026 slightly negative so far (the full per-year table is in the JSON).

Days since the flag (burst day, all setups): sessions 1–5 give 5R+ ~4.2% and 10R+ ~1.6%; sessions
6–20 give ~3.4% / ~1.3%. Earlier is fatter.

**Exits** (burst day, all setups): 10 EMA exp −0.06R, 10R+ 1.1%; 21 EMA −0.04R, 1.5%; 50 SMA
+0.01R, **1.9%**, 20R+ 0.66%. The slower the trail, the fatter the tail, with the same or better
average.

**Stage 2. Which stock** (inside burst-day windows; the same pattern shows up in unflagged groups,
so these are stock facts, not flag facts):
- **Distance to the MA the day before (ATR units):** 0 to +1 ATR above the 21 EMA has the fattest
  tail (10R+ ~1.9–2.0%). Within 0.5 ATR **under** the MA is a little thinner (~1.3%). 0.5–1 ATR under
  drops to ~0.8%, and more than 1 ATR under to ~0.3%, at a higher win rate (small wins). Same for
  the 10 EMA.
- **Rank in the group by 1-month return:** #1 has 10R+ 1.9% vs 1.3% for rank >10.
- **Dollar volume:** $1B+/day 1.7% vs ~1.4% for $50–500M. Small difference.
- **ATR(3)/ATR(14) under 0.6 (contracted):** 1.8% vs ~1.4–1.5%. Thin bucket (4% of trades).
- **At a 52-week high the day before:** worst expectancy (−0.19R), with an ordinary tail.

How to read all this: these are facts about 10 years of today's members, not a rule. The owner's
standing call (2026-12-14) is that anything here is at most a fact on a card. No scoring change.

Not done yet (THEME-RADAR-STAGES follow-ups): stage-2 features split by year, two-feature cuts
with the worse-half / noise guard from `search_r_criteria.py`, theme baskets (industry only here),
earnings proximity (no 10-year earnings dates on hand). The last bar (2026-12-14) was intraday
when fetched.

### Stage 2 deeper: the article's stock traits, two-feature cuts, per year (2026-12-14, run 2)

Owner asked for stage 2 by year and in pairs, plus the article's traits (Martin Luk: most liquid,
strongest 20-day RS vs peers; Qullamaggie: tightest 5-day range, close to the 10 SMA, 5%+ ADR,
$15–50M/day is fine with wide stops; both: "linear and orderly" charts; breadth on/off; probe,
then add on follow-through). Our best measurable versions, all as of the close before entry:

- orderly / linear: `lin20` = signed R² of log close on time over 20 sessions (+1 = straight
  rising line); `er20` = net 20-session move ÷ the sum of daily moves (1 = no back-and-forth);
  `worst5` = worst 5-session % return in the last 20 (GOEV's −28.9% in 5 days = choppy).
- tightness: `range5` = 5-session high−low in ATR; `x10s` = distance to the 10 SMA in ATR.
- RS: `rs20_gap` = 20-session return minus the group median. `adr` = 20-day average (high/low − 1) %.
- breadth: net new 52-week highs across our names the day before (> 0 = on); SPY above its 50 SMA.
- follow-through: burst days in the group over the last 20 sessions (`gbursts20`).

The trade floor dropped from $50M to **$15M/day** for this run (the article's low end). That moved
stage 1: burst day +3.3pp (3R+), fresh burst +2.4pp, no longer positive every year (burst day
2021 −0.4; fresh burst 2018 −0.5). Smaller names in quiet groups also produce big trades.

**Method (guard against noise):** pool = trades entered inside a burst-day window (1.63M trades,
2017-08 → 2026-12), 21 EMA exit. Every single condition (quintile cuts of each feature plus the
owner's/article's bands) and every pair of conditions on different features (~3,700 pairs) is
scored on the **worse chronological half** (`floor`). Noise line: the 95th percentile of the best
floor over 10 runs with R shuffled against the features within each year: **floor 0.128R,
10R+-rate lift 1.35×**. `years` = years the rule's expectancy beat the pool's that year.
Pool: −0.035R, 5R+ 3.8%, 10R+ 1.44%.

**Singles (inside burst-day windows):**

| Condition | exp | 10R+ | years beating pool | Read |
|---|---|---|---|---|
| U&R of the 50 SMA | +0.09 | 1.8% | **10/10** | best single setup |
| U&R of the 21 EMA | +0.05 | 2.0% | 9/10 | |
| any U&R vs PDH break | +0.02 vs −0.09 | 1.8% vs 1.0% | 10/10 vs **0/10** | |
| ADR ≥ 4.6% (Qullamaggie's 5%+) | +0.09 | 1.7% | 7/10 | worse half only +0.01 |
| $1B+/day (Martin) | +0.01 | 1.7% | 8/10 | |
| 0–1 ATR above the 21 EMA | +0.01 | 1.9% | 7/10 | |
| up to 1 ATR **under** the 21 EMA | −0.02 | 1.15% | 5/10 | thinner tail, same in every under-band |
| linear (lin20 ≥ 0.63) | −0.06 | 1.85% | **1/10** | fatter tail, worse average |
| straight path (er20 ≥ 0.35) | −0.11 | 1.4% | 1/10 | |
| tight 5-day range (≤ 1.6 ATR) | −0.03 | 1.5% | 6/10 | no edge alone |
| strong vs group (rs20_gap ≥ +5.9%) | −0.02 | 1.8% | 6/10 | fatter tail, average flat |
| #1 in group by 1-month return | −0.02 | 1.9% | 4/10 | |
| within 4% of the 52-week high | −0.12 | 1.6% | 0/10 | |
| $15–50M/day | −0.02 | 1.4% | 3/10 | |
| tight stop (≤ 0.46 ATR) | −0.03 | **2.7%** | 6/10 | the tail comes with the tight stop (R math), as the owner said |

The pattern across the article's traits: linear, strong-vs-peers, #1 in group and near the high
all carry a **fatter 10R+ tail** but an equal or worse **average**, in most years. Read: those names
run further when they work and fail as often or more. That is a fact about this 10-year sample of
mechanical entries; the traders pick by eye on top of it.

> **Corrected 2026-12-23:** this line judged every rule by the luckiest small one. Against their own shuffles 20 (21EMA exit) and 38 (50-day exit) pass:
> `noise-line-recheck-2026-12.md`.

**Pairs above the noise line (floor ≥ 0.128R):** only two, both a 50 SMA U&R:
- 50 SMA U&R **and** ≥ 0.97 ATR above the 10 SMA the day before: +0.16R both halves, 10R+ 2.7%,
  7/10 years (14k trades). A stock still well above its 10 SMA that undercut the 50 SMA intraday.
- 50 SMA U&R **and** the group had 7+ burst days in 20 sessions (follow-through): +0.15R both
  halves, 9/9 years beat the pool (19k trades).
Just under: ADR ≥ 4.6% & 21 EMA U&R (+0.13 / +0.28 by half, 7/9 years); linear 20 days & a
−10%+ 5-day drop inside it (+0.12, 8/9 years: an orderly trend with one shakeout).
On the tail lift (noise 1.35×) most top pairs are "tight stop & X" (2.0–2.4×), which is the stop
size doing the work; with the stop held aside, setup × extension pairs reach ~1.8×.

**Breadth on / off** (our NH−NL, today's members so it leans "on"): inside burst windows, 10R+
1.54% on vs 1.08% off, but 21 EMA expectancy −0.03 vs −0.05 and on-minus-off is negative in 8 of
10 years. With a 50 SMA exit: +0.04 on vs −0.07 off. SPY above its 50 SMA: same shape. The
article's +1.58R vs −0.31R (Qullamaggie's own 730 trades) is not reproduced on mechanical
entries; the tail part is.

**Probe, then add (follow-through)**: entries 6–20 sessions after a fresh burst, by burst days in
the group in the last 20: 1 (no follow-through) −0.11R / 10R+ 1.14%; 2–3 −0.09 / 1.33%; **4–7
−0.01 / 1.63%**; 8+ −0.23 / 1.21% (late, crowded). 4–7 beats 1 in 6 of 10 years.

Still facts, not rules: nothing here goes into scoring (owner 2026-12-14).

### Probe, then add, as one position (`scripts/analyze_radar_position.py`, THEME-RADAR-POSITION)

Owner yes 2026-12-14. Every test above scores each lot alone; the article's playbook is a position:
a cheap probe with a tight stop right after the burst, cut it if the group shows no follow-through,
add when the theme proves itself. One position per member ($15M+/day) per fresh burst, 10 years,
26,435 positions. Settings fixed before the run (not tuned): probe = the first setup trigger
(U&R of 21 EMA / 10 EMA / prior low / 50 SMA, or PDH break) within 5 sessions, half size; cut at
session 10 if the group has had fewer than 3 burst days since the wave; adds = later triggers up to
session 30 once the group has 3+ burst days, full size, max 2, each with its own stop; the whole
position goes on a close below the 21 EMA (or 50 SMA). Variants put on different risk, so the fair
number is **R per unit of risk** (total R ÷ total risk).

| Variant | avg risk | R per unit (21 EMA exit) | R per unit (50 SMA exit) | position 10R+ |
|---|---|---|---|---|
| single: first trigger, full size, no cut, no adds | 1.0 | +0.043 | +0.038 | 1.4% / 1.6% |
| probe + cut, no adds | 0.5 | +0.053 | +0.046 | 0.3% |
| probe + adds, no cut | 1.1 | +0.043 | +0.070 | 2.3% |
| **playbook: probe + cut + adds** | 1.0 | **+0.064** | **+0.095** | 2.0% / 1.8% |
| adds only (no probe, wait for follow-through) | 2.6 | +0.047 | +0.076 | 6.1% (bigger size) |

- The playbook earns about **1.5× (21 EMA) to 2.5× (50 SMA) the R per unit of risk** of a single
  full-size entry, from the same waves and stocks. The cut alone does little; the cut **and** the
  adds together do (21% of positions were cut).
- **Not every year:** playbook beats single per unit in 4/10 years (21 EMA) and 6/10 (50 SMA). The
  gain comes from big-theme years (2020 +0.79 vs +0.34 on the 50 SMA; 2023 +0.34 vs +0.09 on the 21 EMA). In bad
  years it loses less (2018 −0.18 vs −0.30, 2022 −0.30 vs −0.35 on the 21 EMA). It trails in
  2017, 2019, 2025–26.
- **Sensitivity** (playbook, 50 SMA exit): cut at session 5 / 10 / 15 with 3 burst days → +0.082 /
  +0.095 / +0.087; probe at a third size +0.106; 1 or 3 adds +0.084 / +0.098. But the follow-through
  bar matters: 2 burst days → +0.04 (same as single), 4 → +0.02 to +0.04. So "3 burst days" is a
  peak, not a plateau. 3 was set before the run, but treat the size of the edge as uncertain.

Facts, not a rule (owner 2026-12-14).

### Definitions, criteria and method (THEME-RADAR-MEASURES, 2026-12-14, run 3)

The owner asked for group participation in several forms, better follow-through tests and better orderliness measures, with definitions written down first. Every measure below is coded once in `scripts/radar_measures.py`. The tests are in `scripts/analyze_radar_measures.py`. All values are as of a session's close, and a trade reads them at the session before entry. Nothing looks ahead.

**Shared terms**
- *ATR*: 14-session simple mean of the true range.
- *Members*: today's Finviz list for the industry, used for every past date, so the results carry survivorship bias. *Liquid member*: 20-day average dollar volume of at least $15M.
- *Trade*: one of the five setups from the stage study (prior-day-high break; undercut-and-rally of the prior low, 10 EMA, 21 EMA or 50 SMA). Each has its own stop and is sold on a close below the 21 EMA or 50 SMA. R is after 0.02 ATR of slippage per side and is not capped.
- *Burst day*: a day when 3 or more liquid members of the group burst. *Wave*: a fresh burst, meaning a burst day after 20 quiet sessions.

**Group participation, strength and money flow** (one value per group per day)

| Name | Definition |
|---|---|
| `p21` | % of members closing above their 21 EMA |
| `p50` | % of members closing above their 50 SMA |
| `p_hi20` | % of members at a 20-session closing high |
| `p_rs20` | % of members whose 20-session return beats SPY's |
| `p21_chg10` | `p21` now minus `p21` 10 sessions ago (participation expanding or shrinking) |
| `g_ret20` | 20-session return of an equal-weight basket of the members, % |
| `g_rs20` | `g_ret20` minus SPY's 20-session return. On a single day it ranks groups exactly as `g_ret20` does, so the cross-sectional tables show the same numbers for both. |
| `g_ext21` | % distance of the basket above its own 21 EMA |
| `flow_up20` | Up-volume share: dollar volume on up-close days ÷ all dollar volume, over all members, last 20 sessions. Above 0.5 means more money traded on up days. |
| `dvol_ratio` | Group dollar volume, 10-session mean ÷ 50-session mean |

**Orderly vs choppy** (one value per stock per day)

Why `lin20` (the signed R² of 20 log closes against time) fell short:
- It reads closes only, so a stock that whips 3 ATR inside the day but closes on a line still scores as orderly.
- R² mixes speed with noise. A fast, noisy run and a slow, clean drift can get the same score.

The new set keeps speed and noise apart, measures them in ATR, and also looks at the bars themselves:

| Name | Definition | Orderly = |
|---|---|---|
| `chop14` | Choppiness Index: 100 · log10(Σ true range over 14 ÷ (14-day high − 14-day low)) ÷ log10(14) | low (about 38 or less = trending, 62 or more = choppy) |
| `line_slope` | Slope of a least-squares line through the last 20 log closes, in ATR per session | speed, not quality |
| `line_dev` | Standard deviation of the closes around that line, in ATR | low |
| `tr_cv` | Std ÷ mean of the true range over 20 sessions | low (even-sized bars) |
| `big_bar` | Largest true range of the last 20 sessions ÷ ATR | low (no shock bar) |
| `gappiness` | Mean \|open − prior close\| ÷ ATR, 20 sessions | low |
| `ema_cross40` | Number of closes that crossed the 21 EMA in the last 40 sessions | low |
| `above10_share` | Share of the last 20 closes above the 10 EMA | high |
| `ll_breaks` | Share of the last 20 sessions whose low went under the lowest low of the 5 before (support breaks) | low |
| `pullback_atr` | Deepest close below its running 20-session closing high in the last 40 sessions, in ATR | low |
| `down_up_range` | Mean true range on down-close days ÷ on up-close days, 20 sessions | low (quiet pullback days) |
| `down_up_vol` | Mean volume on down days ÷ on up days, 20 sessions | low |
| `orderly` | Composite: the mean of the daily cross-sectional percentiles of the nine "low = orderly" measures above (chop14, line_dev, tr_cv, big_bar, gappiness, ema_cross40, ll_breaks, pullback_atr, down_up_range), so 1 = most orderly. Equal weights, fixed before any result was seen. A stock needs 7 of the 9 parts that day. | high |

**Follow-through after a wave on day t** (answered for each later day k; one gate per test)

| Gate | Followed through by the close of k when … | Thresholds tried |
|---|---|---|
| `bursts` | the group's burst days in [t, k], counting t, reach X (the first definition) | 2, 3, 4 |
| `basket_up` | the basket's return from the close of t is at least X % | 2, 4, 6 |
| `basket_rs` | that return minus SPY's over the same span is at least X pp | 1, 3, 5 |
| `part_up` | `p21` rose at least X pp since t | 0, 10, 20 |
| `part_level` | `p21` is at least X % | 50, 60, 70 |
| `flow` | the up-volume share over (t, k] is at least X | 0.55, 0.60, 0.65 |
| `basket_held_e21` | the basket has not closed below its own 21 EMA since t | — |
| `own_up` (the stock's own) | the stock's close is at least the close of t + X × ATR(t) | 1, 2, 3 |
| `own_new_high20` (the stock's own) | the stock has closed at or above its prior 20-session closing high since t | — |

Each definition has three thresholds, so a result that holds at only one value shows up as a spike rather than a plateau.

**Method**
1. *Where to look (groups).*
   - Outcome: for each group and date, the share of liquid members that give a 3R+ (or 5R+) trade entered in the next 20 sessions. A trade is the best of the five setups, exited on the 21 EMA.
   - Each day, groups are split into fifths (quintiles) by each measure, so a market-wide move does not shift them. The per-date share for each fifth is averaged over dates.
   - Reported: top fifth (Q5) minus bottom fifth (Q1), and the number of years in which Q5 beat Q1. This is done for all groups, and again for burst-day groups only, still split against all groups that day, to see whether participation adds to the radar flag.
   - `p21` is also read on fixed levels (under 30, 30–50, 50–70, 70 or more).
   - Caveat: a group with more stocks above their averages may simply produce more setups, so it gets more chances to land a 3R trade. Test 2 controls for this because it scores R per trade.
2. *Which stock.*
   - Every trade in the 3.38M-trade table gets the orderliness measures (its own stock) and its group's measures, read at the session before entry.
   - Quintile tables (edges taken from the pool): expectancy, 5R+ and 10R+ rates, each chronological half, and per-year Q5 − Q1.
   - Cuts: singles and pairs at the q20 and q80 extremes, plus fixed `p21` levels and the setups, ranked by the worse chronological half. The noise line is the 95th percentile of the best floor over 10 runs with R shuffled within each year.
3. *When to add.*
   - The probe → cut → add position from THEME-RADAR-POSITION (half-size probe within 5 sessions; cut at session 10 unless the gate holds; up to 2 full adds up to session 30 once the gate holds), run once per gate.
   - Compared on R per unit of risk against the single full-size entry on the same waves and members, overall, by half and by year.

#### Results, run 3 (2017-08 → 2026-12; files `m1/m2/m3.json`, rerun with the command in the script docstring)

These are facts for the card and for our own understanding. Nothing here changes a score in the app.

**1. Where to look: group measures.** Each cell is the share of a group's liquid members that give a 5R+ trade in the next 20 sessions (base rate 19.4%). Q1 is the bottom fifth of groups that day, Q5 the top fifth. "Yrs" counts the years in which Q5 beat Q1.

| Measure | All groups: Q1 → Q5 | Q5 − Q1 | Yrs | Burst-day groups: Q1 → Q5 | Q5 − Q1 | Yrs |
|---|---|---|---|---|---|---|
| `p21` (% > 21 EMA) | 17.8 → 20.6 | +2.9pp | 8/10 | 18.5 → 20.9 | +3.7pp | 9/10 |
| `p21_chg10` (expanding) | 18.3 → 20.4 | +2.1pp | 9/10 | 19.0 → 21.6 | +2.5pp | 8/9 |
| `g_ext21` (basket over its 21 EMA) | 17.3 → 20.6 | +3.3pp | 8/10 | 16.9 → 21.4 | +4.5pp | 7/9 |
| `flow_up20` (up-volume share) | 17.7 → 20.6 | +2.9pp | 9/10 | 19.4 → 20.6 | +1.9pp | 7/10 |
| `g_ret20` (= `g_rs20` in ranks) | 17.5 → 20.2 | +2.7pp | 7/10 | 19.4 → 20.8 | +1.3pp | 4/10 |
| `p50` | 18.0 → 20.2 | +2.1pp | 8/10 | 19.0 → 20.6 | +2.6pp | 6/10 |
| `p_rs20` | 17.9 → 20.2 | +2.3pp | 7/10 | 20.6 → 20.6 | +0.4pp | 5/10 |
| `p_hi20` | 18.5 → 20.3 | +1.6pp | 7/10 | 20.9 → 20.8 | +0.6pp | 4/10 |
| `dvol_ratio` | 19.5 → 19.0 | −0.5pp | 4/10 | 20.3 → 20.0 | −0.2pp | 5/10 |

- **Every participation, strength and money-flow measure points the same way, and the effect is small.** The top fifth of groups gives about 2–3pp more 5R+ names than the bottom fifth, on a ~19% base, in 7–9 of 10 years. The 3R+ line is the same shape.
- **On burst days, participation and group extension still add.** These are the radar's own flags. `p21` (+3.7pp, 9/10 years), `g_ext21` (+4.5pp) and `p21_chg10` (+2.5pp, 8/9) all add. Raw group return, % beating SPY and % at a 20-day high add nothing once the group is bursting.
- **Dollar-volume expansion (`dvol_ratio`) is not a where-to-look read.** It is flat to slightly negative.
- **Levels of `p21`** (all groups): under 30% → 17.5%; 30–50 → 19.0%; 50–70 → 19.6%; 70%+ → 20.4%.
- **Caveat:** groups with more names above their averages produce more setups, so they get more chances at a 3R+ trade. Test 2 scores R per trade, which removes that.

**2. Which stock: orderliness and group measures on each trade.**
- Pool: trades inside burst-day windows, 1.63M trades. Without a cut, expectancy is −0.035R (21 EMA exit) and +0.016R (50 SMA exit).
- In each "low" measure (chop, crossings, support breaks, pullback depth, down/up range), Q1 is the most orderly fifth.

| Measure | Expectancy Q1 → Q5 (21 EMA exit) | 10R+ % Q1 → Q5 (50 SMA exit) | Reads as |
|---|---|---|---|
| `chop14` | −0.08 → −0.02 (Q5 better 8/10 yrs) | 2.0 → 1.9 | trending names (low chop) have a slightly *worse* average, same tail |
| `ema_cross40` | −0.10 → +0.01 (9/10) | 1.8 → 2.0 | names that crossed the 21 EMA often (basing on it) do better on average |
| `ll_breaks` | −0.09 → −0.04 (9/10) | **2.7 → 1.1** | few support breaks: lower average, ~2.5× the 10R+ tail |
| `pullback_atr` | −0.10 → −0.04 | **2.4 → 1.2** | shallow pullbacks: 2× the tail |
| `down_up_range` | −0.03 → −0.08 | **2.4 → 1.4** | quiet down days: better average and fatter tail |
| `line_dev` | −0.04 → −0.03 | 1.7 → 2.1 | noise around the line barely matters |
| `line_slope` (speed) | −0.07 → −0.07 (hump in the middle) | **0.8 → 2.7** | speed drives the tail; `lin20` correlates 0.98 with it, so `lin20` was mostly measuring speed |
| `orderly` (composite) | −0.04 → −0.08 | 1.5 → 2.3 | mixed parts pull opposite ways; not a better single number |
| `g_ext21` (group) | −0.04 → 0.00 | 1.2 → 2.7 | strong group: fatter tail, no worse average |
| `p21` (group) | −0.03 → −0.04 | 1.2 → 2.5 | wide participation: 2× the tail |

- **What "orderly" turned out to mean in these data.** Two families behave differently:
  - Few support breaks, shallow pullbacks and quiet down days are the traits that carry the long tail (2–2.5× the 10R+ rate). They are only partly the same as `lin20` (Spearman −0.74, −0.29, −0.40).
  - Smooth bars and few crossings of the 21 EMA (low chop, low `ema_cross40`, low `tr_cv`) do not add tail. They come with a slightly worse average. A name sitting on its 21 EMA is where the U&R setups are cheapest.
- **The composite `orderly` score mixes the two families, so it is not better than its best part.** Keep the parts separate.
- **Cuts (singles and pairs ranked by the worse half).**
  - Noise line: floor 0.115R and tail lift 1.29× (21 EMA exit); floor 0.23R and tail lift 1.28× (50 SMA exit).
  - Above the line, the rules form one family: **a strong group** (`g_ext21` ≥ 3.8%, `g_ret20` ≥ 8.5%, `p21` ≥ 70–85%, or 7+ burst days in 20) **combined with a U&R of the 50 SMA** (also of the 21 EMA).
  - Example: `g_ret20 ≥ 8.5 & U&R 50 SMA` has a floor of +0.18R / +0.32R (21 EMA / 50 SMA exit). That is 1,584 dates and 9/9 years better than the pool, with 10R+ at 3.8% vs 1.9%. Every member of the family loses in 2018 and 2022.
  - The only orderliness pair above the line is `down_up_range ≤ 0.85 & p21_chg10 ≥ 29`: quiet pullbacks while group participation is jumping. Floor +0.15R (21 EMA exit), 6/10 years.
  - The single best pair (`p21_chg10 ≤ −26 & g_ext21 ≥ 3.8`: participation dropping fast while the basket is still extended, i.e. a shakeout inside a strong group) is thin: 226 dates, negative in 2022–23. Keep it on the list, not on a card.

**3. When to add: follow-through gates in the probe → cut → add position.** Each cell is R per unit of risk. "Single" is one full entry on the same waves (+0.043 with the 21 EMA exit, +0.038 with the 50 SMA exit).

| Gate | 21 EMA exit | 50 SMA exit | Years > single (21 / 50) |
|---|---|---|---|
| `part_level ≥ 70` | **+0.069** | +0.069 | 7 / 6 |
| `bursts ≥ 3` (the first definition) | +0.064 | **+0.095** | 4 / 6 |
| `part_up ≥ 10` | +0.052 | +0.080 | 5 / 6 |
| `part_up ≥ 0` | +0.053 | +0.073 | 6 / 6 |
| `flow ≥ 0.55` | +0.058 | +0.060 | 4 / 5 |
| `own_new_high20` (the stock's own) | +0.056 | +0.035 | 6 / 3 |
| `basket_held_e21` | +0.050 | +0.044 | 6 / 6 |
| `basket_up ≥ 2 / 4 / 6` | +0.037 / +0.013 / +0.005 | +0.063 / +0.046 / +0.044 | 3 / 4 (at ≥ 2) |
| `basket_rs ≥ 1 / 3 / 5` | +0.011 / +0.015 / −0.004 | +0.030 / −0.005 / −0.023 | 4 / 4 (at ≥ 1) |
| `own_up ≥ 1 / 2 / 3 ATR` (the stock's own) | +0.032 / +0.001 / +0.003 | +0.029 / −0.008 / +0.013 | 4 / 5 (at ≥ 1) |

- **Gates built on price** (basket up X%, basket beating SPY, the stock up X ATR) **are at or below a single entry at every threshold.** Waiting for price to prove the move means the adds go on later, against stops further away, and the cut fires more often (17–37% of positions, vs 21–24% for burst days).
- **Gates built on participation hold up across thresholds.**
  - `part_up` at 0 / 10 / 20 gives +0.053 / +0.052 / +0.015 (21 EMA exit) and +0.073 / +0.080 / +0.049 (50 SMA exit).
  - `part_level` at 50 / 60 / 70 rises steadily to +0.069, and both chronological halves are positive (+0.053 / +0.084).
  - Burst days work at 3 but not at 2 or 4 (+0.044 either side). That is a spike, as found before.
- **The stock's own new 20-day high** works with the 21 EMA exit (+0.056, 6/10 years) but not with the 50 SMA exit. The answer to the owner's "yes sure" is: it helps no more than the group's participation does.
- **Caveat: none of the gate differences clears a noise test.** 24 gates were tried and the gaps between the top few are about 0.01–0.03R per unit. Read the table for its pattern (participation over price), not for a winner.

**What the owner asked, answered in one line each**
- *Group participation:* every definition points the same way. Wide and expanding participation (`p21`, `p21_chg10`) and an extended basket add to a burst day, both in where to look (+2.5–4.5pp more 5R+ names) and in the tail per trade (2× the 10R+ rate). Dollar-volume expansion does not.
- *Follow-through:* participation-based follow-through (group % above the 21 EMA rising, or at 70%+) is as good as burst-day counting and smoother across thresholds. Price-based follow-through is worse than not gating at all.
- *Orderly price action:* the earlier linearity number was mostly a speed number. The orderly traits that carry the tail are no support breaks, shallow pullbacks and quiet down days. Smooth-bar measures (choppiness index, few 21 EMA crossings) do not carry the tail.

### Rank climbers vs rank level (GROUP-DETAIL, 2026-12-18)

Owner question behind the new Participation / Ranks row detail: does a group **climbing the
ranks** point to where the 5R trades come from, the way a group's level of strength and
participation does? Same harness as run 3 part 1 (`analyze_radar_measures.py --parts 1`, 2,083
industry members, 2017-08 → 2026-12, 3.38M trades, outcome = share of a group's liquid members
giving a 5R+ trade in the next 20 sessions, base ~19.4%). New measures `g_rank_chg5` /
`g_rank_chg10` (`RANK_CHG_NS`): the group's rank by 20-session basket return N sessions ago
minus now (positive = climbed).

| Measure (all dates) | Q5 − Q1 (pp) | Years Q5 > Q1 | Weak years |
|---|---|---|---|
| `g_ext21` (basket vs its 21 EMA) | +3.24 | 8/10 | 2019 −0.2, 2021 −0.4 |
| `flow_up20` (up-volume share) | +2.90 | 9/10 | 2021 −1.4 |
| `p21` (% above 21 EMA) | +2.87 | 8/10 | 2017 −0.5, 2021 −0.1 |
| `g_ret20` (20-day return = rank level) | +2.69 | 7/10 | 2017 −1.2, 2019, 2021 −1.6 |
| `p21_chg10` (participation rising) | +2.08 | 9/10 | 2018 0.0 |
| **`g_rank_chg10` (rank climbed in 10 sessions)** | **+1.93** | 7/10 | 2018, 2019, 2022 (each ≈ −0.2) |
| **`g_rank_chg5`** | **+1.47** | 7/10 | 2018, 2019, 2022 (≈ −0.1 to −0.5) |
| `dvol_ratio` (dollar volume rising) | −0.47 | 4/10 | — |

Burst-day groups only: `g_rank_chg10` +1.2pp 6/10, `g_rank_chg5` +1.3pp 6/9 (vs `p21` +3.7 9/10).

Read: climbers do point to more 5R names (Q5 20.2% vs Q1 18.2%), but less than the level
measures, and the edge is flat in the choppy years (2018, 2019, 2022) where the level measures
still held. Where a group already **is** (above its 21 EMA, wide participation, up-volume) told
us more than how fast its rank moved. The rank change stays on Ranks as a fact; the row detail
shows rank, participation and the basket's 21 EMA side by side. Not a selector change.

Caveats: the study ranks every industry; the PWA's Ranks view leaves out baskets with fewer than
5 priced stocks, so a small group's on-screen change can differ. Industries only (themes not run).
Not yet split by market (SPY vs 50SMA), not as a top-N dose curve, and no per-quintile EV
(win rate, avg win/loss): SPRINT GROUP-DETAIL-STUDY-2.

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
- Picks rows: display-only "⚡ wave M/D" chip when the pick's industry started a new wave in the last 5 sessions (#543, `pickWaveStart`). No scoring effect.

## Deferred (decided not to take up now)

| Idea | Why not now | Tracked |
|---|---|---|
| Martin Luk's 4-list workflow (Longs/Shorts/Focus/Tracking) | Long-only; Picks Focus + Watchlist + Positions already cover Focus/Tracking/Longs | not taken up |
| Shorts list / short setups | Owner is long-only | not taken up |
| 0.2–0.3% risk per trade, tight-stop sizing | Sizing advice is banned in app copy | not taken up |
| Focus boost for "group new wave" (the chip shipped in #543) | Needs owner's yes (scoring change) | SPRINT THEME-RADAR-PICKS |
| Feed radar facts to the AI brief | Next after the owner sees the view | SPRINT THEME-RADAR-AI |
| Add `radar_recent.json` to the agent feed + `validate_data.py` | Small follow-up | SPRINT THEME-RADAR-FEED |
| Point-in-time membership (no survivorship) | Needs dated member snapshots; starts accruing weekly now | SPRINT THEME-RADAR-PIT |
| R-based probe test in `scripts/`, with narrow themes, probe-then-add and 60+ session holds | The revisit list above | SPRINT THEME-RADAR-TAILS |
| Tab intro, trader attribution on every metric, a "by trader" filter | Owner ask 2026-12-14 | SPRINT THEME-RADAR-INTRO |
| Radar as its own top-level tab | Owner decision | SPRINT THEME-RADAR-TAB |

## GROUP-EV: strong groups as trades (2026-12-18)

**Question (owner):** expand the group bullets with R per trade, win rate, avg win / loss, years,
splits; and run the rank-climber test properly. Script `scripts/analyze_group_ev.py`
(rerun: see **Rerun** at the end of this section). Trades = the THEME-RADAR-STAGES table:
3.38M liquid setups, 2017–2026, low-of-day / 1-ATR stop, exits on a close below the 21EMA or
the 50SMA, after slippage. Group measures from `scripts/radar_measures.py`.

**Base:** −0.042R (21EMA exit), win 25.4%, avg win 2.69, avg loss −0.97, 10R+ 1.35%.

**1. Group strength alone, 21EMA exit, is flat.** Stronger groups raise the tail (10R+ 1.0% →
1.6% from the weakest to the strongest fifth by g_ext21) and the avg winner (1.94 → 3.41) but
also the stop-outs (win 29.8% → 22.5%). With the 50SMA exit the gradient shows: g_ext21 by
fifth −0.050 … +0.020 (10R+ 1.2% → 2.4%). Strong-group winners need room.

**2. The cell that works** (setup-ledger rows 80–85): top 10 groups by g_ext21, up tape (SPY >
50SMA and its 21EMA rising), U&R entries, 50SMA exit: n 55,913, **+0.174R**, win 17.1%, avg win
6.72, avg loss −1.18, 10R+ 3.1%, halves +0.017 / +0.284, 7/10 years, worst year −0.84,
longest losing streak 242, median trade −1.03R, 72% stopped, 85% of the gain from 5R+ trades.
Same entries in any group: +0.032. Top 20: +0.124. Check with stops ≥ 0.1 ATR: +0.183, 6/10
years (the first write-up used a 0.25-ATR floor; the owner corrected it, see working agreement
rule 7). Tail-shaped and 2022–26 heavy.

**2b. By stop width** (same cell, 50SMA exit; `summary.md` §13):

| Stop (ATR) | n | R/trade | Win % | Avg win | Avg loss | 10R+ | Years + | Share of total R |
|---|---|---|---|---|---|---|---|---|
| 0–0.05 | 286 | −1.22 | 6.3% | 38.3 | −3.88 | 4.9% | 3/10 | −4% |
| 0.05–0.1 | 848 | +0.12 | 6.2% | 37.0 | −2.33 | 3.1% | 4/10 | 1% |
| 0.1–0.25 | 6,204 | +0.22 | 10.1% | 15.9 | −1.54 | 3.3% | 4/10 | 14% |
| 0.25–0.5 | 16,390 | +0.08 | 13.6% | 8.2 | −1.21 | 3.3% | 6/10 | 13% |
| 0.5–1 | 22,748 | +0.25 | 19.3% | 5.7 | −1.06 | 3.2% | 7/10 | 58% |
| 1+ | 9,437 | +0.18 | 24.1% | 3.7 | −0.92 | 2.3% | 5/10 | 17% |

Every bin from 0.05 ATR up is positive; most of the R comes from 0.5–1 ATR stops. The real cost
of a near-zero stop is the loss side: under 0.05 ATR the average loss is −3.9R (the next open
gaps through). The examples now show the move captured in ATR next to R: SNDK 2025-09-25
+770R on a 0.12-ATR stop = +108 ATR, still ~+100R on a 1-ATR stop.

**3. Weak tape inverts it.** SPY < 50SMA: all trades −0.011; top 10 groups by p21 −0.086, by
rank climb −0.114. In a weak tape the strongest groups were worse than average.

**4. Rank climbers add nothing.** Grid of 20-session return fifth × 10-session rank-change fifth:
no gradient along rank change in any return row (e.g. return Q5: −0.064 / −0.045 / −0.026 /
−0.039 across climb Q2–Q5). Up-tape climbers −0.050 vs −0.053 for all up-tape trades.

**5. p21 top 5 is the worst slice** (participation already high = late).

**6. Winners vs losers** (r ≥ 10R vs stopped): stock features separate them more than any
group measure (stop distance in ATR, efficiency `er20`, distance above the 21EMA). Group
measures differ by a few percentile points only.

**7. Concentration:** Q5−Q1 by month is driven by a few big months (p21's best 5 months = 28%
of the positive difference).

**Examples (top-10 g_ext21 · up · U&R · 50SMA exit; R / stop / move in ATR):** SNDK
2025-09-25 +770R / 0.12 / +108, ENS 2025-07-21 +279R / 0.11 / +35, FORM 2025-10-28 +167R /
0.29 / +51, CIEN 2025-08-25 +152R / 0.44 / +70, ZM 2020-01-28 +151R / 0.46 / +73. Biggest moves
in ATR: LITE 2025-09-02 +91 ATR (stop 1.23, +72R), AXTI 2025-12-03 +87 ATR (0.73, +115R), WDC
2025-06-23 +76 ATR (1.03, +72R). (The first write-up listed only stops ≥ 0.25 ATR.)

**Where it shows:** Lab tab section `groups_ev`. Follow-up: test it as a Picks source (SPRINT
GROUP-EV-PICKS).

**Rerun (REPLICATION, working agreement rule 13).**
1. `python3 scripts/analyze_radar_stages.py --bars-cache exports/bars_10y --range 10y --trades-out exports/bars_10y_trades.pkl`
   (~10 min; fetches 10 years of Yahoo daily bars for ~2,300 industry members on a cache miss).
2. `python3 scripts/analyze_group_ev.py` → `exports/group_ev/{results.json,summary.md}` (~90 s).
3. `python3 scripts/analyze_group_ev.py --min-stop-atr 0.1 --out exports/group_ev_stop01` (check run).
Check figure: §11 `top10_up_uar` sma50 n 55,913, +0.174R (2026-12-18). Expect small drift: Yahoo
revises bars and members change weekly. Survivorship: today's members for every past date.

**Who ran what.** The first version of `analyze_group_ev.py` (sections 1–9) was written and run
by a subagent (general-purpose, model sonnet, effort not set; prompt: "score the stages trade
table by radar_measures group measures in R, full EV notes, rank-change grid, tapes, winners vs
losers, examples"). The main loop (Opus) reran it end to end and added §10–13 (combos, stop check, stop-width bins, gain in ATR). The PR reviews
were subagents too (#595 sonnet, #596 the main model); neither reran the numbers.

**Gaps (rule 11 not fully met).** The stages pickle stores R per exit but not the exit reason,
hold time or entry price, so this section cannot give the stop / MA-close mix, hold times or
stop as % of price. There is no random-group control row either (the any-group row is the
baseline). Tracked as SPRINT GROUP-EV-SHAPE.
