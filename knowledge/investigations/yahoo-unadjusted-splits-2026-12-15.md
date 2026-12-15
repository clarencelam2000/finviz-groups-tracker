# Yahoo unadjusted splits: measured, and fixed at the source (SPLIT-ADJ, 2026-12-15)

## The problem

Yahoo's v8 chart endpoint sometimes leaves a split unadjusted: bars before the split stay on the
old share basis. Every reader that spans the split goes wrong:

- EMBJ 4:1 (2026-11-16): $78.73 → $18.90 overnight. The app's ATRP read 12.2% (true ~3.5%),
  its 21EMA sat far above price, the Lookup chart was broken.
- SPWR 1:35 reverse (2026-11-18): $0.097 → $4.19. The radar counted it as +15%/10d (RADAR-BAD-BARS)
  and its basket index moved +67% in a day before the median fix (THEME-RANKS).

Earlier band-aids: the radar basket index moved from mean to median (THEME-RANKS); research
scripts rescale when Finviz and Yahoo prices disagree (`SPLIT_TOLERANCE`, `BAR_SCALE_TOLERANCE`);
PRICE-BREAK / PRICE-BREAK-PY cut every history at any one-day move beyond 2.5×.

## What Yahoo actually serves

Asked with `&events=split`, the payload lists every split (`events.splits`: date, numerator,
denominator), **including the ones whose prices it left unadjusted**. So the split itself is
known exactly; only the prices are on two bases.

## Measurement (2,584 tickers × 2 years, fetched 2026-12-15)

Universe: every radar member (industry + theme members), ~200 ETFs, every ticker picked since
October. Script in the session scratchpad (not kept); rerun = fetch with `range=2y&events=split`
and run `yahoo_splits.clean_chart` over each payload.

| | Count |
|---|---|
| Listed splits | 126 |
| Already adjusted by Yahoo | 122 |
| Left unadjusted | 4: EMBJ 4:1, SPWR 1:35, and two stock dividends (OUT 0.976, SCCO 1.008) |
| One-day moves > 2.5× with no listed split | 24 |

The 24 unlisted jumps, by volume on the jump day vs the median of the 20 sessions before:

- **Real news, 17:** ABVX (56× share volume), AUID, BIRD, BMNR (1,811×), CODI, HBNB, KOD, MAAS,
  MRNA (39×, +177% on 2026-08-19), MVST (12.8×), NVTS, PRAX, RGC, RXT, SANA, STKH, XNDU.
  Share volume 12.8×–7,654×, dollar volume ≥ 4.6×.
- **Bad data or split artifacts, 7:** AGXI ×3 (sat at $9.50 / $1 on zero volume for weeks, then jumped: stale quote),
  WBX (×19.4 on 0.1× volume: an unlisted reverse split), CDLR (−71% on 2.3× share / 0.66× dollar
  volume: unlisted split or distribution), EMBJ's own jump bar (its split day has a null close,
  so the jump shows on the next bar; the listed split fixes it), MFP (a one-bar zero-volume start).

**The old 2.5× rule cut the history of all 17 real news moves.** Live check on 2026-12-15: the
app's Lookup card for MRNA said "likely an unadjusted split" and started its chart at 8/19 (83
sessions, no 200MA).

## The fix

One cleaner, `scripts/yahoo_splits.py` (`clean_chart`), JS twin in the worker + PWA:

1. **Apply listed splits Yahoo left unadjusted.** r = first open on/after the split date ÷ last
   close before it. Applied when |ln(r·factor)| < 0.5 × |ln r| (clearly on the old basis).
   Splits moving the price < 1.2× are skipped: a normal day's move hides the basis, and the ones
   seen were ≤ 3%. Prices before ÷ factor, volume × factor. Idempotent: once Yahoo fixes its data,
   nothing more is applied.
2. **Cut only bad-data jumps.** A > 2.5× move with no listed split is kept when its day's share
   volume AND dollar volume are ≥ 3× the prior 20-session median. Otherwise (stale quote: ≥ half
   the 20 sessions with no volume; unlisted split: dollar volume flat) the history starts at the
   jump. No volume at all → cut (the old behaviour).

Result over the same 2,584 tickers: 2 splits applied (EMBJ, SPWR), 4 cuts (AGXI, CDLR, MFP, WBX),
0 cuts on real news. EMBJ's Lookup now reads ATR 3.5% with a full year, 21/50/200MA.

## Where it runs

| Reader | Step 1 (splits) | Step 2 (cut) |
|---|---|---|
| `price_history` (close_spark, ATRP, 21EMA reclaim level) | ✓ | ✓ |
| `theme_radar` → radar counts, leaders, basket idx; `basket_etfs`, `etf_board` | ✓ | ✓ |
| worker `/bars` → PWA Lookup / card charts / chart flipper | ✓ (worker) | ✓ (PWA) |
| `archive_bars` (30m/5m archive), `bars_scoreboard`, `analyze_r_expectancy` | ✓ | — |
| `theme_breadth` (Yahoo spark: no events, no volume) | — | — |

## Limits / open

- **theme_breadth** can't see split events (spark endpoint). One unadjusted name moves one
  basket's % above 21EMA by ≤ 1/n for ~21 sessions. Tracked: SPLIT-ADJ-BREADTH.
- **Unlisted 2:1 splits** (×0.5, under the 2.5× line) are not caught. None seen in the sample.
- The 3× volume line sits in a wide measured gap (bad data ≤ 2.3×/1.9×, news ≥ 12.8×/4.6×) but
  comes from 24 cases.
- Archived 30m/5m files written before a later split stay on the old basis (write-once); the
  scoreboard's `BAR_SCALE_TOLERANCE` rescale still handles that.
