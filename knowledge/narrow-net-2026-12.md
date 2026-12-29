# Narrow the net: fewer, better trades (NARROW-NET, 2026-12-29)

**Owner's ask (his words, 2026-12-29):** *"We've currently been more a "take everything, wide net" style - next phase let's see if we can
narrow the net - as in not take so many trades … the other is to cut down on losses, perhaps earlier, or smaller losses, or even stay out of
and don't take losing trades / lower EV trades. Maybe we go at a study by study level, revisiting previous studies and setups, just adjusting
or removing all trades that don't fit a certain criteria from the current trades list - such as don't count any trade that we took that was
not above a rising 9 that was above a rising 21 EMA? … freeze everything else and just try cutting something one by one, and monotonically or
band-testing?"* Also: stack ranking a day's triggers (*"on any given day with a 30 name Ready list, that might make a 12 stock Focus list, and
6 triggers. But which of the 6 do we take?"*), ATR extension bands from the 9, 21 and 50 (*"0-1,1-2,2-3,3-4 … 0-2,2-4"*), RSI at many lengths,
ATR move in X sessions, P *"up 30% in 7 sessions"* bought at the Dec 24 close, and *"Avoid or reduce risk when coming into earnings"*.

Everything below the quotes is ours: the lists, the feature definitions, every threshold and window not in his words.

## Headline

1. **Cutting works in the account more than per trade.** Three cuts on pullback buys (21EMA distance 0–2 ATR, 2+ ATR above the 50-day,
   5-session move under 2 ATR) keep 53% of the Lab Top RS undercuts. Per trade +0.46R → +0.69R. In a 10-slot account at 0.5% risk, same
   random fill order: 2018–21 5.3% → 26.4% a year (worst drop −42% → −35%), 2022–26 26.3% → 55.7% (−50% → −41%). Weak spot: outside 2020
   and 2025 the per-trade gap is gone (kept +0.11R vs dropped +0.07R).
2. **The 21EMA band is the cleanest single cut.** At a U&R close, 1–2 ATR above the 21EMA is the best band on both pullback lists (+0.68R,
   +0.81R); 2–3 ATR is flat (+0.01R, +0.04R) and under the 21EMA loses (−0.05R, +0.11R; same-day −0.34R, −0.27R). Keeping 0–2 ATR drops
   9–13% of trades that made −0.07R / +0.07R, keeps 99–103% of total R, and holds outside 2020/2025 (dropped −0.17R vs kept +0.01R).
3. **His stack rule (above a rising 9 over a rising 21) helps one pullback list, not the other.** Lab U&R +0.56R vs +0.25R, 8 of 9 years
   ahead, same-day +0.11 vs −0.22R. Top 30 undercuts +0.35R vs +0.32R (that list already requires a rising 21EMA). Breakouts: no change.
4. **"Overbought" works in the stock's own ATRs, not in percent or RSI.** Up 2–4 ATR in 5 sessions at a U&R close: −0.16R (356) and +0.13R
   (340) against +0.45R / +0.63R for names that fell over those 5 sessions, both halves on the Top 30 list. In percent, the hottest names win
   (up 20%+ in 5 sessions +1.91R / +2.42R, small and lumpy). RSI(14) 70+ trades did *better* on pullbacks (+0.81R, +0.92R; 2022–26 only).
   On breakouts RSI(14) 75+ at the prior close lost −0.55R (109, both halves), 70+ made −0.02R (1,067).
5. **Ranking a day's triggers works.** A score averaging six ranks within the day (RSI(21), nearness to 1.5 ATR over the 21EMA, ATRs over
   the 50-day, 9EMA-21EMA spread, 20-session move, dollar volume): the top 1 of a day with 3+ triggers made +0.70R / +0.88R / +0.34R
   (Top 30 undercuts / Lab U&R / breaks) against +0.32R / +0.46R / +0.15R for all; the bottom 1 lost on all three; both eras. Account (Lab U&R,
   10 slots): 2018–21 11.0% vs 4.9% random, 2022–26 48.3% vs 25.6%.
6. **Earnings: smaller losses, not better trades.** Entries 0–2 sessions before a report lose more when they lose (−1.49R vs −1.02R, −1.82R vs
   −1.22R average loss) but their mean is mixed (+0.09R, +1.04R). Half risk for 0–5 sessions before earnings leaves the account where it was
   (20.5% vs 21.0% a year, −61.9% vs −62.7%). "41+ sessions to the next report" lifts R per trade (+0.62R vs +0.17R on undercuts) but is a
   calendar effect: every stock reports in the same weeks, the same-day gap is about 0, and as a day-ranker it does worse than random.
7. **Breakouts: $100M+ a day is the cut.** Half the Top 30 prior-day-high breaks trade under $100M a day (20-session) and made +0.00R; the rest
   +0.28R, both halves (+0.49/+0.14R), total R 99% kept. Already known in another form ($1B+ breakouts, feature library). Above the 21EMA at
   the prior close is the second: drops 13% at −0.03R.

## What we had already done to narrow trades (inventory for "tell me what we've done!")

| Earlier work | What it cut or ranked | Result | Where it lives |
|---|---|---|---|
| Lab base rule | Top 30 by prior RS, inside 0–4 ATR of the 50-day, stop at most 1 ATR, $15M+/day, within 20% of the 52-week high | the frozen list here (9,343 trades, +0.46R) | `scripts/lab_trades.py`, `data/research/lab_trades.json` |
| Top RS 6 checks | RS 98+, $175M+/day, ADR 3+, stop size, 21EMA distance, not crowded; 5–6 of 6 | +1.44R vs −0.06R; account sized 0.5%/0.1% 20.8% vs 16.9% | `buried-findings-2026-12.md`, `entry-proofs-2026-12.md`, Picks pill |
| Stacked edges | #1 in industry + RS top 10 + moves with SPY | U&R +3.10R, breaks +1.19R | `stacked-edges-study-2026-12.md`, Today map |
| Moves on its own (corr under 0.2) | cut | breaks −0.27R vs +0.23R | `spy-linked-study-2026-12.md`, Picks chip |
| Prior-low U&R with a falling 9EMA | cut | −0.12R vs +0.31R | `entries-exits-study-2026-12.md`, "9EMA ↓" chip (no result) |
| 21EMA undercut 2+ ATR off the 20-day high | keep | +0.59R vs +0.23R | same, sprint UAR-DEPTH |
| Prior close above the close 5 sessions before (leader breaks) | keep | +1.12R vs +0.47R | `timesfm-dated-2026-12.md`, sprint LEADER-ENTRY-50 |
| Stop up to 0.5 ATR on breaks | keep | +1.44R hourly vs −0.13 to +0.45R | `leader-greens-2026-12.md`, sprint UAR-5MIN-RECHECK |
| Rested leg (90%+ in 40 sessions, 3+ quiet) and RS bands 1–10 / 11–20 | keep | +3.27R; ranks 1–10 +2.0R vs 11–20 +0.3R | `stockbee-momentum-rank-2026-12.md`, `rested-leg-entries-2026-12.md` |
| Rested-leg cool-offs, skip after 2–4 up closes | cut | no cool-off beats every trigger; skipping after up days barely binds | `rested-leg-entries-2026-12.md` § 8 |
| Bonde triage (spikes, messy charts, event gaps) | cut | in the momentum-rank study's triage section | `stockbee-momentum-rank-2026-12.md` § Triage |
| QQQ overbought after a calm run / QQQ stretched above its 21EMA | market cut | breaks −0.57R vs +0.09R; reclaims −0.35R vs +0.82R | Billboard, Picks banner; sprint QQQ-STRETCH-21 |
| Few VARS days inside RS 90+ | cut | next break −0.22R vs +0.02R | Amber mark in Lookup and Leaders |
| Sales growth with share count up 10%+ | cut | +0.17R vs +0.50R | Lookup red flag |
| Low near a gap zone without testing it | cut | −0.01R vs +0.54R | sprint GAP-NEAR-CARD |
| RSI(3) 70+ on prior-day-high buys (38–89 dates) | cut | −0.37R, never rechecked on 10 years | `r-expectancy-2026-12.md`, sprint RSI3-RECHECK (this study is that recheck) |
| Earnings: day volume in the top fifth; EPS acceleration; a recent earnings gap at a 15% break | rank / cut | +0.10R, +0.06R; after an earnings gap −0.34R | `leader-next-2026-12.md`, sprint EARNINGS-REACTION-LINE |
| Feature library: 165 features on five lists | rank | `ret5` on 21EMA U&R −1.47R top vs bottom fifth; `ext_e21` +0.37R on breaks | `feature-library.md` |
| Sizing by recent batting average; dynamic 0.2–0.5% | size | MAR 0.41 vs 0.31 | `entry-proofs-2026-12.md`, sprint BATTING-AVG-LIVE |
| App screener MA-distance filters (PR 591) | filter | tool, not a tested result | app Picks filters |

What was missing: one place where each of his named cuts is run on the same frozen lists with everything else held, in bands, with the
removed trades' EV, plus day-level ranking. That is this study.

## Method

**Frozen lists** (nothing re-simulated; each trade keeps its own study's R; plain means, winners never capped, rule 7):

| List | Source | Trades | Base R | Entry | Features read at |
|---|---|---|---|---|---|
| Top 30 prior-day-high breaks | `knowledge/entries_exits/top30_trades.csv.gz` kind `pdh`, 2018–26 | 20,820 | +0.14R (app exits), 50-day exit +0.18R | bought during the day over the prior high | prior close (rule 21) |
| Top 30 undercuts | same file, kinds `uar`, `u21` | 11,915 | +0.34R, +0.39R | bought at the U&R close | entry close (close-filled, rule 21) |
| Lab Top RS U&R | `data/research/lab_trades.json` | 9,343 | +0.46R (50-day exit), 21EMA exit +0.23R | bought at the U&R close | entry close |

Bars: the 10-year Yahoo cache (`bars10y`, sha256 `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`, findings-index § Data).
Earnings dates: the Yahoo calendar the leader-next study fetched (`next/fund/quarters.parquet`, `scripts/leader_greens/next/fund/fetch_earnings.py`):
a report before the open counts on its own day, after the close on the next session. **Look-ahead note:** report dates are announced weeks
ahead, but a few move; we use the date as reported.

**Features** (`scripts/narrow_net/build_features.py`; ATR = 14-session mean true range): ATRs from the 9EMA, 21EMA, 50-day, 200-day;
9EMA-21EMA and 21EMA-50-day spreads; 9EMA / 21EMA rising (1 and 5 sessions); his stack rule (close > 9EMA > 21EMA, both above their value
1 session before; a 5-session version beside it); RSI 2, 3, 5, 7, 9, 14, 21; % move and ATR move over 3, 5, 7, 10, 20 sessions; % above the
7-session low; up closes in a row and of the last 10; off the 20-day high and the 52-week closing high; volume ratio; $ volume; ATR %;
the session's range in ATRs; where it closed in its range; sessions to the next earnings and since the last.

**Evals** for every cut: kept vs dropped vs the whole list, the dropped trades' own EV (are we cutting losers or winners?), n, R, median,
win %, avg win, avg loss, 10R+ share, min/max, sum R and share of the list's total R kept, 2018–21 / 2022–26, years where kept beat dropped,
the same-day gap (R minus the same day's other trades), the second exit's R, a worst run of R in date order, and a walk-forward search
(threshold picked on 2018–21 only, read on 2022–26). Ranking: days with 3+ triggers, top K by a feature vs all, the within-day rank
correlation (IC), and a 10-slot account. **Account rules (ours):** close-bought, exits after the frozen hold, 0.5% of equity at risk to the
stop, a position at most 20% of equity (so a gap through a tight stop costs what the capped position loses), compounding; random fill order
is the mean of 20–30 shuffles.

## Results

### One cut at a time (`knowledge/narrow_net/cuts.csv`, bands in `bands.csv`, every threshold in `sweeps.csv.gz`)

Kept R vs dropped R (base in brackets); h = 2018–21 / 2022–26 kept; same-day = dropped trades' gap to the same day's others.

| Cut (keep) | Breaks (+0.14) | Top 30 undercuts (+0.34) | Lab U&R (+0.46) |
|---|---|---|---|
| Owner: above a rising 9 over a rising 21 | 69% kept, +0.14 vs +0.15 | 64%, +0.35 vs +0.32 | 67%, **+0.56 vs +0.25**, 8/9 yrs, same-day −0.22 |
| 21EMA distance 0–2 ATR (his bands) | — | 87%, **+0.40 vs −0.07**, same-day −0.41 | 91%, +0.49 vs +0.07, same-day −0.57 |
| Above the 21EMA | 87%, +0.17 vs −0.03, same-day −0.16 | 90%, +0.39 vs −0.08 | 94%, +0.48 vs +0.09 |
| 9EMA distance under 1 ATR | 81%, +0.14 vs +0.15 | 97%, +0.35 vs −0.08 (h1 −0.47) | 96%, +0.47 vs +0.07 (h1 −0.47) |
| 50-day 2+ ATR | 58%, +0.13 vs +0.16 | 55%, **+0.53 vs +0.10** | 58%, **+0.63 vs +0.22** |
| 5-session move under 2 ATR | 88%, +0.15 vs +0.08 | 97%, +0.35 vs −0.16 (both halves) | 96%, +0.47 vs +0.14 |
| RSI(14) under 70 | 95%, +0.15 vs −0.02 | 98%, +0.33 vs +0.81 (h1 −0.41, h2 +1.72) | 98%, +0.45 vs +0.92 |
| RSI(2) under 90 | 80%, +0.15 vs +0.12 | 97%, +0.32 vs +0.83 | 97%, +0.44 vs +0.86 |
| Under 4 up closes in a row | 92%, +0.15 vs +0.07 | 98%, +0.34 vs +0.21 | 98%, +0.46 vs +0.19 |
| No entry 0–2 sessions before earnings | 96%, +0.15 vs +0.09 (avg loss −1.02) | 97%, +0.35 vs +0.09 (avg loss −1.49) | 97%, +0.44 vs +1.04 (avg loss −1.82) |
| 41+ sessions to the next report | 35%, +0.24 vs +0.09 | 37%, +0.62 vs +0.17 | 39%, +0.62 vs +0.36 (same-day −0.17 kept) |
| $100M+ a day | 51%, **+0.28 vs +0.00** | 49%, +0.60 vs +0.08 | 45%, +0.86 vs +0.13 |

Fixed bands, 21EMA distance at the U&R close: under −1 ATR −0.50 / −0.27R; −1–0 −0.05 / +0.11R; 0–1 +0.27 / +0.32R; **1–2 +0.68 / +0.81R**
(3,142 / 2,995, 5 and 7 years positive, both halves); 2–3 +0.01 / +0.04R (263 / 257). The same shape his intuition expects, just with the
top at 1–2 ATR rather than at the average.

His P example in numbers: up 30%+ in 7 sessions made −0.06R (90) on undercuts and −0.14R (91) on the Lab list against +0.34R / +0.46R, and
+0.20R (453) on breaks against +0.14R. Too few to stand alone; the ATR version (above) is the general form.

Walk-forward (`walk_forward.csv`, threshold picked on 2018–21, read on 2022–26): best out-of-sample lifts were a quiet last week on undercuts
(5-session move at most +1.4%: kept +0.54R vs dropped −0.04R, 62% kept), moving with SPY on breaks (corr 0.34+: +0.28R vs −0.20R),
RSI(9) 55+ and 2+ quiet sessions on the Lab list (+0.69R vs +0.16R; +0.69R vs +0.25R).

### Stacked, with each cut taken out once (`stack.csv`)

| List | Kept | R kept vs dropped | 2018–21 / 2022–26 | Top 3 out | Total R kept | Most of the work |
|---|---|---|---|---|---|---|
| Top 30 undercuts, 4 cuts | 4,666 (39%) | +0.61 vs +0.16 | +0.85 / +0.42 | +0.50 | 71% | 50-day 2+ ATR (without it +0.38R) |
| Lab U&R, 4 cuts | 3,838 (41%) | +0.77 vs +0.24 | +0.82 / +0.73 | +0.61 | 70% | 50-day 2+ ATR, then his stack rule (+0.69R without it) |
| Breaks, 3 cuts | 8,053 (39%) | +0.32 vs +0.03 | +0.61 / +0.13 | +0.30 | 86% | $100M+ a day |

By year (three U&R cuts, Top 30 undercuts): kept beat dropped in 6 of 9 years; 2020 (+3.91 vs +0.14R) and 2025 (+2.12 vs +0.74R) carry the
average; without those two years, kept −0.01R vs dropped −0.02R. Lab list 5 of 9. **The cuts concentrate risk in the trend years' best
trades; in flat years they neither help nor hurt per trade.** In a slot-limited account that is what pays (next section).

### Ranking a day's triggers (`rank_days.csv`, `score_rank.csv`, `account.csv`, `account_variants.csv`)

Within-day rank correlation with R, single features (both eras close): nearness to 1.5 ATR over the 21EMA +0.10 / +0.15, RSI(21) +0.08 /
+0.10, RSI(14) +0.09 / +0.13, ATRs over the 50-day +0.06 / +0.09 (undercuts / Lab). Further above the 9EMA −0.14 / −0.22 and further off
the 20-day high −0.10 / −0.17 sort *the wrong way round*. Stop width is the strongest sorter (−0.51 on the Top 30 lists, tighter is better),
already a known result (stop-width studies) and partly mechanical in R.

Combined score (six features, signs from the 2018–21 bands; the six were picked after seeing all years' fifths, so 2022–26 is not a clean
holdout):

| List | All | Top 1 | Top 2 | Top 3 | Bottom 1 | Top half / bottom half | 2018–21 top 1 vs all | 2022–26 top 1 vs all |
|---|---|---|---|---|---|---|---|---|
| Breaks | +0.15 | +0.34 | +0.26 | +0.20 | −0.26 | +0.24 / +0.06 | +0.44 vs +0.24 | +0.26 vs +0.08 |
| Top 30 undercuts | +0.32 | +0.70 | +0.59 | +0.43 | −0.12 | +0.46 / +0.20 | +0.55 vs +0.32 | +0.82 vs +0.33 |
| Lab U&R | +0.46 | +0.88 | +0.77 | +0.48 | −0.30 | +0.64 / +0.32 | +0.58 vs +0.38 | +1.13 vs +0.53 |

Account (Lab U&R, 10 slots, 0.5% risk, 20% position cap), a year and worst drop:

| Fill order | 2018–26 | 2018–21 | 2022–26 |
|---|---|---|---|
| Random (mean of shuffles) | 19.4%, −64.5% (10th–90th 11.0–27.5%) | 4.9%, −41.9% | 25.6%, −50.2% |
| Combined score | 32.0%, −57.0% | 11.0%, −44.2% | 48.3%, −43.1% |
| RSI(21) alone | 37.9%, −49.9% | 4.0%, −39.4% | 69.9%, −30.7% |
| 6 checks (known) | 41.7%, −56.4% | — | — |
| 21EMA nearest 1.5 ATR | 35.4%, −52.0% | — | — |
| Random, after the three U&R cuts | 38.4%, −52.7% | 26.4%, −35.2% | 55.7%, −41.0% |
| Random, half risk 0–5 sessions before earnings | 20.5%, −61.9% | — | — |

RSI(21) alone is a 2022–26 result (below random in 2018–21); the combined score and the cuts hold in both eras. These accounts all run
deep drawdowns because 10 slots × up to 20% positions is up to 2× gross; the earlier Top 30 account (`entry-proofs-2026-12.md`) showed the
same (−50%). Compare rows, not levels.

## The case for each finding (pitch)

**The 21EMA band (1–2 ATR best, under it and 2+ ATR over it dead).** Concept: a pullback buy works when the stock dips into strength that
is still intact. Under the 21EMA the trend's buyers have already lost the line; 2+ ATR over it, the "pullback" is a wiggle inside a vertical
run and the stop under the day's low sits far under where the trend actually is. 1–2 ATR is a stock that pulled back hard enough to shake
out late buyers while its 21-day trend is still steep. Why it should pay: it removes trades whose average R is zero or negative (−0.07R,
+0.07R) and costs nothing in total R (99–103% kept), and it sorts within the day (same-day −0.41R, −0.57R for the dropped), so it is not just
the market. Evals: two lists, both halves, 5–7 years positive in the best band, holds outside 2020/2025. Weak spot: the 2–3 ATR band has only
~260 trades per list.

**Stretched in its own ATRs over 5 sessions (his "ATR move in X sessions").** Concept: a 2–4 ATR run in a week means the U&R is the first
dip after a spurt, often the start of a pause, not the end of one. In percent the same idea fails because the names that move 20% a week are
the volatile leaders whose winners are huge; ATRs measure the run against the stock's own normal. Evals: −0.16R on Top 30 undercuts in both
halves; +0.13R on the Lab list (2018–21 −0.08R). Only 3–4% of trades, so it narrows a little; the same-day gap (−0.73R, −0.39R) says it is
stock-specific. Weak spot: small n per list.

**His stack rule.** Concept: buy dips only while both short averages are rising in order: the trend is short-term intact. On the Lab list it
nearly doubles R per trade (+0.56R vs +0.25R) in 8 of 9 years, same-day positive, and the 21EMA exit agrees (+0.30R vs +0.08R). On the Top 30
undercut list it adds nothing because that list already requires a rising 21EMA, and the 9EMA part alone splits the Lab list the same way
(`e9_up1`: +0.56R vs +0.25R). Our reading: the rising 9EMA is the live part of his rule. Weak spot: it drops a third of the trades and those
still made +0.25R, so it lowers total R by 18%; it pays only when slots are short.

**Room over the 50-day (2+ ATR).** Concept: the opposite of "overextended". On a Top RS name, being far above the 50-day is the strength
itself; a U&R within 2 ATR of it is a leader that has already given back most of its lead. It does most of the work in the stacked cut and
keeps 80–86% of total R with 55–58% of trades. Weak spot: in 2022–26 the dropped trades still made +0.40R / +0.55R; it is a 2018–21 cut more
than a 2022–26 one.

**Ranking the day.** Concept: on a crowded day the slots go to the names with the steadiest trend (RSI(21), 9–21 spread, 20-session
move, room over the 50-day), the cleanest pullback depth (nearest 1.5 ATR over the 21EMA) and the most money ($ volume). Why it should pay:
the top pick makes about twice the day's average and the bottom pick loses on every list; the account roughly doubles the random fill in
both eras. Weak spot: the six were chosen after looking at all years; a clean holdout is a 2027 live record.

**Earnings.** Concept: a report is a coin flip with a gap. The data agrees on the gap (average loss −1.49R / −1.82R vs about −1.0 / −1.2R) but
not on the coin: those trades' mean is mixed, and half risk changes the account by half a point a year. Not worth a rule on these lists; a
size note at most. The "fresh quarter" lift is the calendar, not the stock.

**Breakouts: liquidity and the 21EMA.** Half of the Top 30 breaks trade under $100M a day and make +0.00R; cutting them keeps 99% of the R.
Breaking out from under the 21EMA (prior close below it) makes −0.03R. Weak spot: 2022–26 is +0.13R vs +0.08R for the stacked cut; the
liquidity cut may lean on today's-names hindsight (big liquid names today were often the winners).

## What this study did not do (gaps)

- **Dated universe (rule 20) not run.** All three lists are today's names. Cuts compare kept and dropped trades inside the same list, so the
  bias hits both sides, but the $ volume cut in particular could lean on hindsight. Sprint NARROW-NET-DATED.
- **Earlier exits / smaller losses not tested.** The lists are frozen with their exits; cutting losers earlier needs a re-simulation (time
  stop, close under the 9EMA in the first sessions, breakeven after +1R). Sprint NARROW-NET-EXITS.
- **Ready → Focus → triggers on the app's own lists not replayed.** The ranking ran on each list's triggers per day, not on the app's nightly
  Ready/Focus history (it does not exist back to 2018).
- No shuffle tests (rule 15 footnote; the cuts were named up front, the score was not and says so).
- New features are in `scripts/narrow_net/build_features.py`, not yet in `scripts/feature_library.py`.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| U&R at a close 1–2 ATR over the 21EMA is the best band; under it or 2+ ATR over it, no edge | +0.68 / +0.81R vs 0–1 ATR +0.27 / +0.32R, 2–3 ATR +0.01 / +0.04R | passed: two lists, both halves, same-day, outside 2020/2025; not run: dated, shuffle | Results card plus a marker on each U&R row (band and its R); sprint NARROW-NET-CARD | 2026-12-29 (this thread's report) |
| Three U&R cuts (21EMA 0–2 ATR, 50-day 2+ ATR, 5-session move under 2 ATR) | Lab list +0.69R vs +0.46R; account 38.4% vs 21.0% a year, both eras | passed: both eras in the account, two lists; failed: no per-trade gap outside 2020/2025; not run: dated | Picks "Narrow" filter with the tested result; sprint NARROW-NET-CARD | 2026-12-29 |
| Owner's stack rule | Lab +0.56R vs +0.25R; Top 30 undercuts +0.35 vs +0.32R; breaks no change | passed on Lab (8/9 years, same-day, both exits); failed on Top 30 undercuts | Fact on the row ("9 ↑ over 21 ↑") with the Lab result; sprint NARROW-NET-CARD | 2026-12-29 |
| 2–4 ATR up in 5 sessions before a U&R | −0.16R vs +0.45R (Top 30), +0.13 vs +0.63R (Lab) | passed both halves on Top 30; small n | Marker on the row with the band result; sprint NARROW-NET-CARD | 2026-12-29 |
| RSI overbought (14 at 70+, 2 at 90+) on U&R | dropped trades did better: +0.81 / +0.92R | failed his hypothesis; carried by 2022–26 | Lab only | 2026-12-29 |
| RSI(14) 75+ at the prior close on breakouts | −0.55R (109) vs +0.15R | both halves; small n | Lab only (too few for a marker) | 2026-12-29 |
| Ranking a day's triggers by a six-part score | top 1 +0.70 / +0.88 / +0.34R vs all +0.32 / +0.46 / +0.15R; account 32% vs 19% | passed both eras; picked after seeing all years | Sort order for tonight's triggers on Picks, with the tested top-1 result; sprint NARROW-NET-RANK | 2026-12-29 |
| Earnings 0–2 sessions before entry | bigger losses (−1.49 / −1.82R avg loss), mean mixed; half risk: account 20.5% vs 21.0% | not a rule | Fact beside the existing earnings badge (avg loss into earnings); sprint NARROW-NET-CARD | 2026-12-29 |
| Breakouts under $100M a day | +0.00R vs +0.28R, total R 99% kept | both halves; not run: dated | Results card on the break rows; sprint NARROW-NET-DATED first | 2026-12-29 |
| "41+ sessions to the next report" | +0.62R vs +0.17R (undercuts) | failed same-day (calendar effect) | Nowhere | 2026-12-29 |

## Rerun

```
python3 -I scripts/narrow_net/build_features.py --bars /path/bars10y --earn /path/quarters.parquet --out /tmp/nn_trades.parquet
python3 -I scripts/narrow_net/cuts.py     --trades /tmp/nn_trades.parquet --out knowledge/narrow_net
python3 -I scripts/narrow_net/evaluate.py --trades /tmp/nn_trades.parquet --out knowledge/narrow_net --shuffles 30
python3 -I scripts/narrow_net/stack.py    --trades /tmp/nn_trades.parquet --out knowledge/narrow_net
```

Needs pandas, numpy, pyarrow. About 10 minutes on 4 cores. Ran by Claude (this thread, 2026-12-29), no subagents.
