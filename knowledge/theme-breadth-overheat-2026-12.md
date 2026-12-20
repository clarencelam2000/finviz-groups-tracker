# Theme breadth "overheat" study (2026-12-10)

**Question (owner, 2026-12-10):** a public post (The Setup Factory / TSF Analytics) claimed that
when too many stocks in a theme are above both their 10 SMA and 21 EMA, the theme tops and then
bases for a couple of weeks before making new highs. Shown for cybersecurity (HACK) with 7 dated
tops. Can we rebuild the method, and does it hold for us, for any theme?

## Their method (reconstructed)

- Theme = a fixed basket of ~40 stocks ("40 constituents").
- Two daily lines: % of constituents closing above their 10-day SMA, and % above their 21-day EMA.
- "Overheated" = both lines in the top band (their circles sit at roughly 85–95%).
- Tops marked on the theme ETF (HACK) by vertical lines.

## Rebuild

- Basket: First Trust CIBR's current holdings (US listings, 41 names), scraped from
  `ftportfolios.com/Retail/Etf/EtfHoldings.aspx?Ticker=CIBR` (plain HTTP works from cloud).
- Bars: Yahoo daily chart API, 2 years, adjusted close.
- `b10` = % of names with close > SMA(10); `b21` = % with close > EMA(21, `adjust=False`).
- Match on 2026-12-09: ours **83% / 80%**, theirs **83% / 85%**. Every date they circled is in a
  ≥ 80% zone in ours. Different 40 names explain the gap; the method is reproduced.

## Test

Nine First Trust theme ETFs, each with its own holdings as the basket: CIBR (cyber), SKYY
(cloud), FDN (internet), QCLN (clean energy), GRID, FTXL (semis), NXTG (5G), AIRR (industrial),
CARZ (autos/EV). ~2 years each, 4,149 theme-days.

- Event = first day both lines ≥ T, with no overheated day in the prior 10 sessions.
- Forward: ETF log return 5/10/20 sessions, excess vs SPY; sessions until the ETF closes above its
  20-day closing high as of the event day (cap 60).
- Baselines: all theme-days, and a single-variable rule (ETF's own trailing 10-day return in its
  top decile).

| T = 85% | n | excess 5d | excess 10d | excess 20d | 20d > 0 | median sessions to new high |
|---|---|---|---|---|---|---|
| Overheat events | 55 | −0.53pp | +0.15pp | +1.41pp | 71% | 2 |
| All theme-days | 4,149 | +0.11pp | +0.19pp | +0.45pp | 59% | 9 |
| ETF top-decile 10d run | 423 | +0.22pp | +0.94pp | +2.17pp | 73% | 2 |

T = 80% and 90% give the same picture.

**By tape (SPY vs its 50 SMA):** SPY above (44 events): 5d −0.10, 10d +0.59, 20d +1.79pp.
SPY below (11 events): 5d −2.26, 10d −1.64, 20d −0.11pp. 11 events, don't size on it.

**Cybersecurity alone** (9 events): 10d −0.69pp, 20d −1.66pp; the two big losers were
2026-10-09 and 2026-10-26 (−19% and −13% over 20 sessions). Semis was the opposite (+3.5pp 20d).

## Findings

1. The breadth measure is easy to rebuild and matches theirs.
2. Across nine themes, overheated breadth did **not** mark tops over 10–20 sessions. It marked
   strength that kept going: better than an average day at 20 sessions, and a new 20-day high in
   a median of 2 sessions. It lost to simply "the ETF ran hard for 10 days".
3. What is real: a small 5-session pause (−0.5pp vs SPY), much bigger when SPY is below its
   50 SMA. Cybersecurity's own 2026 history does fit their story, which is why it looks so clean
   on their chart.
4. Their vertical lines sit at the price top inside each hot zone, which can only be picked in
   hindsight. The first hot day often came before more upside (e.g. cyber 2026-05-21: +8% in 5
   sessions).

## Limits

- Baskets are today's holdings (survivorship in the breadth line; forward returns use the ETF
  itself, so those are unaffected).
- ~2 years, mostly a rising tape.
- Not tried: Finviz industries as baskets (we have no per-industry ticker lists; the Finviz screener
  is Cloudflare-blocked from cloud but works from GitHub Actions).

Build follow-up: SPRINT `THEME-BREADTH`.

## Re-measure after owner pushback (same day)

The owner said the 2026 cyber chart clearly fits the claim, and that the first pass was measuring
the wrong thing. They were right, for three reasons:

1. **Wrong trigger timing.** The first pass measured from the *first* hot day. That day is
   usually early in the run (cyber 2026-05-21: +15% more max gain before the top). The claim
   is about what happens *after* the hot zone ends.
2. **Wrong yardstick.** Average 20-day return vs SPY hides the path. A base is a path
   (drawdown, time to a new high), and the average was moved mostly by two big October events.
3. **Inconsistent call-outs.** 2025-07-03 was also a correct top (−5.8% over 20 sessions; 49
   sessions to a new high) and wasn't highlighted.

**New measures** (on the theme ETF, intraday highs/lows): max gain and max loss over 10/20
sessions, sessions until a close above the high of the hot zone, % of events with a ≥5% drop
before that new high.

**Triggers:** `first_hot`; `every_hot`; `rollover` = first day the 10 SMA line falls below 75%
within 5 sessions of a hot day (known in real time); `price_rollover` = ETF closes below its
own 10 SMA within 5 sessions of a 20-day closing high (price-only control); TSF's own dates
(hindsight, not tradable); all days.

| Cyber 2026 | n | max gain 10d | max loss 10d | sessions to new high | ≥5% drop first |
|---|---|---|---|---|---|
| Breadth rollover | 6 | +1.5% | −7.2% | 24 | 67% |
| Price-only rollover | 5 | +3.3% | −5.5% | 24 | 80% |
| TSF dates (hindsight) | 7 | +0.6% | −10.8% | 26 | 71% |
| All days | 216 | +4.7% | −3.7% | 14.5 | 44% |

| All 9 themes, 2 years | n | max gain 10d | max loss 10d | sessions to new high | ≥5% drop first |
|---|---|---|---|---|---|
| Breadth rollover | 79 | +4.4% | −2.2% | 5 | 22% |
| Price-only rollover | 134 | +3.5% | −2.3% | 10 | 40% |
| All days | 4,149 | +3.4% | −3.0% | 9 | 41% |

**Revised findings.** In cyber 2026 the pattern is real: after breadth rolls over, a multi-week
base with a sizeable shakeout was the norm. The ETF's own chart (losing its 10 SMA right after a
high) gave the same read, usually 1–3 days later. Cyber 2025 and the other 8 themes do not show
it: after a breadth rollover they made new highs faster than on an average day.

**Not yet measured:** constituent-level max gain/loss (the names actually traded); R outcomes of
breakouts taken in hot vs cool themes (R-expectancy harness); length/peak of the hot zone as a
predictor of base length; price-new-high-on-lower-breadth divergence.

## Per theme, plus zone length, divergence and lead time (owner ask, same day)

Owner: don't pool the 9 themes. Each theme vs its own average day. Rollover = 10 SMA line falls
below 75% within 5 sessions of a hot day (both ≥ 85%); zone high = highest close since the zone
started. "Days" = sessions to a close above the zone high; "drop" = % of events with a ≥5% low
before that.

| Theme | 2y rollover n | 2y days / drop | 2y all-days days / drop | 2026 n | 2026 days / drop | 2026 all-days |
|---|---|---|---|---|---|---|
| Cybersecurity | 9 | 23 / 44% | 16 / 46% | 6 | **24 / 67%** | 14 / 44% |
| Cloud | 8 | 10.5 / 25% | 14 / 46% | 5 | 13 / 40% | 16 / 53% |
| Internet | 2 | 3.5 / 0% | 13 / 46% | 1 | 6 / 0% | 13 / 44% |
| Clean energy | 7 | 4 / 43% | 13.5 / 53% | 1 | 60 / 100% | 30.5 / 68% |
| Grid | 8 | 2.5 / 13% | 7.5 / 37% | 3 | 2 / 0% | 8.5 / 53% |
| Semis | 18 | 2 / 17% | 6 / 41% | 10 | 2 / 20% | 5.5 / 50% |
| 5G/networks | 5 | 3 / 0% | 5 / 30% | 1 | 2 / 0% | 5 / 39% |
| Industrial | 10 | 2.5 / 10% | 7.5 / 40% | 3 | 1 / 0% | 15.5 / 57% |
| Autos/EV | 6 | 6.5 / 17% | 7 / 39% | 2 | 32 / 50% | 8.5 / 51% |

Only cybersecurity shows the base (2026 clearly, 2y mildly). Elsewhere a rollover was followed by
a faster new high and fewer 5% drops than the theme's average day. Counts per theme are small
(1–18); don't size on single-theme numbers.

**Zone length / peak (idea 10):** no relationship with base length (Spearman ≈ 0 for hot days,
span and peak vs sessions to new high). Zones of 2+ hot days were if anything milder (3 sessions,
17% drop) than 1-day zones (6, 26%).

**Divergence (idea 11):** ETF new 20-day closing high while the 21 EMA line is ≥15 pts below its
prior-20-session peak (which was ≥ 80%). 44 events over 9 themes; new high again in 1–2.5
sessions median, max 10d loss −0.6% to −1.7% in most themes. Not a warning sign in this data.

**Lead time (idea 12):** sessions from breadth rollover to the ETF's first close below its 10 SMA.
Median 1 (cyber, 5G) to 5 (semis, grid); price almost never broke first (0–12.5%). Breadth
rolls over first, which is also why the price-only rollover reads worse than breadth in most
themes: it fires later, after more of the drop.

## Bullish uses of breadth (owner ask, same day)

Same 9 themes, 2 years, ETF path from the signal day's close.

- **Thrust** = % above 21 EMA goes from ≤30% to ≥70% within 10 sessions (15-session cooldown).
  50 events: next 20 sessions median **+5.4%** (theme average day +1.8%), up 76% of the time,
  10-day max gain +5.3% / max loss −1.8% (average day +3.4% / −3.0%). The thrust's median 20-day
  return beat that theme's own average day in **9 of 9 themes** (narrowly in semis and grid);
  3–8 events per theme.
- **Washout reclaim** (≤20% then back above 50% within 20 sessions): mixed by theme, no edge.
- **Breadth level:** days with 80–100% above the 21 EMA were followed by +2.2pp over 20
  sessions vs the theme's own average (8 of 9 themes positive; cyber ≈ flat). 20–60% was worst.
- **Rotation across themes** (each day hold the top 1 or 3 by breadth, excess vs the 9-theme
  mean, log returns, one number per date, 451 dates): top-1 by breadth level +1.14pp over 20
  sessions, 56% of days; about the same as top-1 by 10-day ETF return (+1.17pp). Both only work
  with SPY above its 50 SMA. Ranking by breadth *change* earned nothing.

Takeaway: the thrust is the one bullish signal that held in every theme. For picking which group
to fish in, breadth level is about as good as plain price momentum, not better.

## Re-test on current themes and on our own industries (owner ask, same day)

Owner: the 9 First Trust themes were picked for download convenience (5G, autos/EV are stale).
Re-ran on 21 hand-built pure-play baskets for current themes (AI chips, semicap, optical, data
center buildout, BTC miners/AI hosting, nuclear, AI power, space, defense, cyber, AI software, gold,
silver, critical minerals, brokers/crypto, homebuilders, betting/casinos, oil services, China
internet; quantum and memory dropped, < 8 names with history) and on 55 Finviz industries.
Industry members come from `fasiha/finviz-git-scraper` `map-sec_all.json` (5,550 tickers with
Finviz industry + market cap; members ≥ $1B, top 40 by cap, industries with ≥ 15 such names).
The map is stale: 77 of its tickers are delisted on Yahoo, so a production build needs a fresh
membership source. Price = equal-weight index of the basket (closes); each basket vs its own
average day.

**Thrust (≤30% → ≥70% above 21 EMA within 10 sessions):**
- Current themes: 194 thrusts, median 20-session return +1.5% vs +1.5% on an average day;
  beat own average in 11 of 19. No edge. Biggest positives: BTC miners/AI hosting, silver,
  betting; biggest negatives: data center buildout, AI chips, defense.
- Industries: 471 thrusts, +1.2% vs +0.6%; beat own average in 29 of 54. Small edge at best.
- Original 9 themes with the same equal-weight method: still +6.0% vs +1.8%. So the change is
  the baskets, not the method.
- By basket size (all 83 baskets): 36+ names median edge +1.9pp (69% positive); 8–35 names
  ≈ 0. Most 36+ baskets are the First Trust 9, so size and theme can't be separated here.
  Narrow baskets thrust ~10 times in 2 years; one name moves breadth 5–12 points.
- By tape: thrusts did better with SPY below its 50 SMA (themes +3.0% vs +0.8%; industries
  +1.2% vs 0.0%) than above it (themes +1.1% vs +1.6%).

**Rotation (hold top 1/3/5 baskets each day, excess vs the cross-section, ~440 dates):**
- Breadth level and 10-day return are about equal overall (themes top-5 20d: +0.65 vs +0.75pp;
  industries top-1: −0.05 vs +1.11pp, top-5: +0.51 vs +0.45pp).
- With SPY below its 50 SMA, ranking by 10-day return lost (themes top-1 −1.2 to −1.9pp;
  industries top-1 −2.0 to −3.2pp) while ranking by breadth level stayed near zero.
- Ranking by breadth change: no edge anywhere.

**Revised takeaway:** on themes the owner trades, breadth is not a buy signal by itself. What it
adds is a participation fact that holds up better than short-term price ranking in weak tapes.
Baskets need roughly 35+ names for the reading to be stable.

## Why the first thrust result looked good: two Aprils, not basket size (same day)

The basket-size explanation given earlier was wrong. Tests:

| Test | Thrusts | Median 20-session return after thrust | Average day |
|---|---|---|---|
| Original 9 themes, full baskets | 50 | +6.0% | +1.8% |
| Same, excluding April 2025 and April 2026 | 34 | +1.9% | +1.8% |
| Same 9 themes, random 12-name subsets (10 draws) | ~60 | +4.1% (range 1.6–5.1) | +1.5% |
| Current themes merged into 6 broad baskets (25–73 names) | 44 | +1.7% | +1.8% |
| Current narrow themes, excluding the two Aprils | 159 | −0.3% | +1.5% |
| Current narrow themes, April thrusts only | 35 | +8.9% | — |

16 of the 50 original thrusts fell in April 2025 (post-tariff rebound) and April 2026. Shrinking
the baskets kept most of the edge; removing the Aprils removed all of it. The thrust is really
the whole market rebounding from a washout, seen inside each theme. Outside those episodes a
theme thrust carried no edge. (Consistent with the earlier finding that thrusts did better with
SPY below its 50 SMA.)

## Finviz screener themes (looked at 2026-12-10)

Finviz's screener has a Theme filter (41 themes) and a Sub-theme filter (269), e.g.
"AI - Power & Energy Solutions", "Semis - Memory & Storage", "Defense - Drones & Anti-Drone
Systems". URL: `finviz.com/screener/stocks?v=111&f=theme_<value>` or `f=subtheme_<value>`
(values in the page's filter JSON, e.g. `theme_cybersecurity`, `subtheme_cybersecuritycloud`).
Theme sizes: 20 (Cybersecurity, Social Media) to 88 (Artificial Intelligence). Lists are curated
and include mega-caps (Cybersecurity = AMZN AVGO CHKP CRWD CSCO ESTC FFIV FTNT GOOGL IBM MSFT
NET OKTA PANW QLYS RPD S SAIL TENB ZS).

**Note:** this new `screener/stocks` path returned HTTP 200 with data from the Claude Code cloud
container on 2026-12-10 (the old `screener.ashx` 301-redirects to it). CLAUDE.md records Finviz as
Cloudflare-blocked from cloud; that was for the groups page and may have changed. Not re-tested
for `groups`.

## Broad thrust episodes and the early thrusters (owner ask, same day)

Owner's point, accepted: the April thrusts were still real buy signals; a market-wide signal is
a signal. The question becomes whether a broad move can be recognised in real time and which
groups to fish in when it happens.

- **Broad episode** = ≥ 25% of the 55 industries thrusted within the last 5 sessions (first such
  day, 30-day gap between episodes). 8 episodes: 2025-04-24, 08-14, 10-23, 11-25, 2026-01-06,
  04-08, 06-15, 10-15. SPY 20 sessions later: +6.4, +1.9, −2.9, +2.5, −0.8, +8.2, +0.3, −1.9%.
  The two big ones (the Aprils) followed crashes; as a market signal alone it is 2 strong cases.
- Thrusts during a broad episode: industries median 20-session +2.3% (66% up, 10d max loss
  −1.1%) vs +0.6% on an average day. Themes did not show this (+0.7%).
- **Early thrusters (real-time version):** baskets that had already thrusted by the day the
  episode is confirmed, measured from that day, excess vs all baskets:
  - Themes: **+1.3pp over 20 sessions, positive in 7 of 8 episodes**; +1.5pp over 40 (5/7).
    The rest: −0.6pp (1/8).
  - Industries: +0.7pp over 20 (6/8); +1.1pp over 40 (4/7). The rest: −0.5pp (2/8).
- Hindsight version (first third of all thrusters in ±21 days, each measured from its own
  thrust date): themes +4.9pp / 20 (6/8), +8.3pp / 40 (7/8); industries +1.5 / +2.6pp; late
  thrusters lagged (1/8). Not tradable as-is (you only know the order afterwards); the real-time
  numbers above are the ones to use.

8 episodes; don't size on it. It matches the owner's hunch: in a broad move, the groups that
thrust first lead.

## Finviz themes and sub-themes: early-thruster test (2026-12-10, autonomous run)

All 41 Finviz themes and 268 sub-themes pulled (953 unique tickers; every list matched Finviz's
count). Code + snapshot: `knowledge/theme-breadth/`. Episodes: the 10 broad episodes from the 55
industries (now including 2025-01-27 and the live one, 2026-12-01). Early = thrusted within 21
days up to the confirmation day; returns from that day, excess vs all baskets in the set.

| Basket set | Baskets | Avg pairwise corr | Early, 20 sessions | Early, 40 sessions |
|---|---|---|---|---|
| Finviz themes as-is | 40 | 0.62 | −0.7pp (4/9) | −0.4pp (5/8) |
| Finviz themes, names in ≥ 4 themes removed | 39 | 0.56 | **+1.4pp (9/9)** | +1.3pp (6/8) |
| …cutoff 3 / 2 | 33 / 26 | | +1.0 (7/9) / +2.5 (8/9) | +1.4 (6/8) / +4.0 (7/8) |
| …cutoff 5 / 6 / 8 | 40 | | −0.2 (5/9) / −0.2 (5/9) / +0.1 (7/9) | ≈ 0 |
| Finviz sub-themes (≥ 8 names) as-is | 180 | 0.43 | +0.7 (6/9) | +0.7 (4/8) |
| Sub-themes, names in ≥ 4 sub-themes removed | 49 | 0.30 | +1.0 (7/9) | +1.8 (7/8) |
| Hand themes (earlier) | 19 | 0.41 | +1.3 (7/8) | +1.5 (5/7) |
| Industries (earlier) | 55 | 0.43 | +0.7 (6/8) | +1.1 (4/7) |

Why Finviz themes fail as-is: they share mega-caps (AMZN in 21 of 41, GOOGL 20, MSFT 18, NVDA
17; 172 of 953 names sit in 3+ themes), so the theme indices are near-copies and "early vs rest"
compares like with like. The cutoff was chosen after seeing the failure; the sweep shows the
edge whenever baskets are distinct (cutoff 2–4) and gone once they overlap (5+), with a sharp
step between 4 and 5. Medium confidence.

Plain thrust (vs the basket's own average day) stays a coin flip on Finviz themes (21/40) and
sub-themes (101/180).

**Consolidated finding:** across every set of distinct baskets (hand themes, industries,
de-duplicated Finviz themes and sub-themes), the groups that thrust by the day a broad episode
is confirmed beat the rest over the next 20 sessions in 6–9 of 9 episodes (+0.7 to +2.5pp).
**Build implication:** baskets must not share names; Finviz themes need de-duplication;
sub-themes are small (most 5–14 names).

**Live (episode confirmed 2026-12-01; "now" = % above 21 EMA at the 12-09 close):**
- Industries, 18 of 55 early: Aerospace & Defense (91%), Rental & Leasing (100%), Real Estate
  Services (83%), Communication Equipment (76%), Oil & Gas Midstream (76%), Drug Manufacturers
  (73%), Specialty Industrial Machinery (72%), Biotechnology (70%), Engineering & Construction
  (70%), IT Services (67%), Building Products (62%), Residential Construction (40%), Electronic
  Components (29%), Packaging (29%), REIT-Residential (25%), Specialty Retail (20%),
  Semiconductors (18%), Insurance-Life (7%).
- Finviz themes (de-duplicated), 9 of 39: Defense & Aerospace (73%), Digital Entertainment (68%),
  Environmental Sustainability (61%), Hardware (61%), Aging Population (57%), Real Estate (53%),
  Transportation (46%), IoT (45%), Semiconductors (35%).
- Hand themes, 3 of 21: Cybersecurity (95%), Data center buildout (39%), Homebuilders (25%).
Several early thrusters have already given most of it back (Semis, Specialty Retail). Not tested
yet: whether early thrusters that *hold* their breadth do better than ones that fade.

### Early thrusters that hold vs fade

Real-time split: LAG sessions after the confirmation day, early thrusters with % above 21 EMA
≥ HOLD vs below; forward 20 sessions from that day, excess vs all baskets in the set. Swept LAG
3/5/10 × HOLD 50/60/70 on four distinct basket sets (episodes 2025-01 → 2026-10, 9 of them).

- **Held:** positive in all 36 combinations (+0.4 to +5.2pp), usually 6–9 of 9 episodes.
  E.g. LAG 5 / HOLD 60: industries +1.0 (6/9), Finviz themes de-dup +2.3 (7/8), sub-themes
  de-dup +3.5 (9/9), hand themes +1.8 (5/9).
- **Faded:** mixed. Clearly negative in industries and sub-themes at LAG 5–10 (−1.2 to −3.7pp),
  but positive in Finviz themes and hand themes in most cells. LAG 3 is too early to tell.

Read: early thrusters that still hold their breadth a week later keep leading. A fade is not a
reliable negative on its own.

---

## Build (2026-12-10): what shipped

- `scripts/theme_breadth.py` + `theme_breadth.yml` (after Daily Picks), `data/themes/`
  (`breadth.csv`, `breadth_recent.json`, `industry_members.json`). PWA: Strength tab → Participation.
- Fresh members from the Finviz screener: 144 industries, 2,083 slots; 95 reach 8+ names, 46 reach
  15+ (the episode set). Finviz started returning HTTP 429 after ~200 quick requests; the script
  backs off 30/90 s and keeps going.
- On the fresh members the broad-thrust dates (n ≥ 15) are 2025-04-24, 2025-10-24, 2025-11-26,
  2026-01-06, 2026-04-08, 2026-06-15, 2026-08-04, 2026-12-01. The 12/1 one counts 18 of 46
  (13 of 46 on the stale fasiha lists). Backfill uses today's members for past dates (survivorship).

## Theme baskets revisited (THEME-HOME, 2026-12-18)

**Why:** the owner saw 6 stocks in Cybersecurity. Finviz's own theme lists 20. The old rule
(drop any stock in 4+ themes from all of them) removed 14, the pure plays included: CRWD (5
themes), PANW, FTNT, OKTA (6), ZS, S, ESTC (4), NET (8). Other themes it gutted: Virtual &
Augmented Reality 23 → 8, IoT 44 → 11, AI 88 → 36.

**Test:** 49 broad-thrust episodes 2017–2026 (industries, 10 years of bars from the radar cache;
the original test had 9). For each basket rule: the early-thrust edge (themes thrusting in the
21 days up to the broad date vs the rest, return over the next 20 / 40 sessions) and the
average pairwise correlation of theme daily returns over 2 years.

| Rule | Early edge h20 (pos.) | Early edge h40 (pos.) | Avg pair corr | Pairs > 0.9 |
|---|---|---|---|---|
| raw (no de-dup) | +0.70pp (32/48) | **+1.49pp** (30/48) | 0.630 | 32 |
| old drop rule (4+ themes out) | +0.67pp (29/48) | +0.56pp (28/48) | 0.547 | 3 |
| home 3 (4+ themes → top 3) | +1.00pp (29/48) | +1.29pp (30/48) | 0.591 | 10 |
| home 2 (every stock → top 2) | +0.89pp (28/48) | +1.13pp (32/48) | 0.575 | 3 |
| **hybrid (≤3 all, 4+ → top 2)** | **+0.82pp** (29/48) | **+1.22pp** (30/48) | **0.580** | **4** |

Medians, h20 / h40: raw +0.88 / +1.24, drop +0.81 / +0.43, home3 +0.68 / +1.15, home2 +0.49 /
+1.07, hybrid +0.63 / +1.17. **Raw has the best 40-session edge** (+1.49pp); its cost is 32
theme pairs moving above 0.9 correlation, i.e. many themes become the same mega-cap basket. The
first write-up showed h40 only for the hybrid; the full table above is from the committed rerun.

Home themes = the themes holding most of the stock's Finviz sub-themes (each sub-theme maps
to the theme holding most of its tickers; ties → the smaller theme). Static sub-theme lists:
`data/themes/theme_subthemes.json` (from `knowledge/theme-breadth/finviz_themes_2026-12-10.json`).

**Read:** the old rule's reason (keep mega-caps from making every theme the same) holds, but
dropping the names outright bought little: its early edge was the lowest of the five. The hybrid
keeps nearly all of the de-correlation (4 pairs above 0.9 vs 3) and every theme keeps its pure
plays. Cybersecurity 6 → 16, AI 36 → 45; the smallest theme now has 14 names, so every theme
gets the % above 21EMA panel. **Not covered:** a stock missing from the sub-theme snapshot has
no vote and falls back to the drop rule (refresh: SPRINT THEME-HOME-REFRESH). Since 2026-12-20 the daily theme run refreshes the sub-theme lists a slice at a time (`refresh_subthemes`, THEME-HOME-REFRESH), so the snapshot no longer goes stale.

**Rerun (REPLICATION, working agreement rule 13):** `scripts/analyze_theme_baskets.py`
(committed 2026-12-18; the first run used scratchpad scripts with the same logic). Inputs: the
member files in `data/themes/`, `data/themes/theme_subthemes.json`, and the 10-year bar cache
`exports/bars_10y` (built by step 1 of the `analyze_group_ev.py` rerun; ~10 min).
`python3 scripts/analyze_theme_baskets.py sizes` (basket sizes per rule; check: Cybersecurity
6 / 17 / 16 / 16 for drop / home3 / home2 / hybrid), `... corr` (check: raw 0.630, 32 pairs),
`... early` (several minutes; check: 49 episodes, raw h20 +0.70pp). Episodes and early thrusters come
from `knowledge/theme-breadth/tb_core.py`. Survivorship: today's members for every past date.

**Shipped:** `theme_breadth.theme_baskets()` (radar uses it too), theme breadth history rebuilt
from 2025-03-17 with the new baskets, breadth files carry `m` (counted tickers), Lookup stars
the themes a stock counts in.

### The 12/17 Participation drop (BREADTH-NULL-LAST, same day)

Run 50210481334 rewrote 12/17 with Yahoo spark's final close null for most names: 1,326 of
1,850 stocks priced. Participation filters on last-day n, so at Min stocks 35 most industries
vanished and the broad thrust read "none in 40 sessions". Fixes: fill the null last close from
`fulldayPrice`; a rewrite with n < 90% of the stored n keeps the stored row
(`BREADTH_KEEP_N_SHARE`); the PWA sizes a group by its largest n over 5 sessions and shows an
amber note when coverage drops; 12/17 repaired (1,851 counted).
