# TimesFM retest on dated history, 2003–2026 (TFM-DATED, 2026-12-29)

**Lede (after the timing check, 2026-12-29).** Read properly, TimesFM adds no usable entry edge on dated 2003–26 history. The
first version's headlines (fan skew, the day-3 add-on, the plain pick score, "above the 50SMA", the +5R fast-bounce card) all
leaned on a close that came after the decision: prior-day-high and early-leader buys fill during the day, but those reads used
that day's close. Re-read at the prior close (or, for day 3 and +5R, from the decision-day close) each edge shrinks to nothing or
reverses. On entries that fill at the close (U&R, breakouts, 21EMA), where the timing was clean all along, the TimesFM reads were
flat. What holds: the two bookkeeping flaws in PR 738, the survivor-list bias (+0.59R vs +0.32R on the same dated trades), and
one plain lead: a prior-day-high leader break whose prior close is above the close a week earlier made +1.12R vs +0.47R (14% of
breaks, 15 of 24 years). Lasting fixes: working agreement rule 21 (read every input before the fill) and sprint ENTRY-DAY-AUDIT.
Pitch doc: https://claude.ai/artifact/GAkYgCaYut8ybraU4PUX1Q (owner's Claude Doc; this file is the method).

## Timing check (second reader, 2026-12-29) — read this before anything below

| Read | First version (used the fill day's close, or measured from +5R) | Read before the decision | Script |
|---|---|---|---|
| Fan skew at entry, 15% PDH breaks | +0.84R vs +0.16R, 20/24 years | +0.48R vs +0.36R, not in steps (+0.36/+0.69/+0.54/+0.69/+0.48), 13/24 | `review/prior_close_skew.py` (68,697 forecasts at t−1) |
| Fan skew at entry, early leaders | +1.02R vs +0.16R, 18/24 | +0.33R vs +0.46R (reversed), 11/24 | same |
| Fan skew, all PDH breaks | +0.93R vs +0.19R, 23/24 | +0.59R vs +0.37R, 18/24; only the most downside-skewed fifth lags | same |
| Scared at entry (q10), all PDH | scared ahead | +0.66R vs +0.50R, scared ahead only 11/24 years | same |
| Day-3 read, best progress quarter | +6.64R vs +5.07R (from entry) | from the day-3 close: −0.11R vs +0.36R (reversed), 10/24 | `review/decision_close.py` |
| +5R scared median / skew | +1.78R vs +0.31R; +1.83R vs +0.58R (from +5R) | from the touch-day close: +0.47R vs +0.14R; skew +0.36R vs +0.61R (reversed) | same |
| +5R fast bounce: take +5R | hold +4.5R vs take +5.0R | labelled at the touch: hold +6.38R vs take +5.0R; sell at the touch close +4.42R vs hold +4.50R | `review/plus5r_live_label.py` |
| PDH break above the 50SMA | +1.03R vs +0.27R (15% PDH), 17/24 | at the prior close, all PDH: +0.67R vs +0.50R, 9/24 | `review/decision_close.py` |
| Plain pick score, live cut | +1.94R vs +0.59R (PDH 15%), 11/11 | prior-close features + prior-day-low stop: top 25% +0.58R vs +0.60R all PDH | `review/pick_score_prebuy.py` |
| Pick score as keep/sell at the entry close | — | keep top 25%, sell the rest at that close: +0.55R per entry vs +0.60R holding all | `review/pick_score_close.py` |
| Prior close above the close 5 sessions before (PDH) | +1.77R vs +0.24R (entry close) | +1.12R vs +0.47R, 14% of breaks, 15/24 years, 2016–26 +1.32R vs +0.48R, $10B+ +0.61R vs +0.35R | `review/decision_close.py` |
| TimesFM reads on close-filled entries (U&R, breakouts, 21EMA U&R and tags) | — | small: no read moves more than about 0.3R top vs bottom on plain means; a few reach 17/24 years; one small lead, U&R 15% with a low forecast peak over the first 5 days (`e_logrs256_emax50` bottom fifth +0.20R vs top −0.07R, 20/24 years) | `analyze.py` doses (plain R columns) |

Where the gap sat (`review/split_day1.py`, each trade's R split at the buy day's close): 15% PDH breaks, top skew fifth +0.84R =
+0.73R on the buy day + +0.11R after; bottom fifth +0.16R = +0.21R + (−0.04R); early leaders top +1.02R = +0.88R + +0.14R.
About 80% of the gap was the buy day itself. With skew read at the prior close the buy-day part is flat across fifths
(+0.37R to +0.47R). A strong buy day (top fifth of buy-day R) went on to +0.39R more vs +0.07R for the rest of PDH breaks,
but only 14 of 24 years and not at $10B+: a weak lead, not a rule.

Why the first version fooled us: on a prior-day-high break the fill is intraday. A strong close that day already banks R (the
stop sits under that day's low) and shifts every close-based read; anything read at that close looks predictive because it
partly contains the first day's result. The skew read at the prior close still ranks 0.86 with the one at the entry close, so
the difference is one day of information, and that day carried the whole edge.

Owner's asks (his words, 2026-12-28): *"Run it plus anything else for TFM that would be cheap to batch in"*; *"Come up with more
definitions, things to test, control for, metrics, features, etc."*; cap and dollar-volume floors because *"bigger cap companies
will reduce this survivorship bias thing a lot more"*; *"We also need more slices than just 2003-2026 … recent years are maybe more
relevant"*; he is wary of reading survivorship-adjusted results *"too pessimistically"*. Everything below that isn't quoted is ours.

## Data and universe

- Panel: `scripts/early_leaders_hold/build_wide_panel.py` (defeatbeta Yahoo daily bars, split-adjusted; dividends via `wide_TR`; dated shares).
  Shared copy `/mnt/project-files/early-leaders/panel/wide_*.npz` (`SOURCES_SHA256` beside it).
- Member on a date (ours): market cap ≥ $1B that day (no share count: 50-day dollar volume ≥ $20M stands in), 50-day dollar volume
  ≥ $20M, price printed ≥ $5. Cap, dollar volume and price at entry are saved; the slices re-cut at $5B / $10B / $25B, $50M / $100M, $10+.
- Survivorship: the panel lists names as they stood (fixes PR 738's "today's 2,192 names" pick), but has no prices for companies
  delisted before about mid-2024. SEC check (`scripts/early_leaders_hold/delisting.py`, `knowledge/delisted/`): of 1,335 missing $1B+ companies
  2009–25, 1,059 were bought out and 118 failed; in no year did more than 0.7% of $1B+ names fail within two years. At $5B+ failures
  are 17 of ~350. So the panel errs toward missing buyouts, not bankruptcies.
- VIX: Yahoo `^VIX` close via yfinance on the Colab VM, `knowledge/timesfm_dated/vix_close_2001_2026.csv`.

## Entries, stops, exits (ours unless marked)

Definitions in the header of `scripts/timesfm_dated/build_events.py`. 194,453 entries 2003–2026:

| Setup | n | R (chandelier) | capped 10R | 5R+ | win |
|---|---|---|---|---|---|
| Leader break 15%, U&R | 15,535 | +0.12 | −0.19 | 6.3% | 18% |
| Leader break 15%, prior-day high | 15,727 | +0.55 | −0.12 | 7.8% | 17% |
| Leader break 10%, prior-day high | 19,069 | +0.55 | −0.10 | 8.0% | 18% |
| All leader breaks (10/15/20%, U&R and PDH) | 94,152 | +0.33 | −0.15 | 7.1% | 18% |
| Breakout to 52-week closing high | 20,164 | −0.01 | −0.17 | 5.3% | 21% |
| 21EMA U&R | 31,905 | +0.14 | −0.22 | 6.5% | 17% |
| 21EMA tag | 26,913 | +0.06 | −0.38 | 6.2% | 15% |
| Early leaders (3+ points, weekly, PDH) | 21,318 | +0.39 | −0.24 | 7.1% | 16% |

- Stops (his): 0.1 ATR under the entry-day low (main); prior-day low − 0.1 ATR (`r_b_*`).
- R = (exit − entry − 0.04 ATR) / (entry − stop); gap through the stop fills at the open.
- Exits (120-session cap, stop always live): 3-ATR chandelier on closes (main), close under SMA50 / EMA21 armed only after a close above
  it, 20/60/120 sessions, and PR 738's day-1 SMA50 (`old50`) for comparison only. Every exit is in `baselines.csv`.

## The two bookkeeping flaws in PR 738 (checked on its frozen round-4 table)

1. 50SMA exit fires on day 1 for most leader pullbacks (leader15 U&R median hold 1 day, 81% out in 2 days). 68% of +5R touches came
   after that exit; "remaining R" was booked as exit minus touch. Held trades only (n=288): width fifths +0.68/+0.20/−0.49/+1.52/+2.31R
   vs the reported −3.76/−3.54/−3.36/−1.89/+0.22R.
2. The scared q10 fifth is 72% above its 50SMA at entry (others 15–32%) with ATR 10% vs 5%; under a 120-day hold the dose is
   +0.75/+0.76/+0.76/+0.37/+0.14R.

## TimesFM run

`make_jobs.py` → 996,976 jobs; `run_vm.py` on one Colab T4 (TimesFM 3.0, `google/timesfm-3.0-pytorch`, batch 64; `timesfm[torch]`
from pip, versions in the VM log). Series: log RS vs SPY (contexts 128/256/512, horizon 20, 60 for 512), log ATR% (128), log volume ÷
50-day (128), (close − SMA50)/ATR (128). Re-forecasts at day 2, day 3 and at the first +2R / +5R touch. Reads relative to the last
context value: median at 5/10/20 (60), q10, q90, width = q90 − q10, skew = (q90 − q50) − (q50 − q10), first-5-step min/max.
TimesFM 2.5 (`google/timesfm-2.5-200m-pytorch`, Apache-2.0) scored 8,192 entries only: our batching ran at 9 forecasts a second.
Run log `knowledge/timesfm_dated/run_progress.txt`; 3.0 reads about 98 minutes; balance 596.11 → 593.61 compute units.
Checksums: `events.parquet` 8307c2cd…288d, `jobs.parquet` 9f3b49d3…65e1, `vm_data.npz` d1496cf6…0a85.

## Findings, first version (kept as the record; superseded for intraday-fill entries by the timing check above)

Fifths within month for entry reads; the day-3, +5R and VIX reads are pooled, not ranked within month.

The first draft judged several reads on a mean capped at +10R a trade. That breaks working agreement rule 7 (no capping,
trimming or winsorising winners) and it hid real signal, so every call below is on the plain mean (owner review, 2026-12-29;
numbers from `scripts/timesfm_dated/review/`, outputs `knowledge/timesfm_dated/review/*.json`).

| Read | Dated result | After plain columns | Call |
|---|---|---|---|
| Fan skew at entry, upside | all leader breaks +0.47R vs +0.15R; early leaders +1.02R vs +0.16R (120-day +1.25 vs +0.47); 18/24 years; $25B+ early 1.10 vs 0.06; 512-day context agrees | plain columns explain 10–15% (R²); after them PDH 15% +0.54R vs +0.34R, early +0.61R vs +0.27R (16/24 years); inside every ATR third +0.6 to +0.9R (PDH, early) | new TimesFM read; PDH 15% raw +0.84R vs +0.16R (20/24 years); not on U&R entries |
| Day-3 median, scared | alone +1.97R vs +1.37R (2016–26) | inside the best day-3 progress quarter (≥ +2.07R at the day-3 close): +6.64R vs +5.07R, median +1.44R vs −0.32R, 5R+ 34.6% vs 27.6%, 2003–15 and 2016–26 | add-on for working trades |
| Entry median, scared | +0.53R vs +0.23R; scared ahead 16/24 years | +0.45R vs +0.25R; scared ahead 17/24 years and in every ATR third | leans the right way |
| Entry q10, scared | +0.40R vs +0.28R; early +0.63R vs +0.14R; PDH 15% +0.74R vs +0.49R | +0.51R vs +0.21R, scared ahead 16/24 years and in every ATR third (−0.07 to −0.68R loved minus scared) | smaller than PR 738, not gone: avoid what the model loves |
| Entry width | doubled 18% vs 5%, fell 30%+ 53% vs 26% | ATR% the same (19% vs 4%, 56% vs 26%); after plain columns wide still ahead +0.53R vs +0.16R (14/24 years) | volatility first; size, don't pick |
| +5R held, scared median | remaining +1.78R vs +0.31R | +1.22R vs +0.59R after touch-day price columns | add-on |
| +5R held, skew | remaining +1.83R vs +0.58R | +1.41R vs +0.81R | about half survives price |
| ATR% forecast (leader breaks) | +0.39R top vs +0.16R bottom, not in steps | — | weak |
| Breakouts, 21EMA reads | flat | — | no use |
| Walk-forward 5R+ model (fit 2003–15, test 2016–26) | AUC 0.57 plain, 0.57 plain + TimesFM, 0.51 TimesFM only (all leader breaks) | — | no add-on |
| TimesFM 2.5 vs 3.0 (n=8,192) | rank correlation width 0.89, q10 0.57, skew 0.44, median 0.34 | — | width/q10 close, skew not |

Plain reads found while competing:

| Plain read | Result | Steady? |
|---|---|---|
| Plain pick score (`analyze.py` § 6), top 5 a week | PDH 15% +1.71R vs +0.59R, 5R+ 11.4% vs 8.0%; early leaders +0.97R vs +0.43R (2016–26, out of sample). Top 5 a week is ranked after the week ends; the live version (score ≥ the past year's cut that kept the same share, `review/pick_score_live.py`, no VIX input) gives PDH 15% +1.94R vs +0.59R keeping 26%, ahead 11/11 years; early +1.53R vs +0.43R, 11/11 | by design; leans on stop width in ATR, depth, ext21, last 5 sessions, volume (`wf_importance.csv`) |
| Depth won back at entry, top 5 a week | PDH 15% +1.64R vs +0.59R | 24/24 years (plain) |
| +5R still held: last 5 sessions | down (6%): −0.6R vs +0.9R remaining. 85% of the down cases touched +5R (intraday high) within 5 days of entry, so the window starts before entry: a fast bounce still under last week's close. Those kept −0.5R vs +1.7R (20/24 years on plain means). True slips inside the trade (touch after day 5, n=309): −1.5R vs +0.3R | `review/plus5r_window.py` |
| VIX at entry, top vs bottom fifth | all leader breaks +0.45R vs +0.30R, VIX fifths pooled across dates | small |

PR 738's names vs the rest on dated 2018–26: the scared q10 read sorts in neither, so the gap
between PR 738 and this run is the exits and the within-month ranking, not the names.

## Review checks (owner doc comments, 2026-12-29; superseded by the timing check above wherever a read uses the entry-day close of a prior-day-high or early-leader entry, or is measured from +5R rather than the touch-day close)

- **Leader breaks under the 50SMA at entry** (chandelier, plain means): PDH 10% +0.78R above vs +0.29R under (53% above);
  PDH 15% +1.03R vs +0.27R (38% above); PDH 20% +1.30R vs +0.30R (30%); U&R 15% +0.17R vs +0.09R; all breaks +0.54R vs
  +0.19R, above ahead 17/24 years; by distance +0.09R (2+ ATR under) to +0.72R (2+ ATR over); $10B+ +0.30R vs +0.20R.
  Sprint LEADER-ENTRY-50 tests entries that wait for the 50SMA (`review/entry_50sma_skew_day3.py`).
- **Survivor list**: on dated 2018–26 trades, names in PR 738's list made +0.59R vs +0.32R for the rest (PDH 15%) and +0.18R vs
  −0.18R (U&R 15%): the hindsight list flatters by about 0.3R a trade. Missing buyouts err the other way and are smaller.
- **+5R fast bounce, entry or exit?** (`review/plus5r_options.py`) Held, the fast bounces end +4.5R on average but median −1.2R;
  taking +5R gives +5.0R, half at +5R +4.75R (median +1.9R). Other +5R touches are better held (+5.84R, median +3.0R). On the
  entry side, PDH breaks closing above the prior week's close made +1.77R vs +0.24R but are 21% of trades and hold only 34% of
  the 10R+ winners; early leaders closing below last week's close made −0.26R (19% of trades, 9% of 10R+ winners).
- **Pick score tiers** (`review/pick_score_cuts.py`, live cut, 2016–26, all PDH leader breaks): top 10% +2.97R, top 25% +1.95R,
  top 40% +1.40R, all +0.60R, every cut ahead 11 of 11 years; a yearly refit lifts early leaders to +1.74R from +1.21R.
- **Speed**: TimesFM 2.5 ran at 9 a second because `ForecastConfig` was compiled without `per_core_batch_size` (default 1), now set in `run_vm.py`; `make_jobs.py` takes `KINDS=` and shuffles jobs (TFM-RUN-SPEED);
  3.0 ran at about 140 a second at batch 256 on a T4.
- **BigQuery** (Google pricing page, read 2026-12-29): TimesFM 3.0 in `AI.FORECAST` bills $0.05 per million input and $0.20 per
  million output tokens, one token per data point; 2.5 bills as ordinary BigQuery compute. This batch (~997,000 series × ~256
  points in, 20 out) is about $13 + $4; a nightly read of ~3,000 names is about 5 cents.

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| PDH leader break, prior close above the close 5 sessions before | +1.12R vs +0.47R | 15 of 24 years, 2016–26 +1.32R vs +0.48R, $10B+ +0.61R vs +0.35R; 14% of breaks, 17% of 10R+ winners | Sprint LEADER-ENTRY-50 (entry test, sizing tilt) | Report and Doc 2026-12-29 |
| Fan skew, day-3 read, +5R reads, pick score, above-50SMA, +5R fast-bounce card | gone or reversed when read before the decision | timing check table | Verdict: no app place; sprint TFM-DATED-POS5R, TFM-DATED-PICKSCORE, TFM-SKEW-LAB closed | Report and Doc 2026-12-29 |
| Scared at entry ("avoid what it loves"), width, ATR% forecast | flat on close-filled entries; small at the prior close | walk-forward AUC 0.57 with or without TimesFM | Verdict: no app place; PR 738's headlines superseded | Report and Doc 2026-12-29 |
| Survivor-list bias | +0.59R vs +0.32R (PDH 15%), +0.18R vs −0.18R (U&R 15%) | same dated trades 2018–26 | Rule 20, sprint DATED-PANEL-ALL | Report and Doc 2026-12-29 |
| Reads taken at the fill day's close | the slip behind every retracted read here | — | Rule 21, sprint ENTRY-DAY-AUDIT | Report and Doc 2026-12-29 |

## Weak spots

Missing pre-2024 delistings; thinner 2003–12 coverage; PDH fills at max(open, prior high) with the whole day's low as stop; chandelier
and armed exits are ours; tight stops give a few +100R trades (plain means lead; medians and 5R+ shares beside them); TimesFM 2.5 on 8,192
entries only; TimesFM 3.0 weights are research-only; skew is weakest in 2008–09 and, for all leader breaks, 2023–26.

## Replicate

```
cd scripts/timesfm_dated; export OUT=/tmp/tfmdated/out PANEL=/mnt/project-files/early-leaders/panel
python3 -I build_events.py && python3 -I make_jobs.py
colab new --gpu T4 -s tfmd; colab upload -s tfmd $OUT/vm_data.npz /content/vm_data.npz; colab upload -s tfmd run_vm.py /content/run_vm.py
colab exec -s tfmd -f launch_vm.py --timeout 60          # runs in the background on the VM; poll with poll_vm.py
TFMD=/tmp/tfmdated ./sync.sh                              # repeat until all chunks are down; then colab stop -s tfmd
RAWDIR=/tmp/tfmdated/vm_out python3 -I assemble.py
VIX=../../knowledge/timesfm_dated/vix_close_2001_2026.csv python3 -I analyze.py && python3 -I extra_checks.py
```

Timing check rerun (prior-close fan skew, about 8 minutes on a T4):
```
OUT=$OUT PRIOR=/tmp/tfmdated/prior python3 -I review/prior_close_jobs.py     # 68,697 jobs; Colab steps in its docstring
PRIORRAW=/tmp/tfmdated/prior/vm_out PRIORJOBS=/tmp/tfmdated/prior/jobs_prior.parquet python3 -I review/prior_close_skew.py
python3 -I review/decision_close.py && python3 -I review/pick_score_prebuy.py && python3 -I review/pick_score_close.py
python3 -I review/plus5r_live_label.py
```

`analyze.py` § 8 reads PR 738's round-4 table (`/tmp/tfm4chk/swf.csv.gz`, rebuilt from the frozen round-4 parts in `/mnt/project-files/frozen-research-data/timesfm`) only for the
survivor-name split. Outputs: `knowledge/timesfm_dated/*.csv` (doses and slices gzipped).
