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
