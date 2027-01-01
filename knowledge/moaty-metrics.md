# Moaty Metrics — Derived Layer Inventory

> What makes this project different from reading Finviz directly: a daily
> derived layer that tracks *change* and *consistency* in rankings over time.
> Plain Finviz shows today's numbers; we show trajectory, conviction, and
> breadth. This file is the source of truth for those metrics — and for the
> in-app "Why this matters" glossary copy.
>
> **Kept in sync with the in-app Guide.** The `GUIDE` constant in
> `docs/index.html` copies the **User one-liner** lines below *verbatim*, and the
> Streamlit dashboard (`dashboard/app.py`) parses them from this file at runtime.
> If you edit a one-liner here, edit the matching `GUIDE` entry too (and vice-versa).
> `tests/test_guide_releases.py::test_guide_one_liners_match_metrics_md` enforces it.

All derived metrics live in `data/*/deltas.csv` and are produced by
`scripts/compute_deltas.py`. `perf_*` raw values live in `data/*/snapshots.csv`.

| Metric | Where | What it is |
|--------|-------|-----------|
| `momentum_score` | deltas.csv | 0–1; avg percentile rank across 6 perf timeframes (week → YTD) |
| `momentum_confirmed` | deltas.csv | momentum_score × rank_agreement; strength gated by consistency |
| `momentum_accel` | deltas.csv | change in momentum_score over 10 sessions; positive = building |
| `regime_short_long` | deltas.csv | short-horizon minus long-horizon percentile; positive = emerging |
| `rank_trend_slope` | deltas.csv | negated LS slope of rank_ytd over 10 sessions; positive = improving |
| `rank_*` | deltas.csv | rank 1 = best performer per timeframe (week/month/…/ytd) |
| `rank_*_delta_Nd` | deltas.csv | rank change vs N sessions ago (N = 5, 10, 20, 50); positive = improved |
| `perf_*_delta_Nd` | deltas.csv | raw perf change vs N sessions ago (acceleration signal) |
| `rank_agreement` | deltas.csv | 0–1; how tightly month/quarter/half ranks cluster |
| Sustained Strength | derived view | top-N in rank_month AND rank_quarter AND rank_half |
| All Green / Breadth | derived view | perf positive across the checked timeframes |
| **Rank Floor** | client-side (Phase 1) | worst rank across month/quarter/half |
| Participation | data/themes/breadth_recent.json | % of an industry's largest $1B+ stocks above 21EMA / 10SMA; thrust + broad thrust computed client-side |
| Theme radar | data/themes/radar_recent.json | per industry/theme: 3-day bursts, volume surges, +15%/10d names, Leading/Mediocre/Lagging by 50/150 EMA; waves computed client-side |

---

## momentum_score
- **Source:** `compute_momentum` (`scripts/compute_deltas.py`).
- **Formula:** mean of `(n - rank_x) / (n - 1)` across week/month/quarter/
  half/year/ytd, where `n` = groups with non-null values. All-NaN columns
  excluded. Range 0.0 (worst) – 1.0 (best); single-row → NaN.
  Day excluded from scoring — too noisy (one session swings the score ~14%).
- **Signals:** broad strength across durable timeframes at once.
- **User one-liner:** "How strong this group is across every timeframe at once,
  from 0 to 100%."

## rank_* (rank_week, rank_month, rank_quarter, rank_half, rank_year, rank_ytd)
- **Source:** `compute_ranks` (L143); `rank(ascending=False, method='min',
  na_option='bottom')`. Rank 1 = highest % gain. Derived, never scraped.
- **User one-liner:** "Where this group places among all groups for a given
  timeframe — #1 is the best performer."

## rank_*_delta_Nd (N = 5, 10, 20, 50)
- **Sign convention:** `rank_prior - rank_today`; positive = improved (rose in
  ranking). NaN until enough history exists. N is in **trading sessions**, not
  calendar days (defined in `scripts/delta_config.py` `LOOKBACK_WINDOWS`).
- **User one-liner:** "How many spots this group moved up (+) or down (−) over
  the last N trading sessions."

## perf_*_delta_Nd
- Raw performance change vs N trading sessions ago — basis for an acceleration
  hint (▲▲ accelerating / ▼ fading). Surfaced on the Today tab's expanded card
  as the "vs 20d ago" context row (wk and YTD perf change over ~1 month).
- **User one-liner:** "How much this group's own return has changed versus N
  trading sessions ago — positive means it's performing better than it was."

## rank_agreement
- **Source:** `compute_rank_agreement` (L183). Converts month/quarter/half
  ranks to percentiles and measures how tightly the three cluster. 1.0 = all
  three timeframes agree on standing; 0.0 = max disagreement. NaN if n ≤ 1.
- **Signals:** a high score *alongside* a high momentum_score = trend confirmed
  across timeframes, not a recent flash.
- **User one-liner:** "How much the 1-, 3-, and 6-month rankings agree — high
  means a consistent trend, not a one-week pop."

## momentum_confirmed
- **Source:** `df_today["momentum_confirmed"] = df_today["momentum_score"] * df_today["rank_agreement"]`
  (`scripts/compute_deltas.py`). Product of two 0–1 scores; range 0–1.
- **Signals:** high only when the group is *both* broadly strong (high momentum_score)
  *and* that strength is consistent across timeframes (high rank_agreement). A strong
  momentum_score with low rank_agreement (e.g. one outlier timeframe dragging up the
  average) will produce a low confirmed score.
- **User one-liner:** "Momentum filtered by consistency — high only when the group is
  strong across timeframes AND those timeframes agree."
- **Lookup tab:** the largest single weight (0.30) in the Lookup SIGNAL card composite
  (`groupSignal()` in `docs/index.html`) — see `rs_confirmed` below for the pairing.

## regime_short_long
- **Source:** `compute_regime()` (`scripts/compute_deltas.py` L249). Short-horizon
  percentile mean (`perf_week`, `perf_month`) minus long-horizon percentile mean
  (`perf_quarter`, `perf_half`, `perf_year`). Range roughly [−1, 1]. NaN if either
  bucket is unavailable.
- **PWA thresholds:** `REGIME_THRESHOLD = 0.15` in `docs/index.html`. Values above
  threshold → Emerging bucket (emerald); within ±threshold → Established; below
  negative threshold → Fading (red).
- **Signals:** positive = recently outperforming relative to its own long-term average
  (an emerging or re-accelerating leader); negative = recently underperforming relative
  to its own trend (a fading leader).
- **User one-liner:** "Whether this group is gaining (+) or losing (−) momentum
  relative to its longer-term trend — positive means recently accelerating."

## momentum_accel
- **Source:** `df_today["momentum_accel"] = momentum_score_today - momentum_score_prior`
  where prior is `ACCEL_WINDOW = 10` trading sessions ago (`scripts/compute_deltas.py`
  L379–391; `ACCEL_WINDOW` in `scripts/delta_config.py`). NaN if fewer than 10
  sessions of history exist.
- **PWA thresholds:** `ACCEL_STRONG = 0.08` and `ACCEL_SLIGHT = 0.02` in
  `docs/index.html`. |accel| > ACCEL_STRONG → double arrow (▲▲/▼▼); > ACCEL_SLIGHT →
  single arrow (▲/▼); within ±ACCEL_SLIGHT → no badge.
- **Signals:** positive = momentum is building over the last 10 sessions; negative =
  momentum is fading. Captures *rate of change*, not absolute level.
- **User one-liner:** "How fast this group's momentum is building (+) or fading (−)
  over the last 10 trading sessions."

## rank_trend_slope
- **Source:** `compute_rank_trend_slope()` (`scripts/compute_deltas.py` L266). Negated
  least-squares slope of `rank_ytd` over the trailing `SLOPE_WINDOW = 10` sessions.
  Negated because rank 1 = best: a falling rank number is improvement, so raw slope is
  negative when improving. NaN if fewer than 2 sessions of history exist.
- **PWA thresholds:** `SLOPE_STRONG = 0.05` and `SLOPE_SLIGHT = 0.01` in
  `docs/index.html`. |slope| > SLOPE_STRONG → double arrow (↑↑/↓↓); > SLOPE_SLIGHT →
  single arrow (↑/↓); within ±SLOPE_SLIGHT → `~` (flat).
- **Signals:** positive = rank_ytd has been trending upward (improving) consistently
  over 10 sessions; negative = trending downward. More reliable than a single-window
  delta because it fits a line to the full trailing window.
- **User one-liner:** "Whether this group's YTD ranking is on a consistent upward (↑)
  or downward (↓) trajectory over the last 10 sessions."

## Sustained Strength
- **Source:** dashboard view (`dashboard/app.py` L552). A group is
  "Consistently Strong" when it is top-N in `rank_month` AND `rank_quarter` AND
  `rank_half` simultaneously (weak = bottom-N in all three).
- **User one-liner:** "Strong across 1, 3, and 6 months at the same time — not
  just a recent flash."

## All Green / Breadth
- **Source:** dashboard view (`dashboard/app.py` L628). A group is "all green"
  when perf is positive across every checked timeframe. The dashboard currently
  checks `perf_week, perf_month, perf_quarter, perf_half, perf_ytd`.
- **PWA divergence (Phase 1):** the Lookup tab's green/All-Green signal gates on
  **month/quarter/half/ytd only** — week and day dots render but do not gate the
  green verdict (less intraday noise). See
  `knowledge/decisions/ADR-003-breadth-excludes-week.md`. This divergence is
  intentional and flagged for possible reconciliation.
- **User one-liner:** "Whether the group is positive across the major
  timeframes — all green means everything's trending up."

## Participation (THEME-BREADTH, 2026-12-10)
- **Source:** `scripts/theme_breadth.py` → `data/themes/breadth.csv` (history) and
  `breadth_recent.json` (PWA). Per Finviz industry: members = up to 40 largest stocks worth
  $1B+ (screener, weekly refresh); `pct_above_21ema` = % closing above EMA(21),
  `pct_above_10sma` = % above SMA(10).
- **Themes (THEME-BREADTH-THEMES):** the same columns for Finviz themes (`basket_type`
  `theme`, members in `theme_members.json`, PWA file `breadth_recent_theme.json`). A stock in
  more than `THEME_MAX_SHARED` (3) themes counts only in its `THEME_HOME_N` (2) home themes, the ones
  most of its Finviz sub-themes point to (THEME-HOME, 2026-12-18; before, it was dropped from all of them).
- **Thrust / broad thrust:** computed in the PWA (`PART_*` constants), never stored. Research:
  `knowledge/theme-breadth-overheat-2026-12.md`.
- **User one-liner:** "How many of an industry's biggest stocks are trading above their 21-day
  and 10-day averages right now, as a percent."

## Theme radar (THEME-RADAR, 2026-12-14)
- **Source:** `scripts/theme_radar.py` → DERIVED `data/themes/radar_recent.json` (rebuilt each
  run, last 130 sessions). Same baskets as Participation. Per basket and session, counts of
  members that: **burst** (avg $ volume ≥ $100M/day over 20 sessions, +4% or more vs the close 3
  sessions back, close above EMA(21)); **surge** (volume ≥ 2× the prior 50-session average, up
  close); **bonde** (+15% or more over 10 sessions); **lead** / **lag** (close above / below both
  EMA(50) and EMA(150); mediocre = the rest). Plus an equal-weight basket index and today's
  per-name facts.
- **Waves:** computed in the PWA (`RADAR_*`, `radarFacts()`): a burst day = 3+ bursting names;
  burst days under 20 sessions apart are one wave. Never stored.
- **Origin:** the "fast scan" (3+ liquid names +4% in 3 days above the 21-day MA), Martin Luk's
  Leading/Mediocre/Lagging lists, Pradeep Bonde's 15%-in-10-days scan and Oliver Kell's volume
  clustering. Our own measurements: `knowledge/theme-radar-study-2026-12.md` (research only).
- **User one-liner:** "How many of a group's largest stocks are moving together today: 3-day bursts, volume surges and 15% runs, and how many sit above their 50 and 150 EMAs."

## Theme ranks (THEME-RANKS, 2026-12-14)
- **Source:** the radar's basket index (`radar_recent.json` `baskets.<kind>.<name>.idx`), computed
  in the PWA (`basketRankSeries()` / `basketRankRows()`, `THEME_RANK_*`). Never stored.
- **Return:** idx[t] / idx[t − W] − 1 for W = 5 / 21 / 63 sessions. Since THEME-RANKS the index
  compounds the **median** member's daily move (was the mean, which one unadjusted reverse split or
  stale quote could swing by 30+ points; see `knowledge/theme-ranks-2026-12.md`).
- **Rank:** 1 = best among baskets with ≥ `THEME_RANK_MIN_NAMES` (5) priced stocks today; ties
  share the better rank. Change = rank N sessions ago − rank now (positive = up), N = 5/10/20.
- **Limits:** today's member lists for the whole window (survivorship); equal-weight, so it reads
  the typical stock, not the cap-weighted group Finviz reports.
- **User one-liner:** "Where each Finviz theme (or industry) ranks by the return of its largest stocks, and how far that rank has moved. Finviz itself ranks industries, not themes."

## Group detail (GROUP-DETAIL, 2026-12-18)
- **Source:** computed in the PWA from `radar_recent.json` (basket `idx`, counts, name facts) and
  `breadth_recent*.json` (`groupDetailModel()`, `groupDetailMembers()`, `GD_*` constants). Never stored.
- **Chart:** basket return since the view's first session; rank by 21-session `idx` return
  (`GD_RANK_WIN`); % above 21EMA (10SMA dotted), thrust / broad-thrust marks from `PART_*`.
- **Stocks:** today's radar name rows split by close vs 21EMA, sorted by RS rating; "near" =
  |close − 21EMA| ≤ `GD_NEAR_MA_ATR` (0.5) ATR.
- **Heat maps:** Participation = % above 21EMA per session; Ranks = rank scaled to 0–100.
- **User one-liner:** "Tap a Participation or Ranks row: the group's return, rank and % above 21EMA on one chart, and which of its stocks sit above or below the 21EMA."

## Closest ETFs (BASKET-ETF, 2026-12-15)
- **Source:** `scripts/basket_etfs.py` → DERIVED `data/themes/basket_etfs.json` (rebuilt each
  evening in `theme_breadth.yml`). For each radar basket, Pearson r and beta of each liquid ETF's
  daily % moves vs the basket index's (`idx`, median member) over `ETF_CORR_SESSIONS` (60), needing
  `ETF_MIN_OVERLAP` (50); top `ETF_TOP_N` (3) kept, plus SPY's r. Universe = hand-kept
  `ETF_UNIVERSE` (~250 in `ETF_GROUPS`, widened 2026-12-15), kept if avg $ volume ≥ `ETF_MIN_DOLLAR_VOL_M`
  ($5M/day; ~200 pass). Ties at 2 decimals go to the more-traded ETF. Schema 2 adds per ETF its
  `kind` and `tracks` (top `ETF_TRACKS_N` baskets by r), read by Lookup on an ETF.
- **Display:** PWA `basketEtfFit()` lists an ETF only when r ≥ `BASKET_ETF_MIN_R` (0.8) and r > SPY's r.
- **Limits:** correlation of daily moves, not holdings overlap; a fit can break when an ETF's
  holdings or the group's leaders change. Basket is equal-weight, ETFs are mostly cap-weighted (β ≠ 1).
- **User one-liner:** "The ETFs whose daily moves most closely matched this industry's or theme's largest stocks over about 3 months, with how closely (r) and how much they moved per 1% (β)."

## RS line on the Lookup price chart (PRICE-CHART, 2026-12-15; RS-LINE-LEAD / RS-LINE-RADAR, 2026-12-16)
- **Source (chart):** the ticker-lookup worker's `GET /bars` (Yahoo, 1 year of daily bars) for the symbol and SPY.
- **Formula (chart):** PWA `rsLineSeries()`: close ÷ SPY's close on the same date (no SPY bar → gap). A
  session is a new high when its RS value is at or above every earlier one in the pull, once
  `RS_LINE_MIN_SESSIONS` (21) values exist. `lead` = a new RS high while the close is below its own
  highest close so far in the pull (blue dot, "before price"). Caption and tap read show
  `rsLineChange()` = % change of the line since the first session in view.
- **Source (radar):** `scripts/theme_radar.py` `rs_line_flags()` over the radar's 2 years of bars for
  ~2,300 $1B+ group members and `RS_BENCH_SYMBOL` (SPY, fetched once): name field `rsl` = % below
  the line's 252-session high (0 = at a high), counts `rsl` / `rslp` (at a high, close not at its
  52-week closing high) per basket, `rsl_names` {high, lead} in `radar_waves.json`.
  Read by Themes → Leaders (toggles, dots on chips), Picks rows (chip), Today (count), Lookup.
- **Benchmark + average (chart, RS-LINE-BENCH / RS-LINE-MA, 2026-12-16):** the strip's benchmark button
  cycles `RS_BENCH_KINDS`: SPY, the sector SPDR (`SECTOR_ETFS`), the industry's closest ETF
  (`basketEtfFit` best in `basket_etfs.json`), or any ticker typed with + (CHART-COMPARE), saved under `RS_BENCH_KEY`; `rsBenchChoices()` skips any
  the symbol lacks or that is the symbol itself. Dashed line = `rsLineEma()`, EMA(`RS_LINE_EMA` 21)
  of the line on the whole pull; caption says above/below it. The radar's facts stay vs SPY.
- **Limits:** price return only (no dividends). The chart's high is a 1-year-pull high; the
  radar's is a 252-session high on 2 years of data, so the two can differ for a few sessions.
  Display only, never a Focus input.
- **User one-liner:** "The price divided by SPY's, drawn under every chart. Rising = beating SPY. Teal dot = a 1-year high; blue dot = a high while the price is still below its own high."

## vs SPY today (RS-TODAY, 2026-12-16)
- **Source:** Picks live (PICKS-LIVE, 2026-12-29): the stock's and SPY's live Yahoo quotes. Fallback: `scripts/collect_morning.py` scrapes `MORNING_BENCH_TICKERS` (SPY, QQQ)
  in their own screener request right after the card scrape (the screener drops ETFs from a list that
  also holds stocks) → DERIVED `data/picks/sessions/<session>_bench.json` (date, collected_at, each
  ticker's Finviz Change and Price). Picks: SPY's `perf_day` from `benchmark/snapshots.csv`.
- **Formula:** PWA `vsSpyToday(change, date, bench)` = the row's day % − SPY's day %, in points; null
  when the bench file is for another date or has no SPY. Open row and sort `vs_spy` on Picks live (no read last), pick filter `minVsSpy` over `vsSpyTf` (RS-TF: 1D/1W/1M, default 1M; `vsSpyMulti()` gives `_vsSpyW`/`_vsSpyM` = Perf Week/Month − SPY's on the same EOD date; 1D = `_vsSpy`).
  Same release: pick filter `rsl` (RS line high / before price, from `pickRsLine`), RS line chip on
  Positions cards.
- **Limits:** a single moment (10:05 / 15:30 / the close), not a trend; a points gap, not a ratio
  (fine for a day). No file before the first run after this ships → no row, no sort pill.
- **User one-liner:** "Your stock's move today minus SPY's, in points, read minutes apart at most. +2 pts = it is up 2% more than SPY (or down 2% less) at that moment."

## ETF board (ETF-BOARD, 2026-12-15)
- **Source:** `scripts/basket_etfs.py` `build_board()` → DERIVED `data/themes/etf_board.json` (same
  run): the last `ETF_BOARD_SESSIONS` (84) SPY session dates and each liquid ETF's closes on them,
  plus `a21`/`a50`/`a200` (last close above EMA(21) after 63 closes / SMA(50) / SMA(200)) and `h52`
  (% below the 252-session closing high), `kind` from `ETF_GROUPS`, Yahoo fund name.
- **Display:** Themes → ETFs. PWA `etfBoardRows()` ranks the pill's set by close-to-close return over
  `THEME_RANK_WINDOWS` with rank change vs `THEME_RANK_BACKS` (same `basketRankSeries` as Ranks);
  vs SPY = return − SPY's; ≈ = best `etfTracks()` group. "Closest to a group" = ETFs `basketEtfFit` lists.
- **RS line (RS-LINE-ETF, 2026-12-16, board schema 2):** `rs_facts()`: ETF close ÷ SPY close over the
  1-year pull; `rsl` = % below the line's `BOARD_HIGH_SESSIONS` high (0 = at it), `rse` = line above its
  EMA(21); null under `BOARD_RS_MIN_BARS` (200) values and on SPY's own row. PWA: `RS` trend label,
  ● RS high (blue = before price: `h52` > 0, `etfRsState()`), Sort → RS high (closest to the high first).
- **Limits:** price return (no dividends); cap-weighted funds vs the equal-weight baskets.
- **User one-liner:** "Sector, industry, theme, country and commodity ETFs ranked by return, how far each rank moved, and whether each sits above its 21EMA, 50 and 200-day averages."

## ETF rotation chart (ETF-CHARTS, 2026-12-15)
- **Source:** `data/themes/etf_board.json` closes (no new data). PWA `rotationPoints()`: RS = close ÷ SPY
  close; RS-Ratio = 100 × EMA(RS, `ROTATION.ema` 10) ÷ SMA(RS, `ROTATION.sma` 40); RS-Momentum = 100 ×
  RS-Ratio ÷ RS-Ratio `ROTATION.mom` (5) sessions earlier; tail = `ROTATION.tail` (5) points `ROTATION.step`
  (5) sessions apart.
- **Display:** Themes → ETFs → Show: Rotation. Sectors pill = the 11 SPDR sector funds (`ROTATION.sectors`);
  any other set = the first `ROTATION.max` (12) rows of the list in its current sort, except Sort → Rank on a
  bigger set = the 6 best and 6 worst by return (`rotationPick`, ETF-CHARTS-2: the top 12 were nearly all
  Leading). Tail fades from oldest to today. Tap a dot → highlight it alone + a strip that opens Lookup; the dot
  again → show all (same as vs Mkt → Map, ROT-SHARED). Axes fit the dots.
- **Limits:** an open approximation, not the licensed JdK RRG; the scale is relative to the dots shown
  (axes fit the drawn set), so distances aren't comparable between two sets.
- **User one-liner:** "Where each ETF sits vs SPY: right = its relative strength is above its own recent average, up = that lead is growing. The tail shows the path over the last 5 weeks."

## Group vs its ETFs chart (ETF-CHARTS, 2026-12-15)
- **Source:** `radar_recent.json` basket `idx` (median stock) + `etf_board.json` closes on the dates both
  hold. PWA `etfBasketOverlay()` / `overlayLines()`: % change since the first of the last
  `ETF_OVERLAY_SESSIONS` (63) sessions where every line is priced; 1M (21, default) / 3M pills
  (`ETF_OVERLAY_WINDOWS`). Legend: each line's change + each ETF's gap to the group in points (`overlayGaps`).
- **Display:** Radar row detail and Lookup Inside (the group, its Closest ETFs, SPY dashed), Lookup on an
  ETF (the ETF, the group it tracks best, SPY). No Guide entry of its own: it sits under Closest ETFs.
- **Limits:** the basket line has no dividends or fees; ETFs are mostly cap-weighted, the basket equal-weight.

## Leaders — bottom-up screen (LEADERS, 2026-12-15)
- **Source:** `scripts/theme_radar.py` (radar schema 4) adds per stock `rs`, `tt`, `h52`, `nh` to
  `radar_recent.json` `names`, and per basket per session `tt` (passing), `tt_n` (members with a
  year of prices) and `nh` (new 52-week closing highs). The PWA screens in `leaderPass()` and
  groups in `leaderGroups()` (Themes → Leaders); constants `TT_*`, `RS_*`, `LEADERS_*`.
- **Trend template:** Minervini's 8 criteria (close > SMA150 & SMA200; SMA150 > SMA200; SMA200 >
  its value 21 sessions back; SMA50 > SMA150 & SMA200; close > SMA50; close ≥ 1.30 × 52-week low;
  close ≥ 0.75 × 52-week high; RS ≥ 70). 52-week high/low from closes, not intraday.
- **RS rating:** 2 × r63 + r126 + r189 + r252 (% returns), percentile among every stock the radar
  prices that day × 99, min 1. Universe = the radar's $1B+ members (~2,300), not the whole market.
- **Market line:** sum of the industry counts (a stock sits in one industry only).
- **Limits:** today's member lists (survivorship); a stock needs 273 sessions of prices before it
  has a read; one bad Yahoo bar can move one stock's SMAs (not the group).
- **User one-liner:** "Bottom-up: screen the stocks first, then see which industries and Finviz themes they bunch up in, the way Minervini reads where leading stocks cluster."

## Your screens — MA distance, radar ranges, saved scans (SCREEN-EXT / SCREEN-SCANS, 2026-12-17)
- **Source:** radar schema 6 adds per stock `c`, `atr` (Wilder 14), `adr` (20-session ADR %, mean
  (high − low) ÷ close, the Top RS checklist's formula), `e9`, `e21` (blank under 63 closes), `s50`,
  `s10`, `s200`, `dh` (sessions since the 52-week closing high), `ins` (inside day), `nr7`, `stk`
  (10 SMA > 21 EMA > 50 SMA > 200 SMA) (`level_facts()` in `scripts/theme_radar.py`). The PWA's SCREEN core
  (`screenExtValue`, `screenExtPass`, `screenRangePass`, `scanAdvance`) applies them on Picks/Morning
  filters (`passesPickFilters`) and Themes → Leaders (`leaderPass`).
- **Distance:** (price − MA) ÷ ATR, or (price ÷ MA − 1) × 100; negative = below. Leaders: radar close
  and levels. Picks/Morning: 20/50 SMA from Finviz (same as before), 9/21 EMA and 10/200 SMA from the
  radar's last close against the card's price; when that close is one session before the price's
  date the EMAs are rolled forward one session with the price (e + 2/(span+1) × (P − e)); the SMAs
  can't be and stay at the radar's close. ATR = Finviz's, else the radar's.
- **Lists and last bar:** Luk lists any-of; last-bar facts (inside day, NR7, the stack) all-of.
- **Scans:** saved Leaders screens per device; "new" = matched on the latest radar date and not on
  the last radar date the scan was opened (stays all that day). Today lists them.
- **Limits:** a rolled EMA treats the live price as the close; 10/200 SMA on Picks are a session old
  until the radar lands (~22:00 ET); ~2,300 radar names, so a pick outside the radar fails a radar MA
  or radar-range filter (the Picks count line says how many).
- **User one-liner:** "Your own limits: distance from the 9 or 21 EMA or the 10, 20, 50 or 200 SMA in ATRs or %, plus radar ranges, lists and last-bar facts. Save a Leaders screen as a scan."

## Tested lists as Leaders filters (SCREEN-TESTED-LISTS, 2026-12-28)
- **Definition:** switches in Themes → Leaders for the radar's nightly lists (`SCREEN_TESTED`), by the same rule as each list's own card.
- **Counts:** "5 of 14" = 5 of the 14 on the list also pass the rest of the screen. "no list tonight" = that block didn't build; a saved scan using it waits.
- **User one-liner:** "Tonight's tested lists as filters in Themes → Leaders. A stock must be on every list you turn on (the two 50-day steps count as one), and pass the rest."

## Rank Floor (new — Phase 1, client-side)
- **Definition:** worst (numerically highest) rank across `rank_month`,
  `rank_quarter`, `rank_half`. "This group is never worse than #N over 1/3/6
  months."
- **Display:** "Top {floor} across 1/3/6mo"; optional band "#{best}–#{floor}".
- **Why month/quarter/half:** matches `rank_agreement` / Sustained Strength
  inputs for one coherent "sustained" story; avoids weekly/daily noise.
- **Status:** computed client-side in `docs/index.html` from existing columns;
  candidate for promotion to a `compute_deltas.py` column later. See
  `knowledge/decisions/ADR-002-rank-floor-metric.md`.
- **User one-liner:** "The best and worst of this group's 1-, 3- and 6-month
  ranks today. The worse one is its floor: low means strong on all three, not just one."
- **Display (LOOKUP-LABELS, 2026-12-14):** Lookup row "1/3/6mo ranks #best–#worst of N".
  The old one-liner said "the lowest it has dropped to", which read as a low point over
  time; it is today's worst of the three windows.

## Week rank chart (Lookup, LOOKUP-CHART 2026-12-14, client-side)
- **Source:** `rank_week`, `rank_month`, `rs_month`, `rs_new_high` from the full
  `deltas.csv` history (`groupRankRows` / `rankChartModel` / `rankSparkline` in `docs/index.html`).
- **Display:** fixed 1..n scale (rank 1 at top), shaded top quarter
  (`RANK_CHART_TOP_FRACTION` 0.25), 1M/3M/6M pills (21/63/126 sessions, choice saved),
  daily beat-S&P strip, tap to read a day, drag to measure the move between two days.
- **Radar row (RANK-CHART-RADAR, 2026-12-14):** industries only, from `radar_recent.json` /
  `radar_waves.json` (`rankChartBursts`): amber = burst day (`RADAR_MIN_NAMES` 3+ stocks bursting),
  ⚡ = first burst day after `RADAR_QUIET_SESSIONS` (20) quiet ones, same wave rule as the Radar view.
- **Participation panel (RANK-CHART-PART, 2026-12-14):** `breadth_recent.json` b21 via
  `groupParticipation` (`rankChartParticipation`): industry = its own basket, sector = member-weighted
  across its industries. Fixed 0–100, dashed `PART_THRUST_LO`/`HI` (30/70), ▲ = thrust day
  (industries only). Panel height `RANK_CHART_PART_PX` (36). Movers/Momentum cards show the newest
  value as "NN% >21EMA" (`cardPartText`).
- **User one-liner:** "Where this group's 1-week return has ranked among all groups each session. Higher on the chart is better; the shaded band is the top quarter."

## rs_day / rs_week / rs_month / rs_quarter / rs_half / rs_year / rs_ytd
- **Source:** `compute_for_group` (`scripts/compute_deltas.py`). Raw RS spreads:
  `group_perf_X − SPY_perf_X` per matching timeframe. SPY data from
  `data/benchmark/snapshots.csv`. NaN when SPY data is absent for that date.
- **Signals:** positive = outperforming S&P 500 over that horizon; negative = lagging.
  Zero = matched the market. Combines with momentum ranks to distinguish leaders that
  beat peers AND beat the market from leaders that merely beat weaker peers.
- **User one-liner:** "How much this group beat or lagged the S&P 500 over each
  timeframe — positive means it outperformed the market."

## rs_score
- **Source:** `compute_rs_score` (`scripts/compute_deltas.py`). Fraction of 6
  timeframes (wk/mo/qtr/6mo/yr/ytd) where the group's RS spread (group perf −
  SPY perf) is positive. Day excluded from scoring — too noisy (stored and
  displayed separately for the "held up on a down day" read). Score 1.0 = beating
  SPY in every counted horizon; 0.0 = trailing in all. This is an absolute signal
  — a rising tide lifting all groups does not inflate the score (unlike
  `momentum_score`, which is a cross-sectional peer rank).
- **PWA:** no longer displayed (replaced by `rs_strength` / `rs_quadrant`,
  RS-SPARSE 2026-12-02). Still an entry test for the emerging / accel / rs_new_high
  Picks buckets and fed to the AI prompt.
- **User one-liner:** "How broadly this group beats the S&P 500 across every
  timeframe at once, from 0 to 100%."

## rs_strength (PWA-computed, not a CSV column)
- **Source:** `rsStrength()` in `docs/index.html` (RS-SPARSE, 2026-12-02). Each RS
  spread `rs_X` is scaled to one month: `rs_X × sqrt(21 / trading days in X)` (week 5,
  month 21, quarter 63, half 126, year 252 — `RS_TF_DAYS`), then averaged over the
  available timeframes. YTD is excluded because its length changes through the year.
  A pure single-row function of columns already in `deltas.csv`, so it is computed in
  the app, not stored (`.claude/rules/data-pipeline.md` § Schema changes).
- **Why:** `rs_score` counts timeframes beating SPY (7 possible values), so +11pp and
  +0.1pp count the same. Ranking raw `rs_X` alone would just repeat the `perf_X` peer
  order (SPY is the same number for every group); the point of the SPY anchor is the
  zero line, which this keeps.
- **Known gap:** the sqrt-of-time scaling is an assumption (spreads growing like a
  random walk), not fitted to our data. Alternative: divide by each timeframe's
  cross-sectional spread that day (needs all groups → would belong in the pipeline).
- **User one-liner:** "How far this group is ahead of (+) or behind (−) the S&P 500, in percentage points, averaged across week to 1 year."

## rs_quadrant (PWA-computed, not a CSV column)
- **Source:** `rsQuadrant()` in `docs/index.html`. Recent side = mean month-scaled
  spread over week + month (`RS_SHORT_TFS`); long-term side = over quarter + half +
  year (`RS_LONG_TFS`). Leading = both > 0, Emerging = recent only, Weakening =
  long-term only, Lagging = neither. Replaces the vs Mkt Emerging / Fading split on
  `rs_regime_short_long`, which labelled about 25 groups a day as Fading while they
  were ahead of SPY on both sides (2026-12-01: 60 "Fading", of which 25 Leading).
- **Known gap:** pure sign at zero, no dead band, so a group sitting right on SPY can
  flip label day to day. No data yet on how often that happens.
- **User one-liner:** "Whether this group is ahead of the S&P 500 recently and long-term: Leading (both), Emerging (recent only), Weakening (long-term only), Lagging (neither)."

## rotation_map (PWA-computed, not a CSV column)
- **Source:** `renderRotationMap()` / `rotmapSeries()` in `docs/index.html` (ROTMAP,
  2026-12-14), vs Mkt tab → Map. Plots each group at (long-term, recent) month-scaled RS
  from `rsQuadrant()`, so the four corners are exactly the Leading / Emerging / Weakening /
  Lagging labels. Trail = the same point on earlier sessions from `deltaAll`:
  `ROTMAP_TRAILS` {5: every session, 10: every 2nd, 20: every 4th} (default
  `ROTMAP_DEFAULT_TRAIL` 10). Axis half-width = 95th percentile of |value|
  (`ROTMAP_AXIS_QUANTILE`) × 1.15 (`ROTMAP_AXIS_PAD`), floor 2pp (`ROTMAP_AXIS_MIN`);
  points beyond it are pinned to the edge, hollow. Industries "All" = dots only; a sector
  chip (from `finviz_sector_industry_map.json`) shows trails + names. Below the chart: groups
  whose quadrant on the first trail point differs from today's (first `ROTMAP_MOVED_SHOWN`
  10, then "Show all"). Tapping a dot highlights its trail (`state.rotmapFocus`), dims the
  rest, and shows a strip that opens Lookup. Industries: a sky ring marks groups with
  `picksFromGroupToday()` > 0 (ROTMAP-PICKS); the strip's "N picks →" calls
  `showPicksForGroup()`. Display only. Since ROT-SHARED (2026-12-15) trails fade from the oldest point
  to today and names are placed by the shared `rotationLabels()`: a name with no free spot is left off
  (count in the caption; tap its dot), same helpers as the ETF rotation chart.
- **Known gap:** the recent side is week-heavy, so daily trails zig-zag; longer trails are
  thinned rather than smoothed (smoothing would show positions the group never had).
- **User one-liner:** "Every group on one chart: up = ahead of the S&P 500 recently, right = ahead long-term, with a trail showing where it sat over the last few sessions."

## group_map
- **Source:** client-side in `docs/index.html` (`groupMapModel`, `groupMapSquarify`, GROUP-MAP 2026-12-15).
  Squarified treemap of the latest `industries/snapshots.csv` rows grouped by
  `finviz_sector_industry_map.json`; colour from one of `GROUP_MAP_METRICS` (`perf_*` from
  snapshots, `rs_month` / `rank_week_delta_5d` / `rank_month_delta_20d` from deltas). Full
  colour at the `GROUP_MAP_COLOR_QUANTILE` (0.9) quantile of |value|, at least
  `GROUP_MAP_SCALE_MIN` per unit. Size = equal or `market_cap`. Nothing stored.
- **User one-liner:** "Every industry as a tile inside its sector, coloured by the window you pick: green = up or ahead, red = down or behind, deeper = bigger."

## rs_agreement
- **Source:** `compute_rs_agreement` (`scripts/compute_deltas.py`). Sign consistency
  of RS spreads across `rs_month`, `rs_quarter`, `rs_half`. Computed as |mean(sign)|
  where sign = +1 if rs > 0, −1 if rs < 0. Score 1.0 = all three medium-term horizons
  agree on direction (all positive or all negative); lower = mixed signals.
- **User one-liner:** "How much the 1-, 3-, and 6-month RS readings agree — high
  means consistently beating the market, not a one-timeframe fluke."

## rs_confirmed
- **Source:** `df_today["rs_confirmed"] = df_today["rs_score"] * df_today["rs_agreement"]`.
  Product of two 0–1 scores. High only when the group is *broadly* outperforming (high
  rs_score — many timeframes positive) AND the medium-term timeframes agree on direction
  (high rs_agreement). A group beating SPY in 5 of 6 timeframes but with mixed 1/3/6mo
  signals is discounted.
- **User one-liner:** "Market-beating strength filtered by consistency — high only
  when the group beats SPY across timeframes AND those timeframes agree."
- **Lookup tab:** tied with `momentum_confirmed` for the largest weight (0.30) in the
  Lookup SIGNAL card composite (`groupSignal()` in `docs/index.html`, `SIGNAL_WEIGHTS`
  in CLAUDE.md/README) — the first time RS reaches the Lookup tab; previously the
  SIGNAL card only used `momentum_score`/`perf_week`/rank delta and never referenced
  relative strength vs the market at all.

## rs_slope
- **Source:** `compute_rs_slope` (`scripts/compute_deltas.py`). Least-squares slope
  of `rs_month` spread over the trailing `SLOPE_WINDOW = 10` sessions. Positive = the
  group is pulling further ahead of the market over time. Unlike `rank_trend_slope`,
  no negation is needed (higher RS = better). NaN if fewer than 2 sessions of SPY +
  group data overlap.
- **User one-liner:** "Whether this group's edge over the S&P 500 is widening (↑)
  or narrowing (↓) over the last 10 sessions."

## rs_accel
- **Source:** change in `rs_score` over `ACCEL_WINDOW = 10` sessions. Positive =
  more timeframes flipping to positive RS vs SPY (breadth of outperformance is growing).
  Earliest-warning RS rotation signal. NaN if fewer than 10 sessions of history exist.
- **User one-liner:** "How fast this group's advantage over the market is building (+)
  or fading (−) over the last 10 trading sessions."

## rs_regime_short_long
- **Source:** `compute_rs_regime` (`scripts/compute_deltas.py`). Short-horizon RS
  breadth (`rs_week`, `rs_month`: fraction > 0) minus long-horizon RS breadth
  (`rs_quarter`, `rs_half`, `rs_year`: fraction > 0). Positive = beating SPY recently
  but not historically (freshly emerging RS leader); negative = established RS leader
  (or a long-term laggard whose short-term RS has faded). Range [−1, 1].
  Configured via `RS_REGIME_SHORT` / `RS_REGIME_LONG` in `scripts/delta_config.py`.
- **User one-liner:** "Whether this group is a new market-beater (+) or a long-established one (−) — positive means relative strength is freshly emerging."

## beats_benchmark_X (beats_benchmark_day / _week / _month / … / _ytd)
- **Source:** `compute_beats_benchmark` (`scripts/compute_deltas.py`). Boolean per
  timeframe: 1 when `rs_X > 0` (the group beats SPY for that horizon), 0 otherwise.
  Blank when SPY data is absent. All 7 columns (including `beats_benchmark_day`) are
  stored; the PWA count excludes day — too noisy for a breadth read.
- **Signals:** the count of 1s across the 6 non-day timeframes ("beats N/6 tf") gives a
  quick breadth-of-outperformance read distinct from `rs_score`. 6/6 = outperforming
  across every tracked horizon. `rs_day` and `beats_benchmark_day` remain visible for
  the "held up on a down day" signal.
- **User one-liner:** "How many of the 6 standard timeframes (week → YTD) this group is currently outperforming the S&P 500 on — shown as "beats N/6 tf" on cards."

## rs_new_high
- **Source:** `compute_rs_new_high` (`scripts/compute_deltas.py`). 1 when today's
  `rs_month` (canonical RS line, `RS_SLOPE_COL`) equals or exceeds its maximum over
  the trailing `RS_NEW_HIGH_WINDOW = 20` trading sessions; 0 otherwise. NaN when fewer
  than 2 sessions of overlapping SPY + group data exist in the window.
- **Signals:** IBD-style RS-new-high flag. **Our outcome runs never found it positive**
  (−1.25 to −1.39pp vs the average group at 10 sessions, 4 runs), so selector v6 retired
  the picks bucket and the PWA shows it as a neutral "RS 20d high" chip (NH-CHIP-1).
- **User one-liner:** "The group's 1-month RS spread vs SPY is at its highest point in the last 20 sessions."

## rs_cross
- **Source:** `compute_rs_cross` (`scripts/compute_deltas.py`). 1 when `rs_month`
  crossed from ≤ 0 to > 0 within the last `RS_CROSS_WINDOW = 5` trading sessions
  (today must be > 0; at least one prior session in the window must be ≤ 0). 0 when
  today's RS is non-positive, or the group has been above 0 throughout the window.
  NaN when fewer than 2 sessions of overlapping data exist.
- **Signals:** discrete rotation trigger. A fresh cross above 0 means the group has
  only *just* begun beating the market — earlier-stage than a group posting RS new
  highs. The 5-session window keeps it tight so it doesn't fire on noise.
- **User one-liner:** "This group's RS spread just flipped from lagging to beating the market within the last 5 sessions — a rotation trigger."

## atr_ext_50 (ATR extension — picks pipeline, Phase 3a)
- **Source:** `compute_metrics_row` (`scripts/picks_metrics.py`). `(Price − sma50_price) / ATR`
  where `sma50_price = Price / (1 + SMA50/100)`. Finviz `SMA50` = "% above 50MA"; we reconstruct
  the MA price level. NaN when ATR or SMA50 is blank.
- **PWA thresholds:** `ATR_EXT_ACTIONABLE = 4.0` and `ATR_EXT_TRIM = 8.0` in `docs/index.html`.
  ≤4× = emerald (actionable); 4–8× = amber (caution); ≥8× = red with "trim" tag.
- **Signals:** the CEO "rubber-band stretch". Over-extension from the 50MA increases mean-reversion
  risk; entries above 4× carry a poor risk-reward profile even in strong groups.
- **User one-liner:** "How many ATR multiples above its 50-day MA the stock is — the rubber-band
  stretch: ≤4× is actionable, ≥8× is a trim candidate."

## launch_ready (launch-ready chip — picks pipeline, display-only)
- **Source:** `computeLaunchReady()` + `launchIsTight()` in `docs/index.html` (pure display, no
  scoring impact). `ohMag = -_pF(r['52W High'])` (% below the 52-week high; Finviz `52W High` is
  a signed % distance, so negating it gives a positive "magnitude below high").
  `ext = _pF(r.atr_ext_50)`.
- **PWA thresholds:** `LAUNCH_NEAR_HIGH_PCT = 8`, `LAUNCH_CALM_EXT_MAX = 3`,
  `LAUNCH_OVERHEAD_PCT = 20`, `LAUNCH_TIGHT_RANGE_ATR = 1.0` (+ `LAUNCH_TIGHT_RANGE_BARS = 5`,
  `LAUNCH_TIGHT_MIN_BARS = 3`), `LAUNCH_TIGHT_VOL_RATIO = 0.9` in `docs/index.html`.
  Coiled: `ohMag <= 8`, `0 < ext <= 3` and tight. Tight = mean of the last 5 positive
  `range_atr_spark` values `< 1.0`; with fewer than 3 such bars, Finviz `Volatility W / Volatility M
  < 0.9`; neither readable = not Coiled. Near high, extended (was "Extended" until 2026-12-06):
  `ohMag <= 8` and `ext > 3`. Overhead: `ohMag > 20`. Otherwise no chip. NaN `ohMag` (missing
  `52W High`) → no chip. Near-high/ext cutoffs calibrated to the live picks pool on 2026-08-11
  (dist-below-52wk-high median -14%, p75 -4.8%, p25 -28.6%; atr_ext_50 median 2.75). On the
  2026-12-04 pool (273 picks) the old rule gave 31 Coiled; tightness keeps ~20 (range test) — the
  1.0 / 0.9 values are new thresholds picked from that day's distribution, not from an outcome study.
- **Signals:** overhead supply (how much stock is sitting above the current price waiting to be
  sold as it recovers) vs. short-term extension, plus whether the range is contracting. A stock
  near its high with low extension and a quiet range has cleared that supply and is coiling.
  A stock extended away from its high gets no chip here — only the ATR-extension number's colour.
- **User one-liner:** "Coiled (green) = just under the 52-week high, not stretched, quiet range. Near high, extended (amber) = already ran. Overhead (red) = far below the high."

## position_chips (At high / At 20MA / Near 50MA — display-only, 2026-12-06)
- **Source:** `computePositionChips()` in `docs/index.html`; single-row functions of `Price`,
  `ATR`, `52W High`, `SMA20/50/200` (Finviz % above each MA), so computed in the browser, not stored.
- **PWA thresholds:** `CHIP_AT_20MA_ATR = 0.5`, `CHIP_NEAR_50MA_ATR = 1.0`. At high: `52W High >= 0`.
  At 20MA: `|Price − 20MA| / ATR <= 0.5` and price above the 50MA. Near 50MA: `|Price − 50MA| / ATR
  <= 1.0` and price above the 200MA. Counts on the 2026-12-04 pool: 16 / 25 / 21 of 273.
- **Signals:** where price sits relative to the high and the two swing MAs; neutral colour, no scoring.
- **User one-liner:** "Where price sits now: At high (at or above the 52-week high), At 20MA (within 0.5 ATR, above the 50MA) or Near 50MA (within 1 ATR, above the 200MA)."

## risk_20ma_pct (risk to 20MA — picks pipeline, Phase 3a)
- **Source:** `compute_metrics_row` (`scripts/picks_metrics.py`). `(Price − sma20_price) / Price`
  where `sma20_price = Price / (1 + SMA20/100)`. Stored as a raw fraction (0.0115 = 1.15%).
  NaN when Price or SMA20 is blank.
- **PWA display:** rendered as a percentage. $-risk = fraction × price.
- **Signals:** the stop-risk to the near-term MA. Tight (<2%) = low per-share risk; >5% = requires
  wider position sizing to stay within standard risk limits.
- **User one-liner:** "What fraction of the current price you'd give back if stopped at the 20-day
  MA — shown as a % (e.g. 1.1% means a tight $1.82 stop on a $165 stock)."

## risk_50ma_pct (risk to 50MA — picks pipeline, Phase 3a)
- **Source:** `compute_metrics_row` (`scripts/picks_metrics.py`). `(Price − sma50_price) / Price`.
  Stored as a raw fraction. NaN when Price or SMA50 is blank.
- **PWA display:** rendered as a percentage. $-risk = fraction × price.
- **Signals:** wider-stop alternative. Use when a position needs more room to breathe through
  intraday volatility without getting shaken out.
- **User one-liner:** "What fraction of the current price you'd give back if stopped at the 50-day
  MA — the wider-stop alternative to the 20MA stop."

## range_atr (day range / ATR — picks pipeline, Phase 3a)
- **Source:** `compute_metrics_row` (`scripts/picks_metrics.py`). `(High − Low) / ATR`.
  NaN when ATR is blank.
- **Signals:** the C1 tightness proxy. <1× = a quiet constructive bar (stock is resting, not
  thrashing); >2× = a wide volatile day. Small values identify stocks that are still coiling inside
  a base rather than breaking out aggressively.
- **User one-liner:** "How much the stock moved today (High−Low) relative to its ATR — below 1×
  is a quiet constructive day; above 2× is a volatile day."

## stage2 (Stage-2 flag — picks pipeline, Phase 3a)
- **Source:** `compute_metrics_row` (`scripts/picks_metrics.py`).
  `1 if SMA50_pct > 0 AND SMA200_pct > SMA50_pct else 0`.
  Equivalence proof: `SMA200_pct > SMA50_pct` ↔ `sma50_price > sma200_price` ↔ 50MA > 200MA.
  NaN when SMA50 or SMA200 is blank.
- **Signals:** the William O'Neil / IBD Stage-2 base condition. The majority of big winning stocks
  spend their best run in Stage 2. Stocks below the 50MA or with an inverted MA stack are in
  Stage 1, 3, or 4 — outside the sweet spot.
- **User one-liner:** "Whether the stock is in Stage 2: price above the 50-day MA and the 50MA
  above the 200MA — the technical configuration where most big winning stocks reside."

## focus_score (Focus quality score — PWA Picks tab, Phase 3b/3d)
- **Source:** PWA-computed (`docs/index.html` `computeFocusScores()`). Not stored in any CSV — derived
  cross-sectionally from today's Focus pool at render time.
- **Formula:** `score = base × (1 − extension_penalty) × (1 − liquidity_penalty) × (1 − earnings_penalty)`.
  - `base = FOCUS_W_GROUP × group_n + FOCUS_W_TIGHT × tight_n + FOCUS_W_QUIET × quiet_n` (0.4/0.4/0.2 weights, sum to 1).
  - Each base component uses the same inverted min–max ruler: `(max − x) / (max − min)` across Focus candidates.
  - Group strength = `grp_sum_mid_rank` (lower = stronger group). Stop tightness = nearest positive MA stop
    (`min(risk_20ma_pct, risk_50ma_pct)` keeping only positive values; 20MA dropped when price is below it).
    Quiet bar = `range_atr` (lower = tighter day).
  - Extension penalty ramps 0 → `PENALTY_MAX` from `ATR_EXT_PENALTY_START` to `ATR_EXT_ACTIONABLE`.
  - Liquidity penalty (Phase 3d) ramps 0 → `LIQUIDITY_PENALTY_MAX` (0.3) as avg $ volume (`Price × Avg
    Volume`) falls from `LIQUIDITY_PENALTY_START` ($60M) down to the `FOCUS_MIN_DOLLAR_VOL` ($30M) gate
    floor. Below the floor a stock isn't a Focus candidate at all (see gate below), so this penalty only
    ever fires in the $30M–$60M band.
  - Earnings penalty (Phase 3d) ramps 0 → `EARNINGS_PENALTY_MAX` (0.7) as the next known earnings date
    goes from `EARNINGS_CAUTION_DAYS` (10) days out to `EARNINGS_IMMINENT_DAYS` (3) days out, holds flat
    at the max through day 0 (today), then a one-day carry-over of `POST_EARNINGS_PENALTY_FRAC` (0.25) ×
    max for daysUntil == −1 (reported yesterday — some post-print digestion/gap risk still applies). 2+
    days past is fully decayed to 0, matching the display badge's "past shown neutrally" treatment beyond
    that one-day grace window.
  - The three penalties are independent multiplicative haircuts (price-location / execution / event
    risk), not additional weighted base components — they answer "can I trade this safely right now,"
    not "how good is the setup," which is what the three `FOCUS_W_*` components already answer.
- **Range:** always [0, 1]; score × 100 displayed as integer in PWA.
- **Normalization edge cases:** all-equal component → 0.5; pool < 5 → rank-based percentile; n == 1 → base
  1.0, still discounted by liquidity/earnings penalties (extension penalty is skipped for n==1, matching
  the pre-3d behavior).
- **Focus gate (hard gates before scoring):** `atr_ext_50 > 0` (price above 50MA) AND `atr_ext_50 ≤
  ATR_EXT_ACTIONABLE` (not over-extended) AND avg $ volume ≥ `FOCUS_MIN_DOLLAR_VOL` ($30M — Phase 3d;
  can't build/exit a position without moving the tape below this). No RSI gate; no Stage-2 gate (3b
  decision — revisit via PICKS-3B-FOCUSGATE).
- **User one-liner:** "A 0–100 score ranking Focus picks by group strength, stop tightness and a quiet bar, cut for extension, thin liquidity, near earnings, overhead and bursts."

## price_basis (Price basis toggle — PWA Picks tab, Phase A + Phase B)
- **Source:** PWA UI state only — not stored in any CSV.
  - Phase A (per-card): ephemeral state; resets to the current global basis on collapse.
  - Phase B (global, `state.picksBasis`): session-only, defaults to `'last'`, not persisted to localStorage.
- **Two modes:**
  - **Last** (default): all stop-distance metrics use the closing price as the entry price.
  - **HoD** (High of Day): substitutes the prior session's High as the realistic breakout entry price.
    Breakout buyers don't fill at the close — they trigger above the prior day's high. HoD shows what
    the risk actually looks like from that realistic fill.
- **Which metrics re-base (stop-distance family):** `atr_ext_50`, `atr_ext_20`, `risk_20ma_pct`,
  `risk_50ma_pct`, $/sh risk per stop.
- **Which metrics stay fixed on close:** `range_atr`, ATR%, MA dollar levels (sma20_price, sma50_price),
  `grp_*` group metrics, `stage2`, RSI, perf columns. Bar/group/instrument properties describe something
  other than the entry — they always come from the close-price session regardless of basis.
- **Label swap in HoD mode:** "trim" (position-management instruction) becomes "extended" (stretch
  description) when atrExt ≥ ATR_EXT_TRIM. Same red color ramp still applies.
- **Phase B (global re-rank, shipped):** a `[ Last | HoD ]` segmented control at the top of the Picks
  tab (next to the All/Focus toggle) sets `state.picksBasis`. `renderPicks()` derives every displayed
  row via `{...r, ...deriveRiskMetrics(r, state.picksBasis)}` (zero-mutation spread overlay) before the
  Focus hard gate, `computeFocusScores`, the All-view sort, and the pre-scored All-view badge map — so
  the whole Focus list re-ranks off HoD, not just one card's display. Collapsed-row badges (`atrExt`,
  `isTrim`, `atrCls` in `renderPickRow`) fall out of the same threading with no extra code, since they
  read off the row argument they're passed. Per-card override (Phase A) still works as a local peek:
  it opens defaulted to the global basis and reverts to it on collapse, rather than hardcoding `'last'`.
  HoD mode is accepted to run systematically stricter than Last (High ≥ Price always → more extension
  and more hard-DQs) — a CEO-approved tradeoff, not a bug; no separate HoD threshold set in v1.
- **User one-liner:** "Switches Picks between Last (the close, default) and HoD (the day's high, a breakout entry price) for every stop-distance number."

## atr_ext_20 (ATR extension to 20MA — PWA Picks tab, Phase 3c)
- **Source:** PWA-computed (`deriveRiskMetrics` in `docs/index.html`). Not stored in `picks.csv` —
  the same client-side formula as `atr_ext_50`, just against the 20MA: `(Price − sma20_price) / ATR`
  where `sma20_price = Price / (1 + SMA20/100)`. NaN when ATR or SMA20 is blank.
- **Display:** a new row in the expanded risk panel — `ATR | 20MA stop (ATR) | 50MA stop (ATR)` —
  mirroring the HoD/20MA-stop/50MA-stop row above it, in ATR multiples instead of dollars/percent.
  Colored by sign (same sky/amber convention as the risk_20ma_pct / risk_50ma_pct cells above it),
  not the 3-tier emerald/amber/red extension bands (those stay on the separate "Ext (×50MA)" cell).
- **Signals:** replaces the old "Stop dist (ATR)" cell, which picked whichever of the 20MA/50MA
  distance was nearer without labeling which one — this shows both explicitly, always in the same
  position, so the reading never silently swaps meaning day to day.
- **User one-liner:** "How many ATR multiples above (or below) its 20-day MA the stock is — the same rubber-band read as the 50MA extension, but against the tighter near-term stop."

## avg_dollar_volume (Avg $ volume — PWA Picks tab, Phase 3c)
- **Source:** PWA-computed (`renderPickRow` in `docs/index.html`). `Price × Avg Volume`, where
  `Avg Volume` is Finviz's trailing average daily share volume (abbreviated string, e.g. `"9.24M"`,
  parsed by `_pVolRaw`). Not stored in `picks.csv` — display-only for now.
- **Signals:** a liquidity check independent of the raw share count. Two names can show the same
  Avg Volume in shares but very different $ liquidity at different price points; this normalizes
  for position-sizing purposes (can you actually fill the size you want without moving the tape).
- **Display-only today.** A follow-up PR is planned to add a liquidity floor (~$30M avg $ volume)
  and a gradual penalty into Focus scoring for thin names.
- **User one-liner:** "The average dollar amount traded per day — Last Price × Avg Volume — a liquidity check independent of the raw share count."

## earnings_proximity (Earnings proximity — PWA Picks tab, Phase 3c)
- **Source:** PWA-computed (`parseEarningsInfo` in `docs/index.html`) from Finviz's `Earnings`
  column: `"Mon DD"` optionally suffixed `/b` (before open) or `/a` (after close); `"-"` for none
  known. No year is given — inferred as the nearest occurrence (current year, rolled forward one
  year if that lands more than 180 days in the past, to handle Dec→Jan wraparound without
  misflagging an already-stale same-year date as upcoming).
- **PWA thresholds:** `EARNINGS_IMMINENT_DAYS = 3` (red) and `EARNINGS_CAUTION_DAYS = 10` (amber)
  in `docs/index.html`. Only upcoming dates (daysUntil ≥ 0) are colored — a past date is shown
  neutrally, since Finviz doesn't always refresh immediately after a name reports, so a stale date
  reflects missing data, not risk.
- **Signals:** earnings is a binary event — a good technical setup can gap through a stop on a bad
  print. Flagging proximity lets a trader choose to size down, wait, or skip a name reporting soon,
  independent of how clean the chart looks.
- **User one-liner:** "The stock's next known earnings date, color-flagged when it falls within the next 10 days — a binary event that adds risk regardless of the technical setup."

## burst_3up (3-up burst — PWA Picks tab, owner rule R2, 2026-12-02)
- **Source:** PWA-computed (`burstInfo()` / `burstPenaltyFrac()` in `docs/index.html`; Python
  mirror `burst_penalty_frac()` in `scripts/replay_picks.py`) from the `close_spark` column —
  raw Yahoo daily closes fetched by `scripts/price_history.py` at picks write time — and the
  Finviz `ATR` column. Thresholds are client-side constants, never stored.
- **Rule:** last 3 closes each higher than the prior close AND
  `burst_atr = (close[t] − close[t−3]) / ATR > 2`. Focus haircut ramps 0% at 2 ATR → 50% at
  4 ATR (`BURST_PENALTY_START` / `BURST_PENALTY_END` / `BURST_PENALTY_MAX`). Demotion, never a veto.
- **Signals:** a short-term burst right before entry raises the chance of a −1 ATR stop-out
  (owner's study, Oct 2026: 48.1% vs 40.9% baseline, 13/14 names). A plain 3-up streak with a
  small net move is noise and is deliberately not penalized.
- **User one-liner:** "Flags a stock that closed higher 3 days running and rose more than 2 ATRs over those days. Its Focus score is cut."

## opening_range (Opening range / first 30-min candle — PWA Morning + Watch cards, OR-FLAG, 2026-12-05)
- **Source:** `scripts/price_history.fetch_opening_ranges()` pulls today's 30-minute Yahoo bars on
  the 10:05 ET Morning read and the 15:30 ET pre-close read; the 09:30 bar's raw high/low are
  stored as `or_high` / `or_low` in `data/picks/sessions/{morning,pre_close}*.csv`.
- **Definition:** width = (or_high − or_low) ÷ ATR(14) at the prior close (the row's `atr`).
  Tight = width ≤ `OR_TIGHT_ATR` (0.6, owner-set 2026-12-05). Break = day high > or_high, or day
  low < or_low, by more than `OR_BREAK_TOL_ATR` (0.02 ATR; day high/low are Finviz, the candle is
  Yahoo, and with no tolerance ~10% of rows show a false break). Thresholds are client-side only.
- **Measured (59 sessions, 8,757 pick-next-day candles, 2026-12-04):** median width 0.53 ATR;
  8% under 0.3, 37% 0.3–0.5, 18% 0.5–0.6, 37% wider. Kept here, not in the app.
- **User one-liner:** "The first 30-minute candle's high and low (09:30–10:00 ET), its width in ATR, and where price sits against its high."

## atrp_regime (Daily range regime / ATRP — PWA Picks, Morning, Watch, trade ticket, 2026-12-04)
- **Source:** `scripts/price_history.atrp_stats()` from Yahoo daily bars (the same 1-year pull
  that feeds `close_spark`), written each EOD picks run to the DERIVED
  `data/picks/atrp_latest.json`. The PWA shows the numbers as-is: no threshold, no flag.
- **Definition:** ATRP = Wilder ATR(14) ÷ close × 100. Ratio = today's ATRP ÷ its 50-session
  average. Streak = sessions in a row above that average. Pre-run normal = the 50-session
  average that ended the day before the streak began (a long run pulls the rolling average up
  and hides itself).
- **Signals:** context for the owner's own judgment, not a flag or a verdict (concept from a
  trader discussing TTWO after the GTA VI launch). Facts only by owner directive (2026-12-05,
  CLAUDE.md § The app shows facts, not advice): no chip, no sizing note, no Focus effect.
  Preliminary outcome study: `knowledge/atrp-sensitivity-2026-12.md` (research only, not app copy).
- **User one-liner:** "How wide the stock's daily range is as a % of price, compared with its own 50-day average, and how many sessions in a row it has run above that average."

## run_rank (1mo run rank — PWA Picks tab chip, ATRP-RUN20-UI, 2026-12-11)
- **Source:** PWA-computed (`runRankPct()` in `docs/index.html`) from Finviz `Perf Month` (~21
  sessions) of every row in `picks_latest.csv` (all list categories, one value per ticker). No CSV
  column, no threshold, no effect on any score. A stand-in for the 20-session return the study used.
- **Definition:** pct = share of today's picks with a strictly lower Perf Month; chip shows
  "1mo run top N%", N = ceil((1 - pct) * 100), at least 1; shown only when N <= `RUN_RANK_SHOW_TOP_PCT` (20).
- **Signals:** none for trading. The GUIDE entry reports preliminary research (`knowledge/atrp-run20-2026-12.md`):
  top-20% runners lagged the same-day pool, -1.55 points over 10 sessions. Facts only, no advice.
- **User one-liner:** "Shown only on picks in the top 20% of today's list by 1-month return. Top 5% = ran more than 95% of today's picks."

## pick_levels (Next-session levels — PWA Picks Focus sheet, PICKS-PLUS, 2026-12-16)
- **Source:** PWA-computed (`pickLevels()` in `docs/index.html`) from `High`, `Low`,
  `Price`, `ATR`, `Earnings` already in `picks_latest.csv`.
  No CSV column. Trigger/stop match `scripts/collect_morning.py` `pick_levels` (pick-day High / Low).
- **Definition:** risk ATR = (High − Low) / ATR; risk % = (High − Low) / High; to trig ATR = (High − Price) / ATR.
  Earnings shown when the next known date is upcoming.
- **Signals:** none; facts the owner uses to set alerts. Copy levels = plain text, one line per stock.
- **User one-liner:** "Where each Focus stock has to trade next session: trigger = the pick day's high, stop = the pick day's low. The same levels Watchlist → Picks live follows."

## picks_live (Picks live — PWA Watchlist → Picks live, PICKS-LIVE, 2026-12-29)
- **Source:** ticker-lookup worker `GET /ext?...&path=1` (Yahoo 5-minute bars: last, open, high, low, first 30 minutes, the day's path) for
  last night's picks; the stored 10:05 / 15:30 rows when a stock has no live quote. PWA `liveState()` / `livePhrase()`. Nothing stored.
- **Definition:** level = the pick day's high and low, its 21EMA and 50SMA. Over = price > high (opened over / crossed). Undercut and back over =
  low under a level (by `LIVE_LEVEL_TOL_ATR` 0.01 ATR) and price over it. Went over, back under = high over the prior high, price not. When both
  happened, the later one names the state. Since = start of the first 5-minute bar after the last close on the other side.
- **Signals:** states and times are facts. On top, the gap trade's names by how many of the three checks they met (`GAP_CHECKS_TESTED`, § gap_checks); without that file, Top 30 by RS within 2 ATR of the 50-day (`GAP_TESTED`, `knowledge/live-labels-2026-12.md`).
- **Limits:** prices up to 3 minutes old plus Yahoo's own delay; times to 5 minutes; averages are last night's.
- **User one-liner:** "Last night's picks at live prices, one line each: where the price is against the prior day's high and low, and since when."

## gap_checks (Gap trade: the three checks, GAP-CHECKS, 2026-12-30)
- **Source:** `scripts/gap_checks.py` in the evening job → DERIVED `data/themes/gap_checks.json`, one row per stock and night in append-only `gap_checks.csv`.
- **Definition:** zone = QQQ 4 to 15% below its 252-session closing high; near = the stock 0 to 2 ATR above its 50-day; ETF = the one of 30 with the highest 60-session correlation of daily moves, 7% or less above its own 50-day. Top 30 by RS, up to 4 ATR above the 50-day.
- **Tested results:** `knowledge/gap-filters-2026-12.md` → `GAP_CHECKS_TESTED` in `docs/index.html`.
- **Display:** Picks live strip and open rows; the Billboard sign "Nasdaq 4–15% below its high" uses the first check alone.
- **User one-liner:** "Three facts from the evening before that sorted the gap trade's results in 2002–07, 2008–17 and 2018–26: the Nasdaq, the stock's 50-day and its ETF."

## alerts_page (Alerts: the bell on top, ALERTS-PAGE, 2026-12-31)
- **Source:** `GET /push/status` and `POST /push/test` on the finviz-positions worker (`worker-positions/src/alerts.js`); the device's own push sign-up; saved scans.
- **Definition:** last = trading date a push of that kind last went out to any of his devices. The market switch: `scripts/signals_night.py` `market_switch()` → `worker-positions/src/marketPush.js`.
- **Display:** header bell → sheet `alertsHtml()`; amber dot when signed in and this device gets none.
- **User one-liner:** "Every push the app can send, in one place: whether this phone gets them, what each kind watches, when it last fired, and a test you can send yourself."

## gap_alerts (Gap trade: the 🔔 alerts, GAP-NEAR-PUSH, 2026-12-30)
- **Source:** `scripts/scan_alerts.js` (evening), `worker-positions/src/gapPush.js` (9:20 and 9:35 ET), for a saved scan of the gap trade's names with its bell on.
- **Definition:** before the open = last pre-market price over the prior high; at the open = opening price over it. Prior high and low from `radar_waves.json` `stack`.
- **Measured:** `knowledge/gap-preopen-2026-12.md` (`scripts/analyze_premarket_open.py`).
- **User one-liner:** "Three pushes for the gap trade's calm names: new ones in the evening, those over their prior high 10 minutes before the open, and those that opened over it."

## ext_hours (Premarket / after hours — PWA Picks chip, levels sheet Ext column, Watchlist → Picks live, EXT-HOURS, 2026-12-16)
- **Source:** ticker-lookup worker `GET /ext?t=A,B,...` (≤ 12 symbols; Yahoo chart `range=1d&interval=5m&includePrePost=true`,
  edge-cached 180 s). PWA `extRead()` in `docs/index.html`. Nothing stored; no CSV column.
- **Definition:** premarket move = last pre bar close vs `chartPreviousClose`; after-hours move = last post bar close vs
  today's regular close (`regularMarketPrice` once settled, else the last regular bar). Vs trig = (last − pick-day High) / ATR.
  Fetched only weekdays 04:00–09:30 ET and after 16:00 ET (weekends: Friday's after hours).
- **Signals:** none; facts only. Yahoo reports volume 0 on extended bars, so no volume is shown.
- **Live (EXT-LIVE, 2026-12-17):** Lookup "This stock" and Positions cards also fetch during regular hours: last regular
  bar vs the prior close. Positions add R = (last − entry) / (entry − initial stop) and ATRs over the current stop (Finviz ATR
  from the held scrape). Premarket % uses `regularMarketPrice` as the prior close when it predates today's open (Yahoo's
  `chartPreviousClose` is two sessions back then, EXT-PREV). Yahoo is asked for a symbol at most once per 3 min per
  Cloudflare location (per-symbol cache) and not at all for 5 min after a 429 (EXT-GUARD).
- **User one-liner:** "Premarket (4:00–9:30 AM ET), live (regular hours) and after-hours (to 8 PM ET) last trade from Yahoo, vs the prior close or today's close."

## ariel_match (Ariel Hernandez swing-match — PWA Picks tab, Phase 4)
- **Source:** PWA-computed (`arielMatch()` in `docs/index.html`). Fully client-side — derived
  from columns already in `picks_latest.csv` (`Price`, `Avg Volume`, `ATR`, `EPS YoY TTM`,
  `Sales YoY TTM`) and `state.data.industries.delta` (`rank_month`, `rank_quarter` for all ~144
  industries at the latest date). Not stored in any CSV; no new scraping.
- **Four gates**, each independently full/soft/none except the dollar-volume gate (hard boolean):
  1. **Group top N** — `rank_month + rank_quarter` ascending sum, full ≤ `ARIEL_GROUP_TOP_N_FULL`
     (40), soft ≤ `ARIEL_GROUP_TOP_N_SOFT` (50).
  2. **$ volume** — `Price × Avg Volume` ≥ `ARIEL_DOLLAR_VOL_MIN` ($100M), hard floor, no soft band
     (a liquidity floor, not a strength signal).
  3. **Daily move** — `ATR / Price` %, full in `[ARIEL_ATR_PCT_FULL_LOW, ARIEL_ATR_PCT_FULL_HIGH]`
     (4–7%), soft in `(ARIEL_ATR_PCT_FLOOR_SOFT, FULL_LOW)` and `(FULL_HIGH, ARIEL_ATR_PCT_CEIL_SOFT]`
     (3–4% and 7–9%), excluded entirely outside `[3%, 9%]` (too quiet or too volatile).
  4. **Growth** — `EPS YoY TTM` AND `Sales YoY TTM` each ≥ `ARIEL_GROWTH_MIN_FULL` (25%) for full,
     each ≥ `ARIEL_GROWTH_MIN_SOFT` (15%) for soft; either metric below the soft floor fails the
     whole gate (AND, not OR).
- **Overall tier:** `full` only if all four gates are full; `soft` if all four gates clear at
  least soft; `null` (no badge) if any gate fails outright.
- **Signals:** a second, independent screen from the same trader whose ATR-extension formula
  (`atr_ext_50`) this codebase already uses — see that entry above. Named and screened for
  swing-trade setups: a leading group, tradeable liquidity, a "healthy but not reckless" daily
  volatility band, and confirmed fundamental growth.
- **User one-liner:** "Whether this stock clears swing trader Ariel Hernandez's four gates at once: leading group, liquid, healthy daily range, strong earnings and sales growth."

## Rotation Phase (AI — sectors only)
- **Definition:** an AI-generated read of where the broad market sits in its
  cycle, labeled Early Cycle, Mid Cycle, Late Cycle, or Defensive, with a short
  reasoning line. Generated nightly from the sector signals; shown on the AI tab
  and summarized in the Phase History strip.
- **User one-liner:** "An AI read of where the market is in its cycle — Early,
  Mid, or Late Cycle, or Defensive — based on which sectors are leading."

## AI Daily Note (AI)
- **Definition:** the freeform plain-English briefing the AI writes each day, one
  per group (sectors and industries). Built from the computed signals — sustained
  strength, notable movers, momentum leaders and laggards, and divergences.
- **User one-liner:** "A plain-English summary the AI writes each day for sectors
  and industries, highlighting strength, movers, and divergences."

## sector_breadth
- **Source:** `loadTaxonomyAndBreadth()` (`docs/index.html` PWA). Loads the
  sector→industry taxonomy map (`data/finviz_sector_industry_map.json`) and
  counts how many of each sector’s constituent industries rank in the top half
  of all industries by `rank_ytd` (rank ≤ 72 of 144). Loaded as a fire-and-forget
  async task after the sectors data loads.
- **Signals:** breadth signal for sector cards. A sector with 12/13 industries in
  the top half is broadly participating; 2/13 means one or two names are carrying
  the sector while the rest lag. High breadth = durable move; low breadth = narrow.
- **User one-liner:** "How many of a sector’s industries are in the top half of all industries by YTD rank — high breadth means the whole sector is participating, not just one or two names."

## market_tape
- **Source:** `computeMarketTape()` / `renderMarketTape()` (`docs/index.html` PWA, Today tab),
  computed client-side from SPY `perf_day` in `data/benchmark/snapshots.csv`. No CSV column.
- **Signals:** a 2×2 matrix. Direction (efficiency ratio over `TAPE_WINDOW` = 10 sessions, same
  formula as `scripts/analyze_signals.py` `efficiency_ratio`) splits moving-one-way vs going-nowhere
  at `TAPE_DIRECTIONAL_MIN` = 0.30. Swing size (sum of |daily moves| ÷ its median over gap-free
  history) splits wide vs tight at `TAPE_WIDE_MIN` = 1.0. Quadrants: Trending, Choppy, Drifting,
  Quiet. A window spanning more than `TAPE_MAX_SPAN_DAYS` (20) calendar days means benchmark rows
  are missing, and no state is called.
- **TAPE-5 (2026-12-14):** Trending/Drifting name the direction ("Trending down", from the sign of
  the compounded 10-session net move). Before, the label was "Trending" in green on 12/11 while
  SPY fell 3.2% over the window. History strip: `computeTapeSeries()`, one read per session using
  only windows up to that day (the median is point-in-time), last `TAPE_HISTORY_SESSIONS` (30)
  shown; `tapeStreak()` gives "N sessions in this state (before: X M)". Index rows
  (`TAPE_INDEX_TICKERS`): raw Finviz quote text, price vs SMA20/50/200 and % below the 52-week
  high. Participation: member-weighted mean of every industry's % above 21EMA / 10SMA from
  `data/themes/breadth_recent.json` (survivorship: today's members over past days).
- **User one-liner:** "What kind of market SPY is in over the last 10 sessions — moving one way or going nowhere, with wide swings or tight narrow candles."

## ai_brief (Today's brief — AI tab, AI-BRIEF 2026-12-14)
- **Source:** `scripts/generate_ai.py` task `brief` (industries only, one call) on inputs from
  `scripts/ai_brief.py`: market tape (same read as the Today tab, ported `computeTapeSeries()`),
  participation (member-weighted `breadth_recent.json`), Rotation top 14 + sustained leaders with
  pick counts, and the Focus ranking (`replay_picks.replay(date, "focus")`). Five labelled bullets:
  Tape, Participation, Leadership, Picks, Watch. Checked by `ai_brief.brief_problems` (every figure
  in the data, no advice words, all five labels) and retried once if a check fails.
- **User one-liner:** "Five lines the AI writes after each close: the tape, participation, which groups lead, where your Focus names cluster, and what to keep an eye on."

## ai_figure_check (figure check on AI cards, AI-BRIEF 2026-12-14)
- **Source:** `ai_brief.figure_check(text, prompt)` per AI field, stored as
  `data/ai/<date>.json` → `<group>.checks.<task>` = `{figures, unmatched}`. A number matches when
  some number in the model's input rounds to it at the precision printed (0.72 matches 0.717).
  "S&P 500" is ignored. Sign is ignored. Numbers written as words are not counted.
- **User one-liner:** "Every number in the AI text was looked up in the data the AI was given. Green means all were found; amber lists the ones that weren't."


## Finviz themes on Lookup (LOOKUP-THEMES, 2026-12-14, client-side)
- **Source:** `data/themes/theme_members.json` (theme → $1B+ tickers, weekly) inverted to ticker →
  themes (`invertThemeMembers` / `stockThemes` / `lookupThemesHtml` in `docs/index.html`); % above the
  21EMA from `breadth_recent_theme.json` (last non-null `b21`).
- **Display:** smallest theme first; ≤ `LOOKUP_THEMES_OPEN` (3) open, more behind "In N Finviz themes".
  3 = `THEME_MAX_SHARED` in `scripts/theme_breadth.py` (a stock in 4+ themes counts only in its 2 home themes, marked ★ on Lookup).
- **User one-liner:** "The Finviz themes this stock belongs to, and what share of each theme's stocks is above its 21EMA today."

## ⚡ wave chip on Picks (THEME-RADAR-PICKS, 2026-12-14, client-side)
- **Source:** `radar_waves.json` (or `radar_recent.json`), `radarNewWaves()`: the stock's own
  Industry had its first burst day after `RADAR_QUIET_SESSIONS` (20) quiet ones within the last
  `RADAR_NEW_WAVE_SESSIONS` (5). Display only; not a Focus score input.
- Study context (stays here, not in the app): `knowledge/theme-radar-study-2026-12.md` § Picks split.

## RMVP pivot on the price chart (RMVP-CHART, 2026-12-15, client-side)
- **Source:** the owner's own locked RMVP spec (2026-10-10, built outside this repo; reconstruction
  of Deepvue's proprietary RMVP with Richard Moglen's settings). Ported to `scripts/rmvp.py` (0
  mismatches vs the owner's original on 438 cases) and its JS twin `rmvpLevels()`; daily bars from
  the worker's `GET /bars`.
- **Formula:** ADR(20) = mean High−Low. Tight bar = 5-bar range / ADR < 3.0 and own range < 2×ADR.
  Coil = run of ≥ 3 tight bars (gaps ≤ 2 bars merge unless a gap bar moved > 3% or ranged ≥ 2×ADR;
  last 12 bars kept), span width ≤ (3/√5)×ADR×√bars. Level = highest High of the tight bars, coil
  low = lowest Low. Freezes on a close > level + 1.5×ADR or < coil low − 1.0×ADR. Merge within 0.3%
  and 30 bars; 2 most recent shown; stale past 65 bars. 21EMA flag = level within 0.5 ATR of the
  21EMA at the coil's end.
- **Limits:** a reconstruction, not Deepvue's formula (calibrated to 7 Deepvue screenshots). One
  year of Yahoo bars, so a coil older than that can't show.
- **On Picks / Morning (RMVP-PICKS, 2026-12-16):** the EOD picks run computes the same levels
  from its 1-year Yahoo pull (`price_history.rmvp_read`) into DERIVED `data/picks/rmvp_latest.json`
  (live levels only). Picks row chip `RMVP ±N ATR` = nearest live level at/above the close (else the
  nearest below) minus the close, ÷ ATR(14); expanded card and Morning cards list every live level
  with its coil low (Morning vs the live price and the status ATR); Focus "Next-session levels" adds
  an RMVP column and Copy levels a line. Display only, never a Focus input.
- **User one-liner:** "A blue line at the high of a tight run of daily bars (a coil): a short-term breakout level. The dotted line under it is the coil's low."

## Two charts, linked (CHART-DAILY-WEEKLY, 2026-12-24, client-side)
- **What:** `pcCtxPaint()` draws `PC_CTX_N` weeks (over daily) or sessions (over 1D / 5D / 1H) above the full-screen chart; `pcCtxAt()` finds the week or day a main bar is in. Read only.
- **User one-liner:** "Full screen, + Weekly: a small weekly chart over the daily one. On 1D, 5D and 1H it is + Daily. Slide on either and the other marks the same time."

## Volume vs its average on the price chart (CHART-VOL, 2026-12-24, client-side)
- **Source:** the chart's own bars (`GET /bars`). **Formula:** `pcVolume()`: the day's volume ÷ the mean of the 20 sessions before it (10 weeks on
  W), needing three quarters of them. Solid bars: the most volume among visible closes above, and below, the prior close.
- **Limits:** none on 1D / 5D / 1H. The stock card's "relative volume" uses 50 days, so the two can differ.
- **User one-liner:** "Under the candles: volume as a multiple of its 20-day average (the line). The two solid bars had the most volume of the up days and of the down days shown."

## MA tag / daily U&R on the price chart (RMVP-CHART, 2026-12-15; MA-TAG-UNDERCUT, client-side)
- **Source:** the owner's MA tag spec (locked 2026-10-05) and daily U&R episode math, from their
  DM Charts Pine scripts. `scripts/ma_tags.py` (`rule="app"`; `rule="locked"` keeps the original)
  + JS twin `maTagEvents()`.
- **Formula:** tag = Low ≤ MA + 0.25 ATR(14) and Close > MA, after a close at/above the MA
  ("undercut" when the Low went under the MA). U&R = the same bar after ≥ 1 close below that MA;
  depth = max(MA − Low) over the below days and the reclaim day ÷ ATR on that day; stop = lowest
  Low − 0.1 ATR. A gap-up close back above that never reaches the zone is not a U&R.
- **Change from the locked spec (2026-12-15):** the locked tag also needed Low ≥ MA. That made the
  daily U&R fire almost only on gap-up reclaims (1.2 a stock-year on the 21EMA vs 15 for any close
  back above) and left undercut-and-hold days unmarked; it marked 2 of 1,370 entry days of the picks
  study's best setup (uar5_ema21). The owner's 0.25–1.0 ATR "unproven" trigger band no longer
  weights the marker: over 10 years it did not sort outcomes (knowledge/rmvp-tune-study-2026-12.md).
- **Rejection ▾ (MA-REJECT, 2026-12-31):** the mirror for a line overhead: previous close < MA, High ≥ MA − 0.25 ATR, close < MA.
  The first close under is a break, not a rejection. Chart mark only (`maRejectEvents`, no Python twin, no study), finished
  daily bars; not on 1D / 5D / 1H or weekly. The Character read's "now resistance" is stricter (see its entry).
- **Limits:** 21EMA and 50SMA only (the charted lines; the owner's 50EMA tag is not drawn).
- **User one-liner:** "▴ = reached the 21EMA (blue) or 50MA (amber) and closed above; big ▲ after closes below. ▾ on top = came from under, turned away."

## What an undercut did next (PAST-SIGNALS, 2026-12-23)
- **Formula:** R = (exit − entry) ÷ (entry − stop). Entry = the undercut day's close; stop = its low, or for a U&R the
  stop its label shows; exit = the stop (the open on a gap under it), else the first close under the 50SMA, else the
  close 120 sessions later. The exit is the Lab studies' (`exit_trade`), without slippage; the stop isn't: a U&R uses the low
  of the whole dip minus 0.1 ATR, the studies the entry day's low, so the read says how wide it is in ATR. `undercutNext` in `docs/index.html`.
- **Why the close and not the cross:** on the 21EMA buying the cross made less; elsewhere about level (`knowledge/reclaim-study-2026-12.md`).
- **Limits:** one day at a time; no per-stock average (a year holds too few).
- **User one-liner:** "On a past day a stock traded under its 21EMA or 50MA and closed back above: what buying that close made, in R. +2.4R = 2.4 times the risk to the stop."

## Anchored VWAP on the price chart (CHART-AVWAP, 2026-12-23)
- **Formula:** from the anchor day on, Σ((high + low + close) ÷ 3 × volume) ÷ Σ volume, on daily bars
  (`avwapSeries` in `docs/index.html`). A week shows its last day's value; 1D / 5D / 1H each day's.
- **Limits:** daily bars, so the anchor day counts whole; a minute-bar VWAP differs a little. Kept on the device, up to 3 per stock.
  An anchor older than the chart's year of daily bars loads the older prices once (up to 5 years).
- **User one-liner:** "The average price paid for the stock since a day you pick, such as earnings, a gap or a low. Close above it = the average buyer since then is up; below it = down."

## Character change on the price chart (CHARACTER-CHANGE, 2026-12-28)
- **Formula:** daily bars against the 9EMA, 21EMA and 50SMA (`charRead` in `docs/index.html`). A visit = the low (from above) or high
  (from below) within 0.25 ATR of the average, after a close 0.5 ATR away; held = a later close (or that one) 0.5 ATR away on the same side. The 9 and
  21EMA use 0.3 ATR for both since 2026-12-31 (owner: CDNA capped four closes at its 21EMA and never got 0.5 under); the
  50MA, weekly lines and the tested 50-day break keep 0.5.
  Respected = 3+ visits held in a row of days on one side. Broke = 2 closes in a row past it. Changed = the first visit held from the new
  side. Failed = back across within 20 sessions of the break (also after a first retest held); the old respect then goes on, and ends at the second failed break in a row.
- **How often (156 stocks, 5 years, at 0.5 everywhere; at 0.3 the 21EMA changes about 1.8× as often, checked on 60 picks over 2 years):** a full change 1.2 times a year per stock in each direction on the 21EMA, 0.7 on the 50SMA.
- **First look (`knowledge/character_change/after_a_change.js`; next 20 sessions in ATR, any day +0.29):** 21EMA bullish +0.48, bearish +0.25;
  9EMA +0.39 and +0.11; 50SMA +0.50 and +0.56. Tested as trades in `knowledge/character-change-study-2026-12.md`: a 50-day that had held a stock
  down 3+ times and is broken made +0.34R against +0.07R for other 50-day breaks; the bearish change didn't predict weakness.
- **On lists (CC-SCREEN, 2026-12-29):** the same read for every radar stock each night (`scripts/char_read.py` `block()`, radar `character`).
- **Weekly (CC-WEEK, 2026-12-29):** on W the same rules on weekly closes and weekly ATRs, for the 10, 30 and 40-week MA and 21-week EMA; failed = back across within 8 weeks.
- **Limits:** reads the chart's own bars, so a stretch older than that shows a "+". 
- **User one-liner:** "An average that price respected from one side breaks, then holds from the other: resistance becomes support (▲) or support becomes resistance (▼)."

## Find VWAPs on the price chart (AVWAP-FINDER, 2026-12-28)
- **Formula:** every swing high and low (5 bars each side) of the last 504 sessions is tried as an anchor (`avwapFind` in
  `docs/index.html`). Offered: the base high (highest high with no close over it for 40+ sessions, else the last one closed over), the
  lowest day after it, then up to 2 lines by held − broke (+1 if both support and resistance) that held 3+ times, more than they broke,
  within 6 ATR of price and 0.5 ATR apart. A visit = within 0.25 ATR; held = a close 1 ATR back; broke = 3 closes in a row past, or one 1 ATR past.
- **Limits:** picked from about 60 lines a stock, so some look good by luck. Not tested as a prediction.
- **User one-liner:** "Anchored VWAPs from the stock's main base high, that base's low, and the swing days whose line price turned at most often. Tap one to see each visit; + keeps it."

## Quick tests on the price chart (QUICK-TESTS, 2026-12-29)
- **Formula:** ten triggers (`QT_TRIGGERS` in `docs/index.html`). Every one is bought at its signal day's close; stop at that day's low, or
  the lower of it and the prior day's; sold at the first close under the 50MA once the price has closed above it, after 120 sessions, or
  counted at the last close if still open. 0.02 ATR lost on each side. All stocks = the same code on ~1,800 liquid stocks (`scripts/quick_tests.py`).
- **Limits:** a handful of trades a stock a year. Today's stocks only. Whether last year's best trigger stays best isn't tested.
- **User one-liner:** "How ten common triggers did on this stock over the past 1 or 5 years, by one trade rule, beside the same trigger on all liquid stocks and buying on any day."

## Gap zones on the price chart + Picks gap chip (DRENDEL-GAPS, 2026-12-18; DRENDEL-SPEC rewrite)
- **Source:** the owner's spec distilled from Nick Drendel's own teaching ("Mastering Unfilled Gaps")
  plus the Deepvue "Drendel Gap Indicator" spec (both summarized in `knowledge/gap-zones-study-2026-12.md`
  § Sources). `scripts/drendel_gaps.py` `gap_zones()` (model "close") + JS twin `gapZones()`.
- **Formula:** up gap = Low > prior Close (zone prior Close..Low; the prior close is the anchor and
  never moves); down gap = High < prior Close (zone High..prior Close). After that, only CLOSES count:
  a close inside the zone shrinks it to that close (support / resistance); a low (high) into the zone
  that closes beyond it is a test (zone unchanged); a close past the anchor closes the gap and it is
  removed. An intraday undercut of the anchor that closes back above it keeps the gap. Still open after
  `GAP_LOOKBACK_SESSIONS` (500) → dropped. The live bar can create a gap (dashed) but its close changes
  none until it settles. Chart draws the 8 nearest (`GAP_MAX_SHOWN`); no size floor.
- **Picks chip (`gapPickChipHtml`):** from `trend_latest.json` (`drendel_gaps.gap_context`, zones
  alive at the prior close): ur = low under the anchor, close back ≥ it; test = low into the zone,
  close above it; inside = close inside (shrink); lost = close under the anchor; near = low within
  `GAP_NEAR_ATR` (0.25) ATR. "(N earlier tests)" = that zone's tests before today. "Down gap N ATR
  above" within `GAP_CHIP_RES_ATR` (3) ATR. Also written: `gap_n_up`/`gap_n_dn` (active gaps),
  `gap_stack` (signed run of same-direction newest gaps). Display only.
- **Limits:** Yahoo daily bars, 1-year pull on charts, so older gaps can't show there. Study results stay
  in `knowledge/gap-zones-study-2026-12.md` and the Lab tab.
- **User one-liner:** "Shaded boxes on the chart: price ranges a stock gapped over and hasn't closed back through. Green = it held there as support, red = it turned price back, grey = untested."

## Top RS — stock-level Picks bucket (PICKS-SOURCES, selector v7, 2026-12-16)
- **Source:** `scripts/collect_picks.py` `select_top_rs()` reads `data/themes/radar_recent.json`
  `names` (`rs`, `dv`, `h52`, `ttm`) from the radar's last session (normally the session before the
  picks date; skipped when it is more than `TOP_RS_MAX_LAG_SESSIONS` behind). Pre-filter: `dv` ≥
  `TOP_RS_MIN_DOLLAR_VOL_M` ($M/day), `h52` ≥ −`TOP_RS_NEAR_HIGH_PCT`, close above SMA50 (`ttm` bit
  `TOP_RS_SMA50_BIT`). Top `TOP_RS_SLOTS` by `rs`, ties by `dv`. Scraped by ticker through the
  `wide` screener block (`build_ticker_list_url`), so the rows have the same 84 columns and base
  filters as every other pick. `list_category` = `top_rs`; `group` = the stock's Finviz industry;
  `grp_*` = that industry's deltas row (`grp_rank_basis` = `rs_rating`).
- **Display:** the first section of Picks → All, then one section per tested list (PICKS-FROM-LISTS, 2026-12-29). Focus scores
  it with the same formula, group strength included.
- **Limits:** RS and prices are from the same evening's close. Left out of the group
  scoreboard (`evaluate_picks.py`, `STOCK_LEVEL_BUCKETS`).
- **User one-liner:** "The nightly Picks list: the 30 highest RS ratings among the stocks the radar tracks, plus every stock on one of that night's tested lists."

## Market state — SPY/QQQ uptrend + follow-through day (MARKET-STATE, 2026-12-17)
- **Source:** `scripts/market_state.py` (Yahoo 2y daily bars, SPY and QQQ) → DERIVED `data/picks/market_state.json`, written by a `continue-on-error` step in `collect_picks.yml`. Constants `MS_*`, `FTD_*` (README § Configurable parameters).
- **Uptrend:** close > EMA21, EMA21 > its value 5 sessions earlier, EMA21 > SMA50, SMA50 > its value 5 sessions earlier. All four parts are in the JSON.
- **Follow-through day:** state machine none → correction (close ≥ `FTD_DD` 8% under the 252-session closing high; day 1 = the lowest close since) → ftd (day ≥ 4, close ≥ +1.25%, volume above the prior day; lasts 40 sessions, day 1 = the FTD day; a close under the rally low returns to correction) → post (window over, until a new closing high). Order of the checks per bar is in `ftd_state`.
- **Display:** a facts-only Today line per index, no verdict colour.
- **User one-liner:** "SPY and QQQ: whether each is in an uptrend, and where it stands in a follow-through day count after an 8% drop from its 52-week closing high."

## Market breadth — Nasdaq-100 / S&P 500 % above averages (MARKET-BREADTH, 2026-12-21)
- **Source:** `scripts/market_breadth_live.py` (definitions in `scripts/market_breadth.py`; Yahoo daily bars of today's members: Nasdaq-100 from jmccarrell/n100tickers, S&P 500 from fja05680/sp500) → DERIVED `data/market/breadth.json` (last 252 sessions of % above the 20/50/200-day SMA, up/down counts, last washout / thrust / 80%+ streak). Live S&P 500 line: DeanFi's `advance-decline/daily_breadth.json` (MIT), read by the app only for a session newer than the evening file and only with ≥ `BREADTH_DEANFI_MIN_STOCKS` (495) names counted.
- **Definitions:** above = close strictly above its own simple N-day average of closes; up/down vs the prior close; washout = a close under `washout_level` (20, the owner's number) % above the 50-day; thrust = under `thrust_from` (20) to over `thrust_to` (60) within `thrust_within` (15) sessions; broad = at or over `overheat_level` (80). Levels come from the JSON's `constants`.
- **Display:** Today card (`breadthCardHtml`, `BREADTH_*` in `docs/index.html`): per index the readings, the last washout (first and sky when ≤ `BREADTH_RECENT_WASHOUT` 20 sessions old), the last thrust, the 80%+ streak; a two-index chart of % above the 20/50/200-day; amber notes for unpriced members and a file older than the newest group data. Facts only; study results stay in the Lab.
- **User one-liner:** "Share of Nasdaq-100 and S&P 500 members closing above their 20, 50 and 200-day averages, with the last washout under 20% above the 50-day and the last thrust."

## Billboard and its QQQ reads (TWIN-DISPLAY, 2026-12-22; BILLBOARD-WATCHLIST, 2026-12-23)
- **Source:** `scripts/market_state.py` `overbought_read()` (`OB_*`) → key `qqq_overbought` in DERIVED `data/picks/market_state.json`: `on`, `rsi14` (Wilder 14), `pct_below_high` (vs the 252-session closing high), `sessions_since_drop` (since the last close 8%+ under it; `since_drop_capped` = none in the 2y pull), `on_sessions` (run length), `last_on` (newest stretch in the pull). `pullback_read()` (`PB_WINDOW` 20, `OB_DROP`, 200SMA) → key `qqq_pullback`: `on`, `close`, `sma200`, `above_sma200`, `pct_below_high`, `sessions_since_drop`, `on_sessions`, `last_on`.
- **Tested results:** `knowledge/market-breadth-study-2026-12.md` § 4c and `knowledge/market_breadth/twin_sweep.md` (radar Top 30 RS, 50 SMA exit, 2017–26); copied into `QQQ_OB_TESTED` in `docs/index.html`, not recomputed. Pullback: § 4d and `knowledge/market_breadth/billboard_signs.md` → `QQQ_PB_TESTED`; signs that failed → `BILLBOARD_FAILED`.
- **Display:** Today billboard (`billboardHtml` over the `BILLBOARD_SIGNS` registry; posted signs on top, then "Signs we watch" = signs that are off with their result and what would turn them on, then a fold of tested signs that didn't pass), a pop-up with the RSI curve and Top N line (`qqqObPopupHtml`), and a Picks banner while it is on (`billboardPicksHtml`; banner only, owner 2026-12-22). Adding a sign: `docs/CLAUDE.md` § Billboard signs. Tags `BILLBOARD_TAGS`: short-term overbought / oversold are the owner's words, the rest ours. No skip / size advice (rule 15).
- **User one-liner:** "Market signs that passed our backtests: posted on Today while they're on, and listed with what would turn them on while they're off."

## Top RS chip — U&R prior low (TREND-PICKS, 2026-12-17)
- **Source:** `price_history.trend_read` on the picks run's 1y pull → DERIVED `data/picks/trend_latest.json` (`TREND_*`). `uar_pdl` = last low < prior bar's low and last close > prior low; `e9_up`/`e21_up` = EMA 9/21 above its value 5 sessions earlier; `stop_atr` = (close − low) ÷ ATR(14).
- **Display:** a chip on `list_category = top_rs` Picks rows when `uar_pdl` is true; on Morning/pre-close `reclaim` cards (`reclaim_ref = prior_low`) of Top RS names, with the stop from the live price and low. Neutral colour, facts only.
- **User one-liner:** "On Top RS names: the day traded under the prior day's low and closed above it, with whether the 9 and 21 EMAs are rising and the stop distance in ATR."

## RS rating and $ volume chip (TOP-RS-CHIP-FACTS, 2026-12-17)
- **Source:** `scripts/price_history.py` `radar_rs_by_ticker()` (field `rs` of `data/themes/radar_recent.json`, the prior session; `rs_date` = that file's last date) and `dvol20_m()` (mean close × volume over the last `DVOL_SESSIONS` 20 bars of the picks run's Yahoo pull, $M) → keys `rs` / `dvol20_m` per ticker in DERIVED `data/picks/trend_latest.json` (no picks.csv column).
- **Display:** one neutral slate chip "RS 98 · $312M/day" on every Picks row (all buckets) and Morning/pre-close card. `$` falls back to Price × Avg Volume on a Picks row when `dvol20_m` is missing; each half hides when unknown. Ignored when the trend file is older than the picks (same rule as the U&R chip). Why these two: in the 10-year Top RS study RS 98–99 vs below and ≥ $125M/day vs below were the two cleanest splits (`knowledge/`); the app shows the numbers only, no colour or threshold.
- **User one-liner:** "RS 98 · $312M/day: the stock's RS rating (1–99, prior session) and its 20-day average dollar volume, shown as plain facts on every pick."

## Top RS checklist chip (TOP-RS-SCORE, 2026-12-17)
- **Source:** `price_history.trend_read` (`adr20_pct`, `stop_pct`, `uar_*`, `ext21_atr`, `first21`) plus `rs`, `dvol20_m`, `top_rs_days20` in DERIVED `data/picks/trend_latest.json`; "crowded" is counted in the app from the day's Top RS rows. PWA `topRsChecks()`, constants `TOP_RS_CHECK_*` (docs/CLAUDE.md).
- **Display:** a pill "✓ 5/6 checks" with one dot per check on Top RS Picks rows, and a Checklist block (one line per check with its value) in the expanded card. Neutral colours; the stop check shows "–" and the count drops to /5 when the last bar was not a U&R. Cutoffs are the owner's six-point checklist from `knowledge/rs-lab-round3-2026-12.md`; the app lists the facts only. **Tiebreaks (TOP-RS-TIEBREAKS, round 4):** `topRsTiebreaks()` adds "+n/4" to the pill and a Tiebreaks block: RS ≥ `TOP_RS_TB_RS` 99, stop ≥ `TOP_RS_TB_STOP_PCT` 3.4% on a U&R day, radar `tts` (template streak, in `trend_latest.json`) < `TOP_RS_TB_TTS_MAX` 47, market-wide template share (`radar_waves.json` `market`) up > `TOP_RS_TB_MKT_PTS` 0.5 pts over `TOP_RS_TB_MKT_SESSIONS` 10 (`knowledge/rs-lab-round4-2026-12.md` § 4).
- **User one-liner:** "The six study checks on Top RS rows: RS 98+, $175M+/day, ADR 3%+, a 1%+ stop on a U&R day, above the 21EMA or a first pullback, not crowded or stale."

## Market reminder line (MARKET-REMINDERS, 2026-12-17)
- **Source:** `scripts/market_state.py` → `data/picks/market_state.json`: per index `above_sma50`, `webster` {state, day, ftd_date, line, rally_low}; top-level `groups` {my_up, up_or_ftd, segment, webster_trouble_both}.
- **Display:** one line above Picks and Morning, near the confirm button of the "I took it" sheet, and under the Today market state card (with each index's Webster detail). Amber left border when the segment is "FTD window only" or "Neither", or both indices are in Webster trouble: a colour for the market's state, not a verdict. Links to the Lab tab section `market`.
- **User one-liner:** "SPY and QQQ against their 50-day average, the market segment and each index's Webster follow-through state, as one line above Picks, Picks live and the ticket."

## M40 rank: close ÷ 40-day average (MOM40 / STOCKBEE-MOMRANK, 2026-12-19)
- **Source:** `scripts/theme_radar.py` (radar schema 7): name fields `m40` = close ÷ its `MOM_SMA_SESSIONS` (40)-day simple average (today included; Stockbee's TC2000 `C/AVGC40`) and `m40r` = its rank (1 = highest) among the names the Top RS bucket ranks (`MOM_RANK_MIN_DOLLAR_VOL_M` $15M/day, within `MOM_RANK_NEAR_HIGH_PCT` 20% of the 52-week closing high, close above the 50-day SMA; ties by $ volume then ticker). `radar_waves.json` `m40_ranks` carries ranks 1..`MOM_WAVES_MAX_RANK` (50).
- **Display:** a violet chip "M40 #k" on Picks rows for k ≤ `MOM40_CHIP_MAX_RANK` (20); an M40 column on Themes → Leaders → Stocks; a "Close ÷ 40-day avg, rank" range filter on Picks and Leaders. Facts only, not a Focus input. Research: `knowledge/stockbee-momentum-rank-2026-12.md` (Lab tab).
- **User one-liner:** "M40 #18: the stock's close ÷ its 40-day average ranks 18th among stocks above their 50-day, within 20% of the 52-week closing high and trading $15M+/day."

## Leader in a 15% pullback (LEADER-HEALTH, 2026-12-24)
- **Source:** `scripts/leader_health.py`, run by `scripts/theme_radar.py` (radar schema 9): top-level `leader_health` {date, items, gone, rules, live} in `radar_recent.json`, copied to `radar_waves.json`. A break = a liquid name ($20M+ 50-day average $ volume, $5+) that closed at a 252-session closing high with RS 90+, then, within 126 sessions of that high, closed 15% (`LH_DEPTH`) under its highest close since. Flags at the break close: G1 close > 10% over the 200SMA, G2 126-session return ≥ 30%, G3 break-day volume < 2× its 50-day average, G4 industry peers' median RS ≥ 75 (3+ peers); green count 0–4, red = 4 − green (the quant-2 tops study's red flags at its own thresholds); `heavy` = break volume ≥ 2×. After the break: failed 50-day retest (5+ closes under, then a high within 1% and a close under), 10 closes in a row under the 50SMA. Tested entry (study E5): the first session within 40 that dips under the prior low and trades back to it, filled at it; stop 0.1 ATR (Wilder 14) under that low; exit a close under the 50SMA. Listed until a close over the old peak or 126 sessions; `gone` 5 sessions. Breaks from `LH_LIVE_FROM` (2026-12-21, the first session after the backtest's last bar) and their entries go to `data/themes/leader_health_signals.csv` (append-only; logged within `LH_CATCHUP` 3 sessions, the first run catches up since `LH_LIVE_FROM`); `live` = their scored outcomes, the rate beside the backtest only over breaks with 120 sessions behind them (`n_full` / `hit_full`).
- **Display:** chip on Picks rows; card in the expanded Picks row and on Lookup (break facts, the four flags ✓/✗, the tops study's later signs, the tested entry's state with its prices, the backtest by green count beside all breaks, the stop-width result under the tested entry: first the reads with the width known at the fill (this fill's group by the width seen at the fill, `ur.sf`, among fills whose day opened under the prior low, `ur.ou`; the hourly cell; the account test; the Lab Top 30 reversal), then the daily table under its own subhead, plain (it reads the width from the day's whole low, which flatters tight stops), and that it isn't past rule 15 (`knowledge/leader_greens/stop_width.json`); the live record); Today card (counts by green flags, new breaks, today's triggers, open entry windows, names that left, live line); ↘n mark in Themes → Leaders chips. Facts and tested results; no sizing, no sell/skip. The combined score (`LEADER_HEALTH_SCORE`) has its own entry below. Research: `knowledge/leader-greens-2026-12.md` option 1, numbers `knowledge/leader_greens/card_numbers.json` (Lab section `leader-greens`).
- **User one-liner:** "A top RS leader that closed at an RS 90+ high, then 15% under its peak: its four green flags at the break, the red ones, later signs and the tested entry."

## Won back after a 15% break (ENTRY-PROOFS, 2026-12-25)
- **Source:** `scripts/leader_health.py` `won_back`, per listed item of the radar `leader_health` block: `lo` the lowest low from the break session through tonight, `won` = (close − `lo`) ÷ (old peak − `lo`), `h` tonight's high, `a` tonight's ATR (Wilder 14). The tested group (app constants `LH_WON_HALF` 0.5, `LH_WON_RS` 70, `LH_WON_FROM` 20 to `LH_WON_TO` 119 sessions since the break): the next session's break of `h`, stop 1 ATR under the fill, exit a close under the 50SMA. The ex-leader sort is the same idea on the RS line: `scripts/leader_edges.py` `fl_rsl_share` → `fallen` items' and armed names' `rsl` (cut 0.4, `FALLEN_RSL`).
- **Display:** on the leader-health card a bar from the low to the old high with the halfway price, this name's group, the table by share, where it's weak; "NN% back" on the Picks chip; Today's leader card lists the group first, highest share first, with tonight's high; chart lines "Half won back" and "Tonight's high". Numbers: `LEADER_COMEBACK` = `cb` of `knowledge/entry_proofs/card_numbers.json` (`scripts/entry_proofs/card_numbers.py`; test). Facts and tested results, no sizing. Research: `knowledge/entry-proofs-2026-12.md`.
- **User one-liner:** "How much of its drop a leader has won back since it broke 15%: 0% = at its low since the break, 50% = halfway to the old high, 100% = at the old high."

## Leader health score (LEADER-HEALTH score, 2026-12-24)
- **Source:** `scripts/leader_health.py` `lh_score` (constants `LH_SCORE_*`), per listed item of the radar `leader_health` block: `sc` tonight, `sb` at the break, `si` the five inputs (1/0), `sv` [close vs the 200SMA %, peers' median RS, close vs the 50SMA %]; the tested entry's `se` (the score at the close before its fill); `sp` the score at the close before tonight; `gone` items carry `sb` and `sl` (last listed). LH = +1 close ≥ 10% above the 200SMA, +1 industry peers' median RS ≥ 75 (G4's peers: 3+ other members of its first Finviz industry), +1 close above the 50SMA, −1 close under the 200SMA, −1 RS rating under 80; −2..+3; an input with no read scores 0. The live log (`leader_health_signals.csv`) records `lh_break` and `lh_entry`; `live.by_lh` / `live.trades_lh` score the live record by level.
- **Display:** a score block on the leader-health card (score now and at the break, the five inputs ✓/✗, tonight's level's tested rates beside all sessions, the next-session tested entry's payoff shape, halves, years, the 60-session exit, the level table, the weak spots, the live line for the break's level); `health n` on the Picks chip and the card badge; Today's counts by score, chips `score · greens/4` ordered by score. On Positions, for a held stock in such a pullback: score, the close before, and how often leaders at that score and distance from the peak made a new high (`posHealthHtml`, `knowledge/position-health-2026-12.md`). Numbers: `LEADER_HEALTH_SCORE` = `scripts/leader_greens/lh_score_constant.py` on `knowledge/leader_greens/lh_score_card_table.json` (test). Facts and tested results, no sizing, no sell/skip. Research: `knowledge/leader-greens-2026-12.md` § The leader-health score (Lab section `leader-health-score`).
- **User one-liner:** "A 15% pullback leader's health, −2 to +3, re-read every close: +1 each for 10%+ over the 200-day, peers' RS 75+ and above the 50-day; −1 under the 200-day or RS under 80."

## Everything on a stock (EVERY-SIGNAL, 2026-12-31)
- **Source:** `SIGNALS` in `docs/index.html`, read client-side from the nightly files already loaded (radar, Live edges, gap checks, sales growers, participation) and the stock's daily bars. Nothing new is stored.
- **On / close / not:** `read(x)` per signal. Close = one condition short and within `SIG_NEAR` (ours). How often a stock that close turned on: `SIG_TURNED` (`close-names-2026-12.md`).
- **Display:** Lookup card, the ◎ Everything button on every chart, an edge's own page (search it by name), Today "Your names tonight" and "Every edge".
- **User one-liner:** "Everything the app knows about one stock in one place: the tested edges it's on tonight, the ones it's close to and what's missing, ranks, groups, scans and Lab rules."

## Live edges (EDGE-BOARD, 2026-12-25)
- **Source:** `scripts/edge_board.py`, nightly after the radar, from `radar_recent.json` and the radar's cached bars: `data/themes/edge_board.json` {date, from, small_n, edges, rows, score, trades}. A row = one stock on one edge while its tested entry can still come (`st` wait: `lv` the price it hangs on, `gap` its distance in ATR, `left` sessions, `s` the stop when it's known in advance) or the evening it came (`in`: fill, stop, R at the close). Edges and their entries: `EDGES`. Signals are logged append-only (`edge_signals.csv`), results once over (`edge_trades.csv`), one trade per stock and edge at a time. `on` = a live trade of the same name is still open since that date (listed, not logged again). `score[edge]`: counts, average R (open trades at tonight's close), `usual` = [average, low, high] of past records of the same length (`sessions`; middle 80%, started every fifth evening), `bt` the finished replay and its years.
- **Display:** Today, on top: per edge its tested R beside its baseline with its weak spot, the tested entry, the stocks nearest entry first (chips; open the list for distances, stops, the stock's own box or points and other lists it is on), ▶ Flip, and the live record (closed by default). Every chart of a listed stock draws its entry and stop (◎, CHART-EDGE-LINES), with each edge's R beside its baseline. Tested results only: no size, no instruction. Research: `knowledge/edge-board-2026-12.md`.
- **User one-liner:** "Every stock with a tested entry for the next session, in one list by edge: the price it hangs on, what that entry made in testing, and a tap to its card."

## Sales growers (GROWTH-LIST, 2026-12-26)
- **Source:** `scripts/sec_growth.py` (nightly, SEC's public data site) keeps `data/themes/growth_facts.json`: per company the latest quarter's end and filing date, sales growth on the year-ago quarter (`g0`), the quarter before's (`g1`), the change over the year in diluted (`sh`) and basic (`bs`) shares, first profit after four losing quarters. `scripts/growth_list.py` lists, in `data/themes/growth_list.json`, names with `g0` and `g1` ≥ `MIN_GROWTH` (25%), basic shares (diluted where a filing has no basic count) up less than `MAX_NEW_SHARES` (10%) and a report under `STALE_DAYS` (200) old, trading $20M+ a day at $5+: `k` quiet = the early-emergence universe (RS 40–89, no RS 90 in 63 sessions) with 0–`MAX_POINTS` (3) of its points; lead = RS ≥ `LEAD_RS` (90) in an industry whose 200-day trend rank is in `STRONG` (0.7 up to 0.9); else = RS 90+ in another industry. One share class per company. The cutoffs are ours.
- **Live record:** `growth_names.csv` logs a quiet name the evening it first shows (again only after 252 sessions); its change is set against the middle liquid stock and SPY over the same days, also when it has left the radar, and its year result goes to `growth_year.csv`. `growth_signals.csv` / `growth_trades.csv` follow the tested trade with `scripts/edge_board.py`'s engine, one trade per stock at a time: edge gr lead, go else, gi RS 90+ with new shares.
- **Display:** Today card "Sales growers" above Early leaders: "Still quiet, to watch" (no price), "RS 90+ in a strong industry" ("over $X" = tonight's high), "RS 90+ with 10%+ new shares"; Show all adds the rest and the weak spots; live lines; ▶ Flip; a card on Lookup and in the open Picks row. Tested numbers = `GROWTH_TESTED` (`knowledge/leader_greens/fundamentals/card_numbers.json`, from `filed.py`: each report used from the day it was filed). Facts and tested results, no sizing, no instruction. Research: `knowledge/leader-fundamentals-2026-12.md` (Lab section `leader-fundamentals`).
- **User one-liner:** "Stocks with sales up 25%+ on the year two quarters running and share count up under 10%: quiet ones the price hasn't noticed, and RS 90+ ones in strong industries."

## Sales growth with new shares (DILUTION-FLAG, 2026-12-26)
- **Source:** `scripts/growth_list.py` `issuers()` → `growth_list.json` `issuers` {ticker: `g0`, `g1`, `sh`, `end`, `filed`, `rs` tonight's rating, `liq` 1 = $20M+ a day at $5+}: every radar stock with sales up 25%+ in both of the last two quarters and its share count up `MAX_NEW_SHARES` (10) % or more in the year. The basic count: the diluted one also jumps when a company turns profitable. Takeover shares and a listing count too. The cutoffs are ours.
- **Display:** chip "◫ new shares +14%" on Picks rows; a card on Lookup and in the open Picks row (falls beside stocks of the same RS band, the RS 90+ break, the steps by new shares); the RS 90+ ones by name on Today's Sales growers card; "◫ new shares" on the name in Today's Early leaders card. Neutral colours, no sizing, no instruction. Numbers `GROWTH_TESTED.issuer`. Research: `knowledge/leader-fundamentals-2026-12.md` finding 3 (Lab section `leader-fundamentals`).
- **User one-liner:** "Sales up 25%+ on the year two quarters running, with the share count up 10%+ in the year."

## Early-emergence list (LEADER-EDGES, 2026-12-24)
- **Source:** `scripts/leader_edges.py` `emergence()` (constants `EM_*`; the frozen cuts and logistic in `knowledge/leader_greens/edges/emergence_model.json`), run by `scripts/theme_radar.py` (radar schema 10): top-level `emergence` {date, items, n, rules} in `radar_recent.json`, copied to `radar_waves.json`. Universe: liquid ($20M+ 50-day average $ volume, $5+), RS 40–89, RS under 90 on each of the last 63 sessions. One point each: RS ≥ 70; 63-session stdev of daily log returns ≥ 2.49%; close ≥ 60.9% over its 252-session closing low; RS line (close ÷ SPY) ≥ 19.7% under its 252-session high; RS minus its 63-session low ≥ 36; 3+ industry peers (its first Finviz industry) at RS 90+. Items = 5–6 points (the list) and 4 (the watch tier): `p`, `pr` (the study's logistic on the same inputs: the chance of a 2× model-book leader by its in-sample fit, 2018–25, base 1.7%), `x` the six values, `ok` 1/0 each, `h` tonight's high (the tested entry is the next session within 20 whose high breaks the prior day's; for the next session that is a break of `h`); `n` {flag, watch, eligible}.
- **Display:** Today card "Early leaders" (names at 5+ with "over $X" = tonight's high, the watch-tier count with the universe's gate, Show all adds the 4-point names, the tested line, ▶ Flip, Lab link; a "left out tonight" line when the radar step failed); a neutral "⇡ early n/6" chip on Picks rows; ⇡n in Themes → Leaders chips; a card in the expanded Picks row and on Lookup (the six inputs ✓/✗, the walk-forward rates beside the base, the tested entry's payoff shape, halves, years, other stops and entries, stop width, floors passed and failed, what wasn't tested). Numbers: `LEADER_EDGES.em` = `knowledge/leader_greens/edges/card_numbers.json` (`scripts/leader_greens/edges/edge_card_numbers.py`; test). Facts and tested results, no sizing, no instruction. Research: `knowledge/leader-edges-2026-12.md` (Lab section `leader-edges`).
- **User one-liner:** "$20M+ a day, $5+, RS 40–89, no RS 90 in 63 sessions, 5–6 of 6 points: RS 70+, big daily moves, far off its low, RS line far under its high, RS rising, 3+ peers at RS 90."

## Ex-leader comeback (LEADER-EDGES, 2026-12-24)
- **Source:** `scripts/leader_edges.py` `fallen_leaders()` (constants `FL_*`), radar schema 10: top-level `fallen` {date, items, armed, n_armed, rules} in `radar_recent.json` and `radar_waves.json` (`tape_up` dropped 2026-12-25: always null). An ex-leader comeback: the highest close of the last 252 sessions is above tonight's; a liquid RS 90+ session at a 252-session closing high came in the 126 sessions up to that peak; the lowest close since is 35%+ under it; RS was under 50 since the peak; liquid tonight; and tonight is the first trigger since the low: a close back over the 200SMA (`ma200`) or RS crossing up through 80 (`rs80`, stage 2; both on one day reads as rs80). `items` = names whose trigger came in the last `FL_RECENT` (10) sessions {ma200, rs80 dates, dep, pk, lo, rs, c, s200, h tonight's high, pe the 200-day trigger's tested entry: [date, fill, 0] once the first prior-day-high break within `FL_PDH_LOOK` 20 came, [null, h, sessions left] while it can, [null, null, 0] when none came}; `armed` = the same ex-leaders not back over the 200-day since the low (the `FL_ARMED_MAX` 40 nearest, with the 200-day and the gap: % the 200-day is above the close).
- **Display:** Today card (ex-leaders back over the 200-day in the last 10 sessions with "over $X" while the tested entry hasn't come; an RS-80-only name as a plain "ex-leader" chip; then the nearest armed names with their 200-day, the tested line with the failed noise test, ▶ Flip, Lab link); a neutral chip on Picks rows ("↺ ex-leader 200-day", plain "↺ ex-leader" for an RS-80-only name, "↺ ex-leader under 200-day" when armed: RS 80 is named only inside the card); ↺ in Themes → Leaders chips; a card in the expanded Picks row and on Lookup (what happened, the 200-day result beside never-leaders with payoff shape, halves, years, other entries and stops, tape, the depth bins with this name's bin in bold; the RS-80 line and its lumpiness (2025 alone vs −0.16R a trade without it); "did not pass the noise test"; what wasn't tested). Numbers: `LEADER_EDGES.fl`. Research: `knowledge/leader-edges-2026-12.md`.
- **User one-liner:** "An ex-leader (RS 90+ at a 52-week high) that fell 35%+ and lost RS 50, on its first close back over the 200-day since the low, or its RS crossing back through 80."

## 200-day trend rank (LEADER-EDGES, 2026-12-24)
- **Source:** `scripts/leader_edges.py` `group_slope()` (constants `GS_*`), radar schema 10: top-level `group_slope` {date, kinds: {industry|theme: {group: [slope %, rank 0–1]}}, takeoff, rules} in `radar_recent.json` only. Group index = the compounded median member daily return over today's Finviz members with bars (5+); slope = % change of its 200-day SMA over 21 sessions; rank = percentile among groups of the same kind. `takeoff` (industries): a group whose rank reached 0.9 after 63 sessions with a computed rank under it (a session with no rank doesn't count as outside: 2026-12-25 fix), in the last 10 sessions, with its top 3 liquid members by RS that close [ticker, RS then, RS tonight] (needs 4+ liquid members with RS, as the study).
- **Display:** Themes → Ranks: "200-day trend NNth" on each row, a "200d trend" sort, "⤴ take-off" on a group that took off, a pop-up with the tested dose by decile, IC, halves, years and member trades (themes marked an upper bound), and the take-off block: the tested R line first, then the top 3 names. Numbers: `LEADER_EDGES.gs`. Research: `knowledge/leader-edges-2026-12.md`.
- **User one-liner:** "A group's rank by how fast its 200-day average is rising (change over 21 sessions), among groups of the same kind. ⤴ take-off = into the top 10% after 63 out."

## Slipped off the Top 30, coming back (RECLAIM-CARD, 2026-12-23)
- **Source:** `scripts/theme_radar.py` `reclaims()`: `radar_waves.json` / `radar_recent.json` `reclaims` {date, items, watch, first, rules}. On the radar's RS Top 30 (`RC_LIST_N` 30, RS rating then $ volume; no $2B floor, so not exactly Picks' list, and names in tonight's Picks Top RS are dropped: `drop_picks`) on an evening within `RC_LIST_SESSIONS` 25 sessions but not the last one, $15M+/day, at most 4 ATR over the 50-day SMA. `items`: closed back above the 21 or 9EMA after 1 to `RC_MAX_UNDER` 10 closes under. `watch`: still under one, with that average's value (`lv`) and the distance in ATR (`gap`); `cap` = the 21EMA above it when that one has been under for more than 10 closes.
- **Display:** a Today card under the rested legs: names back above, then the nearest names still under (`RECLAIM_WATCH_SHOWN` 6, Show all), the backtest beside its same-day baseline, chart flip, Lab link. No size, no advice. Research: `knowledge/reclaim-study-2026-12.md` § On the radar's own list (Lab section `reclaim-watch`).
- **User one-liner:** "Stocks that were in the radar's RS Top 30 in the last 25 sessions, dropped off, and closed back above the 21 or 9EMA after 1–10 closes under it."

## VARS days (VARS-DAYS, 2026-12-28)
- **Source:** `scripts/vars_days.py` (constants `VD_*`), radar schema 11: top-level `vars` {date, n, sessions, min_rs, few, items: {ticker: [days, rank, fifth]}}, copied to `radar_waves.json`; every night's names appended to `data/themes/vars_days.csv`. RS 90+, $20M+ a day over 50 sessions, $5+. Schema 12 adds the plain count for every stock (name field `vd`, no rank).
- **Display:** Lookup card with the five tested fifths, Themes → Leaders → Stocks sort and column, and the amber "RS from a few big days" mark. Numbers: `VARS_DAYS_HISTORY`. Research: `knowledge/vars-rs-2026-12.md` (Lab section `vars-days`).
- **User one-liner:** "Of the last 126 sessions, on how many the stock's move in its own ATRs beat SPY's move in SPY's ATRs. Ranked among tonight's RS 90+ stocks."

## Big-company VARS switch (VARS-SWITCH, 2026-12-29)
- **Source:** `scripts/vars_switch.py` (constants `VS_*`), radar schema 14: top-level `vars_switch` {date, state, mega, p_mega, mega_names, fast, p_fast, lists, floor_m, mega_low, fast_on, n_big, big: {ticker: 3/2/1}}, copied to `radar_waves.json`; each night appended to `data/themes/vars_switch.csv`. Percentiles against `data/themes/vars_switch_history.csv` (the study's weekly rows 2003–26). `big` = $5B+ RS 90+ names (VARS days' gates) by third of VARS days.
- **Display:** a line on Themes → Leaders → Stocks and in Lookup's VARS days card, the `$5B+ top third` sort (that third only), the ▲ mark on Leaders rows, the Screen list `$5B+ top third`. Numbers: `VARS_SWITCH_HISTORY`. Research: `knowledge/vars-switch-2026-12.md` (Lab section `vars-switch`).
- **User one-liner:** "Whether sorting $5B+ RS 90+ stocks by VARS days is paying right now: on, fading or off, from mega-cap leadership and the sort's own last results."

## Narrow the net (NARROW-NET-ZONE, 2026-12-30)
- **Source:** radar `narrow` (`scripts/narrow_live.py`, constants `NN_*`, schema 15): tonight's Top 30 as the dated study read it ($1B+ names over their 50-day, $15M+ a day, within 20% of the 252-session closing high, by unrounded RS score), each with its 3-month move, industry names on the list, same-industry triggers today, RSI(21), place in its industry, share of the industry over the 50-day and how far under its 252-session closing high it was on QQQ's lowest close of the last 63; and the market's net new highs (10-day). Industry = the Finviz industry basket, then `market_caps.json` `industry` for names past a basket's 40 largest. Copied to `radar_waves.json`. Checked against the study's own features: `knowledge/narrow_net/live_parity.csv`.
- **Display:** a ✂ chip on Picks rows on that list (the last tested step breakouts and undercuts get through), the card in an open row and its pop-up (one ✓ / ✗ per rule, tonight's reading, its line, kept vs dropped R at $5B+, the step's R at the stock's own $1B / $5B / $10B floor), the Filters row "Narrow the net" (breakout or undercut rules, up to a step), a line on Picks with tonight's net new highs, and the Billboard sign "Net new highs in the middle band". Numbers: `NARROW_TESTED` = `knowledge/narrow_net/app_numbers.json`. Research: `knowledge/narrow-net-2026-12.md` (Lab section `narrow-net`). Every rule and line is ours.
- **User one-liner:** "Tonight's RS Top 30 against the entry rules that held in our test of companies as they were, 2003–26: one mark per rule, with its tested R."

## RS Top 30, where the R was (STACKED-EDGES, 2026-12-24)
- **Source:** radar `stack` (`scripts/theme_radar.py stack()`): place in industry and on the list by unrounded `rs_score`, 60-session correlation with SPY, tomorrow's lines. R per box = `STACK_GRID` in `docs/index.html`, from `knowledge/entries_exits/stacked_edges.md`.
- **Display:** Today map, one ▦ chip on Picks / Morning / Watch, card in an open Picks row and Lookup, chart deck best box first. Research: `knowledge/stacked-edges-study-2026-12.md`.
- **User one-liner:** "The radar's RS Top 30 on a map of nine boxes: its place in its industry by how closely it follows SPY, each with what trades there made since 2018."

## #1 in industry (RECLAIM-CARD, 2026-12-23)
- **Source:** `reclaims.first`: tonight's Top RS list members with the highest `rs_score` (unrounded RS) of their Finviz industry, `RC_MIN_INDUSTRY` 5+ scored members.
- **Display:** a neutral chip on Picks rows. Not on the off-list card: there it didn't beat the same day's other names. `reclaims.first_top` (RANK-VOLUME) adds "RS top 10". Research: `knowledge/winners-losers-2026-12.md`, `rank-volume-study-2026-12.md`.
- **User one-liner:** "The highest RS score among its Finviz industry's largest stocks ($1B+, up to 40), marked on stocks in the radar's RS Top 30."

## Moves on its own (OWN-MOVES-MARK, 2026-12-24)
- **Source:** `reclaims.own` {ticker: correlation}: tonight's Top RS list members whose daily moves had a correlation under `RC_OWN_CORR` 0.2 with SPY's over `RC_OWN_SESSIONS` 60 sessions (`own_moves()`; every one of the 60 moves needed; not `RC_OWN_SKIP` drug industries, which did the opposite, nor names over 4 ATR from the 50-day, not tested; key left out when SPY didn't load).
- **Display:** a neutral chip on Picks rows; with the correlation; tested results in the Guide and tooltip. Passed the bar in all six cuts of `knowledge/spy-linked-study-2026-12.md` § The weak end. The linked end (0.5+) has no mark.
- **User one-liner:** "The stock's daily moves had a correlation under 0.2 with SPY's over the last 60 sessions, marked on stocks in the radar's RS Top 30."

## Rested leg (RESTED-LEG, 2026-12-20)
- **Source:** `scripts/theme_radar.py` (radar schema 8): top-level `rested` {date, items, rules} in `radar_recent.json`, copied to `radar_waves.json`. Per Top RS name (RS rank ≤ `RL_RS_RANK_MAX` 20 in the m40r pre-filter, 0 < (close − 50SMA) ÷ ATR ≤ `RL_EXT_MAX_ATR` 4, 9 and 21 EMA rising): 40-session high ÷ low ≥ `RL_LEG_MIN` 1.9, ≥ `RL_REST_MIN` 3 sessions since the 10-session high, no day ≥ `RL_SPIKE_MAX` 60% of the 40-session log move; `vdu` = 5-session ÷ prior 15-session volume, quiet ≤ `RL_QUIET_MAX` 0.8. States running / forming / triggered (undercut-and-reclaim of the prior low, 9/10/21 EMA or 50 SMA, low within 1 ATR). Triggered rows go to `data/themes/rested_signals.csv` (append-only). QQQ vs its 200-day: `market_state.json` `above_sma200`.
- **Display:** chip on Picks, Morning, Watch and Positions; card in the expanded Picks row and on Lookup (story, what to look for with trigger prices, the reads, the backtest's payoff shape); Today card; chart overlay (leg box, rest shading, quiet-volume tint, trigger / stop / 50-day exit lines); Positions line for trades taken from one (`meta.setup`). The owner relaxed the facts-only rule for this setup (2026-12-20): the card states the backtest's results in plain words; no position size. Research: `knowledge/rested-leg-robustness-2026-12.md` (Lab section `stockbee-rested`).
- **User one-liner:** "A Top RS leader after a 90%+ 40-day run, paused 3+ sessions with no one-day spike. ◇ forming: tomorrow can trigger; ◆ triggered: dipped under a line, closed above."

## ATR from 50MA dots, 9EMA, RSI and MACD panels on the price chart (CHART-IND, 2026-12-21)
- **Formula:** ext = (close − SMA50) ÷ Wilder ATR(14), per bar on the 1-year pull (`ext50Series`). Yellow dot
  over the bar when ext ≥ `EXT50_DOT_ATR` (7), including the still-trading last bar (live close). Tap read shows
  "±N.N ATR from 50MA" for every day. RSI = Wilder `RSI_PERIOD` (14); MACD = EMA `MACD_FAST` (12) − EMA
  `MACD_SLOW` (26), signal EMA `MACD_SIGNAL` (9), histogram = difference. 9EMA = EMA(9) of closes.
- **UI:** legend buttons (saved in `fvt_chart_overlays_v1`): 9EMA off by default, dots on, RSI / MACD panels
  closed by default (`IND_PANEL_PX` 44 px each). Display only.
- **User one-liner:** "Price chart: a yellow dot over a bar that closed at least 7 ATR above its 50-day average. The tap read gives every day's distance from the 50MA in ATR."
