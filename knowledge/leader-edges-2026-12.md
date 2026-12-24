# Leader edges: early emergence, ex-leader comebacks, group 200-day trend (LEADER-EDGES, 2026-12-24)

Three findings of the leader green-flag study (`knowledge/leader-greens-2026-12.md` options 2, 3 and 4) turned into live
rules, retested through honest entries only, and built into the app the same day. Every definition, threshold, list size
and tuning here is **ours** unless marked **owner**. Owner rules used: the U&R stop 0.1 ATR under the entry day's low
(main stop), the prior-day low as a stop option, risk under 0.5% a trade. The owner's guidance this follows: working
agreement rules 15 (the bar and display levels), 17 (don't be too by the book; hidden alpha is no alpha), 18 (nothing
lost) and 19 (pitch every finding).

**Honest entries only.** The hindsight E1 fill (a U&R "filled at the prior low" on a close back above it) is never used.
Entries: **pdh** = the next prior-day-high break within 20 sessions, filled at max(open, prior high) (the owner stop is a
little optimistic here because the day's low can print after the fill, so the prior-day-low stop column is the clean
read); **close** = the signal-day close; **urc** = the first U&R of the prior-day low within 20 sessions, filled at the
close; **e21** = the first close back above the 21EMA within 20. Exit on a close under the 50SMA; 0.02 ATR slippage a
side; trades deduplicated per (ticker, entry bar). Survivorship: today's 2,308 radar names and today's Finviz lists.

The study's own report, every table and the frozen model: `knowledge/leader_greens/edges/` (`REPORT.md`, `edge*_*.csv`,
`edge*_results.json`, `emergence_model.json`). Scripts: `scripts/leader_greens/edges/`. Nightly port:
`scripts/leader_edges.py` (radar schema 10). App: `docs/index.html` § LEADER-EDGES.

## Headline

| edge | live rule | through honest entries (n, baseline) | floors: halves / noise / without the best 3 | in the app |
|---|---|---|---|---|
| 1 Early emergence | 6-input points score ≥ 5 | pdh **+0.99R (n 7,352)** vs +0.29R for the rest of the same sample; same date and RS bucket +0.58R; prior-low stop +0.66 vs −0.02; close +0.65 vs −0.05 | pass / pass (p 0.003) / pass (+0.90) | Today "Early leaders", Picks chip, Lookup card |
| 2 Ex-leader comeback | an ex-leader fell 35%+ and lost RS 50; first close back over the 200SMA (main) or RS crossing 80 (stage 2) | 200SMA: pdh, prior-low stop **+0.32R (n 1,071)** vs +0.04R for never-leaders, ahead 7 of 9 years. RS 80: close **+1.24R (n 587)** vs +0.14R, 2025 carries it | pass / **fail** (p 0.11; RS 80 p 0.056) / thin (+0.08) | Today "Ex-leader comebacks" (with the armed names and their 200-day), Picks chip, Lookup card, all stating the failed noise test |
| 3 Group 200-day trend rank | slope of the basket index's 200SMA over 21 sessions, ranked within industries / within themes | group IC +0.053 at 63 sessions for industries (t 4.6), **+0.215** for themes (upper bound); RS 90+ members' pdh by decile: **decile 9 +1.03R**, decile 10 +0.34R; take-off top 3: first 20 sessions −0.14R vs +0.26R for other members | group: pass / pass; members: noise **fail** (p 0.08) | Themes → Ranks: rank per row, sort, pop-up with the dose, take-off block |

## Method

### 1. Early-emergence list (`emergence_rules.py` → `scripts/leader_edges.py` `EM_*`)
Universe: liquid (50-day $ volume ≥ $20M, close ≥ $5), RS 40–89, RS < 90 on each of the last 63 sessions. One point per
input (cuts fit on 2018–25 labelled rows by `edge1_emergence.py`, frozen in `emergence_model.json`):
RS ≥ 70; 63-session stdev of daily log returns ≥ 2.49%; close ≥ 60.9% over its 252-session closing low; RS line (close ÷
SPY) ≥ 19.7% under its 252-session high; RS minus its 63-session low ≥ 36; ≥ 3 industry peers at RS 90+. **5–6 = the
list, 4 = the watch tier.** Label: a 2× model-book leader (RS 90 at a 252-session closing high within 63 sessions and a
100%+ rise within 252). Walk-forward by year 2020–26 (cuts fit on years before), against the 347-feature LightGBM, a
6-input logistic and raw RS.

### 2. Ex-leader comeback (`fallen_leader_rules.py` → `FL_*`)
Fires on session t when the highest close of the last 252 sessions is above today's; a leader day (liquid, RS ≥ 90, close
at its 252-session closing high) came in the 126 sessions up to the peak; the lowest close since the peak is ≥ 35% under
it; RS was under 50 on some session since the peak; the name is liquid today; and today is the first trigger since that
low: a close crossing back over the 200SMA (ma200) or RS crossing up through 80 (rs80). The never-leader control is the
same rule for names with no leader day in the window. The window is 252 sessions, the RS history the app holds. The app
also lists **armed** names (every condition but the trigger, no 200SMA reclaim since the low), nearest to the 200-day
first: that's the price where the tested signal would fire.

### 3. Group 200-day slope rank (`group_slope_rules.py` → `GS_*`)
Group index = 100 × the compounded median member daily return over today's Finviz members with bars (≥ 5). Slope = %
change of its 200-day SMA over 21 sessions (10, 42, 63 give the same IC). Rank = percentile within the group's kind.
Take-off = rank ≥ 0.9 after 63 sessions under it; its top 3 = the 3 liquid members with the highest RS that close.
Group level: weekly dates 2018–26, per-date rank IC with the next 63 / 126 sessions' excess over the median group, dose by
decile. Member trades: industries only, liquid members by their industry's decile, honest entries.

### Parity (the app computes exactly what was tested)
`scripts/leader_greens/edges/parity_edges.py` on the study's panel: 2,000 random emergence rows (every input, points,
eligibility, the logistic) and 700 fallen-leader bars (every firing bar of the 10-year scan's sample plus random bars, RS
masked to the last 253 sessions as the radar holds it): **0 mismatches**. Group slope: 121 industries on the last day,
slope within 0.02 points and rank within 0.008 of the study's option-3 index (that index counts a member only on sessions
it has a bar; ours forward-fills 5 sessions, as the study's own `group_index`); take-offs: the port's rule and the
study's agree on every session since 2018 (278 events, 0 cells differ). `tests/test_leader_edges.py` runs it when the
panel is readable and checks real rows from `tests/fixtures/leader_edges_rows.json` otherwise. RS history: theme_radar
pulls 2 years of bars and RS needs 253 closes, so the radar holds about 250 sessions of RS, enough for the 63-session
emergence gate and the 252-session fallen-leader window.

## Results

### Edge 1 (walk-forward 2020–26; flag = 5+ points vs every other row of the same sample)
- Ranking (2× leader label, base 1.71%): points AUC **0.837** vs LightGBM 0.830, logistic 0.828, raw RS 0.660; p@20 12.2%
  vs 11.7% (LightGBM), 6.7% (raw RS).
- List: median **18 names a night** (p10 4, p90 47). 12.2% became 2× model-book leaders (7.2× the base), 27.7% doubled
  within a year (base 5.3%), 30.8% reached RS 90 at a high within 63 sessions (base 8.8%). 41.5% of future-2× rows were
  on the list in the prior 13 weeks vs 8.3% of other rows. Watch tier (4+): median 54 a night, 70.5% vs 22.6%.
- Dose by points 0→6: 2× leader 0.14%, 0.40%, 1.2%, 2.7%, 6.0%, 11.5%, 15.9%; doubled within a year 0.8% → 34.8%.
- Entries (flag vs rest): pdh +0.99 vs +0.29 (median −1.00, win 17.9%, avg win +10.51, 10R+ 5.2%, PF 2.10, without the
  best 1 / 3 +0.96 / +0.90, halves +1.41 / +0.60, QQQ > / < 200 +1.06 / +0.20; prior-low stop +0.66, 1 ATR +0.61, 7%
  +0.56). Close +0.65 vs −0.05; urc +0.58 vs −0.04; e21 +0.70 vs +0.02. Matched (same date and RS bucket): +0.58 pdh,
  +0.57 close; the LightGBM top decile +0.20. 6 points: pdh +1.27R (n 1,288).
- Stop width (pdh, owner stop): 0–0.25 ATR +4.84R (566), 0.25–0.5 +1.74 (1,803), 0.5–1 +0.39 (3,857), 1+ −0.11 (1,126).
- Years (flag minus rest, pdh): 2020 +1.55, 2021 −0.19, 2022 −0.30, 2023 −0.45, 2024 +0.05, 2025 +0.84, 2026 +0.43.

### Edge 2 (2018–26; ex-leader vs never-leader on the same rule)
- ma200, pdh, prior-low stop: **+0.32 vs +0.04** (n 1,071 / 2,873), median −1.00, win 24.3%, avg win +4.39, 10R+ 2.6%,
  without the best 1 / 3 +0.17 / +0.08 (never-leaders +0.02 / −0.01), halves +0.75 / +0.13 (+0.26 / −0.08), ahead 7 of 9
  years, positive 5 of 9. Owner stop +0.58 vs +0.26; close +0.25 vs +0.05. QQQ over its 200-day +0.34 vs +0.09, under it
  +0.24 vs −0.17. By the fall: 35–45% +0.00, 45–55% +0.67, 55–70% +0.61, 70%+ +0.01 (a hump).
- rs80, close, owner stop: **+1.24 vs +0.14** (n 587), win 20.4%, avg win +9.85, without the best 3 +0.06, halves +0.43 /
  +1.60, positive in 3 of 9 years and ahead of never-leaders in 2 of 9 (the study's count; 3 on the rounded year table,
  2021 by 0.01R); 2025 alone +8.54R a trade (94 trades). Prior-low stop +0.92 vs +0.10.
- No edge on urc (+0.21 vs +0.15) or e21 (−0.11 vs +0.11) for rs80.
- About 3.5 ex-leader signals a week. The live rule catches 49% of option 4's slower-window 200SMA events and 39% of its
  RS-80 events; the caught ones paid (pdh +1.46R caught vs +0.07R missed; RS 80 +2.06R vs +0.47R).

### Edge 3 (weekly dates 2018–26)
- Industries (122): IC +0.053 at 63 sessions (t 4.6, 60% of dates > 0), +0.083 at 126; halves +0.057 / +0.051; QQQ up /
  down +0.061 / +0.027; 6 of 9 years. Excess over the median industry by decile at 63: −0.43, −0.24, +0.14, +0.37, +0.28,
  +0.26, +0.44, +0.72, **+1.15**, +0.90.
- Themes (40, today's lists): IC **+0.215** (78% of dates), +0.262 at 126; decile 1 −3.52, decile 10 +1.88; top decile
  minus the rest above zero in 8 of 9 years. Option 3's +0.115 was the blend of both kinds.
- Member trades (RS ≥ 90, pdh, owner stop) by decile 1→10: +0.11, +0.27, +0.33, +0.43, +0.35, +0.70, +0.38, +0.61,
  **+1.03** (n 7,166; prior-low stop +0.49), +0.34. RS ≥ 80: top 20% vs rest +0.46 vs +0.37 (5 of 9 years; shuffle across
  groups p 0.08); top 10% vs rest +0.33 vs +0.43.
- Take-off (248 events, about 28 a year): top 3 by RS vs the same groups' other members / other groups' top 3: fwd 126
  +11.4% vs +8.5% / +7.8%; RS ≥ 90 at +63 33.2% vs 9.3% / 15.7%; 2× in 252 12.1% vs 7.1% / 8.8%; pdh within 20 sessions
  **−0.14R** vs +0.26R / +0.35R; close with the prior-low stop +0.68R vs −0.29R / +0.02R.

## Floors and checklist (rule 15, read through rule 17)

| check | edge 1 | edge 2 (ma200; rs80) | edge 3 (group; members) |
|---|---|---|---|
| both halves | pass | pass; rs80 fail on close in 2017–21 | pass; pass |
| own noise test | pass (p 0.003) | **fail** (p 0.11; rs80 p 0.056) | pass (t 4.6); **fail** (p 0.08) |
| without the best 1 / 3 | pass (+0.96 / +0.90) | pass, thin (+0.17 / +0.08; rs80 +0.06) | n/a; pass (decile 9 +0.61 / +0.57) |
| dose | pass (monotone 0→6) | partial (a hump by depth) | pass; partial (peaks at decile 9) |
| neighbour thresholds | pass (each cut ± one decile step) | pass (depth 30 / 40 / 50%, RS 75 / 85) | pass (N 10 / 21 / 42 / 63); not run |
| most years | partial (4 of 7; behind 2021–23) | pass (7 of 9); rs80 fail (2 of 9) | pass (6 of 9; themes 8 of 9); 5 of 9 |
| more than one entry | pass (pdh, close, urc, e21; 4 stops) | partial (close, pdh yes; urc, e21 no) | n/a; pdh and urc yes, close no |
| pieces | partial (RS ≥ 70 and RS rise wrong-way on R in one half) | ex-leader alone positive; tape not needed for ma200 | single input |

Rule 17's order: all three are mostly yes on size, steps, eras and sense; their weak spots are in one plain line on
each card. None loses money next to its baseline except the take-off entry, which the app states as a fact.

## The case for each finding (rule 19)

### Early emergence
**Concept.** Before a stock tops the RS ranks it already shows a profile: it moves a lot, it is well off its lows, its RS
line is still far below its old high (it came from far down), its RS has jumped fast, and its group already has leaders.
Count the boxes; 5 or 6 puts it on a short list.
**Why it should make money (our hypothesis).** Model-book winners don't start from calm, high-RS names; they start as
violent rebounds in groups that are already working, and the 12-month RS rating notices last. Volatility is the fuel (a
3%-a-day name can double; a 1%-a-day name rarely does). "Far from the RS-line high but far off the low" picks the turn,
not the extension. Peers at RS 90 say money is flowing into the theme. The list says where to look; a level entry then
lets the tail pay for many small stop-outs, which is why the lift is a fatter right tail (avg win +10.5R vs +4.9R) on a
lower win rate.
**Evals.** Walk-forward ranking matches the 347-feature model and doubles raw RS; through entries every stop and entry is
positive while the rest of the same sample is about flat; both halves; a same-date shuffle sits far below the real gap.
Weak spot: 2021–23, when it trailed the rest by 0.2–0.45R a year.

### Ex-leader comeback
**Concept.** A stock that was a true leader, crashed 35%+ and fell out of the RS ranks gets a flag on the first day it
reclaims its 200-day; a second one when its RS climbs back through 80.
**Why it should make money (our hypothesis).** A former leader keeps what made it lead: a product story, sponsorship, a
shareholder base that remembers the run, analysts who still cover it. When the selling is done the same buyers come back
faster than for a name that never led. Most comebacks fail, so the payoff is a tail; the tight stop and 50-day exit are
built for that shape.
**Evals.** Against never-leaders on the same rule, every entry and stop and every neighbouring depth and RS cross; ahead in
7 of 9 years. Weak spots, stated on the card: the gap isn't separable from chance inside the same month (p 0.11); without
the best 3 trades only +0.08R remains; the RS-80 line is a 2025 story.

### Group 200-day trend rank
**Concept.** Rank every group by how fast its slow, structural trend (the 200-day of its basket index) is rising.
**Why it should make money (our hypothesis).** Group moves are slow capital-allocation cycles; funds re-weight sectors over
quarters, so a rising 200-day line persists. The best members of a group in the 70–90th percentile ride that tailwind
before the crowd; once a group is in the top 10% its leaders are extended (the tops study's "late is worse" again).
**Evals.** Group level passes halves, years, dose and the window grid; themes read four times stronger but their lists
carry hindsight (an upper bound). Member trades peak at decile 9 and the top-20% gap fails the noise test. The take-off
names are the right names at the wrong time: they stay leaders three times as often, yet entries in the first 20 sessions
lose.

## Surprises (high confidence)
1. Six plain inputs beat the 347-feature model through entries (+0.58R matched vs +0.20R) at equal ranking AUC: the
   model spreads its picks over about 57 names a night, the points list concentrates on about 18.
2. Option 3's group IC of +0.115 is mostly themes: industries alone +0.053, themes +0.215. The app ranks them separately.
3. A group's best names on its take-off day stay leaders three times as often (33% vs 9% RS 90 three months on) but
   entries in the next 20 sessions made −0.14R vs +0.26R for the group's other members.

## Gaps and open points
- No portfolio sim of any of the three lists (the sizing sub-study owns that).
- Edge 2's 252-session window misses slow comebacks (51% of option 4's 200SMA events); those paid about 0R.
- Edge 3's member trades and take-offs were run on industries only; themes are not tested through entries.
- Theme baskets: the study's used `dedupe_themes` on today's theme lists (the panel has no sub-theme file); the app ranks the radar's
  theme baskets, which keep a stock in many themes only in its home themes (sub-theme votes). A few multi-theme stocks sit
  differently, so the app's theme ranks can differ a little from the tested ones (themes are an upper bound anyway).
- Survivorship everywhere (today's lists). Earnings and fundamentals are not used.
- No live record yet (unlike the leader-health card): the radar writes tonight's lists but does not log them. A sprint row.

## Rerun
```
# the study (numba needed; LG_ROOT holds the panel and the opt2 / opt3 / opt4 outputs; scratch cache /tmp)
export LG_ROOT=/mnt/project-files/leader-greens
python3 -I scripts/leader_greens/edges/edge1_emergence.py   # ~3 min, writes emergence_model.json
python3 -I scripts/leader_greens/edges/edge1_variant.py
python3 -I scripts/leader_greens/edges/edge2_fallen.py      # ~1 min
python3 -I scripts/leader_greens/edges/edge3_groups.py      # ~2 min
python3 -I scripts/leader_greens/edges/edge3_themes.py; python3 -I scripts/leader_greens/edges/edge3_ic_check.py
python3 -I scripts/leader_greens/edges/emergence_rules.py   # self-checks of the live rules
python3 -I scripts/leader_greens/edges/fallen_leader_rules.py
python3 -I scripts/leader_greens/edges/group_slope_rules.py
# copy $LG_ROOT/next/edges/{REPORT.md,*.csv,*.json} to knowledge/leader_greens/edges/, then:
python3 scripts/leader_greens/edges/edge_card_numbers.py     # card_numbers.json; paste its line into LEADER_EDGES
python3 scripts/leader_greens/edges/parity_edges.py          # the app's port vs the study's rules (0 mismatches)
python3 scripts/leader_greens/edges/make_edges_fixture.py    # tests/fixtures/leader_edges_blocks.json
python3 -m pytest tests/test_leader_edges.py tests/test_pwa_leader_edges.py
```
Inputs: the leader-greens panel (`$LG_ROOT/panel/*.parquet`, today's radar names, Yahoo daily bars, built by
`scripts/leader_greens/build_panel.py`) and the option 2 / 3 / 4 outputs (`opt2/events.parquet`, `opt3/gidx.parquet`,
`opt4/`), all in the quant-3 channel folder; `knowledge/findings-index.md` § Data lists how to refetch them.
Who ran it: a Claude Opus 5.5 subagent (study) and a second one (app build), 2026-12-24.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Names scoring 5–6 of six early-emergence points | 12.2% became 2× leaders vs 1.71%; next prior-day-high break +0.99R vs +0.29R (7,352) | passed halves, noise (p 0.003), without the best 3, dose, neighbours, entries; partial years (4 of 7), pieces; not run: portfolio sim | Today card with tonight's names, Picks chip, Lookup / open Picks row card, Leaders mark (levels 2–3); Guide `early_emergence`; Lab `leader-edges` | not yet (the main session's report) |
| The 4-point watch tier | 6.0% became 2× leaders vs 1.71%; doubled within a year 15.8% vs 5.3% | dose step of the same score | Count on Today, names under Show all, its own chip and card wording | not yet |
| Ex-leader's first close back over the 200-day after a 35%+ fall | +0.32R vs +0.04R for never-leaders (1,071), ahead 7 of 9 years | passed halves, neighbours, years; failed noise (p 0.11); thin without the best 3 (+0.08) | Today card (fired names and the armed names with their 200-day), Picks chip, card stating the failed noise test; Guide `fallen_leader` | not yet |
| Ex-leader's RS crossing back through 80 | +1.24R vs +0.14R at the close (587) | failed noise (p 0.056), years (positive 3 of 9; 2025 +8.54R a trade), halves on close | Second line on the same card and chip ("stage 2"), with its lumpiness | not yet |
| Industry 200-day trend rank, deciles 8–9 | excess over the median industry +0.72 / +1.15 pts at 63 sessions vs decile 1 −0.43; RS 90+ members' breaks in decile 9 +1.03R vs decile 10 +0.34R | group: passed halves, IC t 4.6, dose, window grid; members: noise failed (p 0.08), not monotone | Themes → Ranks: rank on every row, sort, tested pop-up (level 3); Guide `group_slope_rank` | not yet |
| Theme 200-day trend rank | IC +0.215; decile 10 +1.88 pts vs decile 1 −3.52 | passed halves, years (8 of 9); upper bound (today's lists); not run through entries | Same pop-up on the Finviz themes tab, marked an upper bound | not yet |
| Top 3 by RS of an industry that just took off | RS 90 again 33% vs 9%, 2× 12% vs 7%; entries in the first 20 sessions −0.14R vs +0.26R for the other members | path and leadership pass; R through entries is negative | Take-off block on Themes → Ranks with both facts, no instruction | not yet |
| Slow comebacks (over a year after the peak) | about 0R | n/a (outside the live window) | Lab only (study doc) | not yet |
