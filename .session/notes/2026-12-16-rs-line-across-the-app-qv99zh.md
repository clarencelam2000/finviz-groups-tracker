## 2026-12-16 — RS line vs SPY across the app: radar screen, Picks chip, Today, chart "before price" (RS-LINE-RADAR / RS-LINE-LEAD)

**Status:** PR open (owner tier: `scripts/theme_radar.py` + `docs/`). Safe to close once it merges; then RS-LINE-LIVE.

**Owner ask:** build on the RS line chart (PRICE-CHART, 12-15): improve it and bring it to more views; autonomous, surprise me.

**Pick and why:** the RS line only existed on one chart at a time, so "which stocks have their RS line at a high
right now" (the IBD/Minervini leading tell, especially *before* price) couldn't be asked across the market.
The radar already has 2 years of bars for ~2,300 $1B+ stocks; one extra SPY fetch makes the line for all of them.

**Landed (one PR, no CSV change):**
- `theme_radar.py` schema 5: `RS_BENCH_SYMBOL` (SPY, `fetch_bench`, never fatal), pure `rs_line_flags()`; name field
  `rsl` (% below the line's 252-session high, exactly 0 only at a high), basket counts `rsl`, `rslp` (at a high while the
  close isn't at its 52-week closing high), waves `market.rsl/rslp` + `rsl_names` {high, lead} (~2 KB, for the Picks chip).
  Dropped a third `rsl_n` series (60 KB raw, nothing read it). Full file +~110 KB raw / ~+10 KB gzip; ~12 s compute.
- PWA (`RS_LINE_MIN_SCHEMA` 5): Leaders toggles "● RS line high" / "● RS high before price" (count line + Δ + Rising
  when alone), teal/blue dots on chips and Stocks rows, market card line; Picks row chip; Today line count; Lookup
  "Radar today" line; chart-flip facts. Older radar file: toggles hidden, a saved RS screen switched off.
- Price chart strip (RS-LINE-LEAD): blue dots = RS high while price is below its pull high; caption = line's % vs SPY
  over the view + "at a 1-year high, before price"; tap read adds "RS +x% vs SPY since M/D(/YY)". Caption moved above
  the strip (it covered the newest dots).
- Guide `rs_line` (tabs lookup/themes/picks) + moaty-metrics, README/CLAUDE.md/docs CLAUDE.md rows, release 2026.12.16, sw v165.
- Tests: `tests/test_pwa_rs_line_radar.py` (6 Node + 3 Playwright), +7 in `test_theme_radar.py`, +2 in
  `test_pwa_group_etf.py`, +1 in `test_pwa_card_chart.py`. Non-browser suite 1,996 passed; local smoke all clear.

**Real-data check (local radar run, 2,306/2,306 priced, 12/14 session):** 2,007 stocks with a year of line, 81 at an
RS-line 52-week high, 73 of them before price (SPY pulling back). Leaders "before price": Biotech 8, Medical Devices 7,
Entertainment 6, Regulated Water 4. 12 Picks rows got the chip. KOD chart: 22 RS highs in 1Y, 6 before price.

**Decided myself:** 252-session high (same window as the radar's price 52w high); "before price" needs the template's
year of prices (else just "high"); chip/dot colours teal = high, blue = before price (IBD's blue-dot convention).

**Next:** RS-LINE-LIVE; ideas RS-LINE-BENCH (RS vs the sector/closest ETF on the chart), RS-LINE-STUDY.
Sandbox: Python Playwright needs `/opt/pw-browsers/*-1259` → `-1243` symlinks (not committed).

### Review fixes (same PR)
- Reviewer subagent: no correctness bugs; two edge cases fixed: RS toggles now hidden when the radar run didn't load SPY (`rsLineAvailable` checks `rules.rs_line_bench`), and an older radar file no longer wipes a saved RS-line toggle (screen uses `eff`, saved prefs untouched). Review comment posted on PR #565.

## Follow-up PR (same day, owner: "keep going"): RS benchmarks, 21EMA, ETFs, Morning
Status: PR open, owner merges (owner tier). Branch restarted from default after #565 merged.

### What landed
- **RS-LINE-BENCH:** chart RS strip's benchmark button (`.pc-rs-bench`, `__rsBench`) cycles SPY →
  sector SPDR (`SECTOR_ETFS`) → industry's closest ETF (`basketEtfFit` best); pure
  `rsBenchChoices`/`rsBenchPick`/`rsBenchNext`; saved under `RS_BENCH_KEY`. Industry/sector from
  Lookup result → picks row → `industry_members.json`, sector via taxonomy (`rsBenchInfo`). Each side
  file loads once (`_rsBenchLoads`); stays on SPY until the ETF's bars land. Charts carry
  `opts.symbol`. Checked locally on NVDA: SPY −35.9% → XLK −27.5% → SOXX −9.2% over 6M.
- **RS-LINE-MA:** dashed EMA(`RS_LINE_EMA` 21) of the RS line on the whole pull; caption
  "above/below its 21EMA".
- **RS-LINE-ETF:** `basket_etfs.rs_facts()` → etf_board.json schema 2 `rsl`/`rse`
  (`BOARD_RS_MIN_BARS` 200). Themes → ETFs: `RS` trend label, ● RS high (blue = before price,
  `etfRsState`), Sort → RS high. Real run (12/14 close, 200 ETFs): SPY 10.5% off its high; only XPH,
  FXH, REZ at RS-line highs, all before price; 127 with the line above its 21EMA.
- **RS-LINE-MORNING:** `rsLineChipHtml(ticker)` shared by Picks rows, Morning cards, Watch cards.
- **RS-SINCE-ENTRY:** Positions Details row "vs SPY since entry" (pure `posVsSpy`): stock % since entry,
  SPY % from its entry-day close to its close on the position's last bar date, and the RS gap.

### Correction
- The first PR's summary called RS-LINE-LIVE "RS on Morning reads". It's the post-merge check of the
  first nightly run (Dec 16 evening); still open, now also covers the ETF board schema 2.
- Review (PR #569): no bugs. Fixed nits: benchmark button shows on SPY too (side files load once
  either way), "(XLK loading…/didn't load)" hint while a benchmark ETF is pending, saved RS sort on
  an older board falls back for Rotation too, `rsBenchInfo` memoized for scrubbing, `posVsSpy`
  turns a UTC `created_at` into its ET date, docs/CLAUDE.md table row fixed.

## Third PR (same day, owner: "RS deeper and wider"): vs SPY today, RS filters, Positions chip
Status: PR open, owner merges (owner tier: touches `scripts/collect_morning.py`). Branch restarted from default after #569 merged.

### What landed
- **RS-TODAY:** `collect_morning.py` scrapes SPY/QQQ (`MORNING_BENCH_TICKERS`) in their own request after
  the card scrape → DERIVED `data/picks/sessions/<session>_bench.json` (pure `build_bench_payload`). PWA:
  pure `vsSpyToday()` (day % − SPY day %, points, same session date only) → "vs SPY today" row on
  Morning / Pre-close / Watch cards and a Morning sort pill "vs SPY" (only once a file exists).
  Guide `vs_spy_today`. First file: the 10:05 run on Dec 17.
- **Finding (fixed):** the Finviz screener drops ETFs from a `t=` list that also holds stocks (curl from
  cloud, 2026-12-16: `t=NVDA,SPY` → NVDA only; `t=XLK,NVDA,SPY,AAPL` → AAPL, NVDA; `t=SPY,QQQ` → both;
  `t=ZZZQX,SPY` → SPY). So a watched or held ETF in a mixed batch never got a quote. `fetch_ticker_quotes`
  now asks once more for missing tickers on their own (`retry_missing`, default on; skipped when all
  are missing). Shared with `collect_held.py`, so held ETFs get their EOD bar too.
- **RS-FILTERS:** pick filters (Picks + Morning) `rsl` (RS line high / before price, via `pickRsLine`;
  chips hidden until the radar is schema 5) and `minVsSpy` ("Today vs SPY ≥ N pts"; Picks from the EOD
  benchmark, Morning from the same scrape). Live check, 12/15 close (SPY −1.27%): 28 of 113 shown picks
  beat SPY by 1+ point.
- **RS-LINE-POS:** RS line chip on Positions cards.

### Next
- RS-TODAY-LIVE (SPRINT): Dec 17 after 10:05 ET, check `morning_bench.json` landed and cards show the row.
- RS-LINE-LIVE still open (tonight's radar schema 5 run turns the RS filter chips on).
