# ATRP sensitivity study (2026-12-04)

> **Preliminary research, not app copy.** 89 pick dates (2026-06-25 to 2026-12-03), overlapping
> 10-session windows (closer to ~9 independent reads), a stretch where the whole pick pool lost
> money. By owner directive (CLAUDE.md § The app shows facts, not advice) none of this appears
> in the PWA: the app shows the raw ATRP numbers and the owner decides.
>
> Comparison page: `planning/mocks/atrp-sensitivity-2026-12.html` (also published as a private
> Artifact). Reproduce: `knowledge/investigations/atrp-sensitivity/README.md`.
> Follows up `knowledge/atrp-regime-study-2026-12.md` (PR #457's study).

## Headline

- **The 21-session streak is the only ATRP setting that holds up, and it's smaller than first
  reported.** Picks with ATRP above their own 50-day average for 21+ sessions lagged the same
  day's picks by **−1.2pp over 10 sessions with one number per date** (−3.3pp per event), and
  lagged on 59% of dates. A random flag of the same size scores −0.53..+0.56pp per date.
- **It's about zero since September.** Jun–Aug −2.5pp, Sep–Dec +0.4pp.
- **The 1.2× ratio shows no edge** once each date counts once: +0.5pp, lagging on 42% of dates.
- **Bigger lead outside ATRP:** picks in the top 20% by 20-day return lagged on 70% of dates,
  −1.6pp per date, in both halves. Focus's `atr_ext_50` penalty catches little of it (runners
  with extension < 2.5 lag −2.5pp per date). Untested against the `analyze_signals.py --compare`
  harness. Tracked: SPRINT ATRP-RUN20 / GitHub issue.

Why per event and per date differ: a few dates had 30+ flagged names that all fell together.
Per event those dates count 30 times; per date once. Per date is the fairer read.

## Method

- Universe: every unique (date, ticker) in `data/picks/picks.csv`: 21,167 usable events,
  1,523 tickers (4 of 1,576 failed to fetch). Yahoo daily bars, 2 years.
- Spread: forward log return minus the mean of all picks on the same date (no count-dependent
  gain, no compound-then-subtract; see `knowledge/alpha-study-working-agreement.md`).
- Reported per event, per ticker, per date; % of dates the flagged names lagged; SPY above/below
  its 50-day SMA; Jun–Aug vs Sep–Dec halves; "skip gain" = pool improvement from dropping the
  flagged names. Random-flag control: 300 draws at the same prevalence.

## Results, 10-session hold (pp vs same-day picks)

| Rule | Share | Per event | Per ticker | Per date | Lag % dates | Jun–Aug | Sep–Dec | Skip gain bp |
|---|---|---|---|---|---|---|---|---|
| Ratio ≥ 1.2 | 4.1% | −2.08 | −1.21 | +0.51 | 42 | −1.27 | +2.76 | 15 |
| Ratio ≥ 1.3 | 1.9% | −3.12 | −1.69 | −0.38 | 51 | −1.84 | +1.96 | 10 |
| Ratio vs pre-run ≥ 1.3 | 3.9% | −3.64 | −3.12 | +0.09 | 54 | −3.05 | +4.36 | 24 |
| Streak ≥ 10 | 10.4% | −1.38 | −1.93 | +0.04 | 50 | −1.34 | +1.75 | 34 |
| Streak ≥ 15 | 7.3% | −2.20 | −2.45 | +0.20 | 48 | −1.77 | +2.66 | 32 |
| **Streak ≥ 21** | 4.6% | −3.33 | −3.40 | **−1.22** | 59 | −2.51 | +0.38 | 27 |
| Streak ≥ 25 | 3.5% | −4.24 | −4.15 | −1.57 | 59 | −3.20 | +0.45 | 24 |
| Streak ≥ 30 | 2.4% | −4.54 | −3.98 | −1.05 | 53 | −3.34 | +2.09 | 15 |
| Streak ≥ 21 & ratio ≥ 1.2 | 1.7% | −5.10 | −4.12 | −1.64 | 50 | −2.77 | +2.47 | 14 |
| Streak ≥ 21 & pre-run ≥ 1.3 | 2.4% | −5.51 | −5.41 | −2.90 | 62 | −3.92 | +0.13 | 22 |
| Streak ≥ 21 counted at 1.05× avg | 1.9% | −4.33 | −4.56 | −2.37 | 62 | −2.95 | −0.19 | 14 |

Streak bands, per date: 0: +0.22 · 1–5: +1.49 · 6–10: +1.81 · 11–15: +1.04 · 16–20: +1.80 ·
21–30: −1.34 · 31–45: −1.00 · 46+: −3.35 (71 events).

5-session hold points the same way, smaller: streak ≥ 21 −0.66pp per date, ratio ≥ 1.2 −0.05pp.

## Tunable settings

| Setting | Tested | Streak ≥ 21 (or scaled equivalent), per date | Read |
|---|---|---|---|
| ATR period | 10 / 14 / 20 | −0.82 / −1.22 / −0.43 | 14 is best and matches Finviz |
| Average window | 20 / 50 / 100 | +0.79 (≥8) / −1.22 / −2.22 (≥42) | 20 erases it; 50 fine |
| Streak margin | > 1.00× / > 1.05× avg | −1.22 / −2.37 | sharper, half the names |
| Earnings-gap proxy | streak began with ≥ 2 ATR gap | 63 events | not the driver |

## Is the streak just "extended"? No, it's a different group

- Streak ≥ 21 names: median 20-day-return percentile 0.30 (pool 0.50); median `atr_ext_50`
  0.45 (pool 1.88). They're mostly not extended.
- Streak ≥ 21 and not extended / not top-volatility: −0.44pp per date. Streak ≥ 21 and
  (extended or top-volatility): −3.48pp per date, 266 events.

| Simpler filter | Share | Per date | Lag % dates | Jun–Aug | Sep–Dec | Skip gain bp |
|---|---|---|---|---|---|---|
| Top 20% 20-day return | 20.2% | −1.63 | 70 | −1.30 | −2.03 | 42 |
| …and `atr_ext_50` < 2.5 | 4.2% | −2.51 | 56 | −2.82 | −2.14 | 14 |
| Top 7% absolute ATRP that day | 7.2% | −2.56 | 55 | −3.65 | −1.22 | 20 |
| `atr_ext_50` ≥ 4 | 17.1% | −0.74 | 65 | −0.03 | −1.59 | 9 |

## What was decided

- PWA shows ATRP, ratio, streak and pre-run average as plain facts: no chip, no threshold, no
  sizing note (owner directive 2026-12-05). `ATRP_ELEVATED_RATIO` removed.
- No Focus penalty from ATRP (ATRP-FOCUS closed): per-date effect −1.2pp, about zero since
  September, skip gain 0.27pp.

## What would change the conclusion

- Streak ≥ 21 lagging clearly again on new dates (re-run this harness; SPRINT ATRP-RECHECK).
- The 20-day-run lead failing the head-to-head against simpler top-N baselines (ATRP-RUN20).
