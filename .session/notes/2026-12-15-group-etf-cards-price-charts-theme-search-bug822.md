## 2026-12-15 — Lookup: closest ETF on every group, candle charts with RS line, theme search (GROUP-ETF / PRICE-CHART / LOOKUP-THEME)

**Status:** PR open (docs/ feature). Safe to close once it merges; then GROUP-ETF-LIVE.

**Owner ask:** "Airlines should give me the JETS stuff, chart and info" without looking up JETS; more and more
accessible charts; autonomous, surprise me.

**Answer to "do we have ETFs for every group?":** mostly. basket_etfs.json (12/14): 98 of 136 industries and
35 of 40 Finviz themes have an ETF with r ≥ 0.8 and above SPY's r; all 11 sectors have a Select Sector SPDR.
The rest (e.g. Advertising Agencies, best XLC r .67) now say "No ETF moves closely" with the nearest one.

**Landed (one PR, PWA only, no data/CSV change, no new fetch endpoints):**
- **Closest ETF card** (`groupEtfCardHtml`, pure `groupEtfChoices`) on industry/sector/theme lookups, after the
  group card: the ETF's full setup (price, MAs in % and ATR, ATR, 52w high, volume, 1mo/3mo vs SPY) + chart, pills
  to switch between listed ETFs, links. Sectors use `SECTOR_ETFS` (mirror of etf_overrides.csv SPDR rows, tested).
  Group lookups drop the duplicate Closest ETFs chips from Inside. Overlay "Group vs its ETFs" appears once
  etf_board.json exists.
- **Price chart** (`priceChartModel`, `priceChartHtml`) replaces the 56px sparkline on "This stock" too: daily
  candles, 21EMA/50/200MA (computed on the full year), volume, 3M/6M/1Y pills (saved), tap/drag to read a day.
- **Surprise: RS line** (`rsLineSeries`, `rsPanelHtml`): price ÷ SPY under every chart, teal dots on 1-year RS
  highs (after 21 sessions), "at a 1-year high" when today is one. Guide `rs_line` (+ moaty-metrics).
- Review fixes: one in-flight theme-members fetch, `doLookup` waits for theme names, ETF card shows its bars date, RS caption says "N sessions of data" on short pulls, dead `setupSparkSvg` removed.
- **Theme search** (`themeNames`, `themeLookupHtml`): Finviz themes in typeahead ("Th" badge), exact match and
  aliases (space, crypto, quantum, robots, cyber); theme card = members, basket 1W/1M/3M, Radar ›, charts grid,
  closest ETF card, % above 21EMA, radar counts, member chips. Industry wins a name clash (Semiconductors).
- Release folded into 2026.12.15.5 (Dec 15 already had 2 entries; bullets merged to stay at 6), sw v158.
  README + docs/CLAUDE.md rows.

**Checks:** new `tests/test_pwa_group_etf.py` (5 Node) and `tests/test_pwa_group_etf_lookup.py` (4 Playwright)
pass. Python Playwright launches in this sandbox after symlinking `/opt/pw-browsers/chromium-1243` →
`chromium-1259` and `chromium_headless_shell-1243` → `-1259` (pip playwright 1.66 expects 1259; not committed).
Full browser suite: see PR. Node Playwright with live data: Airlines/JETS, Technology/XLK, Gold/GDX, Advertising
Agencies (none), Space Tech/UFO, crypto alias, AVGO/LLY charts, scrub + pills, 0 page errors. pwa_smoke local: all clear.

**Next:** GROUP-ETF-LIVE, PRICE-CHART-PICKS (idea), LOOKUP-THEME-STOCK (idea).
