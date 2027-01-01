# docs/ — PWA (GitHub Pages)

> Loads only when working in `docs/`. Root `CLAUDE.md` has the project-wide picture; this
> file holds detail specific to `index.html` / `sw.js` that doesn't need to load every session.

`docs/` is named per GitHub Pages convention: "Deploy from branch → /docs" only supports `/`
or `/docs` as source. Do not rename it without switching to GitHub Actions deployment first.

## PWA display thresholds (near top of `<script>` in `index.html`)

These constants gate visual indicators in the PWA. Edit them directly in `index.html` — they
are not derived from the CSV pipeline. Any change must also update `README.md` § Configurable
parameters and, if it's a scoring/display constant tracked by the anti-drift guard, bump
`data/picks/display_methodology.json` (see `scripts/CLAUDE.md` § Picks pipeline).

> **Note (2026-08-31):** `groupPerfCard()`/`contextSignalCard()` empty-state copy doesn't assert
> "not tracked" as fact anymore — `findGroupData()` can't distinguish a genuine taxonomy gap from
> a failed/incomplete data load, so both now say data didn't load and offer a `window.__refresh()`
> button instead. See PR #381.

| Constant | Default | Controls |
|----------|---------|---------|
| `TAPE_WINDOW` | `10` | Market tape matrix (Today tab): SPY sessions per read. Mirrors `analyze_signals.EFFICIENCY_WINDOW` — keep equal. |
| `TAPE_DIRECTIONAL_MIN` | `0.30` | Market tape: efficiency ratio at/above this = "moving one way" (Trending/Drifting); below = "going nowhere" (Choppy/Quiet). Sits between the labelled thrust (~0.51) and the rest (0.14–0.22). |
| `TAPE_WIDE_MIN` | `1.0` | Market tape: 10-session sum of SPY |daily moves| ÷ its historical median at/above this = wide swings; below = tight/narrow candles. |
| `TAPE_MAX_SPAN_DAYS` | `20` | Market tape: if the 10-session window spans more calendar days than this, benchmark rows are missing and no state is called (amber gap note instead). |
| `TAPE_HISTORY_SESSIONS` | `30` | Market tape history strip (TAPE-5): past sessions shown as coloured cells (one tape read each, computed with only data up to that day, `computeTapeSeries()`); tap one for its read. ▲/▼ on Trending/Drifting cells. Display-only. |
| `TAPE_INDEX_TICKERS` | `['SPY','QQQ']` | Market tape index rows (TAPE-5, `computeIndexRows()`): day/week %, price vs 20/50/200MA and % below the 52-week high from the newest `benchmark/snapshots.csv` row per ticker. Each must be in `BENCH_TICKERS`. IWM left out (owner: not their process). |
| `TAPE_PART_CHANGE_SESSIONS` | `5` | Market tape participation line (TAPE-5, `computeParticipationTotals()`): "N% above 21EMA N sessions ago". The all-industries % is the member-weighted mean of `breadth_recent.json` (industries share no stocks); weights are today's member counts. |
| `TAPE_LEADERS_N` | `5` | Market tape rotation chips: how many industries in each of the "Gaining strength vs own trend" (top by `regime_short_long`) and "Fading vs own trend" (bottom) rows. Display-only. NEW / Nd streak badges compare against the same N on prior sessions. |
| `ROTATION_CHIP_TOP` | `14` | Movers cards (NH-CHIP-1, 2026-12-10): show a teal "Rotation #N" chip when the group ranks N-th by `regime_short_long` among its peers today and N ≤ this. Mirrors `ROTATION_SLOTS` (14) so it marks the groups the Rotation picks bucket takes; keep the two equal. Hidden when there are ≤ this many peers (sectors). 0 hides the chip. Replaced the NH chip on Movers. |
| `REGIME_THRESHOLD` | `0.15` | Boundary between Emerging / Established / Fading buckets in the Momentum tab's Rotation view (peer-rank `regime_short_long`). Also the card color cutoff — must stay consistent (uses `REGIME_THRESHOLD` in both places). No longer used by the vs Mkt tab since RS-SPARSE (2026-12-02) — see `RS_TF_DAYS`. |
| `PART_THRUST_LO` / `PART_THRUST_HI` / `PART_THRUST_WINDOW` / `PART_THRUST_COOLDOWN` | `30` / `70` / `10` / `15` | Themes tab → Participation (moved from Strength 2026-12-14; THEME-BREADTH, 2026-12-10; `partThrustIdx()`): thrust = % above 21EMA ≥ 70 after ≤ 30 within the prior 10 of the industry's own non-null rows; 15-row cooldown. Must mirror `knowledge/theme-breadth/tb_core.py`. Reads `data/themes/breadth_recent.json` (`PARTICIPATION_URL`, lazy-loaded on first open). Not stored. Tests: `tests/test_pwa_participation.py` (Node). |
| `PART_BROAD_SHARE` / `PART_BROAD_DAYS` / `PART_BROAD_GAP_DAYS` / `PART_EARLY_LOOKBACK_DAYS` | `25` / `5` / `30` / `21` | Participation `partEpisodes(data, minNames)`: broad thrust = ≥ 25% of eligible industries (n ≥ the Min stocks choice) thrusting within 5 sessions, > 30 calendar days apart; "thrust first" = thrust within 21 calendar days up to that date. Facts only (date, counts, names, % now) — no verdict copy. |
| `PART_THEME_MAX_SHARED` / `PART_THEME_HOME_N` | `3` / `2` | Participation Industries/Themes toggle (THEME-BREADTH-THEMES, `state.participationKind`, session-only): label-only mirrors of `scripts/theme_breadth.py` `THEME_MAX_SHARED` / `THEME_HOME_N` (THEME-HOME 2026-12-18: a stock in 4+ themes counts only in its 2 home themes). Themes read `breadth_recent_theme.json` (`PARTICIPATION_THEME_URL`, `loadParticipationThemes()`). The broad-thrust date always comes from industries; in Themes the "thrust first" list is `partThrustFirst(themeData, date, minN)` (themes thrusting in the `PART_EARLY_LOOKBACK_DAYS` up to it). |
| `PART_SIZE_SESSIONS` / `PART_COVERAGE_WARN` | `5` / `0.9` | BREADTH-NULL-LAST (2026-12-18): breadth files carry `nn` (stocks counted per session) and, for themes, `m` (counted tickers). Pure `partSize(b)` = max `nn` over the last 5 sessions (fallback `b.n`) feeds the Min stocks filter, `partEpisodes` and `partThrustFirst`, so a thin last session (Yahoo null closes, 12/17: 1,326 of 1,850) can't hide groups or erase a broad thrust. Pure `partCoverage(data)` → amber `.part-coverage` note under 90%. Lookup themes: `stockThemes` marks `counted` from `m`, `lookupThemesHtml` stars them. Tests: `tests/test_pwa_participation.py`, `tests/test_pwa_lookup_themes.py`. |
| `LEADERS_HEAT_SESSIONS` / `LEADERS_HEAT_FULL_PCT` | `40` / `50` | HEAT-MORE (2026-12-18): Themes → Leaders "Show: List / Heat map" (`state.leaders.view`, saved in `LEADERS_PREFS_KEY`; heat only when `leaderSeriesKey` has a stored history): pure `leaderHeatValues(series, base, n)` = passing ÷ `tt_n`, 50%+ full green, `.leader-heat-row`. Themes → ETFs "Show: List / Heat map / Rotation": `.etf-heat-row` cells = rank heat (`rankHeatValue`) over `THEME_RANK_HEAT_SESSIONS`. Chart flipper facts: groups "N of M pass template", stocks "Template n/8 (misses …)" via `leaderMissed`. |
| `PART_MIN_STOCKS_CHOICES` / `PART_MIN_STOCKS_DEFAULT` / `PART_MIN_STOCKS_KEY` | `[8,15,25,35]` / `15` / `fvt_part_min_stocks_v1` | Participation "Min stocks" pills (replaces `PART_EPISODE_MIN_NAMES`): one choice that both hides industries with fewer stocks (`b.n`) from the list and sets `partEpisodes` eligibility (passed in as a parameter; the function stays pure). Persisted in localStorage. |
| `PART_EPISODE_SHOW_SESSIONS` / `PART_SPARK_SESSIONS` | `40` / `40` | Participation: show the broad-thrust line while it is ≤ 40 sessions old; sparkline length (fixed 0–100 scale, dashed guides at 30/70). |
| `RADAR_MIN_NAMES` / `RADAR_QUIET_SESSIONS` / `RADAR_NEW_WAVE_SESSIONS` / `RADAR_LIST_MAX` / `RADAR_LIQUID_M` | `3` / `20` / `5` / `25` / `500` | Themes → Radar (THEME-RADAR, 2026-12-14; `radarFacts()`, `radarWaveText()`, `renderRadar()`): burst day = 3+ bursting names; burst days < 20 sessions apart = one wave (a wave older than the file reads as "burst days on N of 130 sessions"); "New burst waves" = started within 5 sessions; 25 rows before Show all; chips $500M+/day brighter. Reads `radar_recent.json` (`RADAR_URL`, `loadRadar()`, lazy); the Today line reads the small `radar_waves.json` (`RADAR_WAVES_URL`, `loadRadarWaves()`) unless the full file is already loaded. `radarFreshness(data, newest)` (pure) + `radarAsOfHtml()`: stocks priced (`coverage`, schema 2+) and an amber line when the radar's last date is before `state.latestSnapshotDate`; the Today line adds "as of M/D" then. Lookup "Inside <industry>" adds `radarLookupHtml()` (counts + the stock's own Leading/Mediocre/Lagging), "Radar ›" → `__openRadar(name)`. Tests: `tests/test_pwa_theme_radar.py`. |
| `RADAR_RET_SESSIONS` / `RADAR_WEAK_LAG_SHARE` / `RADAR_SORT_MIN_NAMES` | `21` / `0.5` / `8` | Radar order (RADAR-ORDER, 2026-12-15; pure `radarOrder(rows, sortKey)` + `basketReturn(b, n)`): rows show the basket's 1M `idx` return; count sorts (⚡ ◆ ★ Leading %) put `weak` groups (1M under the median group's AND lag/lead_n > 0.5, the owner's "fails both" rule) after all others with a divider line; Leading % / 1M sorts put `small` groups (lead_n < 8) last; ties → 8+ stocks, then better 1M. New `ret` sort (1M, no weak demotion). Owner report: Semis (1M −12.6%, 32/38 Lagging) 2nd on ⚡ with 2 movers; Insurance - Life (−14.5%, 14/14 Lagging) 2nd on ◆. Tests: `tests/test_pwa_radar_order.py`. |
| `RADAR_TRADERS` / `RADAR_PREFS_KEY` / `THEMES_INTRO_KEY` / `TODAY_RADAR_MAX` | 5 traders / `fvt_radar_prefs_v1` / `fvt_themes_intro_v1` / `6` | Themes tab (THEME-RADAR-TAB/-INTRO, owner yes 2026-12-14; `renderThemes()`, `openThemesView(view)`): Radar + Participation sub-views, an intro card (collapsed state saved under `THEMES_INTRO_KEY`). Trader pills: `RADAR_TRADERS` = `{id, name, cols, sort, what}`; picking one shows only its count columns/legend lines and applies its sort; the burst-wave strip shows only when ⚡ is in `cols`. Radar sort, trader and sub-view are saved under `RADAR_PREFS_KEY` (`loadRadarPrefs()` at boot; default sort ⚡). Today: `renderTodayRadarLine()` lists `radarNewWaves(data, kind)` (pure; industries then Finviz themes) up to `TODAY_RADAR_MAX` chips, nothing when none; a chip → `__openRadar(name, kind)`. Attribution copy only, no advice. Tests: `tests/test_pwa_theme_radar.py`. |
| `THEME_RANK_WINDOWS` / `THEME_RANK_BACKS` / `THEME_RANK_SPARK_SESSIONS` / `THEME_RANK_MIN_NAMES` | 5/21/63 / `[5,10,20]` / `40` / `5` | Themes → Ranks (THEME-RANKS, 2026-12-14; pure `basketRankSeries(data, kind, win)` + `basketRankRows(series, back)`, `renderThemeRanks()`): ranks every radar basket (Finviz theme or industry) by its `idx` return over the window, rank 1 = best, ties share; change = rank `back` sessions ago − now. Baskets with < 5 priced stocks today are left out. Saved under `THEME_RANK_PREFS_KEY`. Radar files below `THEME_RANK_MIN_SCHEMA` (3) show a wait line. Rows open the group detail (GROUP-DETAIL), which links to Radar. `idx` compounds the median daily move since radar schema 3 (one unadjusted split moved the mean-based line +67% in a day). Tests: `tests/test_pwa_theme_ranks.py`. |
| `GD_*` / `PART_BACKS` / `PART_HEAT_SESSIONS` / `THEME_RANK_HEAT_SESSIONS` / `PART_PREFS_KEY` | see README | GROUP-DETAIL (2026-12-18): Participation and Ranks rows open in place (`toggleGroupOpen(view, kind, name)`, one at a time, `state.groupOpen`; range `state.gdRange` via `__gdRange`). Pure `groupDetailModel(radar, part, kind, name, n)` (basket return since view start, rank by `GD_RANK_WIN` return via `basketRankSeries`, p21/p10, thrust/broad marks, facts) → `groupDetailChartHtml()` (three stacked SVG panels, labels in a `GD_GUTTER_PX` gutter, one scrub listener `gdWireScrub`); pure `groupDetailMembers(radar, members, nearAtr)` (above/below 21EMA by RS, near list) → chips + Flip deck `gd:<kind>:<name>`; Radar › / Lookup › / Lab link. Heat map (`view: 'heat'` on both): pure `heatColor`, `rankHeatValue`, `heatCellsSvg`. Participation adds Δ column (`PART_BACKS`), Rising sort, 1M rank, prefs `PART_PREFS_KEY`; Ranks rows add % >21EMA. Guide `group_detail`. Tests: `tests/test_pwa_group_detail.py`, `tests/test_pwa_theme_ranks.py`. |
| `BASKET_ETF_MIN_R` | `0.8` | Closest ETFs (BASKET-ETF, 2026-12-15; pure `basketEtfFit(data, kind, name)`, `basketEtfHtml(kind, name, basket1m)`, `loadBasketEtfs()`, `BASKET_ETF_URL`): ETFs from `basket_etfs.json` shown only when r ≥ this and > SPY's r. Ranks rows add "ETF X"; Radar detail (with the basket's 1M) and Lookup Inside <industry> show chips (tap → Lookup). Lookup on an ETF: `etfTracksHtml()` / pure `etfTracks(data, t)` lists the groups it tracks (schema 2 `tracks`, same r rule; chip → `__openRadar`). Tests: `tests/test_basket_etfs.py`. |
| `ETF_BOARD_KINDS` / `ETF_BOARD_PREFS_KEY` | 7 pills / `fvt_etf_board_prefs_v1` | Themes → ETFs (ETF-BOARD, 2026-12-15; `renderEtfBoard()`, pure `etfBoardRows(board, etfData, prefs)` + `closestEtfSet(data)`, `loadEtfBoard()`, `ETF_BOARD_URL` = `etf_board.json`): ranks the pill's set by close-to-close return through `basketRankSeries` (same windows/backs/line as Ranks), vs SPY pp, `21 50 200` above/below flags, % off the 52w closing high, ≈ best tracked group. Rows → Lookup. Missing file → wait line. **RS-LINE-ETF (2026-12-16, board schema 2):** rows carry `rsl`/`rse` (RS line vs SPY: % below its 1-year high, above its 21EMA); `etfTrendHtml` adds an `RS` label, pure `etfRsState(r)` → ● RS high (blue 'lead' when `h52` > 0), Sort `rs` (closest to the RS high first; hidden on a schema-1 file). Tests: `tests/test_pwa_etf_board.py` (Node). |
| `ETF_OVERLAY_SESSIONS` / `ROTATION` | `63` / `{ema:10, sma:40, mom:5, tail:5, step:5, max:12, sectors}` | ETF charts (ETF-CHARTS, 2026-12-15). Pure `overlayLines(dates, series, n)` + `etfBasketOverlay(board, radar, kind, name, tickers, n)` → `overlayChartHtml()`: the basket (median stock, `radar_recent.json` idx) vs its Closest ETFs vs SPY as % change over `ETF_OVERLAY_SESSIONS`, in `basketEtfHtml()` (Radar row, Lookup Inside) and `etfTracksHtml()` (Lookup on an ETF: the ETF vs its best group). `overlayNeedsData()` loads board + radar once. Pure `rotationPoints(board, tickers, o)` / `rotationQuad(x, y)` → `rotationHtml()`: Themes → ETFs "Show: Rotation" (`etfBoardPrefs.view`), relative-rotation quadrants vs SPY with 5-point weekly tails; Sectors pill = `ROTATION.sectors`, other sets = first `ROTATION.max` rows in the list's sort. Tests: `tests/test_pwa_etf_charts.py`. **ETF-CHARTS-2:** `ETF_OVERLAY_WINDOWS` 1M (21, default, matches the chips) / 3M (= `ETF_OVERLAY_SESSIONS`) pills, saved as `etfBoardPrefs.chartWin` (`__etfOverlayWin`); legend adds each ETF's gap to the group in points (pure `overlayGaps(ov)`, last session both priced) and the chart's top/bottom %. Rotation: pure `rotationPick()` (Sort → Rank with > `max` rows → best max/2 + worst max/2 by return, `how:'ends'`), `rotationDomain()` (axes fit the dots + 100), `rotationLabels()` (no overlaps); tails fade oldest → today; tap a dot → `state.rotFocus` highlight + `.rot-focus` strip (tap → Lookup), the dot again or the background → all; Rotation hides Return/Change/Sort for Sectors and Change under Rank. |
| `LEADERS_*` (template/new-pass/RS/off-high/$vol choices, `LEADERS_FRESH_SESSIONS`, `TT_CRITERIA`, `LEADERS_BACKS`, `LEADERS_MIN_NAMES`, `LEADERS_CHIPS_SHOWN`, `LEADERS_STOCKS_MAX`, `LEADERS_SPARK_SESSIONS`, `LEADERS_PREFS_KEY`, `LEADERS_MIN_SCHEMA`) | see README | Themes → Leaders (LEADERS, 2026-12-15): bottom-up screen. Pure `leaderPass(f, scr)` (AND of active filters, missing input fails), `leaderGroups(data, kind, scr, back)` (pass / eligible per basket; eligible = members with the inputs the screen needs), `leaderSort()`, `leaderSeriesKey(scr)` (only template-alone → `tt`, new-highs-alone → `nh` have a stored history; others are today-only, so no Δ/line/Rising), `leaderMarketSeries()` (sum of industry counts, industries share no stocks). Reads `radar_recent.json` schema 4 name fields `rs`/`tt`/`h52`/`nh`/`ttm` (criteria bitmask, bit i = `TT_CRITERIA[i]`)/`tts` (sessions in a row passing). `leaderCriteriaCounts()` feeds the "What's the trend template?" panel; `leaderMissed()` names the failed checks on Lookup. Lookup "Radar today" adds the stock's RS, template score and 52-week-high distance (`radarLookupHtml`). Tests: `tests/test_pwa_leaders.py`. |
| `TODAY_LEADERS_SPARK` | `40` | Outside Themes (owner yes 2026-12-15). LEADERS-TAPE: Today line `renderTodayLeadersLine()` = market-wide template count (+ % of members with a year of prices, new highs, change vs `LEADERS_BACKS`, spark of the last `TODAY_LEADERS_SPARK` sessions); tap → `openThemesView('leaders')`. LEADERS-PICKS: display-only `TT n/m` chip on Picks rows (`pickIndustryTemplate()`, hidden under `LEADERS_MIN_NAMES`). Pure readers `templateMarketSeries(data)` / `industryTemplateNow(data, industry)` take either radar file: `radar_waves.json` carries `market` {tt, tt_n, nh} (industry sums) and per-industry `tt_now` [passing, read]; schema < 4 → nothing shown. Tests: `tests/test_pwa_leaders_today_picks.py`. |
| `LOOKUP_MEMBERS_SHOWN` | `12` | Lookup "Inside <industry>" member chips before "Show all N" (LOOKUP-INSIDE). See § Lookup additions. |
| `PRICE_CHART_RANGES` / `PRICE_CHART_DEFAULT` / `PRICE_CHART_RANGE_KEY` / `RS_LINE_MIN_SESSIONS` | 21/63/126/252 / `6M` / `fvt_price_chart_range_v1` / `21` | Lookup price chart (PRICE-CHART, 2026-12-15): replaced the "This stock" sparkline. Pure `priceChartModel(bars, n)` (last n bars; 21EMA/50MA/200MA computed on the whole 1y pull, then cut; `pct` vs the prior close) → `priceChartHtml(chartId, bars)` (SVG candles + MA polylines + volume, `preserveAspectRatio="none"`, labels as HTML overlays). `_priceCharts[chartId]` keeps bars for `__priceChartRange` (re-draws just that chart) and the one delegated scrub listener (`_priceChartScrub`, `.pc-plot`, `touch-action:pan-y`). RS strip: pure `rsLineSeries(bars, spyBars, min)` (close ÷ SPY close by date, `nh` = at/above every earlier value after `min` values) → `rsPanelHtml()`; needs `_barsCache.SPY`. Guide `rs_line`. Tests: `tests/test_pwa_group_etf.py` (Node). **RS-LINE-LEAD (2026-12-16):** `rsLineSeries().lead` (RS high while the close is below its own pull high, blue dot), `rsLineChange(rs, i)` (% vs SPY since the first value in view) in the strip caption and the tap read (`rsReadHtml`); `priceChartView()` now carries `m.rs/rsNh/rsLead`. |
| `PC_CLOSE_SESSIONS` / `PC_CLOSE_MA_SLACK` | `21` / `0.25` | PC-CLOSE (2026-12-22): on 1M the price scale follows the candles; an MA counts only within 25% of their range (else a far 200MA squashed them), pure `pcOffScale` puts ↑/↓ + price in the legend for a line fully off the scale. CHART-TOGGLES: legend switches come from `ovToggle(chartId, key, on, onCls, label, guideId)` (`.pc-ov`, TAP-24, struck through when off, ⓘ kept on the chip's line); plain text = always drawn. Tests: `tests/test_pwa_chart_toggles.py` (Node). |
| `WN_STORY_MAX` / `WN_STORY_REPLAY` / `WN_SUB_MAX` / `WN_DEMO_SYMBOL` / `WN_CHART_FALLBACK` | `6` / `3` / `14` / `SPY` / `NVDA` | What's New (WHATS-NEW-2): most Catch me up slides; slides when nothing is new; longest view name kept in a "Tab → View" tag; the live demo's symbol; what the Charts tag opens with no recent ticker. |
| `PC_GAP_NIGHTS` / `PC_GAP_MIN_NIGHTS` | `252` / `60` | POSITION-GAP-LINE (2026-12-28; why: `knowledge/r-to-account-2026-12.md` § 2): Entry & stop lays each of the last year's overnight moves on the trade: how many would open under the stop, and where the worst would open, in R from the entry. Measured from the entry for a planned trade, from the last close for an open one (`Entry` level or a running practice trade). Pure `pcNightGaps(bars)`, `pcGapLineHtml(ru, q, gaps, from)`; `pcGapLineFor` picks the bars (daily, cut in Replay, none on a Lab trade). Ex-dividend opens count as moves. In R on purpose: no position size (root `CLAUDE.md`). Tests: `tests/test_pwa_chart_tools.py`. |
| `PC_RULER_ROOM` / `PC_RULER_HANDLE_PX` / `PC_SETTLE_MS` / `FLIP_UNDO_MS` / `FLIP_MARK_GUARD_MS` | `0.08` / `32` / `350` / `5000` / `350` | Chart tools (2026-12-22). **Touch rule (owner, 2026-12-22): a finger sliding on the chart always reads day by day; a new chart feature does not change that slide or use press-and-hold.** CHART-MEASURE: `.pc-tool-measure` pins the day last read (`_pcSel` → `_pcPin`, keyed chart + symbol), then `pcReadHtml` shows pure `pcMeasure(m, i, j)` (close to close, ATR of the start day, benchmark via the RS line); no day read yet → armed, the next one is the start. CHART-STOP-RULER (`.pc-tool-ruler`, label "Entry & stop"): `_pcRuler` {e, s}; lines move only by `.pc-rl-h` handles in the gutter (relative drag, `touch-action:none` on them alone), typing, or `pcRulerStops` chips; pure `pcRulerCalc`, `pcRulerScale`, `pcRulerHandles`; `__pcRulerUse` (Morning actionable cards only) sets the ticket's price and a `chart` stop basis (`ts.chartStop` in `ws4StopLevels`), drops an open "I took it" confirm, and expires when the row's date changes (`ws4ExpireChart`). Redraws wait while a handle is dragged or a price is typed (`pcBusy` / `pcSettle`). FLIP-THUMB-BAR: `chartFlipNavHtml(n, marked)` sticky `.flip-bar`; Mark advances, `.flip-undo`. Tests: `tests/test_pwa_chart_tools.py`, `test_pwa_card_chart.py`, `test_pwa_trade_ticket.py`. |
| `PC_SWING_BARS` / `PC_DIV_RSI_MIN` | `2` / `1` | MEASURE-DIV (owner ask, 2026-12-22): `pcMeasure()` also returns `rsi` / `macd` on both days and `swing` (pure `pcSwing()`: both days swing lows, or both swing highs; bullish = lower low + higher indicator, bearish = higher high + lower). Values always show, RSI / MACD panels on or off; `pcSwingLines()` joins the two days on price, RSI and MACD. PC-NUDGE: `.pc-nudge` ‹ › step the day read by one (`__pcNudge`). Swings use the bars left of the view too (`m.preC`), so a divergence reads the same on every range; `swing.wait` > 0 = too new to be confirmed, and the read says so. `pcHeldDay()` = the day a redraw, a leaving mouse and ‹ › go back to (a fresh open starts on the newest day). `pcReadHold` measures the measured reads too, so tapping Measure doesn't move the plot. **CHART-TRADE-STORY:** `posStory(p)` → `opts.story` (via `cardChartRegister(…, story)`) draws B / T badges, the stop staircase (`pcStopSteps`: a move holds from the next session) and +R lines from the first stop; needs the positions worker's `story` field (without it: buy badge and +R lines only). Get a chart's model with `pcModel(chartId)`, which carries `m.story`. **MEASURE-LINE (owner, 2026-12-22):** swings, divergences and the price line all use closes, because RSI and MACD are built from closes (`m.preC` = the closes left of the view). The RS strip gets the same line (`.pc-sw-s`) and the read the RS line's % change (`x.rs`). **CHART-WATCH-MARK:** ★ on the session a watchlist name was added (`pcWatchAt`, from `quickWatchEntry` + `watchAddedDate`; active entries only, not on 1D) and an "On your watchlist" line above the plot; overlay key `watch`, on by default. |
| `PRICE_CHART_WEEK_RANGES` / `PRICE_CHART_WEEK_DEFAULT` / `PC_WEEK_MAS` / `PC_WEEK_EMA_MIN` | 52/104/262 weeks / `2Y` / `[10, 40, 30]` / `42` | CHART-WEEKLY (owner ask, 2026-12-22): the W pill (`__pcWeekly`, `_pcWeek`, in memory) swaps every chart to weekly bars from the worker's `/bars?tf=w` (`loadWeekBars`, `_weekCache`; bars carry `tf:'w'`, a reply without it is refused). `pcBars(daily, symbol)` picks what a chart draws; `_priceCharts` always keeps the DAILY bars. On weekly `m.wk` is true, `m.sma50` / `m.sma200` hold the 10 / 40-week averages, `m.sma30w` the 30-week (switch `w30`), and RMVP, MA tags, gaps, the rested leg and the 7-ATR dot are off (daily rules). Entry & stop always reads `pcDailyModel()`. Picked days stay daily dates; `pcDayIx()` finds their week. `_pcDrawn` holds what each chart last drew, so reads never use bars that aren't on screen, and a redraw waits while a finger slides (`_pcSliding`). `PC_WEEK_STALE_MS` (15 min) refetches the older of stock / benchmark when their newest bars end on different days. The bad-data cut runs in the worker on daily bars (`brk` in the reply). Tests: `tests/test_pwa_chart_weekly.py`. |
| `PC_INTRA` / `PC_WEEK_LABEL_PCT` | see code / `9` | CHART-HOURLY (2026-12-28): the intraday ranges in one table (`1D`, `5D`, `1H`: the worker's `tf`, pill class, words); `_pcDay.key` = the one that is on. 1H = the last 21 sessions in 1-hour candles (`/bars?tf=60`, `HOUR_DAYS`), drawn by the 5D code (`fiveDayChartBars`, `fiveDayHtf`; `m.d5` = several sessions, `m.hr` = hourly) with the daily averages, RMVP, gaps and MA tags. Separators and dates are per week (`pcDayMarks`). An older worker answers without `tf` 60: the daily chart stays and says so. Tests: `tests/test_pwa_chart_hourly.py`. |
| `PC_DAY_REFRESH_MS` / `PC_DAY_IDLE_MS` / `PC_DAY_TICK_MS` / `PC_DAY_LEVEL_X` / `PC_OR_MINUTES` | 60 s / 15 min / 15 s / `0.25` / `30` | CHART-TODAY-5M (2026-12-22): the 1D pill (`pcSetDay`, `_pcDay`, in memory) swaps every chart to the latest session's 5-minute bars from the worker's `/bars?tf=5` (`loadDayBars`, `_dayCache`, bars carry `tf:'5'`). Pure `dayChartBars(j, daily)` adds VWAP (regular session), the first 30 minutes, and the prior day's high / low and daily ATR, left out when the daily bars don't end on the same prior close. `m.m5` is true, % is vs the prior close, `m.rel` = points vs SPY at the same minute; the RS strip, rested leg and trade story are off. **Daily levels (CHART-1D-DAILY, 2026-12-22):** pure `dayHtf(b, daily)` works out the 9/21/50/200 averages, live RMVP, gap zones and today's MA tag from DAILY bars with the daily chart's own functions (`bars.htf`; null while the daily bars are out of date). An average is the daily one as it stood at that minute, so its last value equals the daily chart's; before the open it is yesterday's. During the session RMVP levels are as of the last close (`rmvpPrior`, chip says so); once it has closed, RMVP, gaps and tags use the settled daily bar and equal the daily chart. Far ones never widen the scale past `PC_DAY_LEVEL_X`; the legend gives their price. Picks and pins are kept apart from the daily ones (`_pcPicksAside`). `pcDayTick()` refreshes only charts on screen. **5D (CHART-5D, 2026-12-22):** the last five sessions in 15-minute candles, regular hours (`_pcDay.five`, `_fiveCache`, worker `/bars?tf=15`, bars `tf:'15'`, `m.d5` as well as `m.m5`). Pure `fiveDayChartBars` ends each settled session on its daily close and gives every bar its own prior close (`pcs`); pure `fiveDayHtf` runs `dayHtf` once per session, so each session's averages end where the daily chart's did. No VWAP, first 30 minutes or pre-market. `PC_FIVE_CLOSE_TOL` `0.1` = largest gap between a session's last trade and its daily close before the daily levels are left out (a note says so). Tests: `tests/test_pwa_chart_day.py`. Legend (CHART-LEGEND-FOLD, 2026-12-22, every range): `tog()` lists a drawn line as plain text and shows its switch only while ☰ Lines is open (`open` in `CHART_OVERLAYS_KEY`, starts folded); RSI / MACD switches always show. |
| `BARS_RETRY_MS` / `DAILY_SETTLED_MINS` | 5 min / 16:30 ET | 1D chart (CHART-TODAY-5M): the prior day's high, low and ATR are used only from daily bars that end on the trading day before and were read after this time that day; older ones are asked for again, at most this often per symbol. Keep the settle time at least the worker's 15-minute bar cache after 16:00. |
| `PC_FIB_LEVELS` / `PC_FIB_ORDER` / `PC_FIB_MIN_PX` / `PC_FIB_LABEL_PX` | `.236 .382 .5 .618 .786` / label priority `.618 .382 .5 .786 .236` / `30` / `9` | MEASURE-FIB (owner, 2026-12-22): while measuring, pure `pcFib(m, a, b)` finds the leg inside the measured days wick to wick (up: highest high and the lowest low before it; down: the mirror) and how much was given back since, until its end is taken out. `pcFibPaint` draws the lines in `.pc-fib`; overlay key `fib`, on by default, the Fib button shows only while measuring. Pullback levels only: the owner said no targets yet. |
| `PC_DAY_PLOT_PX` | `290` | Price plot height on 1D, px (other ranges: `PC_PLOT_PX` 200). 1D has no RS, RSI or MACD strip (owner, 2026-12-22), so the candles get the room; `m.showRsi`/`m.showMacd` are false and Measure leaves RSI / MACD out there. |
| `PC_FULL_ID` | `'pc-full'` | CHART-FULLSCREEN (owner ask, 2026-12-22): ⛶ → `__pcFull(chartId)` draws the same chart in `#chart-full` (z-56, over the flipper); `pcCopyTools()` carries the day read, measurement and ruler in and back out; `pcFullFit()` sets `--pc-h`, the drawing's height (never under `PC_PLOT_PX`). Esc / Back / opening the Guide close it. The Guide overlay sits at z-55 so ⓘ works over the chart flipper. |
| `RS_LINE_MIN_SCHEMA` | `5` | RS-LINE-RADAR (2026-12-16): radar schema 5 name field `rsl` (% below the RS line's 52-week high, 0 = at a high), basket counts `rsl`/`rslp`, waves `market.rsl/rslp` + `rsl_names` {high, lead}. Pure `rsLineState(f)` → 'lead' / 'high' / null; Leaders toggles `scr.rsl` / `scr.rslp` (`leaderPass`, `leaderEligible`, `leaderSeriesKey` → 'rsl'/'rslp', switched off on an older file), `rsLineDot()` on chips + Stocks rows, market card line; Picks chip `pickRsLine(ticker)` (`.pick-rsl-chip`); Today `.today-leaders-rsl`; Lookup `rsLineText()` (`.radar-me-rsl`); chart-flip facts. Display only. Tests: `tests/test_pwa_rs_line_radar.py`. |
| `RS_OWN_KEY` / `RS_OWN_KEEP` / `RS_OWN_RE` | `fvt_rs_own_v1` / `6` / ticker rule | CHART-COMPARE (2026-12-28): `+` (`.pc-rs-add`) beside the pills → `__rsOwnOpen(chartId)`, a native `<dialog id="rs-own">` (above full screen; the chart's key handlers step aside while it is open). The ticker is saved only once its daily bars load, becomes kind `own` in `rsBenchChoices(…, own)`, and stays picked from chart to chart; Tall RS draws its closes behind the RS line. Intraday RS stays vs SPY. Tests: `tests/test_pwa_chart_compare.py`. |
| `RS_LINE_EMA` / `RS_BENCH_KINDS` / `RS_BENCH_KEY` | `21` / spy·sector·group·own / `fvt_rs_bench_v1` | RS-LINE-MA / RS-LINE-BENCH (2026-12-16): the chart's RS strip draws pure `rsLineEma(rs)` (dashed, `.pc-rs-ema-line`; caption `.pc-rs-ema` above/below) and `.pc-rs-bench` pills (RS-BENCH-PILLS 2026-12-20: one `.pc-rs-bench-opt` button per choice, 28 px, `__rsBench(chartId, kind)`; no kind = step to the next) over pure `rsBenchChoices(symbol, info, etfData)` (SPY, `SECTOR_ETFS[sector]`, `basketEtfFit` best; never the symbol itself) via `rsBenchPick` / `rsBenchNext`. `rsBenchFor(symbol)` (impure) reads `rsBenchInfo()` (Lookup result → picks row → `industry_members.json`; sector via `state.taxonomy`), loads each side file once (`_rsBenchLoads`) and the ETF's bars, stays on SPY until they land; `rerenderPriceCharts()` re-draws every chart. Charts now carry `opts.symbol` (`priceChartView(bars, n, symbol)`). Tests: `tests/test_pwa_group_etf.py` (Node), `tests/test_pwa_lookup_setup.py` (Playwright). **RS-LINE-MORNING:** the same chip (`rsLineChipHtml(ticker)`, shared with Picks rows) on Morning cards (`morningCardHtml`) and Watch cards (`watchCardHtml`); `renderMorning()` loads `radar_waves.json` once. Test: `tests/test_pwa_morning.py`. |
| `PC_TAP_MS` / `PC_TAP_MOVE_PX` / `PC_TAP_APART_PX` | `300` / `8` / `10` | CHART-DOUBLE-TAP (2026-12-23): two quick still taps on one spot of a chart = the shortest range (1M; 1Y on W) and back (`pcDoubleTapKey`, `_pcRangeBack`, saved under `PC_RANGE_BACK_KEY` `fvt_price_chart_back_v1`). Each tap still reads its bar at once. Off while Measure waits for a start day or Entry & stop is open. |
| `PC_SEEN_MIN` / `PC_SEEN_MAX` / `PC_SEEN_KEY` | `2` / `400` / `fvt_chart_seen_v1` | CHART-SINCE (2026-12-22): daily charts shade the sessions after the last earlier session you looked at that symbol, with the % since its close (pure `pcSince(d, c, entry, today)` / `pcSeenNext`; a look = half the plot on screen, any view; looks on one ET day are one visit). Overlay key `since`, on by default; not on W, 1D / 5D or in replay. Device only. |
| `PC_STORY_FIT_X` | `1.15` | TRADE-REPLAY (2026-12-23): on a chart with a position's `story`, Replay starts at the buy day and follows the real trade (`pcStoryCut`, pure `pcTradeAt`): trims, stop moves and the sale appear on their days, R at each close. ↺ Replay trade on every Positions card (`__posReplay`); closed cards have a chart (shut by default, `posClosedChartOpen`) with S = sold (`story.exit`, `posStoryExit`). The worker stores no fill date: `pcStoryOnBars` puts S on the first session from the exit signal to the confirm whose range holds the fill; an unconfirmed (auto) exit reads "modeled exit". T marks the engine's rule trims (7+ ATR over the 50MA, at that close), not confirmed sales: say "rule trim". Entry & stop and 🎲 are hidden there. `pcStoryFits` checks the recorded buy against the buy day's range × this; a mismatch (split, wrong date) draws no trade. A trade that can't be followed (bought today, or before the bars) gets the ordinary replay from ⛶. |
| `PC_PRACTICE_PARTS` | `[15, 25, 33, 50]` | REPLAY-WICK (2026-12-23): the % of what is held that Sell part offers (`trade.parts`; R is then the whole trade's). An Entry strictly inside the shown day's candle is bought that day (`intra`), its stop counting from the next session, because daily bars can't say whether the low came first; at the exact high or low, or outside, it waits. `posRedrawWhenFree`: a background redraw of Positions waits while a field is being typed in. |
| (REPLAY-ORDERS) | | 2026-12-23: practice replay has its own buttons (`pcPracticeHtml`): Buy at close (your stop if set, else the nearest low or average at least `PC_PRACTICE_MIN_ATR` 0.5 ATR under, else 1 ATR), Move stop, Sell at close (`trade.sold`); the line says which way a waiting order needs the price to go. What's New demo `replay` (`WN_DEMOS`, `wnReplayDemo`): the real Replay on SPY, or What if on a made-up trade (`wnSampleTrade`). App updates: `sw.js` precaches with `cache: 'reload'`, the app looks for a new version on resume, and `swReloadWhenFree` waits while a chart, form or field is open. |
| (TRADE-WHATIF) | | 2026-12-23: **What if** in a trade replay (`pcWhatHtml`, state `_pcReplay.what`, pure `pcWhatIf` / `pcWhatText`): set another stop at the shown day's close, or at the real exit's if you are past it with no what-if stop on (watched from the next session, gap fills at the open, replaces the real exit) or skip a recorded sale, and compare R with the trade as it was. Tap only, nothing drags. Only what is known on the day shown counts. Without recorded sales: R per share, rule trims left out. Never saved. |
| (TRADE-STOPS) | | 2026-12-23: **✎ My stop** (`posMyStopHtml`, draft in `state.posMyStop`) records the stop really set at the broker, as of now. `posDerive.curStop` is then yours (`ownStop`), `appStop` the app's; `pending` = the app raised its stop since your last word and yours isn't already tighter (the to-do list and banner). `POS_STOP_FAR` (0.3): a stop that far under the last close, or at/above it, needs a second tap on Save. Charts: your stops are the dashed `pc-story-mine` line from the day you recorded them, Replay says "your stop". Exit signals still use the app's stop. |
| (TRADE-FILLS) | | 2026-12-23: Positions cards have **✎ My sales** (`posSalesHtml`, draft in `state.posSales`): real early sales (date, price, shares) and the day the rest was sold, saved by `POST /positions/:id/sales`. Once recorded, `posDerive` takes shares held from them (`real`, `sold`, `banked`) and `posClosedOutcome` gives the whole trade's $ and R over every share bought; charts and Replay show them in place of the rule trims. Closed trades can also correct the exit price there (`correct-exit`), so an auto close can carry the real fill. Not recorded (no rows, "I sold nothing early" unticked → `trims: null`) = the app's trim rule, labelled "rule trim". The red steps are the app's stop ("app stop"). |
| `PC_ZOOM_MIN` / `PC_ZOOM_PAD` | `5` / `0.05` | CHART-ZOOM (2026-12-23): ⤢ Zoom in Measure's row makes the measured days the view (`_pcZoom`, `pcZoomWin`; daily and weekly, not 1D / 5D). Buttons only, no gesture: a slide keeps reading days. The model is cut, not rescaled (`priceChartModel(bars, n, to)`), so averages, RSI and RS are the same numbers; `m.past` = newer bars exist to the right, so anything after the view (★, exit, a later gap or pivot) is left out via `pcAfter`, and levels away from the candles are listed under the chart. Ends on ✕ Zoom out, double-tap, a range, Entry & stop, a Replay step, or opening the chart afresh; W and full screen keep it. |
| `PC_CTX_N` / `PC_CTX_PX` / `PC_CTX_KEY` | `{ w: 104, d: 63 }` / `104` / `'fvt_chart_ctx_v1'` | CHART-DAILY-WEEKLY (2026-12-24): + Weekly / + Daily in full screen (`__pcCtxToggle`, off by default, saved). `pcCtxPaint()` runs before `pcFullFit()` on every full-screen redraw; `pcShowDay` → `pcCtxFollow` marks the week or day above, `pcCtxSlide` on `.pc-ctx-plot` goes the other way through `_pcSel` + `pcShowDay`. The plot is deliberately not `.pc-plot`, so Measure, double tap and the ruler never see it; it does count for `_pcSliding`. Lifting on a week outside the view moves the daily chart with `pcZoomSet` (`pcCtxGo`; not with Measure or Entry & stop open). In Replay the weeks are cut to the day and the running week is built from daily bars (`pcCtxWeeks`). Hidden on W and on Lab's past setups. **CHART-LINKED-FLIP** (2026-12-24): full screen opened from `pc-flip` shows the flipper's own nav (`pcFlipBar`) and swaps names in place (`pcFlipSync`, called by `renderChartFlip`; `el._flipKey` = ticker + trade day, so a redraw of the same name keeps a measurement; a name still loading shows no chart). |
| `PC_IMG_SCALE` / `PC_IMG_PAD` | `3` / `12` | CHART-SHARE (2026-12-23): ⇩ Image in the chart's legend. `pcImageCard` copies the chart without its buttons, `pcImageCanvas` paints the copy (SVGs as pictures, boxes and text on the canvas; no `foreignObject`, unreliable on iPhones), then the share sheet on a phone or a download. Nothing is uploaded or kept. A new chart mark shows up in the picture by itself if it is an SVG shape, text, or a box with background / border; CSS transforms that rotate, gradients and shadows don't. |
| `PC_VOL_AVG` / `PC_VOL_AVG_WEEKS` | `20` / `10` | CHART-VOL (2026-12-24): pure `pcVolume` → `m.vol` (average before each bar, multiple, most-volume up and down bar); read, thin average line and two solid bars in the volume strip, legend "Most volume". Daily and W only. |
| `PC_NEXT_MAX` | `120` | PAST-SIGNALS (2026-12-23): reading an undercut day (triangle, solid or big) on a daily chart also says what it did next in R (`undercutNext`: bought that close, stop at the undercut's low or the U&R's shown stop, sold at the first close under the 50MA; the studies' exit and `MAX_HOLD`, but for a U&R the whole dip's low instead of their entry-day low, so the read shows the stop's width in ATR). In Replay it knows only the days shown. The per-stock average lives in Quick tests, beside all stocks. |
| `QT_SESSIONS` / `QT_SLIP` / `QT_HOLD` / `QT_RECLAIM` / `QT_NEW` / `QT_FEW` / `QT_PREFS_KEY` | `252` / `0.02` / `120` / `[4, 10]` / `3` / `10` / `fvt_quick_tests_v1` | QUICK-TESTS (owner idea and stop options, 2026-12-29; `planning/quick-tests.md`): ⚡ button on daily charts, not on W, intraday, Replay or Lab. The block between `// ── QUICK-TESTS core` and `// ── end QUICK-TESTS core` is lifted word for word by `scripts/quick_tests.js`: keep it pure, and rerun `quick_tests.py` for both windows when it changes. `pcQtSet` (what shows), `pcQtHtml` (rows), `pcQtDotsHtml` (the picked row's signals). Rows read `pcDeepBench` bars, finished sessions only; the all-stocks side is `data/themes/quick_tests.json` (`QUICK_TESTS_URL`, `loadQuickTests`). No ranking of triggers per stock: not tested. Tests: `tests/test_quick_tests.py`, `tests/test_pwa_quick_tests.py`. |
| `PC_AVWAP_KEY` / `PC_AVWAP_MAX` / `PC_AVWAP_CLS` | `fvt_avwap_v1` / `3` / 3 colours | CHART-AVWAP (2026-12-23): ⚓ VWAP in Measure's row (Zoom takes its place once a stretch is measured, so the row stays one line) draws the average price paid since the picked day (`avwapSeries`, daily bars, (H+L+C)/3 × volume) on every range; kept per symbol on the device, removed by its legend ✕. In Replay only anchors set there show (`_pcReplay.av`). It stretches the scale only as far as a near level does. |
| `PC_AVF_BARS` / `PC_AVF_SWING` / `PC_AVF_BASE` / `PC_AVF_TAG` / `PC_AVF_AWAY` / `PC_AVF_FORGIVE` / `PC_AVF_REACH` / `PC_AVF_MIN_HELD` / `PC_AVF_MAX` / `PC_AVF_CLS` | `504` / `5` / `40` / `0.25` / `1` / `2` / `6` / `3` / `4` / 4 colours | AVWAP-FINDER (owner idea, 2026-12-28): pure `avwapFind(daily)` → base high, base low, most held (`avwapSwings`, `avwapBaseHigh`, `avwapVisits`); opened per chart by `.pc-avf-btn` (`_pcAvf`, in memory), read from `pcDeepBench` (up to 5 years; Replay: only its cut bars), memoised per bars object; a still-trading last bar is left out. `pcAvfSvg` draws the lines, `pcAvfDotsHtml` the picked one's visits, `pcAvfHtml` the rows; + goes through `__pcAvwap`. A kept anchor before the chart's year loads the older prices in `pcAvwapSet`. Worked example: IONQ on 2025-05-12 gives the 2025-01-07 high. Not tested as a prediction: say so wherever the counts show. |
| `PC_CC_CROSS` / `PC_CC_TAG` / `PC_CC_AWAY` / `PC_CC_MIN_HELD` / `PC_CC_FAIL` / `PC_CC_FAIL_SHOW` / `PC_CC_MAS` | `2` / `0.25` / `0.5` / `3` / `20` / `10` / 9EMA, 21EMA, 50MA | CHARACTER-CHANGE (owner idea, stages and names his, 2026-12-28): pure `charRead(b, line, atr)` → stage broke / changed / failed / respected, side, days, `role` (days the respect has run, through one failed break), visits held, events (`i` the bar, `at` the close that settled it); `charReads(bars)` runs it on daily bars (9 and 21EMA with `PC_CC_AWAY_EMA` 0.3, 2026-12-31; CC-WEEK 2026-12-29: on weekly bars `PC_CC_WEEK_MAS` with `PC_CC_WEEK_FAIL` 8 / `PC_CC_WEEK_FAIL_SHOW` 4 weeks, words in weeks; a `quiet` average marks the chart only once tapped; none intraday; a still-trading bar or week left out; memoised per bars object). `pcCharHtml` = the buttons under the legend (always on, overlay key `cc`), a tap on one (`_pcCc`) adds the sentence (`charLong`) and a dot per visit; `pcCharMarksHtml` = ◆ at the current 21EMA / 50MA break and change; `pcCharReadHtml` = the day read. ▲ and ▼ name the direction of the change, not good or bad. Not tested in R: make no claim about what follows. Follow-ups CC-* on the sprint board. |
| `PC_MAV_CLS` | rose = high, teal = low | MEASURE-AVWAP (2026-12-28): while Measure has a start, `pcMavPaint` (called from `pcShowDay`, so it follows the finger) draws the AVWAPs from the stretch's first highest-high and lowest-low day (`avwapEnds`, daily bars) in `<g class="pc-mav">`; the row `.pc-mav-row` under the tools holds ⚓ (overlay key `mav`, on by default) and one chip per line that keeps it through `__pcAvwap`. Not on 1D, 5D, 1H, nor for a weekly stretch that starts before the daily bars. |
| `pcRangeAtrHtml` / `pcOrWhere` / `pcOrTagHtml` | no constants | CHART-ATR-READ, CHART-OR-ATR (2026-12-28): a candle's high to low over the ATR before that candle (`m.atrIn`; intraday each session's prior daily ATR, `atrs` on 5D / 1H, W the weekly ATR), and the 1D opening range's width and distance from price (`m.or`, null when the daily ATR isn't known). |
| `PC_DEEP_DAYS` / `PC_DEEP_PARTS` / `PC_DEEP_OVERLAP` / `PC_REPLAY_KEEP` | `780` / `2` / `14` / `560` | REPLAY-OLDER (2026-12-23): when Replay starts, two past windows (`/bars?from=&to=`) are joined in front of the live year (`pcJoinBars`: shared days, rescaled when one side missed a split; `_deepCache`), about 5 years, for Replay only (`pcReplayDeep`: not a trade's replay, not Lab). The date in the header is the phone's date picker (`__pcReplayDate`); 🎲 or an older date tapped while loading waits (`rp.want`). `pcCut` keeps `PC_REPLAY_KEEP` sessions before the day so a step stays quick; RS highs still look back one year; the benchmark's older days load too (`pcDeepBench`); W draws days before `PC_REPLAY_MIN_WEEKS` (10) weeks exist. |
| `PC_REPLAY_BACK` / `PC_REPLAY_MIN` / `PC_REPLAY_ROOM` | `40` / `60` / `20` | CHART-REPLAY (2026-12-22): ↺ Replay in full screen. `opts.replay` makes `priceChartHtml` cut the bars (`pcCut`) before anything is computed, so nothing later can leak in; position levels, story, ★, rested-leg lines and an unknown report are left out. Pure `pcReplayTrade(bars, trade, day)` follows the Entry & stop prices in R (gaps fill at the open, a stop counts from the next session). Nothing is stored. |
| `RS_TALL_PX` | `120` | RS-TALL (owner idea, 2026-12-22): legend switch `rsTall` (off by default). `m.rsBn` = the benchmark's closes (close ÷ RS, so it follows the SPY / sector / group pills), drawn on its own scale; pure `rsDivergence(c, rs, done, from, side)` takes the benchmark's newest lower closing low (`PC_SWING_BARS`, finished bars only) against the low it broke (the lowest swing low back to where it last closed that low, not the neighbouring one: RS-LOW-PAIR, 2026-12-23) and shows it only if the stock's own swing low was higher and its first low not undercut since; both ends sit on the stock's own lows, and the read adds its days when they differ, drawn as `.pc-ll` on both panels and read in `.pc-ll-read`. `side` 'high' (RS-HIGH-PAIR, 2026-12-23) is the same rules upside down: benchmark higher high, stock lower high (`m.rsDiv` holds up to one of each; lows white, highs orange, `PC_DIV_CLS`). Rejected after screenshots: a third group line (tangled), % on one scale (SPY goes flat), separate lanes (SPY squashed). |
| `RS_PAIR_NEXT` | `10` | RS-PAIR-HISTORY (2026-12-23): sessions after an older pair was confirmed that its read covers. Pure `rsPairs(c, rs, done, from, side)` holds all the rules (`rsDivergence` = its `live`): `old` = earlier pairs plus a newest one that ended, with `k` (day both lows were confirmed; the count starts at its close, never at the low), `end`, `next`; `forming` (RS-PAIR-EARLY) = the benchmark closed through its earlier low within `PC_SWING_BARS` sessions and the stock's closes haven't reached its own, `wait` closes to go; `event` = the benchmark's newest break whatever the stock did. Chart: `m.rsDiv[].kind` live solid / forming dashed / old faint until picked (`_pcPair`, buttons `.pc-pair` under the chart, `pcPairsHtml`); `pcPairLevels` = dotted line and `.pc-pair-tag` at the first low / high, and a First low chip in Entry & stop (added in `pcRulerPanelHtml`, not in `pcRulerStops`, whose nearest entry other tools pick by themselves). In a zoomed past view and in Replay only bars up to the view's last day count. Groups (RS-PAIR-GROUPS): `groupPairs(dates, closes, spyDates, spyCloses)` on basket `idx` and ETF board closes vs that file's SPY closes (84 sessions, joined by date), memo `pairsVsSpy`; Themes → Ranks / ETFs row arrows `pairMarkHtml` (↗ higher low, ↘ lower high), count buttons `pairFilterHtml` (`state.pairFilter`, not saved), open-row lines `pairReadHtml`. A group's pair counts only against SPY's newest break. |
| `RS_STRIP_PX` / `RS_CROSS_HOLD` | `52` / `3` | RS-STRIP (2026-12-20): `rsPanelHtml()` strip height in px (viewBox = px); pure `rsEmaBands(rs, ema, x, y)` shades line vs 21EMA (`.pc-rs-band`, teal above / rose below, split at crossings), `rsEmaCrossesHeld()` (from `rsEmaCrosses`, drops crosses reversed within `RS_CROSS_HOLD` sessions, newest kept) → `.pc-rs-x` ▲/▼, `rsEmaStreak(rs, ema, i)` → caption "above its 21EMA Nd" and tap read (`.pc-rs-read-x`), `.pc-rs-now` latest dot, `.pc-rs-hi` faint high guide, 24px `.pc-rs-bench`, scrub dot `.pc-rs-cur` (moved by `_priceChartScrub`). **GD-RS:** `groupDetailModel(..., {spyBars})` adds `rs`/`rsEma` (basket `idx` ÷ SPY close, EMA on the whole file); `groupDetailChartHtml` draws an RS panel (`.gd-rs`, `.gd-rs-band`, `.gd-rs-x`), `gdReadText` adds the RS read; `groupDetailHtml` loads SPY via `loadBars`. Display only. Tests: `tests/test_pwa_rs_strip.py` (Node). |
| `MOM40_MIN_SCHEMA` / `MOM40_CHIP_MAX_RANK` | `7` / `20` | MOM40 (STOCKBEE-MOMRANK, 2026-12-19): radar schema 7 name fields `m40` (close ÷ 40-day SMA) and `m40r` (rank among the Top RS pre-filter), waves `m40_ranks` (ranks 1–50). `pickMom40Rank` / `mom40ChipHtml` (Picks row chip "M40 #k", k ≤ 20), `mom40Available`, Leaders → Stocks M40 column, `SCREEN_RANGES.m40r` in `PICK_RANGE_KEYS` / `LEADERS_RANGE_KEYS` (input shown only once the radar has the field). Display only, not a Focus input. GUIDE `m40`. Lab section `stockbee`. |
| `RESTED_MIN_SCHEMA` / `RESTED_HISTORY` / `RESTED_LINE_LABEL` | `8` / see code / see code | RESTED-LEG (owner ask 2026-12-20): radar schema 8 `rested` {date, items, rules} (in `radar_waves.json`; `restedData`, `restedItemFor`, BRK.B → BRK-B). Item states `running` (big leg, not paused: not a setup) / `forming` (`lines` = trigger levels under the close) / `triggered` (`hit` lines, `stop`, `sa` in ATR). `restedChipHtml(ticker)` on Picks rows (first chip), Morning, Watch and Positions; `restedCardHtml(ticker)` in the expanded Picks row and on Lookup (`stockSetupBodyHtml`, chartId `pc-setup`): `restedStory`, `restedLookFor` (prices), the reads, `restedHistoryHtml` (never the average without how many lost; numbers in `RESTED_HISTORY` / `RESTED_BO` = companies as they were, `knowledge/rest_takeoff/results.json`, compared by `tests/test_rest_takeoff.py`: never edit by hand). Today `#today-rested` (`renderTodayRested`, pure `restedTodayHtml`, ▶ Flip deck `rested`). `priceChartHtml` draws `restedOverlay` (leg box, rest shading, sky volume bars in the rest) and `restedChartLevels` (trigger / stop / 50-day exit) when the symbol has an item and the caller passed no levels. Ticket `ws5BuildPayload` stores `meta.setup` {kind:'rested_leg', st, quiet, date}; Positions `posRestedLineHtml`. QQQ state: `restedQqqOn(market_state)` (`above_sma200`). The owner relaxed the facts-only rule for this setup (2026-12-20): the card states the backtest's results; no position size. Guide `rested_leg`, Lab `stockbee-rested`. **RESTED-GONE (2026-12-23):** `rested.gone` {ticker: {last, was, why}} keeps a departed name `RL_GONE_SESSIONS` (5) sessions; `restedGoneHtml` replaces the card (Lookup, expanded Picks row) and Today lists them; words in `restedWhyText`. Tests: `tests/test_pwa_rested_leg.py` (Node). |
| `LH_MIN_SCHEMA` / `LEADER_HEALTH_HISTORY` / `LH_TOPS` / `LEADER_HEALTH_SCORE` / `LEADER_HEALTH_STOP_WIDTH` / `LH_SCORE_INPUTS` / `LH_TODAY_SHOWN` / `LH_NEW_SESSIONS` / `LH_LIVE_SMALL` | `9` / study numbers / tops study / score study numbers / stop-width numbers / the five inputs' text / `8` / `5` / `30` | LEADER-HEALTH (owner yes 2026-12-24): radar schema 9 `leader_health` {date, items, gone, rules, live} (in `radar_waves.json`; `leaderHealthData`, `leaderHealthItemFor`, BRK.B → BRK-B). Item: `bd` break date, `pk` [peak date, close], `ses`, `dep` % under the peak, `v` [200SMA %, 126-session %, volume ×, peers' RS], `g` G1–G4 (1/0/null), `n` greens (red = 4 − n), `heavy`, `rs`, `cu` closes under the 50SMA since, `rt` / `u50` dates of the tops study's later signs, `ur` the tested entry (`watch` {lv, left} / `none` / `open`·`stopped`·`exit` {d, e, s, sa, ou, sf, x, r}; `ou` 1 = the fill day opened under the prior low, `sf` the width seen at the fill then), `s50` (last close). `leaderHealthChipHtml` on Picks rows (neutral); `leaderHealthCardHtml` in the expanded Picks row and on Lookup (after the rested card): flags ✓/✗, `leaderHealthAfterHtml`, `leaderHealthEntryHtml`, `leaderHealthStopWidthHtml` (issue #716 STOP-WIDTH-FACT, under the tested entry; 2026-12-25 review order: first the reads with the width known at the fill: this fill's `ur.sf` group in the reclaim split (upper edges inclusive, `rhi`; or why there is none), the hourly cell (+1.36R vs +1.98R daily, same dates), the account test (no MAR gain) and the Lab Top 30 reversal; then the daily table under its own subhead "Daily bars (width read from the day's whole low, which flatters tight stops)", plain: no bold lead, no highlighted row, `data-group` still the fill's `sa` group (lo inclusive, hi exclusive); then the rule-15 floors it misses; neutral colours; '' for `none`; `LEADER_HEALTH_STOP_WIDTH` = `scripts/leader_greens/stop_width_numbers.py` on `knowledge/leader_greens/stop_width.json`, a test checks they're equal), `leaderHealthHistoryHtml(n, sw)` (by green count beside all breaks, payoff shape, without the best 3, halves, years; the per-count stop-width cell with the hourly correction; "(Stop width, above)" only when `sw`, the block is on the card) + `leaderHealthTableHtml`, `leaderHealthLiveHtml`; `leaderHealthGoneHtml` for a name that left. Today `#today-leader-health` (`renderTodayLeaderHealth`, pure `leaderHealthTodayHtml`, ▶ Flip deck `leader-health` with `leaderHealthChartLevels`); Leaders chips `leaderHealthMark` (↘n). `LEADER_HEALTH_HISTORY` = `knowledge/leader_greens/card_numbers.json` (`scripts/leader_greens/card_numbers.py`; a test checks they're equal): update both when the study is rerun. **Health score (LEADER-HEALTH score, 2026-12-24):** item `sc` (tonight, −2..+3), `sb` (at the break), `si` (five inputs 1/0: 200SMA 10%+ over, peers' RS 75+, over the 50SMA, under the 200SMA, RS under 80), `sv` [200SMA %, peers' RS, 50SMA %], `ur.se` (score at the close before the fill); `gone` `sb`/`sl`; `live.by_lh` / `live.trades_lh`. `LEADER_HEALTH_SCORE` = `scripts/leader_greens/lh_score_constant.py` on `knowledge/leader_greens/lh_score_card_table.json` (`pull` = any pullback session, `brk` = the break; `lv[score]` rates, `r` the tested R with its payoff shape, halves, years; `tape`, `auc`, `neg`; a test checks they're equal: rerun the script and paste when the study is rerun). `leaderHealthScoreHtml` (card: now and at the break, `leaderHealthInputsHtml`, tonight's level's rates beside all sessions, the next-session U&R, the break level's line, `leaderHealthScoreTableHtml`, `leaderHealthScoreWeakHtml`, Lab link); '' without `sc` (older radar file). Chip/badge `health n`, Today `By health score` counts, chips `score · greens/4` ordered by score, tested line, Lab `leader-health-score`; live line adds the break level's live count (`leaderHealthLiveHtml(live, rules, sb)`). Guide `leader_health_score`. Facts and tested results only, no sizing, sell or skip. Guide `leader_health`, Lab `leader-greens`. Tests: `tests/test_pwa_leader_health.py` (Node), `tests/test_pwa_leader_health_browser.py` (Playwright). |
| `POSITION_HEALTH` | study numbers | POSITIONS-HEALTH (2026-12-25, `knowledge/position-health-2026-12.md`): `posHealthHtml(it, sym)` under `posFactsHtml` on an open Positions card, only when the ticker is in the radar's `leader_health.items` (a leader's 15% pullback). Score `sc`, the close before `sp` (absent in older files: left out), and the study's new-high rate for that score at the same distance from the peak (`dep`), beside the lowest score's and all scores'. No score in an ordinary open trade: tested, nothing to sort. Tests `tests/test_pwa_position_health.py`. |
| `LE_MIN_SCHEMA` / `LEADER_EDGES` / `EM_INPUT_TEXT` / `EM_TODAY_SHOWN` / `FL_TODAY_SHOWN` | `10` / study numbers / the six inputs' text / `10` / `8` | LEADER-EDGES (2026-12-24, `knowledge/leader-edges-2026-12.md`): radar schema 10 `emergence` {date, items, n, rules} and `fallen` {date, items, armed, n_armed, rules} (both in `radar_waves.json` too; `tape_up` dropped 2026-12-25, it was always null) and `group_slope` {date, kinds, takeoff, rules} (`radar_recent.json` only), from `scripts/leader_edges.py`. `edgeBlock` / `edgeRadar` gate on the schema; `radarLeftOutHtml(data, minSchema, key, label)` puts one "left out tonight (radar step failed)" line on Today when a file new enough (schema ≥ 10, or ≥ 9 for `leader_health`) lacks the block. **Early emergence:** item `p` points, `pr` logistic (shown as the chance of a 2× model-book leader by the study's in-sample fit, 2018–25, base 1.7%), `x` six values, `ok` 1/0 (EM_INPUT_TEXT order), `h` tonight's high (`_leNextBreak`: "next entry tested: a break of $X (tonight's high)" on the card, "over $X" on Today chips); `emergenceChipHtml` (Picks rows, neutral "⇡ early n/6"), `emergenceCardHtml` (open Picks row and Lookup: `emergenceInputsHtml` ✓/✗, `emergenceHistoryHtml` rates beside the base, the tested entry's payoff shape, halves, other stops and entries, stop width, years, floors, not tested), `emergenceMark` (Leaders chips), Today `#today-emergence` (`renderTodayEmergence`, pure `emergenceTodayHtml`, ▶ Flip deck `emergence`). **Ex-leader comebacks:** `fallenFor` → {kind fired / armed}; item `h` tonight's high, `pe` the 200-day trigger's tested entry ([date, fill, 0] / [null, tonight's high, sessions left] / [null, null, 0]; `_flEntryText`); `fallenChipHtml` (only the 200-day trigger is named: an RS-80-only name shows a plain "↺ ex-leader"), `fallenCardHtml` + `fallenHistoryHtml(dep)` (200-day line beside never-leaders, the RS-80 line with 2025 and the rest, −0.16R a trade without 2025, the failed noise test, depth bins with this name's in bold; RS 80 is named only inside the card), `fallenMark`, Today `#today-fallen` (`fallenTodayHtml(b, showAll, qqqUp)` with QQQ from `restedQqqOn(state.marketState)`, deck `fallen`). **200-day trend rank:** Themes → Ranks `groupSlopeRowHtml` ("200-day trend NNth", "⤴ take-off"), sort pill `slope` (saved in `THEME_RANK_PREFS_KEY`), `groupSlopePopHtml(kind)` behind "200-day trend rank: how it tested" (`_gsPop`), `groupTakeoffHtml` (industries; the tested R line first, then the names). `LEADER_EDGES` = `knowledge/leader_greens/edges/card_numbers.json` (`scripts/leader_greens/edges/edge_card_numbers.py`; a test checks they're equal). Facts and tested results only: neutral colours, no sizing or instruction. Guide `early_emergence`, `fallen_leader`, `group_slope_rank`; Lab `leader-edges`. Tests: `tests/test_pwa_leader_edges.py` (Node), `tests/test_leader_edges.py`. |
| `EC_EDGES` / `EC_SAME` / `EC_CLOSE_TOL` | `st_u st_b lh3 lhg em fl` / `0.0005` / `0.02` | CHART-EDGE-LINES (2026-12-28): pure `edgeChart(board, ticker, bars, now, day)` → the lines (`Break`, `Undercut`, `Tested stop`; prices within `EC_SAME` of each other are one line) and the words under the chart's buttons (`pcEdgeHtml`, `.pc-edge`; below the chart on purpose: they arrive late and must not move it). Only while the entry can still come: gone once the session after the board's date has closed. `rl` and `rc` are left out (`restedChartLevels`, `reclaimChart` draw them), `gs` too. Same charts as RECLAIM-LINE: not on W, in a replay, on a past view or trade, or on a stock you hold. Pure `edgeLevels` joins them with the lines a chart already has; on 1D they take the place of Prior high / low, and on 1D / 5D "today" is read from the intraday bars (`pcDaySoFar`). A split since the board's date (`EC_CLOSE_TOL`) draws nothing. Switch `edge` in `chartOverlayPrefs` (on by default, `◎ Tested entries` in ☰ Lines). Each edge's baseline is `vs(tag)` and its win share `won(tag)` in `ebEdges()`: a new edge needs both, and a place in `EC_EDGES`. Tests: `tests/test_pwa_chart_edge_lines.py`, `tests/test_pwa_chart_edge_lines_browser.py`. |
| `EDGE_BOARD_URL` / `EB_SCHEMA` / `EB_SHOWN` / `EB_TRADES_SHOWN` / `EB_FAMILY` / `EB_SHORT` / `EB_HEIGHT_KEY` / `EB_HEIGHT_FIRST` | `themes/edge_board.json` / `1` / `6` / `12` / see code / see code / `fvt_edges_px` / `1300` | EDGE-BOARD (2026-12-25, `knowledge/edge-board-2026-12.md`): Today `#today-edges`, above the market tape. `renderTodayEdges` ← `loadEdgeBoard` (`state.edgeBoard`: null not loaded, false failed or absent = no section). Pure: `ebEdges()` = one config per edge (heading, tested entry, result line, Lookup card selector, row mark), its numbers read from the constants of each edge's own card, so they can't drift; `edgeBoardHtml(d, open, next, behind)`, `ebRows`, `ebAlso` (other lists the name is on; `EB_FAMILY` edges count as one), `edgeScoreHtml`, `ebScoreText`, `edgeDeck`. `openEdgeCard(sym, id)` = Lookup scrolled to that edge's card. **Place for the sizing line** (sprint SIZING-CARD-CHECKS, once its checks hold): under the section's name count, in `edgeBoardHtml`. Tests `tests/test_pwa_edge_board.py`. The section keeps its last closed height on this device (`EB_HEIGHT_KEY`; `EB_HEIGHT_FIRST` px on a first visit) while the file loads, so the tape under it doesn't move. |
| `GROWTH_LIST_URL` / `GR_SCHEMA` / `GR_LEAD_SHOWN` / `GR_QUIET_SHOWN` / `NS_TODAY_SHOWN` / `GR_LIVE_SMALL` / `GROWTH_TESTED` | `themes/growth_list.json` / `1` / `6` / `4` / `6` / `30` / study numbers | GROWTH-LIST and DILUTION-FLAG (2026-12-26, `knowledge/leader-fundamentals-2026-12.md`): Today `#today-growth`, above Early leaders. `renderTodayGrowth` ← `loadGrowthList` (`state.growthList`: null not loaded, false failed or absent = no card; Lookup loads it in `ensureInsideData`, Picks in its own render). `items`: `t`, `k` 'quiet', 'lead' (RS 90+ in a strong industry) or 'else' (RS 90+ in another; Lookup only), `c`, `h` tonight's high, `rs`, `p` early points (quiet only), `ind`, `rk` its 200-day trend rank, `g0` / `g1` sales growth last / quarter before, `sh` share change (basic, diluted where there's none), `end`, `filed`, `first`, `on` the evening it was logged (quiet). Only 'lead' shows a price: nowhere else did a grower's break beat other stocks'. `issuers` {ticker: g0, g1, sh, end, filed, rs, liq} = the same growth with 10%+ new shares → `newSharesFor`, `newSharesChipHtml` (Picks rows), `newSharesCardHtml` (Lookup, open Picks row), `newSharesTodayHtml` (RS 90+ names on the same Today card), "◫ new shares" on names in `emergenceTodayHtml`. Pure: `growthTodayHtml(d, showAll, behind)`, `growthCardHtml(ticker)`, `growthLeadTestedHtml` / `growthQuietTestedHtml` / `growthWeakHtml(k)` (one text for both places), `growthLiveText`, `growthDeck(d, k)`. `GROWTH_TESTED` = `knowledge/leader_greens/fundamentals/card_numbers.json` (test). Under `GR_LIVE_SMALL` live trades the line says too few to judge. Guides `growth_list`, `new_shares`. Tests `tests/test_pwa_growth_list.py`, `_browser.py`. |
| `LEADER_COMEBACK` / `LH_FIVE_MIN` / `LH_WON_HALF` / `LH_WON_RS` / `LH_WON_FROM` / `LH_WON_TO` / `FALLEN_RSL` / `TOP_RS_CHECKS_ACCOUNT` | study numbers / 5-minute check / `0.5` / `70` / `20` / `119` / RS-line sort numbers / checklist account numbers | ENTRY-PROOFS (2026-12-25, `knowledge/entry-proofs-2026-12.md`). The four number constants are `cb`, `m5`, `fl`, `ck` of `knowledge/entry_proofs/card_numbers.json` (`scripts/entry_proofs/card_numbers.py` prints them; `tests/test_entry_proofs.py` checks they're equal). `leader_health` items carry `lo`, `won`, `h`, `a`; `leaderHealthComeback(it)` = half or more won back, RS 70+, 20 to 119 sessions since the break (the study's cuts: change one and rerun it). `leaderHealthWonHtml` (card, above the score block; '' without `won`, an older radar file), "NN% back" on the Picks chip (rounded down), Today's first group with "over $X" = tonight's high, first in the ▶ Flip deck, chart levels "Half won back" / "Tonight's high". `LH_FIVE_MIN`: the 5-minute caveat in the stop-width block. `fallen` items / armed carry `rsl` (at the 200-day reclaim / tonight); `fallenRslHtml` on the card, `_flOrder` puts 200-day names at `FALLEN_RSL.cut` or more first, highest share first. `TOP_RS_CHECKS_ACCOUNT`: the account sentence in `topRsChecksTestedText`. Facts and tested results only. Guide `leader_won_back`. |
| `CC_HISTORY` | study numbers | CC-SCREEN (2026-12-29, `knowledge/character-change-study-2026-12.md`): radar schema 13 `character` → `charRadar()`: switches `broke50` and `cc_{s50,e21}_{up,down}` in `SCREEN_TESTED` (rows '50-day was resistance (either)' and 'Changed in 10 sessions'), `listMarks` (`broke50`, `char`), Lookup `charCardHtml` (`.char-card`), Live edge `cc` in `ebEdges()` / `EC_EDGES`. Equal to `knowledge/character_change/card_numbers.json` (a test checks); update both when the study is rerun. |
| `WEEK_HISTORY`, `CC_BREADTH` | study numbers | CC-WEEK / CC-EARLY-TAPE (2026-12-29, `knowledge/weekly-character-study-2026-12.md`): `character.w30` → switch `w30`, `listMarks`, Lookup `weekCardHtml` (`.w30-card`), Live edge `w30` in `ebEdges()` (tags `90`, `75`, `\|50` = a resisting 50-day broke just before). `charBreadthHtml` = the 50-day break by share of stocks above their 200-day, with tonight's from `character.above200` (`char_read.above_200`, also in the waves file). Both equal JSON files in `knowledge/character_change/` (tested). |
| `VARS_DAYS_HISTORY` / `VARS_FEW_TEXT` | study numbers / mark text | VARS-DAYS (2026-12-28, `knowledge/vars-rs-2026-12.md`): radar schema 11 `vars` {date, n, sessions, few, items: {ticker: [days, rank, fifth]}} (waves too). `varsCardHtml` in Lookup's setup card (no key, or a stock outside RS 90+ / $20M+ a day = no card), Themes → Leaders → Stocks sort `state.leaders.by` (`rs` or `vars`, saved; the VARS column takes M40's place while it sorts), amber mark at `vars.few` or under in either sort. `tests/test_vars_days.py` checks the numbers against the study's tables. |
| `VARS_SWITCH_HISTORY` / `varsSwitchLineHtml` / `varsBigThird` | study numbers / line / third | VARS-SWITCH (2026-12-29, `knowledge/vars-switch-2026-12.md`): radar schema 14 `vars_switch` {date, state, mega, p_mega, fast, p_fast, lists, mega_low, fast_on, n_big, big: {ticker: 3/2/1}} (waves too; `varsSwitchData`). Line on Leaders → Stocks, under Today's Billboard (`today-vars-switch`) and in Lookup's VARS card (`vars-big`); Leaders sort `by: 'big'` = the $5B+ top third only, ▲ `leader-bigtop` on rows; `listMarks` key `bigtop`; screen list `SCREEN_TESTED.bigtop`. `tests/test_vars_switch.py` checks the numbers against `knowledge/vars_rs/switch_*.csv`. |
| `NARROW_TESTED` / `NARROW_ACCOUNT` / `narrowRules` / `narrowStepOf` | study numbers / rules / step | NARROW-NET-ZONE (2026-12-30, owner "Build into the app"; `knowledge/narrow-net-2026-12.md`): radar schema 15 `narrow` {date, fields, names: {ticker: [k, ind, ret63, top, trig, rsi, rank, members, br50, offq]}, zone: {now, lo, hi, on, run, hist, dates, n}, qlow, rules} (waves too; `narrowData`). `narrowRules(it, nd)` = 8 rules with tonight's reading, pass, line and the $5B kept / dropped R; `narrowStepOf(rules, 'brk' \| 'und')` = the last of `NARROW_STEPS` (four cuts → #1 + group → zone → off-high) passed in order (RSI for breaks only). Picks: ✂ chip `.pick-narrow-chip` + card `.narrow-card` / sheet `__narrowPeek`; pick filter `narrow` ('brk'/'und') + `narrowStep` (default 'full', not counted), row `.pf-narrow`, count `_narrow`; zone line `.narrow-zone-line` under the Picks banners (taps the sign). Billboard sign `nnh_zone`. `NARROW_TESTED` = `knowledge/narrow_net/app_numbers.json` (`scripts/narrow_net/app_numbers.py`); `tests/test_narrow_live.py` checks it and the block. |
| `LEADERS_TOP_RANGES` | `mc` | SCREEN-MCAP / VARS-ALL (2026-12-29, radar schema 12): Leaders range filters shown beside RS and $ volume. Market cap: `SCREEN_RANGES.mc` (stored $M, typed $B), sort `by` = `cap` / `capup` (`capSorted`, `capText`), a note counts stocks with no cap whenever the filter or sort is on. `vd` = the plain VARS count for every stock: sorts with the ranked ones, grey when `varsItem` has none; Lookup shows it as one line (`.vars-plain`). |
| `OWN_MOVES_HISTORY` | see code | OWN-MOVES-MARK (2026-12-24): the backtest in the Picks "Moves on its own" chip (`ownMovesChipHtml`, radar `reclaims.own` {ticker: correlation}; no key = no chip; Top 30 names only). Source: `knowledge/spy-linked-study-2026-12.md` § The weak end; the level is `RC_OWN_CORR` in `scripts/theme_radar.py`. |
| `STACK_GRID` / `STACK_ALL` / `STACK_DIP` / `STACK_BEST` / `STACK_SHAPE` / `LINKED_TESTED` | see code | STACKED-EDGES (owner ask 2026-12-24): backtest R per box of the RS Top 30 map, from `knowledge/entries_exits/stacked_edges.md` (`tests/test_stacked_edges.py` recomputes them from the saved trades). Radar `stack` {date, names, sign, rules} → Today card `renderTodayStack` (`stackTodayHtml`, box tap `_stackCell`, `_stackMode`), `stackDeck` (best box first), `stackChipHtml` on Picks / Morning / Watch (replaces "#1 in industry" and "Moves on its own"; those two show when the file has no `stack`), `stackCardHtml` in the open Picks row and Lookup, `__stackPeek`. Stocks over `rules.ext_max_atr` ATR above the 50-day aren't placed. `linkedRead` = the Billboard sign `leaders_linked`. No `stack` = nothing drawn. |
| `RECLAIM_WATCH_SHOWN` / `RECLAIM_HISTORY` / `IND_FIRST_HISTORY` | `6` / see code / see code | RECLAIM-CARD (2026-12-23): radar `reclaims` {date, items, watch, first} → Today card `renderTodayReclaim` (`reclaimTodayHtml`, `reclaimDeck`; no key = no card) and the Picks "#1 in industry" chip (`indFirstChipHtml`, Top 30 names only). RECLAIM-LINE (2026-12-24): `reclaimChart` draws that price (or the tested stop) and one sentence on every daily / 1D / 5D chart of a listed stock; not on W, replays, past trades or stocks you hold (once positions have loaded; signed out it can't know); the price is gone once the next session has closed, the stop a session later. The two history constants are the backtest shown: `knowledge/reclaim-study-2026-12.md` § On the radar's own list. |
| `MORNING_BENCH_URL` / `PRECLOSE_BENCH_URL` / `PICK_FILTER_RSL` | `<session>_bench.json` / `{high, lead}` | **RS-TODAY (2026-12-16):** `loadMorning()`/`loadPreClose()` also load the session's DERIVED SPY/QQQ read (`loadSessionBench`, `state.morningBench`/`preCloseBench`, false = missing). Pure `vsSpyToday(change, date, bench)` = day % − SPY day % in points, null on another date → `vsSpyTodayRow()` (`.vs-spy-today`) on Morning/Pre-close cards (`_morningBenchNow`, set in `renderMorning`) and Watch cards (morning bench); Morning sort `vs_spy` (pill only with a read). Picks rows get `_vsSpy` from `picksBenchToday()` (EOD `benchmark/snapshots.csv` SPY `perf_day`). **RS-FILTERS:** pick filters `rsl[]` (`pickRsLine`; RS line chips hidden until the radar is schema 5) and `minVsSpy` (may be < 0, missing = hidden) over `vsSpyTf` (**RS-TF:** `PICK_FILTER_VS_SPY_TF` 1D/1W/1M, default `PICK_FILTER_VS_SPY_TF_DEFAULT` = `month`; 1W/1M from `vsSpyMulti()` = Perf Week/Month − SPY perf_week/month on the same EOD date, row fields `_vsSpyW`/`_vsSpyM`), chip counts `_rsl`. **RS-LINE-POS:** `rsLineChipHtml()` on Positions cards (`renderPositions` loads `radar_waves.json` once). Guide `vs_spy_today`. Tests: `tests/test_pwa_rs_today.py` (Node), `tests/test_pwa_morning.py`, `tests/test_pwa_card_chart.py`. |
| `PC_EARN_RETRY_MS` | 30 s | CHART-EARNINGS (2026-12-22): Finviz's `Earnings` date from today's picks row. Pure `pcEarnings(daily, {day, session})` finds the session that traded on it (after the close = the next one), its % and the % since, always from DAILY bars; `pcEarnAt` puts the E on it (its week on W, its first regular bar on 1D / 5D). Overlay key `earn`, on by default. `parseEarningsInfo` rolls a date over 180 days ahead back a year (a December report read in January). |
| `RMVP` / `MA_TAG_BAND_ATR` / `MA_TAG_STOP_ATR` / `MA_TAG_RECENT` / `CHART_OVERLAYS_KEY` | owner's locked specs / `0.25` / `0.1` / `10` / `fvt_chart_overlays_v1` | RMVP-CHART (2026-12-15): `priceChartHtml()` draws the owner's RMVP pivots (pure `rmvpLevels(bars)`: blue level from the coil's start to its freeze or the last bar, dotted coil low over the run, live ones labelled in the right price gutter, PC-GUTTER 2026-12-20: `PC_GUTTER_REM`, pure `pcGutterLabels` spreads overlapping labels; last close and the view high/low sit there too) and MA tag / U&R triangles (pure `maTagEvents(bars)`, 21EMA sky / 50MA amber; small = tag, big = U&R; a tag's Low may sit under the MA (MA-TAG-UNDERCUT); touch tags faint, undercut tags and U&R solid). Pure `chartPivotsInView(levels, from, N, lo, hi)` picks the levels a window draws: only live ones and ones whose coil starts in view widen the y-range (RMVP-CHART-RANGE). `chartOverlays(bars)` caches both per bars object (WeakMap) and drops tags on a still-trading last bar (`barsLastIsOpen`). Scrub read lists the day's tags (`m.tagsAt`). Legend buttons toggle each (`__chartOverlay`, saved). "This stock" adds `rmvpSetupRowsHtml()` rows (live levels + last tag within `MA_TAG_RECENT`). Python twins `scripts/rmvp.py`, `scripts/ma_tags.py`; parity `tests/test_rmvp.py`. Guide `rmvp`, `ma_tag`. |
| `RSI_PERIOD` / `MACD_FAST` / `MACD_SLOW` / `MACD_SIGNAL` / `EXT50_DOT_ATR` / `IND_PANEL_PX` | `14` / `12` / `26` / `9` / `7` / `44` | CHART-IND (owner ask 2026-12-21): `priceChartModel` adds `ema9`, `ext50` ((close − SMA50) ÷ Wilder ATR, pure `ext50Series`), `rsi` (pure `rsiSeries`), `macd`/`macdSig`/`macdHist` (pure `macdSeries`), all on the whole pull then cut. `chartOverlayPrefs` gains `ema9` (off), `ext` (on), `rsi` / `macd` (off) → legend buttons `.pc-ov-ema9/-ext/-rsi/-macd`; `rsiPanelHtml` / `macdPanelHtml` (`.pc-rsi`, `.pc-macd`, inside `.pc-plot` so the scrub cursor spans them). Tap read adds `.pc-ext-read` (every day) and RSI / MACD values when their panel is open. `.pc-ext-dot` over the bar's high when ext ≥ 7, still-trading bar included. Guide `ext50_dot`. Tests: `tests/test_pwa_chart_indicators.py` (Node). |
| `GAP_LOOKBACK_SESSIONS` / `GAP_MAX_SHOWN` / `GAP_MIN_ATR` / `GAP_CHIP_RES_ATR` | `500` / `8` / `0` / `3` | DRENDEL-GAPS (2026-12-18; DRENDEL-SPEC: close-only state changes, `gapZones(bars, lb, min, lastOpen)` leaves gaps untouched by a still-trading bar's close): pure `gapZones(bars)` (twin of `scripts/drendel_gaps.py`, parity `tests/test_drendel_gaps.py`) → `chartOverlays().gaps` (live-bar gap `forming`) → `chartGapsInView()` → `.pc-gap` rects drawn under candles (emerald support / red resistance / slate untested; dashed while forming), legend "▭ Gaps" (`chartOverlayPrefs.gaps`), scrub read `.pc-gap-read`. "This stock" `rmvpSetupRowsHtml` adds `.gap-row` (nearest zone under/over, `gapNearest`). Picks row chip `gapPickChipHtml` (pure `gapPickParts(t)`) from `trend_latest.json` `gap_ctx` (ur/test/inside/lost/near)/`gap_zone`/`gap_tests`/`gap_res_atr`. Guide `gap_zones`. Facts only; study in `knowledge/gap-zones-study-2026-12.md`. |
| `CARD_CHART_SRC_KEY` / `CHART_FLIP_PRELOAD` / `CHART_FLIP_MARKS_KEY` / `PRICE_BREAK_RATIO` | `fvt_card_chart_src_v1` / `2` / `fvt_chart_flip_marks_v1` / `2.5` | CARD-CHART (Lookup's "This stock" and group ETF charts use the same switch, always open, since 2026-12-22; the old TradingView drawer there is gone): "Show chart" on Picks/Morning/Watch/Positions → `cardChartHtml(symbol, chartId)` (source pills Quick chart / TradingView, saved; default Quick) → `cardChartBodyHtml()` (bars via `loadBars`, re-renders `#cc-<chartId>` on load) → `priceChartHtml(chartId, bars, { levels })`. `cardChartRegister(symbol, chartId, levels)` stores levels before the panel opens (Positions: `posChartLevels(p)` entry + current stop; Watch: `watchChartLevels(entry)` above/below level). Ids from `cardChartId(prefix, key)`. `priceChartHtml` `opts.levels` = dashed lines + labels, widen the y-range; `_priceChartOpts` keeps them across range re-draws. CHART-FLIP: `renderPicks()` sets `_flipList` (pure `chartFlipItems(rows)`, Focus score order or All's on-screen order) → "▶ Flip N charts" → `__openChartFlip(deckId, i)` full-screen `#chart-flip` (‹ ›, arrow keys, swipe outside `.pc-plot`, Esc). **CHART-FLIP-MORE:** every list registers a deck (`chartFlipRegister(deckId, items, label)` / `chartFlipDeckButton()`, items `{ticker, r?, score?, company?, group?, sub?, facts?, badge?, levels?}` — `r` = a picks row and fills the rest): `picks`, `morning` (`morningFlipItem`, cards' order), `watchlist` (`watchFlipItem`, your level), `positions` (`posFlipItem`, entry/stop, R, P&L), `leaders`, `radar:<kind>:<name>` (pure `radarFlipOrder`), `lookup-members`, `lookup-theme` (`chartFlipStockItem` + pure `chartFlipRadarFacts` from `radar_recent.json`). **LAB-FLIP (2026-12-24):** `lab-list`, `lab-now-<id>` (`labFlipItem`), `lab-tonight-<id>` (`LAB_TONIGHT`: the Today card's names on the finding it links to), `etf-board`, `picks:<bucket>[:<group>]` (`pickFlipHtml`), `morning:<status>`, `scan:<id>`, `lookup-Pinned` / `lookup-Recent`, `positions-closed` (`posClosedFlipItem`, one per trade, not per ticker); Lab's past trades and examples step through `labShow` instead (`labTradesBtn`). ★ Mark / M → `CHART_FLIP_MARKS_KEY` (pure `chartFlipMarksFor`, `chartFlipToggleMark`); counter / G / Done → grid (`chartFlipGridHtml`: jump, Flip marked = deck `marked`, Finviz charts, Copy, Clear). PRICE-BREAK / SPLIT-ADJ (2026-12-15): the worker's `/bars` applies splits Yahoo lists but left unadjusted and returns them as `splits`; `loadBars()` runs pure `barsAfterBreak(bars)`, which cuts only a > `PRICE_BREAK_RATIO` jump that `breakIsReal()` rejects (share and dollar volume < `BREAK_REAL_VOLUME_X` × the prior `BREAK_VOLUME_LOOKBACK` median, or a stale zero-volume quote); `_barsCache[sym].brk`/`.splits` → `barsBreakNote(entry)` (grey split line, amber cut line). Same rule as `scripts/yahoo_splits.py` (parity on real fixtures in `test_pwa_card_chart.py`). Tests: `tests/test_pwa_card_chart.py`; `tests/test_pwa_picks_chart.py` sets the source to `tv`. |
| `SECTOR_ETFS` | 11 SPDRs | Closest ETF card (GROUP-ETF, 2026-12-15; `groupEtfCardHtml(kind, name)`, pure `groupEtfChoices(data, kind, name)`): on a group lookup (industry, sector, Finviz theme) after the group card, the closest ETF's own setup + price chart (`stockSetupBodyHtml(sym, 'pc-group-etf')`, bars via `loadBars`), pills to switch between listed ETFs (`state.groupEtfSel`, session-only), "Group vs its ETFs" overlay when `etf_board.json` is loaded, links. None passes the r rule → "No ETF moves closely" + the nearest ETF's r. Group lookups pass `etfs=false` to `lookupInsideHtml` (no duplicate chips). Sector map mirrors `data/etf_overrides.csv` (test). |
| Theme search (LOOKUP-THEME) | — | Finviz themes are searchable in Lookup: `themeNames()` (keys of `theme_members.json`, kept as `state.themeMembersRaw`; `renderLookup()` starts the load), `findGroupByName` / `typeaheadSuggestions` / `resolveGroupSynonym` (theme aliases in `GROUP_SYNONYMS`: space, crypto, quantum, robots, cyber) return `groupKey: 'themes'` (badge "Th"); industries/sectors win a name clash ("Semiconductors"). `themeLookupHtml(name)`: header (members, basket 1W/1M/3M from radar `idx`, Radar ›, charts grid), Closest ETF card, % above 21EMA (`breadth_recent_theme.json`), `radarLookupHtml(name, null, 'theme')`, member chips. |
| `SETUP_EMA_MIN_BARS` / `SETUP_RS_SESSIONS` / `SETUP_SPARK_SESSIONS` | `63` / 21 & 63 / `120` | Lookup "This stock" card (LOOKUP-SETUP, `computeStockSetup()`): 21EMA needs 63 closes (mirrors `price_history.EMA_MIN_BARS`); 1mo/3mo return windows vs SPY; sparkline length. See § Lookup additions. |
| `RANK_CHART_RANGES` / `RANK_CHART_TOP_FRACTION` | 21/63/126 / `0.25` | Lookup week-rank chart (LOOKUP-CHART): range pills and the top-quarter band. Default range, storage key and plot height (`RANK_CHART_DEFAULT`/`_RANGE_KEY`/`_PLOT_PX`) are in code + README. See § Lookup additions. |
| `ACCEL_STRONG` | `0.08` | `momentum_accel` threshold for double-arrow (▲▲/▼▼) badge on Momentum cards. |
| `ACCEL_SLIGHT` | `0.02` | `momentum_accel` threshold for single-arrow (▲/▼) badge. Within ±`ACCEL_SLIGHT` = neutral `~` glyph (steady); NaN/insufficient history = dimmed `—`. |
| `SLOPE_STRONG` | `0.05` | `rank_trend_slope` threshold for double-arrow (↑↑/↓↓) glyph on Today cards. |
| `SLOPE_SLIGHT` | `0.01` | `rank_trend_slope` threshold for single-arrow (↑/↓) glyph. Within ±`SLOPE_SLIGHT` = `~`. |
| `RS_STRONG` | `2.0` | RS spread (pp vs S&P) threshold for deep-color badge in vs Market tab and Today cards. |
| `RS_SLIGHT` | `0.5` | RS spread threshold for mild-color badge. Within ±`RS_SLIGHT` = neutral chip. |
| `RS_TF_DAYS` | `{week:5, month:21, quarter:63, half:126, year:252}` | vs Mkt RS strength / Leading-Lagging (RS-SPARSE): trading days per timeframe. Each `rs_X` spread is scaled to one month as `rs_X × sqrt(21 / days)` before averaging. Computed client-side from columns already in `deltas.csv`, no CSV column. |
| `RS_SHORT_TFS` / `RS_LONG_TFS` | `['week','month']` / `['quarter','half','year']` | Which scaled spreads make up the "recent" and "long-term" sides of the Leading / Emerging / Weakening / Lagging split. Each side is "ahead" when its mean is above 0 (above SPY). YTD is excluded (its length changes through the year). |
| `RS_STRENGTH_BAR_MAX` | `10` | Display only: month-scaled pp at which the vs Mkt diverging bar is full (~90th percentile of recent spreads, Oct–Nov 2026). |
| `ROTMAP_TRAILS` | `{5:1, 10:2, 20:4}` | Display only: vs Mkt Map trail lengths (sessions) → plot every Nth session, so longer trails stay ~6 points. Default `ROTMAP_DEFAULT_TRAIL` = 10. |
| `ROTMAP_AXIS_QUANTILE` / `ROTMAP_AXIS_PAD` / `ROTMAP_AXIS_MIN` | `0.95` / `1.15` / `2` | Display only: Map axis half-width = 95th pct of \|value\| × 1.15, at least 2pp; points beyond are pinned to the edge, hollow. |
| `ROTMAP_LABEL_MAX` / `ROTMAP_MOVED_SHOWN` | `16` / `10` | Display only: chars of a name beside its dot; "changed quadrant" rows before "Show all". **ROT-SHARED (2026-12-15):** both rotation maps (vs Mkt → Map `rotmapSvg` and Themes → ETFs `rotationHtml`) draw trails with the shared `rotationTailSvg(xy, col, o)` (segments fade oldest → today, `.rot-tail[data-trail-n]`, date under the highlighted trail's start) and place names with `rotationLabels(pts, W, H, avoid, o)` (6 spots per label; vs Mkt uses `hide:true`, so a name with no free spot is left off and counted in the caption, the highlighted group's always shows). Same tap rule on both: dot = highlight, again = clear, strip under the chart = Lookup. Tests: `tests/test_pwa_etf_charts.py` (helpers), `tests/test_pwa_rotation_map.py`. |
| `TAB_SCROLL_MARGIN_PX` | `24` | Display only: space left beside the active tab when the phone tab bar scrolls it into view. |
| `GROUP_MAP_*` (`METRICS`, `COLOR_QUANTILE` 0.9, `SCALE_MIN`, `HEIGHT_RATIO` 1.7, `HEADER_PX` 15, `EXTREMES_N` 5, `PREFS_KEY`, label `ABBR`/`PREFIX`) | see README | Strength → Map (GROUP-MAP, 2026-12-15): Finviz-style treemap, sectors (`state.taxonomy`; unmapped → "Other") holding their industries, coloured by the chosen pill. Pure `groupMapSquarify(items,x,y,w,h)` (squarified, biggest first), `groupMapScale(values, unit)`, `groupMapColor(v, scale)` (slate → emerald/red), `groupMapModel(tax, indSnap, indDelta, secSnap, secDelta, metric, size, W, H)` (Size Equal or `market_cap`, missing cap = median), `groupMapShortName()` (tile label only). `renderGroupMap(el)` draws % positioned buttons from the box's px width (redrawn on resize); tile → `openGroupPeek(name,'industries')`, sector strip → `'sectors'`; • = group has picks today; Highest/Lowest chips. Map hides the Sectors/Industries toggle, top-N row and why-links. Prefs `state.groupMap`. Guide `group_map`. Tests: `tests/test_pwa_group_map.py` (Node + 1 Playwright). |
| `QS_MAX` / `QS_SCREENS` | see README | Quick search (QUICK-SEARCH, 2026-12-15): header `#qs-btn`, `/` (outside a text field) or Ctrl/⌘-K → `#qs-overlay`. Pure `quickSearchResults(q, ctx)` ranks: exact ticker → groups (prefix, word-start, contains; first name wins a clash) → tickers (symbol prefix, then company name; picks before members) → screens (label, then `keys`) → "Look up X" for a ticker-shaped query with no exact hit. `quickSearchCtx()` = picks (with Company), watchlist, `industry_members.json` (loaded on open via `loadIndustryMembers`), sector/industry snapshots + `themeNames()` (loads `theme_members.json`). Alias via `resolveGroupSynonym`. Empty query lists Lookup recents. Choosing: ticker → `__lookupSym`, group → `doGroupLookup`, screen → `quickSearchOpenScreen` (switchTab + sub-view click / `__setPicksView` / `__setMorningSubtab` / `openThemesView` / `openHub`). Tests: `tests/test_pwa_quick_search.py`. |
| `MOVERS_LIST_MAX` | `10` | Display only: max rows in each Movers list. Gainers hold only groups that moved up, losers only groups that moved down (MOVERS-SPLIT). |
| `BREADTH_GATE_TFS` | `{month, quarter, half, ytd}` | Lookup card "Raw Perf" dot row (`breadthStrip()`): which of the 6 displayed timeframes gate the "All green" verdict. Week and year render as dots but don't gate. Also shared as `DOT_ROW_TFS`'s tf/label/order source for the new `rsBreadthStrip()` vs-S&P dot row, so both rows line up dot-for-dot. |
| `RS_TF_LABEL` | see code | `rsChip(v, tf)`'s timeframe qualifier (e.g. "(1mo)" in "+9.8pp vs S&P (1mo)"). Derived from whichever `tf` the caller passes — not hardcoded — so a future caller passing `rs_week` gets "(1wk)" automatically instead of a silently wrong label. |
| `SIGNAL_WEIGHTS` | `{momentumConfirmed:0.30, rsConfirmed:0.30, rankDeltaShort:0.15, regime:0.15, breadth:0.10}` | Lookup tab SIGNAL card (`groupSignal()`): per-factor weight in the 0–1 composite. A factor with no source data is excluded and the remaining weights renormalized (same convention as `momentum_score`'s NaN handling), so missing data shrinks the average instead of injecting a fake neutral value. |
| `SIGNAL_ROTATION_PCTILE` | `0.90` | Lookup SIGNAL card (EMRG-16, 2026-12-02): when a group's `regime_short_long` percentile among its peers (`regimePercentile()`, needs `findGroupData().allDeltas`) is ≥ this (only with ≥ `SIGNAL_ROTATION_MIN_PEERS`=10 peers, and only when `momentum_confirmed` < 0.6 — a confirmed leader keeps its read), the momentumConfirmed factor uses max(`momentum_confirmed`, that percentile). 0.90 ≈ top 14 of 144 industries, matching the 13-slot Rotation bucket. On 2026-12-01 it changed 6 verdicts, all top-decile regime groups; a 0.15-regime gate changed 19 incl. mid-pack groups. Set above 1 (e.g. 1.01) to disable — the top group scores exactly 1.0, so 1 still fires. |
| `SIGNAL_FAVORABLE` / `SIGNAL_CAUTION` | `0.65` / `0.35` | Lookup tab SIGNAL card verdict thresholds on the `groupSignal()` composite score. `>= SIGNAL_FAVORABLE` → FAVORABLE, `<= SIGNAL_CAUTION` → CAUTION, between → MIXED, no data on either side → NO SIGNAL. |
| `SIGNAL_RS_TFS` | `['week','month','quarter','half','year','ytd']` | Lookup SIGNAL card wording only (`weakRsLabel()`, 2026-12-02): when `rs_confirmed <= 0.3`, counts how many of these `rs_*` columns are positive on the row and says "mixed vs S&P (beating on N of M timeframes)" or "lagging S&P on all M timeframes", instead of the old "lagging S&P" for every low score. Same week→YTD set as `rs_score`. Paired `weakMomentumLabel()` says "strong but uneven momentum" when `momentum_confirmed <= 0.3` but `momentum_score >= 0.5` (0.5 = an average group by definition of a mean percentile, not a tuned cutoff). Wording only: scores and `SIGNAL_WEIGHTS` unchanged. |
| `BREADTH_TOP_HALF_FRACTION` | `0.5` | Sector-breadth "top half" cutoff, shared by `computeSectorBreadth()` (Strength-tab breadth table, week/month/quarter/half toggle) and `computeSectorTopHalfCounts()` (Today-tab sector card breadth bar + expand-in-place drill-down, YTD only). One threshold, two render targets — added when PR #178 (Today-tab breadth bar) was reconciled with the independently-shipped Strength-tab table (`122a4d1`). |
| `MIN_MARKET_CAP_B` | `5` | Picks tab base display filter (C6); rows below this market cap ($B) are hidden. |
| `ATR_EXT_ACTIONABLE` | `4.0` | ATR-extension emerald band cap; also the Focus hard-DQ line (Phase 3b). |
| `ATR_EXT_TRIM` | `8.0` | ATR-extension red band start; flags a held position as a trim-10% candidate. |
| `ATR_FROM_LOD_CLEAN` / `ATR_FROM_LOD_CHASE` | `0.6` / `1.0` | Morning tab (WS3, ADR-013) bands on `atr_from_lod` = (price − session low) / ATR, shown on every Morning/Watch card status (owner decision 2026-09-02 dropped the original actionable-only gate — see below). `<= 0.6` emerald, `> 1.0` red, between amber; colour only since 2026-12-29 (MORNING-NO-ADVICE), same bands regardless of status. Owner-set 2026-08-08; CLEAN lowered 0.8 → 0.6 on 2026-12-02 when it became the **R3 chase-demotion line**: under the Morning Focus sort, `sortMorningEntries` puts every name above it below every clean/unknown-LoD name in the same status bucket (tier demotion, never hidden; other sort modes unaffected). |
| `LIVE_MAX_NAMES` / `LIVE_JUST_MIN` / `LIVE_JUST_MAX` / `LIVE_ROWS` / `LIVE_LAG_MIN` / `LIVE_LEVEL_TOL_ATR` | `150` / `30` / `10` / `8` / `15` / `0.01` | PICKS-LIVE (2026-12-29), Watchlist → Picks live: stocks followed at once; minutes and most names in the strip on top; rows before "Show all"; minutes behind the newest price before a row shows its own time; how far past a level (ATR) counts as crossed. |
| `GAP_TESTED` | `atr` 2, `max` 4 (nothing further out was tested); near / far of the 50-day: R 2018–26 (`r`), without 2020 (`x20`), 2008–17 (`r0`), trades, win %, average winner | The gap trade, Top 30 by RS on companies as they were (`knowledge/live-labels-2026-12.md`); change only with the study, and `atr` with `edge_board.GAP_NEAR_ATR`. Read by Picks live (`liveGapHtml`, the open row's line) and the `gp` group of Live edges |
| `GAP_CHECKS_TESTED` / `GAP_CHECKS_URL` / `QQQ_ZONE_TITLE` | `zone` 4–15%, `near` 2, `etf` 7, `max` 4; `steps[0–3]`: R 2018–26, without 2020, 2008–17, 2002–07; zone / depth / climbing-out rows | GAP-CHECKS (2026-12-30, `knowledge/gap-filters-2026-12.md`): the gap trade by how many of three evening-before checks were met. `data/themes/gap_checks.json` (`scripts/gap_checks.py`) → `liveGapChecksHtml` (Picks live strip), `gapCheckRows` (open row), Billboard sign `qqq_zone`. Change only with the study; `tests/test_gap_checks.py` compares every number |
| `EDGE_DATED` | study numbers | TURN-EDGES (2026-12-30, `knowledge/turn-edges-2026-12.md`): nine Live edges on companies as they were, `all` / `on` (Nasdaq 4–15% below its high) / `off` per period. `ebZone(q, date)` (null unless `gap_checks.json` is from the board's evening), `ebMarketText` (line on top of Live edges and Tested entries), `ebDatedText` (per list and chart row), `ebCalm` (calm names first on `st_u` / `st_b`). Rested legs aren't in it (quiet and heavy differ too much to pool): their row shows both. `gs` (take-offs vs equal RS), `wide` (RS ranks 51–100, the zone pop-up) come from EDGES-DATED-REST (`tests/test_rest_takeoff.py`). `ebEdges()` runs in the order of R in the zone since 2018, then `rl` and `gp`. Each list's numbers on today's companies show only when it's open. Sits next to `GAP_CHECKS_TESTED` because the tests lift that block. `tests/test_turn_edges.py` compares it with `knowledge/turn_edges/results.json`: never edit by hand. |
| `SCREEN_TESTED.gapcalm` / `gapbig` | group `g` | GAP-SURFACES (2026-12-30, owner: "any other surfaces to put this other than Today"): the names on Today's gap card as Leaders switches, Picks and Watchlist filters and saved scans. `gapAttach(data, gc)` puts them on the radar file as `gap` (absent when the two files are from different evenings = "no list tonight"). Also `gapTriggerText` (Leaders rows), `gapCalmChipHtml` (closed Picks rows, watch cards), ⇈ mark, and `.gap-bell` on Today's card (`gapAlertToggle`: one saved scan "Gap trade, calm" with its evening alert). `scan_alerts.js` lifts the same code. |
| `SIGNALS_NIGHT_URL` / `sigIsNew` / `mySignalsBellHtml` | — | SIGNAL-NEAR-ALERT (2026-12-31): `signals_night.json` marks a stock "New" (`SIG_NEW`) in Your names tonight and on an edge's page, new ones first, only when the file is from the radar's evening. The bell line under Your names shares the device's one push subscription (`_watchPushOn`, `__watchAlertsOn`). Push text: `worker-positions/src/signalPush.js`. |
| `GAP_TODAY_MIN` | 2 | GAP-TODAY (2026-12-30, the first surface check): fewest checks met to be on Today's gap trade card (`#today-gap`, first card after yours; pure `gapTonight(gc, rd)` / `gapTodayHtml`, `renderTodayGap`). Since GAP-WIDTH: calm stocks open and first, bigger movers behind a tap, then by checks, then closest to the trigger; one line on top while the Nasdaq turn is on (`gapTrendText`). Prices from the radar's `stack`, checks from `gap_checks.json`; both must be from the same evening. After 9:30 ET it says the open has passed, after the close it goes (`gapPhase`). Files from two evenings: one amber line, no names. Hidden outside the Nasdaq zone, where 3 of 3 can't happen; the Billboard's fold says what it needs. `gapStockHtml(ticker)` puts one stock's checks on top of `stackCardHtml` (Lookup, open Picks row). Test: `tests/test_pwa_gap_today.py`. |
| `GAP_TREND_TESTED` / `QQQ_TURN_TITLE` | `calm.atr` 4 (ATR % of price); `turn`, `states`: R 2018–26, 2008–17, 2002–07 | GAP-TREND / GAP-WIDTH (2026-12-30, `knowledge/gap-trend-width-2026-12.md`): calm stocks against bigger movers with 2 or 3 checks in the zone (`gapCalm`, `gapWidthText`: Today, Picks live strip, Lookup, chart cards), and the Billboard sign `qqq_turn` with six Nasdaq states. Reads `trend` and per-name `a` from `gap_checks.json`; a file without them shows the old grouping by checks. `tests/test_gap_trend_width.py` compares every number with the study |
| `OR_TIGHT_ATR` / `OR_BREAK_TOL_ATR` | `0.6` / `0.02` | Morning/Watch card opening-range rows (OR-FLAG, issue #453, owner yes 2026-12-05; `morningOrInfo()`/`morningOrRows()`). Width = (`or_high` − `or_low`) / `atr` from the session store's raw Yahoo 09:30 candle. `<= OR_TIGHT_ATR` → green "tight" (the only coloured part). Status line: distance from OR high in ATR, or "Broke OR high" / "Lost OR low" when the day's Finviz high/low clears the candle by more than `OR_BREAK_TOL_ATR` × ATR (0 tolerance gave ~10% false breaks from feed rounding; 0.02 gives ~1.5%). Blank `or_high`/`or_low` → no rows. |
| `RUN_RANK_SHOW_TOP_PCT` (+ `runRankPct()` / `runRankTopN()`) | 20 | Picks row "1mo run top N%" chip (ATRP-RUN20-UI, #458, owner yes 2026-12-11): percentile of `Perf Month` (~21 sessions, stand-in for the study's 20-session return) among every row of `picks_latest.csv`, deduped by ticker; N = ceil((1 − pct) × 100), min 1. Neutral slate chip, shown only when N ≤ `RUN_RANK_SHOW_TOP_PCT` (owner 2026-12-11; 100 = every row), no scoring effect, no CSV column. Tap → Guide entry `run_rank` (preliminary study findings; copy mirrors `knowledge/moaty-metrics.md`). GUIDE `detail` may be a string or an array of paragraphs. Tests: `tests/test_pwa_run_rank.py` (Node), `tests/test_pwa_burst.py` (Playwright). |
| `PICK_LEVELS_SHOWN` | `10` | PICKS-PLUS (2026-12-16). **FOCUS-DEDUP:** pure `focusDedupe(scored)` merges Focus rows of one ticker (group in 2+ buckets) into one list row, first = highest score, `cats` = all buckets (subtitle "Group · Rotation · Emerging"); scoring stays per (ticker, bucket) row, so `display_methodology.json`/`replay_picks.py` are unchanged (the planning doc's "Focus keeps multi-category entries" now only describes scoring). **PICK-LEVELS:** pure `pickLevels(r)` (trigger = High, stop = Low, risk ATR/%, to-trigger ATR, earnings days) → `pickLevelsHtml()` `<details>` sheet in Focus (top `PICK_LEVELS_SHOWN`, Show all; session-only `state.pickLevelsOpen/All`), `pickLevelsText()` for Copy levels. **MORNING-TRIG-GAP:** `morningTriggerGap(r)` → "Vs trigger" row on Triggered / Setting up / Failed breakout cards. **MARKET-STRIP:** `marketStripModel(series, idx, part, tt)` (tape + streak, SPY/QQQ day % and vs 20/50MA, all-industries % above 21EMA, trend-template count, ▲▼ vs `TAPE_PART_CHANGE_SESSIONS`) → `marketStripHtml()`; `marketStripFor(tab)` on Picks (benchmark EOD) and Morning (live via worker `/bars`, `marketIdxFromBars`). Lazy loads patch only `#market-strip-<tab>` (`refreshMarketStrip`), never a full list re-render. Guide `pick_levels`. Tests: `tests/test_pwa_picks_plus.py`. |
| `EXT_CHUNK` / `EXT_REFRESH_MS` / `EXT_CHIP_MIN_PCT` | `12` / 3 min / `1.0` | EXT-HOURS (2026-12-16): premarket / after-hours reads from the worker's `GET /ext` (Yahoo 5-min bars with pre/post). Pure `etClock()`, `extWindow(now)` ('pre' weekdays 04:00–09:30 ET, 'post' after 16:00 / overnight / weekends, null in regular hours — nothing is fetched then), `extRead(q)` (pre part in premarket, post part after hours), `extVsTrigger()`, `extRows(items, reads, rowsBy, sort)`. `loadExt()` fetches sorted chunks of `EXT_CHUNK` (= worker `EXT_MAX_SYMBOLS`) into `_ext`, refetching after `EXT_REFRESH_MS`; `ensureExt(tickers, rerender)` always adds `TAPE_INDEX_TICKERS`. Shown as: Picks row chip `.ext-chip` (|move| ≥ `EXT_CHIP_MIN_PCT`), levels sheet Ext column (↑trig when a premarket last ≥ trigger), market strip line `.ext-strip` (SPY/QQQ), Morning third read pill "Ext hours" (`state.morningView === 'ext'`, `extViewHtml()`: Focus + active watchlist + open positions, sort `state.extSort`; never picked automatically: in premarket the pill shows a green dot, EXT-PILL-DOT 2026-12-17, because an automatic premarket default made Morning tests depend on the clock). Picks re-renders via `safeRerenderPicks()` (skips while an input is focused or a "+ Watch" panel is open). **EXT-LIVE / EXT-LOOKUP / EXT-POS (2026-12-17):** `extWindow(now, live)` returns 'live' in regular hours only for callers passing `live` (Lookup "This stock", Positions cards); `extRead(q, want, today)` takes the part from the client window (EXT-BOUNDARY: a read cached at 09:29 or 15:59 shows its live / AH part at once; pre and live need `q.date` = today ET), `reg` = label "Live"; Picks chips never show live. `extLineHtml(sym, pos)` = one `.ext-line[data-sym]` line (price, %, time; a position adds R vs entry/initial stop and ATR over the current stop from `last_raw.ATR`), filled by `extPatchLines()` in place (no card re-render). **EXT-TICK:** `ensureExt(..., {view})` keeps the latest call per tab in `_extViews`; `extTick()` re-runs the current tab's every `EXT_TICK_MS` (60 s) while visible and on `visibilitychange`. Guide `ext_hours`. Tests: `tests/test_pwa_ext_hours.py`, `worker/test/ext.test.js`. |
| `EXT_SHUT_REFRESH_MS` | 30 min | Refetch age while nothing trades (`extMaxAge`): 20:10 to 04:00 ET, weekends, holidays. |
| `watchAlertsHtml` / `watchPushCheck` | no constants | LIVE-CROSS-PUSH: the 🔔 line on My list. Which stocks alert is decided in `worker-positions/src/levels.js` (`LEVEL_TIER` focus, or a level set): keep the count here in step. |
| `RMVP_URL` | `picks/rmvp_latest.json` | RMVP-PICKS (2026-12-16): `loadRmvp()` (with `loadPicks`, best-effort like ATRP) → `state.rmvpData`; `rmvpFor(ticker)` → `{date, levels}` (`[]` = no live level). Pure `rmvpNearest(levels, price?, atr?)` = nearest live level at/above the price, else nearest below (stored EOD distances, or recomputed vs a live price) and `rmvpAwayText()` ("+0.4 ATR", + = level above). Picks row chip `.pick-rmvp-chip` (`rmvpChipHtml`), Picks expanded card + Morning cards `rmvpRowsHtml()` (`.rmvp-rows`; Morning vs `r.price`/`r.atr`, so `volSetupSectionHtml` skips it with `staleTrailing`), Focus levels column `.pick-levels-rmvp` + Copy levels line. Display only, never a Focus input. Guide `rmvp` (tabs + morning). Tests: `tests/test_rmvp_picks.py`. **RMVP-FILTER (owner yes 2026-12-16):** pick filter `rmvpMaxAtr` + `rmvpSide` (`PICK_FILTER_RMVP_SIDE` any/under/over, default any, not counted as active): pure `rmvpFilterDist(levels, price, atr, side)` = smallest |ATR distance| on that side, vs the row's `Price`/`ATR` (Morning live), else the stored `atr`; `rmvpEma21` checkbox → `rmvpFilterLevels()` keeps only `ema21` levels; `rmvpNearest(..., side)` ('under'/'over'/'abs') + `rmvpChipSide()` make the row chip show the level the filter reads; bar row `.pf-rmvp`, count `_rmvp` (rows with a live pivot). Tests: `tests/test_pwa_pick_filters.py`, `tests/test_rmvp_picks.py`. |
| `SINCE_LAST_KEY` / `SINCE_TOP_N` / `SINCE_CLIMBERS_N` / `SINCE_NAMES_SHOWN` | `fvt_since_last_v1` / `10` / `3` / `4` | Today "Since you last looked" (SINCE-LAST, 2026-12-16): `#today-since-last` above the tape, `renderSinceLast()` (called from `renderToday()` and again when participation / radar waves land). Pure `sinceLastAdvance(stored, latest)` keeps `{seen, prev, hid}`: a newer industries-delta date moves `seen` → `prev`; the card shows while `seen` = newest date, `prev` set and not closed (✕ sets `hid`). Pure `sinceLastModel(prev, latest, ctx)`: from = last data date ≤ prev; SPY = compounded `perf_day` (null if a session is missing), tape `tapeLabel` then → now, top `SINCE_TOP_N` by `rank_month` In / Out, top `SINCE_CLIMBERS_N` rank gains, % above 21EMA (`computeParticipationTotals`) and trend-template count (`templateMarketSeries`) at or before each date. Names → `__lookupGroup`. First visit = no card. Tests: `tests/test_pwa_since_last.py`. |
| `NAV_TABS` / `NAV_GROUP_KEYS` | 12 tab ids / 3 kinds | NAV-HISTORY (2026-12-16): `switchTab()` pushes `#<tab>`, `doLookup()` (ticker path) `#lookup/<TICKER>`, `doGroupLookup()` `#lookup/<kind>/<name>` via `navPush()`; pure `navStep()` replaces the bare `#lookup` entry with the result. `popstate`: `navCloseTopOverlay()` (chart flipper → its grid first, Quick search, group sheet, Guide hub) then re-pushes `_navCurrent`, else `navRoute(location.hash)` with `_navRouting` set so the replay pushes nothing. Pure `navParse()` returns null for hashes the app didn't write (left alone). Boot routes any hash (`#positions` from the SW notification included). Back from the very first entry still leaves the app. **NAV-HISTORY-VIEWS:** `NAV_VIEWS` (tab → state key + view ids) adds `#themes/<view>`, `#picks/<all|focus>`, `#morning/<picks|watchlist>`; `navTabHash(tab)` is what `switchTab` pushes, `navViewChanged(tab)` pushes on a sub-view toggle, `navRoute` sets the view before `switchTab`. Tests: `tests/test_pwa_nav_history.py`. |
| `TOP_RS_CHECK_RS` / `TOP_RS_CHECK_DVOL_M` / `TOP_RS_CHECK_ADR` / `TOP_RS_CHECK_STOP_PCT` / `TOP_RS_CHECK_EXT21_ATR` / `TOP_RS_CHECK_CLUSTER_MAX` / `TOP_RS_CHECK_STALE_DAYS` | `98` / `175` / `3` / `1` / `0.45` / `2` / `17` | TOP-RS-SCORE (owner yes 2026-12-17): the six-point Top RS checklist (`knowledge/rs-lab-round3-2026-12.md` § 5). Pure `topRsChecks(row, trend, sameIndustryCount)` → `{checks:[{key,label,pass,value,detail}], passed, available}`: RS ≥ 98 · 20-day $ volume ≥ $175M/day (falls back to Price × Avg Volume) · ADR ≥ 3% · stop ≥ 1% of price (only when the last bar was a U&R; else `pass: null`, count drops to /5) · ≥ 0.45 ATR above the 21EMA or a first 21EMA pullback · not crowded (≤ 2 Top RS rows in the industry today, counted client-side by `topRsIndustryCount`) and not stale (on the list < 17 of the last 20 dates, `top_rs_days20`). Inputs from `trend_latest.json` (`adr20_pct`, `stop_pct`, `uar_any`, `ext21_atr`, `first21`, `top_rs_days20`; see scripts/CLAUDE.md). `topRsChipHtml(r)` = "✓ 5/6 checks" pill with one dot per check (filled met, hollow not met, dashed n/a; neutral colours), tooltip lists every check; `topRsChecklistBlockHtml(r)` = the expanded card's Checklist (✓/✗/– + value) with "What is this? → Lab" (`openLab('checklist')`). `TOP_RS_CHECKS_HISTORY` + `topRsChecksTestedText()` (CHECKS-RESULT, 2026-12-24): the tested line in the chip tooltip and under the Checklist, from `data/research/lab_trades.json` Top 30 U&R buys 2018–26 (5–6 met +1.44R n 3,108 vs ≤4 −0.06R n 6,033; 15% won, +16.5R avg win, −1.2R avg loss; 2022+ +0.97R vs +0.21R; ahead 7 of 9 years, 5–6 negative in 4); entry U&R close, stop that day's low, exit close under the 50-day; cutoffs picked in-sample; recompute: `check_buried_findings.load()`, rows `rk1 <= 30` with `r` set, `pts >= 5` vs `<= 4` (mean, win share, mean win/loss, mean without the 3 largest, by year, `date >= 2022`); every row is a U&R so the result is for a count out of 6 only. Facts only. Guide `top_rs_checks`. Tests: `tests/test_pwa_checklist_reminders_lab.py`, `tests/test_pwa_top_rs_checklist_lab.py`. |
| `TOP_RS_TB_RS` / `TOP_RS_TB_STOP_PCT` / `TOP_RS_TB_TTS_MAX` / `TOP_RS_TB_MKT_PTS` / `TOP_RS_TB_MKT_SESSIONS` | `99` / `3.4` / `47` / `0.5` / `10` | PWA Picks (TOP-RS-TIEBREAKS, round 4, `knowledge/rs-lab-round4-2026-12.md` § 4): the four tiebreak facts on Top RS rows ("+n/4" on the checklist pill, a Tiebreaks block when expanded): RS rating at least N; stop at least N % of price (U&R day only); trend template passing fewer than N sessions in a row (radar `tts`, written to `trend_latest.json` by `merge_rs_dvol`); market-wide template share up more than N points over M sessions (`radar_waves.json` `market`). Edit in `docs/index.html`; facts only. |
| `MARKET_SEGMENT_LABEL` / `MARKET_AMBER_SEGMENTS` | see code / `{ftd_only, neither}` | MARKET-REMINDERS (2026-12-17): pure `marketReminderHtml(ms, where)` (`where` = picks / morning / ticket / today) renders one line from `market_state.json`: SPY/QQQ vs the 50SMA (`above_sma50`), the tape segment (`groups.segment`: both / ftd_only / up_only / my_up_only / neither) and each index's Webster state (`websterShort`; Today adds `websterDetail` with the line in the sand and rally low), plus "Why this matters → Lab" (`openLab('market')`). Amber left border only for `ftd_only`, `neither`, or `webster_trouble_both`: a colour for the market's state, not a verdict. Mounted by `renderMarketReminder(elId, where)` at `#picks-market`, `#morning-market`, under the Today market-state card, and in the "I took it" confirm sheets (`ws5ConfirmHtml`, `manualConfirmHtml`). An older `market_state.json` without the new keys renders nothing. Guide `market_reminder`. |
| `LAB_TABS` / `LAB_NEWEST` | Tonight, Entries & exits, Leaders, Market & groups, Model book, Reading / `4` | LAB-TABS (2026-12-29): `#lab/<id>` (`NAV_VIEWS.lab`, `state.labTab`). Every section of `lab.json` needs a `topic` (`entries` / `leaders` / `market` / `book`, checked by `validate_data.check_lab_shape`); newest first inside a sub-tab, the newest `LAB_NEWEST` also linked from Tonight. `openLab(id)` switches to the finding's sub-tab. The model book downloads only when its sub-tab is open. |
| `READ_URL` / `KNOWLEDGE_URL` / `READ_TOPICS` / `READ_SEEN_KEY` | `${BASE}/research/reading.json` / the repo's `knowledge/` / All, How we test, Entries, Leaders, Market / `fvt_read_v1` | LAB-READING (owner ask 2026-12-30: "a separate sub tab or section for docs and stuff or dossiers and write ups"): Lab → Reading lists `reading.json` (built by `scripts/build_reading.py`): dossiers as cards, studies as rows. One opens at `#lab/reading/<id>` (`state.labDoc`, own Back step), its markdown fetched on tap and drawn by pure `readMd(md, items)` / `readInline` (escaped first; no raw HTML; ```` ```chart ```` blocks = a `labBarChartSvg` spec; a link to a listed file opens here, other repo files on GitHub). `openRead(id)` from anywhere: Lab findings ("Read the full study", lab.json `study`) and Billboard pop-ups (`sign.study`) use it. Tests: `tests/test_reading.py`, `tests/test_pwa_reading.py`. |
| `LAB_URL` / `LAB_CAPTION` | `${BASE}/research/lab.json` / "Backtests on 10 years of daily bars. Research only: past results, not advice." | LAB-TAB (owner ask 2026-12-17): last tab before Legacy (`data-tab="lab"`, after Positions). `loadLab()` (lazy, `fetchSide`, `state.labData` null = not loaded, false = failed), pure `labHtml(data)` / `labSectionHtml(sec, open)`, `renderLab()`, `window.__labRetry`. Schema 1: `{schema, updated, title, intro[], sections:[{id, title, paras[], table:{cols[], rows[][]}, notes[]}]}`, every key optional except `sections[].title`; all text escaped; **LAB-V2 (2026-12-17) schema 2**, same file, schema 1 still renders: per section `callout` (big bold headline), `kpis` [{label, value, sub}] (1–4 tiles), `chart` {type:'bar', title, labels[], values[], unit, optional `series2[]` + `labels2` = [legend of values, legend of series2]} → pure `labBarChartSvg` (horizontal bars by sign, zero line, value labels), `table.tone_cols` (column indices whose numbers are coloured by sign via pure `labToneHtml`; a leading `-`/`−`/`–` is read as negative, so don't tone a year range), `table.bold_rows`, `table.caption`, `examples` [{ticker, date, r, note}] (ticker → `__lookupSym`). Every text field takes `**bold**`, `==highlight==`, `__underline__` (pure `labInline`: escape first, then markup). Sections with an `id` render as `<details id="lab-<id>">`; `openLab(id)` switches to Lab, opens and scrolls to it (used by the Top RS checklist link → `checklist` and the market reminder link → `market`). `validate_data.check_lab_shape` type-checks the new keys. **LAB-BATCH (2026-12-18):** per section `added` (YYYY-MM-DD, shown as "· added Dec 18" in the summary via pure `labAddedLabel`) and `batch` (round name); pure `labSectionsHtml` prints a heading wherever `batch` changes, so each round of studies reads as its own group (owner: separate new studies from the ones already there). Give every new section both keys. Tests: `tests/test_pwa_checklist_reminders_lab.py` (Node), `tests/test_pwa_top_rs_checklist_lab.py` (Playwright). Original schema-1 notes: first section open, table scrolls sideways with a sticky first column; a cell longer than `LAB_WRAP_CHARS` (40) wraps at min 12rem instead. This is the place for study results that haven't passed the bar (working agreement rule 15, FACT-BAR); findings that pass may also show on trading screens (owner's explicit ask): clearly labelled research, no advice. Content is `data/research/lab.json` (checked by `validate_data.check_lab_shape`); fill it from `knowledge/`. Tests: `tests/test_pwa_lab_tab.py`. |
| `LAB_TRADES_URL` / `LAB_LIVE_URL` + `LAB_*` | see README | LAB-LIVE (owner ask 2026-12-23). A `lab.json` section with `trades: {name, where:[[column, op, value]…], one, said, note?, tune[]}` gets a block above its write-up (`#labt-<id>`, `labTradesHtml`, filled by `labPaint` when opened): **Meet it now** (`labNowRows` → pure `labNowHit`: list names from `lab_live.json` `now`; what only the entry day settles becomes "stop 3.4%+ away"), entered in the last `LAB_RECENT` sessions, the EV tiles (`labEv`, ended trades only), since `added`, the dot plot (`labDotsHtml`, year buttons), Winners/Losers/Random/Latest, cutoff boxes (`labTuneHtml`, each box = `labEv` with that one cutoff changed). Ops = `LAB_OPS` = `lab_trades.match()`; facts and their cutoffs = `LAB_F`. `one` = one open position per stock. **Top card** `#lab-now-card` (`labNowCardHtml`): market segment, list, live counts; on a weekday after 09:31 ET with an older file, `labDayBars` loads the list's bars and `labToday` finds undercut-and-back-above names. **A trade's chart** = `labShow` → `labTradeBars` (worker `/bars` with `from`/`to`; a reply without `from` is an older worker = error) → `labStory` (entry = close, stop = low, exit day from the table) → `__pcFull` with `opts.title`, `opts.note` (HTML under the chart, hidden in Replay), `opts.range` (a view of its own, never saved) and `bars.bench` (SPY of the same dates). **Practice** = `__labPractice` → Replay with `opts.lab.quiz` (no name, no year: `m.noYear`; facts above the chart on the day only), Pass/Finish = `__labReveal`, score `LAB_SCORE_KEY`. Without the files the Lab reads as before. Facts only: no advice, no sizing. Tests: `tests/test_pwa_lab_trades.py` (Node, counts equal Python's), `tests/test_pwa_lab_live.py` (browser). |
| `MODEL_BOOK_URL` / `MODEL_BOOK_ROWS` / `MODEL_BOOK_BEFORE_DAYS` / `MODEL_BOOK_AFTER_DAYS` / `MODEL_BOOK_WINDOW_DAYS` / `MODEL_BOOK_SORTS` | `${BASE}/research/model_book.json` / `30` / `120` / `90` / `790` / gain, RS, fewest days, latest peak | MODEL-BOOK-LAB (owner's vision 2026-12-24): a `lab.json` section with `book: true` (and an id; `validate_data.check_lab_shape`) gets `<div class="lab-book">` filled when opened (`__labBook`, lazy `loadModelBook`, `_mbook` null / false / file). File = `scripts/leader_greens/export_model_book.py` ← `knowledge/leader_greens/model_book.csv`: {schema, n, core, inds[], cols[], rows[][]} (`t` ticker, `ind` index into `inds`, `src` p/c, `s` start, `sp`, `pk` peak, `pp`, `g` gain %, `d` sessions, `b` 15%+ bases, `dd`, `dv` $M/day at the peak, `e` end, `on` ongoing, `h52` / `g52`, `rs` peak RS, `r90` / `g90`, `jump`, `tier`, `core`). Pure `modelBookRows(book, ui)` (core only, industry, year = under way start → peak, ticker prefix; sorts `MODEL_BOOK_SORTS`), `modelBookChoices`, `modelBookHtml`, `modelBookRowHtml`; a row → `__labBookShow` → `labWindow` (worker `/bars` from/to; pure `modelBookWindow`: `MODEL_BOOK_BEFORE_DAYS` before the start to `MODEL_BOOK_AFTER_DAYS` after the peak, cut to `MODEL_BOOK_WINDOW_DAYS` under the worker's 800) → `labOpenChart` with start / peak lines (`modelBookLevels`). Facts only. Tests: `tests/test_pwa_model_book.py` (Node + the export). |
| `RS_DVOL_TIP` / `RS_DVOL_TIP_20D` / `RS_DVOL_TIP_AVG` | RS part / 20-day $ volume part / Price × Avg Volume part | TOP-RS-CHIP-FACTS tooltip on the "RS 98 · $312M/day" chip (`rsDvolChipHtml`, `morningRsDvolHtml`): the $ part names the source actually used (`dvol20_m` from trend_latest.json, else the Picks row's Price × Avg Volume); "RS as of <rs_date>" is appended. $ volume of 0 or missing hides that half. |
| `NAV_SCROLL_KEY` / `NAV_SCROLL_WAIT_MS` | `fvt_nav_scroll` / 4000 | NAV-SCROLL (2026-12-22): scroll position per history entry (`_navScroll[navI]`, sessionStorage on `pagehide`). `history.scrollRestoration = 'manual'`: the browser's restore and `render()`'s used to scroll to two different places on Back. `navNoteScroll()` records, `navRestoreScroll(y)` restores after `navRoute` and, for up to `NAV_SCROLL_WAIT_MS`, again as a loading screen grows (a touch, wheel or key ends it). Tab taps still use `state.scrollPos[tab]`. Tests: `tests/test_pwa_nav_scroll.py`. |
| `JUMP_HOLD_MS` / `JUMP_GAP_PX` | `15000` / `8` | JUMP-TO (2026-12-24, owner report: a Lab link landed mid-section). `jumpTo(find, { under })` is the one way to land on a spot in a page: under `#top-bar` (plus `under()` px of a second sticky row), asked again as the page grows until a touch, wheel, key, new screen or `JUMP_HOLD_MS`. Page-level `scrollIntoView({block:'start'})` hides the target behind the header and drifts as data loads above it (`tests/test_pwa_jumps_flippers.py` fails on one). `switchTab(tab, true)` = a link, opens the tab at its top; the tab bar calls `switchTab(tab)` and returns to where you were. CSS `--top-bar-h` = the sticky header's height, for rows that stick under it (Morning's `#morning-jump`). |
| `PICK_CAT_ORDER` / `PICK_OLD_ORDER` / `PICK_LIST_ABOUT` | 9 lists / 6 old buckets / heading, rule and tested R per list | PICKS-FROM-LISTS (owner yes 2026-12-29): Picks → All shows one flat section per list (`pickSectionsHtml`), a stock on every list it is on, whatever its size (`passesPicksAllFilter`: volatility floor only); Focus still needs the base filter (`isFocusRow`). `FOCUS_ROTATION_TOP_N` 14 = the groups the old rotation bucket tagged. Old buckets: `renderOldPicks` (Legacy → Old picks, `PICKS_LEGACY_URL`), no filters or Focus. The R in `PICK_LIST_ABOUT` comes from `knowledge/picks-buckets-2026-12.md`; update both. |
| `LEGACY_TABS` | movers, momentum, strength, vsmarket, oldpicks | LEGACY-TAB (owner 2026-12-22): these share one `#legacy-tab` button, last in the tab bar; `#legacy-bar` (in `main`) holds their `.tab-btn.legacy-btn` buttons. Tab ids, sections and `#movers`-style links are unchanged; the button opens `state.legacyTab` (last used, session only). A browser test must click `#legacy-tab` before one of them. The header and tab bar stick together as `#top-bar` (LANDSCAPE-NAV): never give the tab bar its own sticky offset. |
| `NAV_BTN_PREF_KEY` / `NAV_LONG_PRESS_MS` | `fvt_nav_buttons` / 450 | NAV-BUTTONS (2026-12-16): `#nav-pill` ‹ › for the installed app. history has no can-go-forward read, so `navPush`/popstate keep `_navLog` (hash per index, sessionStorage `fvt_nav_log`) and stamp `history.state.navI`; pure `navLogSet`/`navCan`/`navLabel`. Shown only when standalone (pref `'1'`/`'0'` overrides) and `navCan` has a side; body gets bottom padding while shown. Hold/right-click Back → `navOpenMenu()` list, row = `history.go(k - i)`. Tests: `tests/test_pwa_nav_buttons.py`. |
| `BURST_UP_STREAK` / `BURST_PENALTY_START` / `BURST_PENALTY_END` / `BURST_PENALTY_MAX` | `3` / `2.0` / `4.0` / `0.5` | Focus scoring, 5th multiplicative haircut (owner rule R2, 2026-12-02; `burstInfo()`/`burstPenaltyFrac()`): last 3 closes each higher AND `burst_atr = (close[t] − close[t−3]) / ATR` → cut ramps 0% at 2 ATR to 50% at 4 ATR. Plain 3-up with a small net move is never cut. Reads the `close_spark` column (raw Yahoo closes); blank → no cut. Amber "3-up +X ATR" row chip when it fires; Focus debug breakdown shows Ovhd + Burst lines. Tracked by `display_methodology.json` v8 + mirrored in `replay_picks.burst_penalty_frac()`. |
| `LAUNCH_NEAR_HIGH_PCT` | `8` | Launch-ready chip (Picks tab, Phase 1, `computeLaunchReady()`): `ohMag` (% below 52-week high) `<=` this = "near the high" (little overhead supply). Display-only, no scoring effect. |
| `POWER_OF_3_ATR_MULT` | `1.5` | "Pre-Power of 3" MA-bunching chip (B-5, issue #379) in the Volatility & setup section (`volSetupSectionHtml`): fires when price, the 20MA and the 50MA all fit inside one band this many ATRs wide. Owner-set band (a fact, doc §4.0 — not an invented cutoff); larger = looser. **Computed client-side from the raw Price/ATR/SMA20/SMA50 columns — deliberately NOT a stored CSV column** (a config-dependent pure single-row value belongs at render time — see `.claude/rules/data-pipeline.md` § Schema changes to ground-truth CSVs). Real-time on Morning/Watch because those four are in `_SETUP_FRESH_COLS`. Not tracked by `display_methodology.json` (a display fact, not part of the All/Focus scoring). |
| `VOLATILITY_FLOOR_PCT` | `1.0` | Hard exclusion gate (2026-09-02, owner call after the APGE false-"coiled" case, `passesVolatilityFloor()`): a row is hidden from Picks (`passesPicksBaseFilter`), Focus (`isFocusEligible`), and the Morning picks-confirmation read (`renderMorning`) when its `Volatility W` % OR ATR/Price % is below this floor — provably near-dead (buyout-frozen, halted, or a perpetual preferred) rather than a genuine tight coil. NaN passes through (unknown ≠ low). The user's own **watchlist** and a direct **Lookup** ticker search are exempt (explicit intent) — Lookup instead shows an amber "Low volatility" chip (`tickerContextHtml`). Validated 2026-09-02 against the live picks pool: both `Volatility W` and `ATR/Price` have a real gap between ~0.5% and ~1.2% (the next names up are legitimate low-vol mega-caps starting at 1.2%+), so `1.0` sits in that gap rather than being an eyeballed cutoff. **Computed client-side from the already-scraped `Volatility W`/`ATR`/`Price` columns — not a stored CSV column** (a row-visibility decision, not a schema change; see `.claude/rules/data-pipeline.md` § Schema changes to ground-truth CSVs). Tracked by `display_methodology.json` under `base_filter`/`focus_dq` (`v6` entry) — the Focus *scoring formula* itself is unchanged, only the candidate pool. |
| `LAUNCH_CALM_EXT_MAX` | `3` | Launch-ready chip: `atr_ext_50` `<=` this (and `> 0`) alongside near-high = `Coiled` (once tight); `>` this = `Near high, extended` (renamed from `Extended`). |
| `LAUNCH_OVERHEAD_PCT` | `20` | Launch-ready chip: `ohMag >` this = `Overhead` (deep below high, heavy overhead supply). |
| `LAUNCH_TIGHT_RANGE_ATR` / `LAUNCH_TIGHT_RANGE_BARS` / `LAUNCH_TIGHT_MIN_BARS` | `1.0` / `5` / `3` | Coiled tightness test (2026-12-06): mean of the last 5 positive `range_atr_spark` values must be `<` 1.0 (needs >= 3 valid bars). Names with less history fall back to `LAUNCH_TIGHT_VOL_RATIO`. Display-only. Picked from the 2026-12-04 pool, no outcome study. |
| `LAUNCH_TIGHT_VOL_RATIO` | `0.9` | Coiled tightness fallback: Finviz `Volatility W / Volatility M` `<` this when there is no range history. Plain W<M is true for ~90% of the pool, so a ratio is needed (pool median 0.77). Display-only. |
| `CHIP_AT_20MA_ATR` / `CHIP_NEAR_50MA_ATR` | `0.5` / `1.0` | Position chips (`computePositionChips()`): "At 20MA" = within this many ATR of the 20MA and above the 50MA; "Near 50MA" = within this many ATR of the 50MA and above the 200MA. "At high" has no constant (52W High distance >= 0). Neutral colour, display-only. |
| `SCREEN_EXT_MAS` / `SCREEN_EXT_UNITS` / `SCREEN_EXT_UNIT_DEFAULT` / `SCREEN_LEVELS_MIN_SCHEMA` / `PICK_EXT_KEYS` / `LEADERS_EXT_KEYS` / `SCREEN_RANGES` / `PICK_RANGE_KEYS` / `LEADERS_RANGE_KEYS` / `SCREEN_LISTS` / `SCREEN_FLAGS` / `SCREEN_EMA_SPANS` / `PICK_RADAR_MAS` / `LEADER_SCANS_KEY` / `PICK_PRESETS_KEY` / `SCREEN_SCANS_MAX` / `SCREEN_SCAN_NAME_MAX` | see README | Free-form screens (SCREEN-EXT, 2026-12-17): MA distance, radar ranges, lists, presets and saved scans on Picks/Morning and Leaders. No numeric threshold: the owner types the values. See § Pick filters (Added 2026-12-17). |
| `SIGNALS` / `SIG_NEAR` / `SIG_SHOWN` / `SIG_MINE_SHOWN` / `LH_WON_R` | registry / RS 5, 1 ATR, 5%, 2 places, corr 0.1, rank 0.05, best boxes 2 ATR (`ext`) / `8` / `6` / study numbers | EVERY-SIGNAL (2026-12-31, working agreement rule 23): the one list of everything the app can say about a stock. `sigCtx(t)` gathers its data, `sigRead(id, x)` → on / near / off with steps, trigger, result; `sigNames(id)` = tonight's names. Read by `stockSignalsHtml` (Lookup card, `__stockSignals` sheet behind ◎ Everything on every chart), `signalPageHtml` (`__openSignal`), `__openSignals` (index), quick search and the Lookup box (`sigSearch`), and `renderTodayMine` (signed in only; nothing leaves the device). `SIG_NEAR` is a display cut-off; `SIG_TURNED` (CLOSE-NAMES) = of 100 stocks that close, how many turned on within 5 sessions (10 for the 30-week), by distance: `read()` returns `by: [kind, distance]`, `sigOdds` words it, close lists sort by it (`sigLikely`). Kinds the study didn't run return no `by` and show no number. `tests/test_close_names.py` compares it with `knowledge/close_names/results.json`. New edge, switch or nightly list = a row here; `tests/test_signals.py` guards it on the repo's real data. |
| `SCREEN_TESTED` / `SCREEN_TESTED_ROWS` | 5 rows | Themes → Leaders switches for the night's tested lists (`tested[]` in a screen, AND, through `screenTestedPass`). Row `b` (`SCREEN_TESTED_EITHER`, CC-TWO-STEP) = the two steps of a bullish 50-day change, "1 · Broke above" and "2 · Now support": both on = either; `CC_STEP2` = step 2's study numbers. Each `pick(block)` must use the same rule as that list's own card. Needs `radarName`'s `on`; `scan_alerts.js` runs the same code, so anything a `pick` calls must be lifted there too (EVERY-SIGNAL added `flags3`, `box` and, from the growth list attached by `growthAttach`, `growlead` / `growquiet` / `newshares`; `STACK_EDGE_BOXES` and `LH_FLAGS_MIN` mirror `edge_board.MAP_BOXES` / `LHG_MIN`). `tested` is stored only when used, so older scans keep their key. |
| `listMarks(ticker, skip)` / `listMarksHtml` | no numbers of its own | LIST-MARKS: the one place that names the tested lists a stock is on for Morning, Watchlist and Positions; `skip` = lists that screen shows its own way. A new nightly list gets a line here and a row in `knowledge/surface-map.md`. |
| `PICK_FILTERS_KEY` / `PICK_FILTER_CHIPS` / `PICK_FILTER_BUCKETS` | `'fvt_pick_filters_v1'` / 6 labels / 9 lists + 6 old buckets | Pick filters (PICK-FILTERS, 2026-12-09): localStorage key for the user's saved filters, and the chip vocabulary (position chips + launch-ready labels). No numeric threshold: the owner types their own $ volume / ADR % values. See § Pick filters. |
| `ATR_EXT_PENALTY_START` | `2.5` | Focus-score extension penalty ramp start; 0 penalty below this, ramps to `PENALTY_MAX` at `ATR_EXT_ACTIONABLE`. |
| `PENALTY_MAX` | `0.5` | Max Focus extension-discount fraction (50% haircut at 4×). `score = base × (1 − penalty_fraction)`, always ∈ [0, 1]. |
| `FOCUS_W_GROUP` | `0.2` | Focus score weight for the group-strength component. Since EMRG-15 (`display_methodology.json` v9) the component is the group's percentile among ALL industries today (`focusGroupPercentiles()`, needs industry deltas — `loadPicks` now loads them): sustained strength (rank_month+quarter+half), or for Rotation-tagged groups the better of that and its `regime_short_long` percentile. Falls back to raw `grp_sum_mid_rank` if industry deltas fail to load. Lowered from `0.4` on 2026-07-16 (`display_methodology.json` v3); freed weight moved to `FOCUS_W_QUIET`. |
| `FOCUS_W_TIGHT` | `0.4` | Focus score weight for nearest-MA stop tightness component. |
| `FOCUS_W_QUIET` | `0.4` | Focus score weight for quiet-bar component (`range_atr`). Raised from `0.2` on 2026-07-16 (`display_methodology.json` v3). |
| `FOCUS_MIN_POOL` | `5` | Min Focus candidates before falling back from min–max to rank-based normalization. |
| `BUTTON_V` | `'311'` | Lookup deep-link button: Finviz screener view number (tight Stage-2 layout). Mirror of `data/picks/screener_config.json` `button.v`. Anti-drift guard in `tests/test_picks_button_config.py`. |
| `BUTTON_BASE_FILTERS` | `['cap_midover','ta_sma20_sa50','ta_sma50_pa']` | Lookup deep-link button: base Finviz filters prepended before `ind_<slug>` / `sec_<slug>` token. Mirror of `screener_config.json` `button.base_filters`. |
| `BUTTON_SORT` | `'sma50'` | Lookup deep-link button: sort order (ascending distance from 50MA). Mirror of `screener_config.json` `button.sort`. |
| `BUTTON_FT` | `'4'` | Lookup deep-link button: `ft` (filter type) parameter. Mirror of `screener_config.json` `button.ft`. |
| `EARNINGS_IMMINENT_DAYS` | `3` | Picks tab expanded card: earnings-date badge turns red when the next known earnings date is within this many days. |
| `EARNINGS_CAUTION_DAYS` | `10` | Picks tab expanded card: earnings-date badge turns amber when within this many days (and beyond `EARNINGS_IMMINENT_DAYS`). Only upcoming dates are colored — a past/stale date (Finviz hasn't refreshed) shows neutrally. |
| `FOCUS_MIN_DOLLAR_VOL` | `30_000_000` | Focus scoring (Phase 3d): hard gate — a stock must have avg $ volume (Price × Avg Volume) at or above this to be a Focus candidate at all. |
| `LIQUIDITY_PENALTY_START` | `60_000_000` | Focus scoring: above this avg $ volume, zero liquidity penalty; ramps to `LIQUIDITY_PENALTY_MAX` right above the `FOCUS_MIN_DOLLAR_VOL` floor. |
| `LIQUIDITY_PENALTY_MAX` | `0.3` | Focus scoring: max multiplicative score haircut for a Focus candidate near the liquidity floor. |
| `EARNINGS_PENALTY_MAX` | `0.7` | Focus scoring: max multiplicative score haircut for earnings within `EARNINGS_IMMINENT_DAYS`; ramps in from 0 at `EARNINGS_CAUTION_DAYS`. |
| `POST_EARNINGS_PENALTY_FRAC` | `0.25` | Focus scoring: one-day carry-over penalty (this fraction of `EARNINGS_PENALTY_MAX`) for a stock that reported exactly 1 day ago; 2+ days past is fully decayed to 0. |
| `OVERHEAD_PENALTY_START` | `8` | Focus scoring (Phase 2): `ohMag` (% below 52-week high) at/below this gets 0 overhead-supply penalty. Aligns with `LAUNCH_NEAR_HIGH_PCT`'s near-high free zone. |
| `OVERHEAD_PENALTY_END` | `30` | Focus scoring: `ohMag` at/above this gets the full `OVERHEAD_PENALTY_MAX` haircut; ramp is linear between START and END. Calibrated to the live pool's ~p25 `ohMag` (~28.6%). |
| `OVERHEAD_PENALTY_MAX` | `0.20` | Focus scoring: max multiplicative score haircut for deep overhead supply (far below 52wk high). Kept below the extension (`0.5`) and earnings (`0.7`) penalty ceilings so overhead acts as a tiebreaker, not a veto. |
| `ARIEL_GROUP_TOP_N_FULL` | `40` | Ariel match (Phase 4): group must rank in the top N industries by `rank_month + rank_quarter` ascending sum to fully qualify. Computed from `state.data.industries.delta` (all ~144 industries), not limited to groups picks.csv has stock rows for. |
| `ARIEL_GROUP_TOP_N_SOFT` | `50` | Ariel match: soft-qualify extension for ranks 41–50 (near-miss on the group gate). |
| `ARIEL_DOLLAR_VOL_MIN` | `100_000_000` | Ariel match: hard floor on avg $ volume (Price × Avg Volume, same formula as `FOCUS_MIN_DOLLAR_VOL`); no soft band — a liquidity floor, not a strength signal. |
| `ARIEL_ATR_PCT_FLOOR_SOFT` / `ARIEL_ATR_PCT_CEIL_SOFT` | `3.0` / `9.0` | Ariel match: daily-move gate (ATR/Price %) is excluded entirely outside this range — too quiet below the floor, too volatile above the ceiling. |
| `BREADTH_URL` / `DEANFI_LIVE_URL` / `BREADTH_CHANGE_SESSIONS` / `BREADTH_RECENT_WASHOUT` / `BREADTH_CHART_SESSIONS` / `BREADTH_DEANFI_MIN_STOCKS` / `BREADTH_SERIES_COLOR` | `${BASE}/market/breadth.json` / DeanFi `advance-decline/daily_breadth.json` / `5` / `20` / `252` / `495` / `{ndx: sky, spx: violet}` | Today → Market breadth card (MARKET-BREADTH, 2026-12-21; `breadthCardHtml()`, `renderTodayBreadth()`, `#today-breadth`): per index (Nasdaq-100 first) % above the 50-day with its value 5 sessions earlier, 20/200-day, up/down; last washout (first and sky when ≤ 20 sessions old), last thrust, 80%+ streak; chart of % above the 20/50/200-day (pills, `state.breadthSeries`, session-only) over 252 sessions with dashed guides at the JSON's `constants.washout_level`/`overheat_level` (levels are never hard-coded here). Live S&P 500 line from DeanFi (`deanfiLiveText()`, fetched client-side) only for a session newer than the file's S&P 500 date and with ≥ 495 names counted. Amber notes: `breadthPricedNote()` (priced < members), `breadthStaleNote()` (file date < `state.latestSnapshotDate`). Facts only. Failed fetch = no card / no live line. Tests: `tests/test_pwa_market_breadth.py` (Node). |
| `BILLBOARD_TAGS` / `BILLBOARD_SIGNS` / `BILLBOARD_FAILED` / `BILLBOARD_BASE` / `QQQ_PB_TESTED` / `QQQ_PB_TITLE` / `QQQ_OB_TESTED` / `QQQ_OB_TITLE` | 8 tags / 4 signs / 4 tested signs that failed / the test's list line / study numbers and app names | Today Billboard + Picks banners (TWIN-DISPLAY, 2026-12-22; "Signs we watch" and the pullback sign BILLBOARD-WATCHLIST, 2026-12-23). A registry of signs and one generic renderer: see § Billboard signs below for the contract and how to add one. `QQQ_OB_TESTED` = the study's figures (§ 4c, `knowledge/market_breadth/twin_sweep.md`): update when it is rerun. `QQQ_PB_TESTED` = § 4d and `knowledge/market_breadth/billboard_signs.md` (checked against that file by a test). Tests: `tests/test_pwa_billboard.py` (Node). |
| `ARIEL_ATR_PCT_FULL_LOW` / `ARIEL_ATR_PCT_FULL_HIGH` | `4.0` / `7.0` | Ariel match: full-qualify band for the daily-move gate; the two outer bands (floor–low, high–ceiling) are soft-qualify. |
| `ARIEL_GROWTH_MIN_FULL` | `25` | Ariel match: EPS YoY TTM AND Sales YoY TTM must each be ≥ this % for the growth gate to fully qualify (AND, not OR). |
| `ARIEL_GROWTH_MIN_SOFT` | `15` | Ariel match: soft-qualify floor for EPS YoY TTM AND Sales YoY TTM — either metric below this fails the growth gate outright. |
| `WATCHLIST_TTL_SESSIONS` | `20` | Watch card "N mornings left" — display-only mirror of the worker's `WATCHLIST_TTL_SESSIONS` (worker-positions), which owns the real `sessions_remaining` counter. |
| `WATCHLIST_EXPIRING_AT` | `1` | Watch card footer: `sessions_remaining <= this` shows the amber "expiring" cue (e.g. "1 morning left" in amber). |
| `WATCHLIST_GAUGE_PAD` | `0.08` | Fraction of the price domain padded on each end of a watch card's levels gauge so end markers (prior high/low, your level) aren't clipped at the track edges. |
| `WATCH_TIERS` / `WATCH_TIER_TTL` / `WATCH_NOTE_MAX` / `WATCH_PREFS_KEY` / `WATCH_BARS_MAX` | Focus·Ready·Later / `{20,20,42}` / `140` / `fvt_watch_prefs_v1` / `40` | WATCH-TIERS (owner ask 2026-12-20): see § Watchlist lists below. TTL and note max mirror the worker (`tests/test_pwa_watch_tiers.py` checks). |
| `TOP_RS_ENGINE_PRESET` | `{TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none"}` | **Same as the standard rules since TWO-CLOSE-RULE (2026-12-23): no longer sent; the ticket offers Standard or the switch preset; kept to label older trades.** Before: ENGINE-20SMA-TAIL (owner 2026-12-17): sent as `meta.config` (+ `meta.list_category: "top_rs"`) by `ws5BuildPayload` for `top_rs` pick rows; "I took it" confirm step shows a checkbox (checked by default, `ws5ToggleTopRs`), Positions Details shows "Exit rules: Top RS". Mirrors `scripts/analyze_r_expectancy.py`. Tests: `tests/test_pwa_top_rs_preset.py`. **TOP-RS-EXIT-SWITCH (owner 2026-12-18):** the checkbox became a 3-way radio (`ws5SetTopRsRule`: Standard / "Top RS: 50SMA close" = the preset above / "Top RS: 20SMA close until +5R, then 50SMA" = `TOP_RS_SWITCH_PRESET` `{TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: false, BREAKEVEN_R: 999, TRIM_START_ATR: 999, SEVERE_BREAKDOWN_ATR: 999, EXIT_SWITCH_R: 5}`, mirrors the study: initial stop only, close-based exits; the study also capped holds at 120 sessions, the engine does not). Default for `top_rs` picks stays the 50SMA preset. `posExitRuleKind(cfg)` → `'switch'`/`'top_rs'`/null; Positions Details "Exit rules" shows the label (`POS_EXIT_RULE_LABEL`). Needs migration `0008_peak_r.sql` applied to prod D1 before the worker deploy (the sweep UPDATE writes `peak_r`). |
| `POS_UNDO_MS` | `10000` | POS-UNDO (2026-12-19): how long the "Logged TICKER · Undo" toast shows after a successful `POST /positions` (manual form confirm and ws5 "I took it" confirm). Display only; the worker's `VOID_WINDOW_MINUTES` (15) is the real limit. Undo → `window.posUndoLog(id)` → `POST /positions/<id>/void`, then re-fetches positions; the ws5 path also removes the `taken:<date>:<ticker>` marker. A 409's reason (`err.reason`, kept by `posApi`) is shown. Tests: `tests/test_pwa_pos_undo.py`. |
| `POS_VISIBLE_STATES` | `{'open','managing','closing'}` | Positions tab: worker `state` values that always render as a live card. Since WS5-5 the live fetch is `?state=open,managing,closing,closed&closed_within_sessions=POS_GRACE_SESSIONS` — `posIsLiveVisible(p)` (not a bare `POS_VISIBLE_STATES.has()`) is the real client-side gate, additionally keeping `closed` rows within the grace window. |
| `POS_STATE_BADGE` | see code | Positions tab: small uppercase badge on `managing` cards; `open` gets no badge. `closing` no longer has an entry — WS5-4a hoists `closing` rows out of the card list into the confirmation strip, so they never reach this lookup. |
| `POS_GRACE_SESSIONS` | `2` | Positions tab (WS5-5, #332): trading sessions a `closed` position keeps showing in the live positions list (read-only "closed" badge card) before it drops to the Closed section only. Compared against the server's `sessions_since_close`. |
| `POS_CLOSED_HISTORY_SESSIONS` | `60` | Positions tab (WS5-5): how many trading sessions back the lazy-loaded Closed section fetches (`?closed_within_sessions=60`) once expanded — ~3 trading months. |
| `POS_EXIT_REASON_LABEL` | see code | Positions tab (WS5-7 / WS5-4a): maps `advance()`'s exit-check reason enum (`stop_hit`, `gap_down_below_stop`, `close_below_50ma`, `close_below_20ma`, `severe_breakdown`, `two_close_below_20ma`) to the plain-English phrase shown in the confirmation strip's expanded reason pill and the Activity trail. |
| `POS_EXIT_REASON_SHORT` | see code | Positions tab (WS5-4a): terse companion to `POS_EXIT_REASON_LABEL` for the confirmation strip's collapsed one-line summary (e.g. `stop_hit` → "stop hit", `gap_down_below_stop` → "gap-down"). |
| `POS_PRECLOSE_SEVERITY_META` | see code | Positions tab (WS5-8): pre-close advisory band item severity (`act`/`close`/old `heads_up`) → pill label + Tailwind classes. Display strings/classes, not a numeric threshold — see § Pre-close read below. |
| `POS_ENGINE_DEFAULTS` | `{BREAKEVEN_R: 3, ADVISE_TRIM_PCT: 0.15, TWO_CLOSE_EXIT: 999, SEVERE_BREAKDOWN_ATR: 3, TRIM_START_ATR: 7, TRIM_PCT: 0.1, EXIT_SWITCH_R: null, PRE_WIDEN_TRAIL: "none", WIDEN_TRAIL_BASIS: false}` | ENGINE-RULES (2026-12-23, #670): mirror of the worker's `ENGINE_CONFIG` for "How this trade exits" (`posExitRuleLines`), the +3R trim chip (`posTrimSuggestion`) and the old-stop note (`posOldRuleStop`). Held equal by `tests/test_pwa_engine_rules.py`; change the worker first. |

## CSS: a page `<style>` rule loses to a Tailwind class

The Tailwind CDN adds its stylesheet **after** the page's `<style>`, so a one-class rule such as
`.pick-row { gap: ... }` loses to `gap-2` on the same element, silently. Outrank it (`.pick-row.flex`,
`button.tap`). Browser tests stub Tailwind out, so they can't see this: measure the computed style with
the real CDN (`scripts/dev/pwa_smoke.js` or a short script against a local `docs/` server). Found
2026-12-31: narrow-phone spacing that never applied.

## Layers: what covers what (LAYER-ORDER, 2026-12-31)

Whatever opened last is on top. Every screen that covers the app is in `LAYER_IDS` and calls `raiseLayer(el)` as it opens
(`LAYER_BASE` 50; each takes the highest open one + 1). Don't give a new layer a fixed `z-index`: add it to `LAYER_IDS`.
Back and Esc close the top one (`navCloseTopOverlay`); a chart's keys work only while it is on top;
`switchTab()` closes the chart layers, so a link in a sheet never lands on a hidden screen. Fixed levels
below the layers: header `z-[35]` (over in-page chart handles at 20–30), Back pill 40. Toasts 100. `showModal()` dialogs
(`#rs-own`) are the browser's own top layer. Sheets stop at 75dvh (group / Everything) and 80dvh (Guide). Pull-to-refresh
ignores every layer. Test: `tests/test_pwa_layers.py`.

## Billboard signs (TWIN-DISPLAY, 2026-12-22)

The Billboard (Today, `#today-billboard`) is level 4 of working agreement rule 15: market signs that passed
the bar, posted while they're on, each with tags that say what it reads, its facts and its tested results.
Nothing is posted most days (owner 2026-12-22: "fine if the billboard is empty or light"); under the posts, **Signs we
watch** lists every sign that is off with its result beside the whole list's, what would turn it on and when it was last
on, and a fold lists tested signs that failed (`BILLBOARD_FAILED`; owner yes 2026-12-23, mock
`planning/mocks/billboard-watchlist-2026-12-23.html`). Picks shows a banner for a
posted sign whose study put it there (`#picks-billboard`). Code: `docs/index.html` § Billboard.

**When a sign goes on (decided in the study, not by asking the owner):** the study's "Where each finding goes" table
says it passes the rule 15 floors and most of the checklist, says "billboard", and picks its tags from
`BILLBOARD_TAGS`. The board is for market-wide readings, the same for every stock that day (market, breadth,
tape, an index), and market-wide counts of names (`names_watch`: e.g. how many new 90% legs are resting, each
tapping through to its own card). A result for one setup or one stock belongs on its rows or cards, not here. The PR is owner tier anyway (`docs/index.html`), so he sees it at merge.

**How to add one (no renderer change):**
1. Data: the reading has to be in a file the app loads. Prefer an existing evening file (market_state.json:
   add a key in `scripts/market_state.py`, with a parity test against the study's own mask). A new file needs
   a loader: add its key to `billboardCtx()` and its load to `billboardEnsure()`.
2. Its tested numbers as one constant (like `QQQ_OB_TESTED`), copied from the study with the study path in a
   comment, never recomputed in the app.
3. One entry in `BILLBOARD_SIGNS` following the contract in the comment above it: `id`, `title` (the app's
   name, never a study's working name), `tags`, `lab` (a `data/research/lab.json` section), `study` (repo
   path), `read(ctx)`, `asOf` (the close it is from; the board header shows the newest), `on`, `facts` (2–3
   tiles), `tested` (rows: entry, R with it on, the whole list's R, a caveat note),
   `base` (the test's list and exit), `needs` (what would turn it on, with today's numbers), `results` (rule 15 level 2: plain words, by entry type, halves and years, payoff shape,
   what wasn't tested); optional `run`, `lastOn`, `popup` + `more` (its button label), `banner` (only if the study puts it
   on Picks). Signs that are off show in Signs we watch,
   posted ones above it. **A market sign that fails the floors gets a `BILLBOARD_FAILED` row** in the PR that lands its study.
4. A row in `SIGNS` in `tests/test_pwa_billboard.py` (an on and an off ctx). The contract tests then check
   its tags, Lab section, study file, as-of date, both states, and that nothing it renders says skip / avoid / hold off /
   size down or a working name.
5. Guide entry `billboard`: add the sign in a detail bullet if room allows (caps in § Writing What's New),
   and `knowledge/moaty-metrics.md`. A What's New bullet.

**Tags:** `BILLBOARD_TAGS` mirrors rule 15's list (a test fails if a label is missing there). A sign that fits none uses `other` and its own one-line
read. A new tag needs the rule 15 list edited in the same PR (the owner reads that list). `top_warning` only
for a sign tested as a top (issue #646). Tag counts are shown; what a count means (several overbought signs at
once) is stated only once the count is tested.

**Keeping it true:** when a study is rerun, update its constant. If a rerun fails the bar, remove the sign in
the same PR as the study update: registry entry, its constant and helpers, fixture row, Guide bullet and its
`knowledge/moaty-metrics.md` block (kept in sync), its data key if nothing else reads it, a What's New bullet
saying it was taken off, and its row in the study's "Where each finding goes" table. The board never says what to do: no skip, avoid, hold off or size down (owner 2026-12-21:
"At least not yet"); colours stay neutral (sky border, slate chips).

## Watchlist (Morning + Positions, WS5 §8b)

Personal per-ticker watch entries that ride the morning status-check pipeline for a limited
window, with an optional private "level of interest" overlay.

- **Two surfaces.** Morning tab: a "Your watchlist" section (`renderWatchlistSection()`), since
  morning-subtabs-watchlist rendered in its own subtab pane (`#morning-subtab-watchlist`) rather
  than stacked above the picks list — see § Morning tab below. Positions tab: an "＋ Add to
  watchlist" collapsible, a sibling to the §8a manual-entry expander (separate state, separate
  handlers — not merged with `manualEntry`).
- **Levels gauge defaults to hidden** (morning-subtabs-watchlist, owner request). `watchGaugeHtml()`'s
  "Show levels ▸ / Hide levels ▾" toggle (`__toggleWatchGauge`) is keyed by `state.watchGauge[ticker]`
  as a **SHOWN** flag — absent/false = hidden, the opposite polarity from the original "collapsed?"
  meaning the same map held before this change. The flip needed no per-ticker initialization: a
  ticker simply never added to the map now reads as hidden by construction.
- **Soft-remove, not delete (morning-subtabs-watchlist, migration 0007).** The watch card kebab's
  "Remove" (`window.watchRemove`) now sends `PATCH /watchlist/:id {remove:true}` — NOT the old
  `watchDeleteApi`/`DELETE` — so the row survives server-side as `status:'removed'` and drops into
  a collapsed **"Recently removed"** bin (`watchRemovedCardHtml`, mirrors the existing "Expired"
  bin) instead of vanishing. `worker-positions/src/watchlist.js::watchlistTickers()`'s
  `status = 'active'` filter (used by both `heldTickers()`'s scrape union and the public
  `GET /watchlist-tickers` feed) already excludes `removed` identically to `expired` — the ticker
  stops being scraped on the very next held-feed run with no separate filter needed. A removed
  card still renders a free TradingView chart (`watchChartAffordance` needs only the ticker
  symbol, independent of any backend feed) plus a **Restore** button
  (`window.watchRestore` → `PATCH {restore:true}`, same renew-with-fresh-TTL semantics as
  `watchRenew`). The hard `DELETE`/`watchDeleteApi` path still exists, reserved for graduation
  cleanup only (`watchGraduate`'s post-`POST /positions` cleanup) — a graduated ticker becoming a
  real position should vanish outright, not sit in a removed bin. Both terminal statuses purge
  after `WATCHLIST_PURGE_DAYS` (worker-side `tickWatchlist()`), symmetric.
- **Merge model, two sources joined client-side by ticker.** (1) The *public system read*:
  `morning_latest.csv` rows for this ticker — the same server-computed status pipeline
  (`pick_status.py`) that scores picks, so watch tickers get a real triggered/gapped/reclaim/etc.
  status without any private data leaving the CSV. (2) The *private feed*: owner-bearer
  `GET /watchlist` on the `finviz-positions` worker, which returns `level_type`/`level_value`,
  `sessions_remaining`, `status`, and reference values (`prior_high`, `prior_low`, `atr`, `sma20`,
  `sma50`). The Morning-tab card (`watchCardHtml(entry, pub)`) merges the two by `ticker` at
  render time, via the shared `findWatchPub(ticker)` helper (defined just above `watchCardHtml`).
  **`findWatchPub` deliberately does NOT require `list_category === 'watchlist'`
  (WATCHLIST-PUB-LOOKUP, 2026-09-04 — fixed a real bug, not a hardening).** It prefers an exact
  `'watchlist'`-tagged row but falls back to ANY row for the ticker: `collect_morning.py`'s
  `union_watch_levels()` drops a watch ticker's own row whenever that ticker ALSO qualifies as a
  Focus pick that day — the Focus pick's row (tagged `accel`/`leaders`/etc.) wins the collision,
  and no `'watchlist'`-tagged row is written for that date at all, even though the same
  `pick_status` engine computed a real classification. A strict `list_category` filter then finds
  nothing and the card falls into the `awaitingFirstRead` "Pending read" state forever — confirmed
  live on tickers that were both watched and recurring Focus picks (one had never shown a real
  status since being added, since it already qualified as a pick before the watch entry existed).
  The lookup is always called for one specific ticker the user is actively watching, so dropping
  the `list_category` constraint can't accidentally pick up an unrelated ticker's row.
- **Three card states, not two (WS-POSITIONS-STATUS, 2026-08-25).** `entry.prior_high == null`
  (no `ticker_quotes` bar exists at all yet) → the true "Added — first morning check lands
  tomorrow AM" state. A bar can exist (live via `GET /watchlist`, which updates hours before the
  next `collect_morning.py` run) while `pub` is still null or `pub.status ===
  'awaiting_first_read'` (`pick_status.STATUS_AWAITING_FIRST_READ`) — that's a separate "Reference
  bar captured — first live read after the next scheduled check" state, distinct from both
  "Adding" and a genuine `no_quote` (an established ticker Finviz actually failed to quote today).
  Collapsing these into one `no_quote` copy is exactly what made a brand-new watch ticker show
  "Morning feed missed this ticker" when nothing was missed — see
  `planning/watchlist-status-honesty-and-seeding.md`.
- **Privacy — load-bearing:** `level_value` (the user's private price/MA threshold) never
  leaves the owner-bearer `/watchlist` path. There is no server-side "met/not-met" computation
  or storage of that comparison — the your-level read (`watchYourLevel()`) is computed entirely
  client-side from the already-fetched private entry plus the public price/low, so the level
  itself is never exposed through the public `morning_latest.csv` feed or any unauthenticated
  endpoint.
- **Graduation.** A watch card's "I took it →" reuses the §8a manual-entry ticket
  (`state.manualEntry`, prefilled ticker + `graduateWatchId`) rather than a separate trade-entry
  path. On a successful `POST /positions`, the client also `DELETE`s the watch entry
  (`watchDeleteApi`, best-effort) so a graduated ticker drops off the watchlist.
- **Reclaim status** (`pub.status === 'reclaim'`) uses the 50MA ref recovered from the private
  feed (`entry.sma50`); if `sma50` is null (no EOD bar yet), the card falls back to the
  non-reclaim body rather than showing a ref it doesn't have. **BARS-P1 (2026-12-04):** when the
  public row says `reclaim_ref === 'ema21'`, the card shows "Ref (21EMA)" with the row's
  `reclaim_ref_value` instead (that level is in the public session CSV, so no private field is
  needed).
- Constants: see the display-thresholds table above (`WATCHLIST_TTL_SESSIONS`,
  `WATCHLIST_EXPIRING_AT`, `WATCHLIST_GAUGE_PAD`). The worker's `WATCHLIST_TTL_SESSIONS` (source
  of truth for the real countdown) and `WATCHLIST_PURGE_DAYS` are documented in
  `worker-positions/README.md`.

### Watchlist lists: Focus / Ready / Later (WATCH-TIERS, owner ask 2026-12-20)

Spec, user stories and KPIs: `planning/watchlist-v2.md`.

- **Stored on the worker, in `watchlist.meta`** (`{tier, note, added_date}`; no migration). `POST
  /watchlist` takes optional `tier`/`note`; `PATCH /watchlist/:id` takes `{tier}` and/or `{note}`
  alone (level untouched). A list change restarts the count at `WATCH_TIER_TTL[tier]` (Later 42).
  A re-add of an active name keeps its list, note and `added_date`; a re-add after expiry/removal
  starts a new period (list cleared, note kept, `added_date` = today).
- **Watchlist → My list** groups active names by list (`watchGroupByTier`; sections always shown for
  the three lists, "Not sorted" only when non-empty), each sorted by `MORNING_STATUS_META` order then
  A–Z (`watchSortEntries`). A row (`watchRowHtml`) = ticker, ★ if marked today, status pill, list
  buttons (`watchTierBarHtml` → `__watchSetTier`; tapping the lit list = not sorted), facts (price,
  day %, % since added vs SPY via `watchSinceAdded` on `/bars`, RS, TT, ext21 from `posFactsModel`),
  note, mornings left; the old full card (`watchCardHtml`) sits under "Details ▾" (`state.watchOpen`),
  so every older card test still finds its markup. Header: `watchHealth` counts. Each list has a Flip
  deck (`watch-<tier>`), Copy (TradingView text, `watchCopyAllText`), Finviz ↗ and the median since
  added; sections fold (`WATCH_PREFS_KEY`). Late loads re-render through `watchSafeRerender()`
  (skips while a field in the section has focus).
- **Chart flipper:** a "Watch on" list row under the chart; keys 1/2/3; the grid's marked block adds
  "Watch all marked on [list]" (`__watchMarkedTo`, one request per name, in order).
- **Today:** `#today-watch` Focus strip (`renderTodayWatch`), signed in and non-empty only. It never
  fetches while the took strip's load runs (WATCHLIST-LOOP).
- **Note:** quick-watch panel field (`.qw-note`, sent only if changed). **KPI hook:** a log from a
  watch card's "I took it →" adds `meta.from_watch = {tier, added_date, note}` to the position.
- Tests: `tests/test_pwa_watch_tiers.py` (Node), `tests/test_pwa_watch_tiers_ui.py` (Playwright),
  `worker-positions/test/watchlist.test.js`, `test/index.test.js`.

### Inline "+ Watch" quick-add (2026-09-04)

Generalizes `state.watchAdd`'s Positions-tab-only collapsible so a ticker can be watched
without `switchTab('positions')`, mounted at three spots plus one fix:

- **Picks tab row** (`renderPickRow`'s action bar, mountKey `qw_pick_<key>` — since
  `renderPickRow` is the shared row renderer, this also covers any other consumer of it, e.g.
  a picks-pool row surfaced from Lookup Stage-2).
- **Picks live open row** (`liveDetailHtml`, mountKey `qw_morning_<ticker>`).
- **Lookup tab ticker result** (`renderLookup`, mountKey `qw_lookup_<symbol>`).
- **Morning tab Watchlist-subtab "Edit level"** (`watchEditLevel`, mountKey
  `qw_watch_<ticker>`) — previously set up `state.watchAdd` and called
  `switchTab('positions')`, the same jump-away pattern the three new spots above were built to
  avoid. Now opens the same inline editor in place.

Unlike `state.watchAdd`'s free-text ticker field (which debounces a `lookupTicker()`/FMP
resolve call as the user types), every quick-watch mount is handed an already-known ticker —
there is no resolve step and no ticker input in this UI at all.

- **Instant add, optional refine — one tap persists it.** Tapping "+ Watch" on an unwatched
  ticker fires `watchAddApi({ ticker })` immediately; the level-of-interest form (same
  Above/Below/20MA/50MA chips as `watchAddHtml()`) then opens inline as a *second, optional*
  call to the same upsert-by-ticker endpoint — never required to persist the original add. An
  already-watched ticker's button instead reads "✓ Watching" and opens straight into the level
  editor (seeded from the existing entry), with no re-POST until Save is pressed.
- **State**: `state.quickWatchAdded` (Set of tickers added this session — optimistic, unioned
  with `state.watchlistData` via `isTickerWatched()`), `state.quickWatchOpenPanels` (Set of open
  mountKeys), `state.quickWatchForm` (mountKey → `{levelType, levelValue, submitting, error,
  justAdded}`). Shared helpers: `quickWatchButtonHtml`/`quickWatchPanelHtml` (render),
  `renderQuickWatchButton`/`renderQuickWatchPanel` (DOM-patch by id, same discipline as
  `__togglePickChart` — never a full re-render on open/close/typing).
- **`ensureWatchlistLoaded()`**: Picks and Lookup never otherwise trigger `loadWatchlist()`
  (only Morning/Positions tab renders do), so without this a signed-in user landing straight on
  Picks would see "+ Watch" on every row even for already-watched tickers. Best-effort,
  deduped via `state.watchlistLoading`; called once per `renderPicks()` pass and once when the
  Lookup ticker card renders, each with a callback that re-renders that view once the fetch
  lands. The Morning tab needs no extra call — its existing batch loader already fetches
  `state.watchlistData`.
- Signed-out tap opens the panel showing a sign-in nudge only ("Session expired — sign in on
  the Positions tab…") — no add attempted, same wording convention as `watchAddErrorText`.
- Tests: `tests/test_pwa_quick_watch.py` (Playwright — runs in CI's `playwright-test` job).

## Lookup additions (LOOKUP-SETUP / LOOKUP-INSIDE / LOOKUP-LABELS, 2026-12-14)

- **"This stock" card** (`#lookup-setup`, `stockSetupHtml()`), first after a ticker's header,
  for every ticker (ETFs too), not only ones in today's picks. Bars come from the ticker-lookup
  worker's `GET /bars?t=X` (Yahoo 1y daily, edge-cached 15 min; Yahoo has no CORS header, so
  the browser can't call it). `loadBars()` keeps a session cache (`_barsCache`) and also loads
  SPY for the "vs SPY" returns. `computeStockSetup()` is pure: price, day %, vs 21EMA/50MA/200MA
  in % and ATR (50MA ATR coloured with the owner's `ATR_EXT_*` bands), Wilder ATR(14) and ATR %,
  52-week high, volume ÷ 50-day average, 1mo/3mo return and vs SPY, Stage 2, and the shared
  position chips via `setupAsFinvizRow()`. Bars that fail to load show one line + Retry. Picked
  stocks still get the "in today's Stage-2 picks" block in the Signal area.
- **"Inside <group>" card** (`#lookup-inside`, `lookupInsideHtml()`), after the Signal card on a
  ticker and after the group card on a group result: `groupParticipation()` (pure) reads
  `breadth_recent.json` (% above 21EMA/10SMA, change over `TAPE_PART_CHANGE_SESSIONS`, sparkline,
  thrust date within `PART_EPISODE_SHOW_SESSIONS`), plus the all-industries %. Industries also
  list members from `industry_members.json` (`MEMBERS_URL`, `loadIndustryMembers()`) as chips
  (largest first, `•` = in today's picks, tap → `__lookupSym`) and a Finviz charts-grid link. A
  sector combines its industries (member-weighted) and lists each industry's % (tap → its Lookup).
  Both files lazy-load once (`ensureInsideData()`), then Lookup re-renders.
- **Labels:** group card rows renamed (Week rank "▲N in 5d · ▼N in 50d", "1/3/6mo ranks",
  "Beat S&P" / "Return above 0" dot rows, "Rank by timeframe", "Return by timeframe", "YTD rank
  change") and given `guideInfoBtn(id)` ⓘ buttons; `tests/test_guide_releases.py` checks their ids.
  The Guide `rank_floor` one-liner now says it is today's worst of the three ranks.
- Tests: `tests/test_pwa_lookup_inside.py` (Node), `tests/test_pwa_lookup_setup.py` (Playwright),
  `worker/test/bars.test.js`.
- **Week-rank chart (LOOKUP-CHART, 2026-12-14)** replaced the 48px "Week rank · last 30d"
  sparkline: `groupRankRows()` (deltaAll history) → pure `rankChartModel(rows, n, sessions)`
  (0–100 coords, fixed 1..n scale, change/best/top-¼/beat-S&P counts) → `rankSparkline(name,
  groupKey, n, rangeKey)`. Dots, labels, cursor and tip are HTML overlays in % (the SVG uses
  `preserveAspectRatio="none"`, which would squash circles/text). Range pills re-render only
  the `.rc-card` (`__rankChartRange`). Scrub: `touch-action:pan-y` so a sideways drag scrubs
  and an up/down swipe scrolls; on touch the reading stays after lift, a tap elsewhere
  (document `pointerdown`) clears it; pointerdown anchors drag-to-measure (rank move between
  two sessions). Strip: tall cell = `rs_new_high`, which can be true while still behind S&P.
  Tests: `tests/test_pwa_rank_chart.py` (Node + Playwright).
- **Radar row on the rank chart (RANK-CHART-RADAR, 2026-12-14):** for industries, pure
  `rankChartBursts(radar, name, minNames, quiet)` maps the radar's burst counts onto chart dates
  (uses `state.radarData`, which Lookup already lazy-loads, else `state.radarWaves`). Amber strip
  cell = burst day, ⚡ + faint vertical line on the plot = new wave (same rule as `radarFacts`).
  Tip shows "N bursting", drag shows burst days in the range. Sectors and themes: no row.
- **Finviz themes on Lookup (LOOKUP-THEMES, 2026-12-14):** `loadThemeMembers()` inverts
  `theme_members.json` to ticker → themes; pure `stockThemes()` sorts smallest theme first with
  each theme's last `b21` from `breadth_recent_theme.json`; `lookupThemesHtml()` lists ≤
  `LOOKUP_THEMES_OPEN` (3, = `THEME_MAX_SHARED`) open, more behind a `<details>`. Chips open the
  theme on Radar (`__openRadar(name,'theme')`). Both files load in `ensureInsideData()`.
  Tests: `tests/test_pwa_lookup_themes.py`.
- **Rank line on Movers / Momentum cards (CARD-RANK-SPARK, 2026-12-14):** `cardRankSpark()` +
  pure `rankPathPoints()` (fixed 1..n, rank 1 on top), history from `rankHistoryIndex()` (name →
  rows, cached per `deltaAll`). Movers: the chosen rank over the window; Momentum: month rank,
  `CARD_SPARK_SESSIONS` (week rank zigzagged too much at 56px). Tests: `tests/test_pwa_card_spark.py`.
- **Participation on the rank chart and cards (RANK-CHART-PART / CARD-PART, 2026-12-14):**
  `rankChartParticipation(data, names)` → `{date:{p21,th}}` from `groupParticipation` (sector = its
  industries from `state.taxonomy`, member-weighted) + `partThrustIdx` (single industry only).
  `rankSparkline()` draws a `.rc-part` panel (`RANK_CHART_PART_PX` 36, 0–100, dashed 30/70, ▲ thrust);
  tip and drag read it. Cards: `cardPartText()` appends "NN% >21EMA" to Movers/Momentum sublines;
  adds "(M/D)" when the breadth file is behind; `ensureCardPart(rerender)` loads `breadth_recent.json` once. Tests: `tests/test_pwa_rank_chart_part.py`,
  `tests/test_pwa_rank_chart.py` (panel).
- **⚡ wave chip on Picks rows (THEME-RADAR-PICKS, owner yes 2026-12-14):** `pickWaveStart(r.Industry)`
  maps `radarNewWaves(data,'industry')` (cached per radar file); `renderPicks()` lazy-loads
  `radar_waves.json`. Display only, never a Focus input. Test: `tests/test_pwa_pick_wave_chip.py`.
- **Side-file fetch limit (PART-STUCK, 2026-12-14):** `fetchSide()` adds
  `AbortSignal.timeout(SIDE_FETCH_TIMEOUT_MS)` (20 s) to the participation, members and radar
  JSON loads so a hung fetch ends in the "didn't load + Retry" state.

## AI tab — daily brief, figure check, Lookup mentions (AI-BRIEF, 2026-12-14)

- **Daily brief card** (`#ai-brief`, `aiBriefCardHtml`) renders first on the AI tab (both
  Sector/Industry toggles) from `industries.brief` — five bullets parsed by the pure
  `parseAiBrief()`. Each bold label is a button: `AI_BRIEF_SECTIONS` maps Tape → Today,
  Participation → Strength (participation view), Leadership → Momentum, Picks/Watch →
  Picks. Keep it in step with `ai_brief.BRIEF_SECTIONS`. In Picks/Watch lines, tickers
  (`[A-Z]{2,5}`, minus `AI_BRIEF_NOT_TICKERS`) open Lookup. Older files without a brief
  render no card.
- **Figure check chip** (`aiFigureCheckHtml`, `.ai-figure-check`) under the brief, note and
  briefing cards: "✓ All N figures found in the data" or amber "X of N … not found: …",
  from `<group>.checks.<field>` written by `generate_ai.py`. ⓘ → guide `ai_figure_check`.
  No checks → no chip.
- **Lookup "In the AI notes"** (`#lookup-ai-mentions`, `aiMentions()` pure,
  `AI_MENTION_SOURCES`, `AI_MENTIONS_MAX` = 4): a group lookup lists the sentences/bullets
  of today's AI text that name the group (whole-word match), with an "AI tab ›" button.
- **Chip linkify boundary:** `buildGroupChipIndex` now matches whole words only
  (`(?<![A-Za-z0-9])…(?![A-Za-z0-9])`) — before, "Financials" rendered as "Financial ›s".
- Share text leads with the brief. Tests: `tests/test_pwa_ai_brief.py`.

## AI tab — spend card (AI-WALLET-PWA, 2026-09-11)

A small "AI Spend" card renders at the bottom of `renderAI()`'s output, reading
`data/ai/spend.json` (rebuilt by every `generate_ai.py` run — see `scripts/CLAUDE.md` § AI
spend controls). `loadSpend()`/`state.spendData`/`SPEND_URL` follow the same load-once,
reset-on-`__refresh()` convention as the rest of the AI tab's data (`loadAI`/`state.aiData`).

- **Account-wide, not date-scoped.** Unlike the rest of the AI tab, the spend card doesn't
  change when the user navigates the AI date picker — `spendSectionHtml()` is called from
  every one of `renderAI()`'s three exit points (`_noData`, "not yet available" empty state,
  and the normal briefing-cards path), so it's always the last thing rendered regardless of
  which state the tab is in.
- **Self-omits on a missing/failed fetch** (a repo that hasn't run `generate_ai.py` since
  AI-WALLET landed, or a network hiccup) — `spendSectionHtml()` returns `''` when
  `state.spendData` is null, same silent-degrade convention as `behindThis()`'s provenance
  drawer.
- **Budget bar is a display ceiling, not an enforcement mechanism** — mirrors
  `SPEND_SOFT_BUDGET_USD`'s own doc note (scripts/CLAUDE.md, root CLAUDE.md § AI spend
  controls): going over it shows a red bar + explicit "nothing is blocked" copy rather than
  implying a hard stop. Tested in `tests/test_pwa_ai_spend.py` (Playwright — runs in CI's
  `playwright-test` job, see `.claude/rules/branch-commit-discipline.md` § Playwright tests).

## Morning tab (WS3, ADR-013)

**Tested entries (MORNING-TESTED, 2026-12-29).** Third pane, `#morning/tested`, `renderMorningTested()`: last night's Live edges rows (`edge_board.json`) at live prices, else against the newest read taken against
that list (`ebReadNow`, `ebLiveRead`: `MORNING_EDGES_URL` / `PRECLOSE_EDGES_URL`, `board` = the list's date). `ebLive(row, entry, quote)` states what the day's open/high/low/price show, per entry type:
over = the high passed the line; dip = under it and back; undercut = never "reached" before the close, its tested entry is a close above; `in` = entered last session, now in R. The high and
low don't say which came first, so entry and stop both touched are both named. No quote, or a split overnight (`EB_LIVE_BASIS`) = not compared; after `EB_READ_BY` with no read the pane says so. Groups `EB_LIVE_GROUPS`. No read yet: the list, nearest entry first. Facts and tested results only.
**WATCHLIST-TAB (owner, 2026-12-29):** the tab button reads **Watchlist**; ids, hashes (`#morning/…`) and code keep `morning`. Pane order My list, Tested entries, Picks live. Every app start opens on My list; the pane
stays put within a session. What's New notes may lead with `Watchlist:` or, in older entries, `Morning:` (both in `RELEASE_NOTE_TABS`). **Renew (WATCH-RENEW):** `watchRenewBtnHtml` puts "↻ Renew to N" on every row that
would gain mornings and on expired cards; `__watchRenewAll` does the whole list, one PATCH at a time. A failed renew says so.
**Shared filters:** Picks and Morning filters take the night's tested lists (`tested`, combined by `screenTestedPass`, `SCREEN_TESTED`) and the `mc` / `vd` ranges; `pickRangesOn()` skips a range the loaded
radar file has no field for.

**Subtabs (morning-subtabs-watchlist).** The tab has two panes, `#morning-subtab-picks`
(`renderMorning()`'s picks-confirmation cards) and `#morning-subtab-watchlist`
(`renderWatchlistSection()`'s "Your watchlist" — see § Watchlist above), switched by a
segmented-pill nav (`renderMorningSubtabs()` / `window.__setMorningSubtab`) that mirrors the
Picks All/Focus toggle's look. Both panes render unconditionally on every `state.tab === 'morning'`
pass (`render()` calls `renderMorningSubtabs(); renderWatchlistSection(); renderMorning();` every
time) — switching subtabs is a pure visibility toggle (`classList.toggle('hidden', ...)`), no
re-fetch or re-render. Default pane was `'picks'` until WATCHLIST-TAB above (`state.morningSubtab`, session-only, resets on
reload) — the picks confirmation read is the tab's primary ADR-013 job; the watchlist is the
user's own opt-in radar, previously stacked above it in one scroll. The Watchlist subtab button
shows an active-entry count badge when non-zero.

**Picks live (PICKS-LIVE, 2026-12-29).** The third pane replaced the Morning / Pre-close / Ext hours cards (two Finviz scrapes a day, ~87,000 px on a phone) with one line a stock at live
Yahoo prices. Owner: "quite hard to read, verbose, and there is not much signal / noise ratio"; and "gapped through don't chase" is "blanket statement territory that I dislike".
- **Data:** `liveBuild()` = last night's picks (tested lists, plus the Focus names of older buckets) + `/ext?...&path=1` quotes for them and SPY/QQQ (`liveEnsure` → `loadExt`, refetched every
  `EXT_REFRESH_MS`; a failed refetch keeps the last quote, `extKeep`). A stock with no live quote falls back to its stored 10:05 / 15:30 row (`liveScrapeRows`; those jobs still run: `collect_morning.py`,
  history and the fallback). An older worker without `path` works too: no line, no "since". Modes: `day`, or `next` once tonight's list is in (last closes and after hours against the new levels).
- **Load on Yahoo** (measured 2026-12-29 on the live worker): one refresh of 118 names = 10 worker calls, at most 118 Yahoo chart calls (one per name per 3 minutes, edge-cached), 0.8 s, no refusals. Only while the tab
  is on screen. A Yahoo 429 / 403 pauses `/ext` and the intraday charts together for `EXT_COOLDOWN_SECONDS`; this pane then keeps the last quotes with their time (a stock that never got one shows its stored read). Fewer calls: SPRINT EXT-BATCH.
- **State:** pure `liveState(quote, levels)` → a `LIVE_SECTIONS` key plus `pick_status.py`'s status key (ticket, stripe, "I took it"). It differs from the Python on purpose: when a stock both went over and
  undercut a level, the 5-minute path says which came last, and that names it. "Since" = the first 5-minute bar after the last close on the other side. `livePhrase()` is the line's text: facts only, no advice
  words (tests check). `liveJustNow()` = the last `LIVE_JUST_MIN` minutes' crossings; opening beyond a level isn't one.
- **Never call an old price live:** `liveQ()` marks a kept quote from an earlier day `old` (its date and time show, no "I took it"); `liveLead()` dates the market by SPY, else QQQ, else the newest quote, and a lead quote
  over `LIVE_LAG_MIN` old isn't "Live" either. `liveSameScale()`: previous close outside the stored range by more than `EB_LIVE_BASIS` = a split, not compared.
- **Ticket:** only a field you type in becomes an override (`ws4Recompute(t, 'price' | 'low')`); the others follow each new quote (`liveTicketRefresh`).
- **Rows:** `liveRowHtml` (one tap opens `liveDetailHtml`: Ticket, ＋ Watch, Lookup, I took it, the day's numbers, tested gap line, marks, chart, then "All numbers" = the Volatility & setup section).
  One row open at a time. While a row is open or a field has focus, new quotes patch `.lv-sum` and `#live-head` only (`liveRefresh`), so a chart or a typed price is never lost.
- **Rows in the stored columns:** `liveRow()` writes each live item with the morning store's column names, so the ticket, "I took it" and the chart's stop tool read live prices unchanged (`activeSessionRows()`).
- **My list and Tested entries** use the same quotes: `liveWatchPub()` moves a watched stock's stored read to the live price (before that day's first scrape the entry's own prior high / low stand in, until
  17:30); `ebLiveRead` takes any number of reads, the live one last (`ebReadNow`).
- **Sorts** (`LIVE_SORTS`, `sortMorningEntries`, inside a section, never across): Focus score by default, with the owner's off-the-low rule: names over `ATR_FROM_LOD_CLEAN` last. Session-only.
- **Gap trade on top (GAP-NEAR, 2026-12-30):** `liveGapNames()` / `liveGapHtml()`: Top 30 stocks within `GAP_TESTED.atr` of the 50-day. Evening and premarket: the price each must open over and its stop; after the open: which did, with R from the open (−1 once the stop traded). Follows the pick filters; redrawn with each quote. An open row of a stock that opened over its high, up to 4 ATR above the 50-day, shows the result for its own side.
  **Three checks (GAP-CHECKS, 2026-12-30):** when `gap_checks.json` is from the evening of the list (`m.gapQ`), the strip groups the Top 30 names up to 4 ATR over the 50-day by checks met (3 and 2 as chips, fewer as tickers), and
  the open row lists each check; else the near-50-day strip above.
- **ATR off the low** (`morningAtrLabel`): number and the owner's colours on every priced row, no words (MORNING-NO-ADVICE, #606).
- **Focus score, sort and ticket share one computation:** `renderMorning()` calls `focusScoreMapForPool()` once into `_morningFocusMap`; the row, the `focus` sort and `ws4FocusScore()` read that map.
- **Pick filters:** the shared `pickFiltersBarHtml()` bar on last night's columns, except vs SPY, which is live.
- **Reclaim labels** on watch cards name the level from `reclaim_ref` (prior low, 21EMA, 50SMA).
- **Compression "Volatility & setup" section (B-6, issue #379).** An open Picks live row
  (`liveDetailHtml`, behind All numbers) and every watch card (`watchCardHtml`) renders the shared
  `volSetupSectionHtml(r, {staleTrailing:true})` section (the A-2 seam, defined near `volSpark`)
  — the same one the Picks card uses (`renderPickRow` omits `staleTrailing`): B-1 Vol W/M (+
  contracting/expanding fact tint) · Rel volume · 52W-high dist, B-2 range tightening, B-3 volume
  dry-up, B-5 Pre-Power of 3 (MA-bunching COIL-PRECONDITION chip — price/20MA/50MA within a
  `POWER_OF_3_ATR_MULT`×ATR band, computed **client-side** in `volSetupSectionHtml` from raw
  Price/ATR/SMA20/SMA50 — NOT a stored CSV column, since it's a config-dependent pure single-row
  value; plus the two shown SMA % distances and the classic MA-to-MA cluster spread %; the full
  undercut→reclaim trigger is a later slice, B-5b). Because it's computed at render time and
  Price/SMA20/SMA50/ATR are in `_SETUP_FRESH_COLS`, the B-5 chip is **real-time** on Morning/Watch
  (fresh MA levels), unlike the B-2/B-3 trailing sparklines which stay last-close (see below). `staleTrailing:true` labels the B-2/B-3 sub-headers "Range/Volume over last
  10 sessions (as of last close M/D)" — those two sub-blocks alone come from the picks_latest
  cross-ref (last night's close), unlike the fresh B-1 row above them or the Picks tab (where the
  whole card is same-EOD-run, so no lag to caveat). It's inserted after the card's metric rows
  and before the trade ticket / CTA (context before action). The row it renders from is built by
  `setupRowForCard(ticker, freshRow)`: base = the `ws4FindPicksRow` cross-ref to `picks_latest`
  (carries the B-2/B-3 trailing sparkline cols, multi-day, plus its own `date` — the as-of date
  shown in the caveat), with the B-1 raw cols overridden by
  this-morning's fresh scrape-wide values from the morning store row (`r`) / watch public read
  (`pub`) — those columns are on the morning store since A-1-IMPL (scrape-wide). Self-hides (returns
  `''`) for an orphan with no picks history and no fresh scrape. The **trade ticket** deliberately
  does NOT render it separately — it lives inside the morning card, which already shows it above the
  ticket, so a second copy would duplicate.
- **"I took it" creates a real position (WS5 phase 1, #309).** It is login-gated: signed out, the
  tap shows a "Sign in on the Positions tab" note (no write); signed in, it opens an inline confirm
  (entry/stop/qty captured from the trade ticket's current state via `ws5BuildPayload`) → `POST
  /positions` to the `finviz-positions` worker (`POSITIONS_API`). The old `taken:<date>:<ticker>`
  localStorage marker is **kept, additively** — it still drives the card's "✓ Logged" state, but is
  now written only after a confirmed 201 (see `ws5ConfirmTakeIt`). `window.__morningTookIt` was
  removed; the writer is now `window.ws5TakeIt` → `ws5ConfirmTakeIt`.

## Pick filters (PICK-FILTERS, owner yes 2026-12-09)

A collapsible **Filters** bar at the top of Picks (`#picks-filters`, filled by `renderPicks()`)
and Morning (inside `#morning-list`, built by `renderMorning()`). One filter set,
`state.pickFilters = {minDolVolM, adrMin, adrMax, earnDays, maxExt20, maxExt50, minFocus, priceMin, priceMax, maxOffHigh, sectors[], group, buckets[], chips[], rsl[], minVsSpy, vsSpyTf, rmvpMaxAtr, rmvpSide, rmvpEma21, narrow, narrowStep}` (`rsl`/`minVsSpy` RS-FILTERS 2026-12-16; `vsSpyTf` RS-TF; `rmvpMaxAtr`/`rmvpSide` RMVP-FILTER, see the thresholds table), shared by both tabs and saved to
localStorage (`PICK_FILTERS_KEY`, `loadPickFilters()` at boot). Panel open/closed is session-only.

- **Logic (`passesPickFilters(row, f, launchLabel, focusScore)`): AND between groups, OR within the chip
  group.** $ vol = `focusDollarVol()` (Price × Avg Volume) ≥ `minDolVolM` × 1e6. ADR % = Finviz
  `Volatility M` (average daily high-low range, month) within `[adrMin, adrMax]`. Chips: the
  row carries ANY selected label from `computePositionChips()` + the launch-ready label. An empty
  group is off. **Missing data fails an active numeric filter** (unknown can't confirm the floor).
- **Added 2026-12-10 (PICK-FILTERS-MORE):**
  - `earnDays` N: hides names whose next known earnings (`parseEarningsInfo`) is 0..N days away.
    No known date, or a past/stale one, passes (it isn't "within N days"), unlike other fields.
  - `maxExt20` / `maxExt50`: max ATRs above the 20MA / 50MA. Picks uses the row's `atr_ext_*`
    on the active Last/HoD basis; Morning re-derives them (`deriveRiskMetrics(row,'last')`) on the
    live-merged row. Below the MA (negative) passes; missing is hidden.
  - `minFocus` (0–100): the card's Focus score ≥ N. Non-Focus-candidates (no score) are hidden.
    Picks scores the **pre-filter** pool once (`preFilterScored`) and the filter, All-view badges
    and Focus ranking all read it, so a user filter never re-scores the names it keeps (before
    2026-12-10 Focus view re-scored the filtered pool). Morning uses `_morningFocusMap` (same).
- **Added 2026-12-10 (PICK-FILTERS-NEXT):**
  - `priceMin` / `priceMax`: the row's `Price` (Morning: live). Missing is hidden.
  - `maxOffHigh` N: within N% of the 52-week high (`-52W High`). At/above the high passes. A
    finer, numeric version of the `Overhead` chip (> `LAUNCH_OVERHEAD_PCT` 20% below the high).
  - `sectors[]` (OR within): `pickRowSector()` maps the row's group through `state.taxonomy`
    (`finviz_sector_industry_map.json`, loaded by the bar on first open). Unknown sector is hidden.
  - `group`: one industry group (`pickRowGroup()` = `group` column, falls back to `Industry`).
    Dropdown lists the groups in the pool with counts. **Session-only:** `savePickFilters()` and
    `loadPickFilters()` both drop `group`, so it never survives an app reopen (owner 2026-12-10).
  - `buckets[]` (OR within): `list_category`, labels in `PICK_FILTER_BUCKETS`. Morning tests the
    Morning row's own `list_category`/`group`, not the joined EOD row's.
  - **TAPE-4:** the Today tape's "N picks" badge and the group card's "View →" call
    `showPicksForGroup(name)`: sets only `group` (other saved filters stay) and opens Picks.
    `picksFromGroupToday()` now counts rows passing `passesPicksBaseFilter`, so the badge number
    matches the list it opens when no other filters are on (before, it counted raw rows, e.g. 3
    vs 2 shown). It does not apply the Ariel-match or user filters, which stay on after the tap.
- **Section counts (PICK-FILTERS-COUNTS, 2026-12-10):** `pickSectionCount(shown, total, noun)`.
  With any filter on, Picks bucket + group headers read "1 of 2 names" and Morning status headers
  "(17 of 18)": total = the section's size before the Filters panel (Picks: `displayRowsAll`,
  i.e. after base + Ariel filters; Morning: `enriched`). No filter on → plain "2 names" / "(18)".
  The Morning mini-nav keeps the shown count only (compact).
- Picks applies it after the Ariel filter and the Last/HoD basis overlay (so chips match the
  card), in both All and Focus. The "N of M shown" count is the pool before Focus gating.
- **Added 2026-12-17 (SCREEN-EXT / SCREEN-RANGES / SCREEN-SCANS):** a shared **SCREEN core**
  (`// ── SCREEN core` … `// ── end SCREEN core` in `docs/index.html`, also grabbed by Node tests)
  used by Picks/Morning filters and Themes → Leaders.
  - `ext` = `{ma: {min, max, unit}}`, ma ∈ `PICK_EXT_KEYS` (`e9`, `e21`, `s10`, `s20`, `s50`, `s200`) on Picks /
    `LEADERS_EXT_KEYS` (`e9`, `e21`, `s10`, `s50`, `s200`) on Leaders (no 20 SMA in the radar), unit ∈ `SCREEN_EXT_UNITS` (`atr` default, `pct`).
    Value = `screenExtValue(price, level, atr, unit)`: (P − L) ÷ ATR or (P ÷ L − 1) × 100, negative
    below. Free-form, negatives allowed; either bound may be blank. **Replaces `maxExt20`/`maxExt50`**:
    a saved max moves into `ext.s20/s50 = {max, unit:'atr'}` (same result). Picks: 20/50 SMA in ATR
    = the row's `atr_ext_*` (basis overlay) as before; % from Finviz `SMA20`/`SMA50`; `PICK_RADAR_MAS`
    (9/21 EMA, 10/200 SMA) from the radar name row vs the card's price `P` (Morning: live), ATR =
    Finviz `ATR` else radar `atr` (`pickExtValue`). When the radar is exactly one session older than
    the card's price date (`radarRollSessions`, NYSE calendar; `pickRadarDate`/`pickPriceDate`,
    Morning rows `_pxDate`), the EMAs are rolled forward with that price (`screenEmaRoll`,
    spans `SCREEN_EMA_SPANS`); SMAs are not rolled. An entry with no bound is dropped (`screenExtBound`). Leaders: radar `c`/`e9`/`e21`/`s50`/`atr`
    (`radarExtValue`). Radar levels need schema ≥ `SCREEN_LEVELS_MIN_SCHEMA` (6).
  - `rr` = `{key: {min, max}}` over `SCREEN_RANGES` (rs, tt, tts, rsloff = −rsl, r3, r10, vr, adr,
    dh = sessions since the 52-week closing high);
    Picks uses `PICK_RANGE_KEYS`, Leaders `LEADERS_RANGE_KEYS`. `lists[]` ⊂ `SCREEN_LISTS` (L/M/G =
    the radar's Leading / Mediocre / Lagging), OR within, sorted. `flags[]` ⊂ `SCREEN_FLAGS` (`stk`
    10 > 21 > 50 > 200, `ins` inside day, `nr7`), AND within (`screenFlagPass`), sorted. A Picks row needs a radar name row
    (`pickRadarName`, lazy `loadRadar()` when the panel opens or a filter needs it); none = fails.
  - Picks presets: `PICK_PRESETS_KEY` `[{id, name, f}]` (group filter stripped). Leaders saved scans:
    `LEADER_SCANS_KEY` `[{id, name, scr, seen}]`; `scanAdvance(seen, date, syms)` keeps `prev` through
    the same radar date, so "N new" names stay marked all day; `SCREEN_SCANS_MAX` 12,
    `SCREEN_SCAN_NAME_MAX` 32. Today's `#today-scans-line` (`renderTodayScansLine`) lists scans with
    count + new and loads the full radar only when scans exist.
  - Scan alerts (SCAN-ALERTS, 2026-12-17): each saved scan has a bell (`leaderScanBell`; on from the
    start since ALERTS-PAGE, for a new scan and for one the server never saw) that PUTs the scan to the positions worker (`/scans/:id`, owner sign-in) and makes
    sure push is on (`posPushEnsure`, sharing `posPushSubscribe` with exit alerts). Leaders reads
    the server copy once per app open (`syncLeaderScans` → pure `mergeServerScans`, in the SCREEN
    core): the server decides the bell, deleted-elsewhere scans drop. Deleting a scan DELETEs it on
    the server. The nightly job `scripts/scan_alerts.js` extracts the SCREEN core and
    `leaderPass`/`radarName` by marker strings: renaming those markers breaks it (it exits 1).
    A push opens `#themes/leaders` (NAV-HISTORY-VIEWS `NAV_VIEWS` hash; sw.js posts `OPEN_URL`).
    Two meanings of "new": the chip's "N new" counts since you last looked on this device
    (`scanAdvance`); the push counts since the server's last evaluated radar date. The bell shows
    what the server holds after a PUT (`res.scan.alert`). Deleting while signed out leaves the
    server copy alerting, and the next signed-in sync brings the scan back.
  - Leaders: RS / Off high / $ vol / Passing are typed inputs (`.leader-num`, the `LEADERS_*_CHOICES`
    as datalist suggestions); `normalizeLeaderScr` accepts any number ≥ 0 (template ≤ 8, still pills).
    `leaderEffectiveScreen` switches off (without clearing) what an older radar file can't answer.
    Any ext/range/list filter makes `leaderSeriesKey` null (no stored history).
  - Tests: `tests/test_pwa_screen.py` (Node), plus the Picks cases in `tests/test_pwa_pick_filters.py`.
- Facts only: the owner enters their own values; no defaults, no advice copy.
- Computed client-side from columns already in the row — no CSV column.
- Tests: `tests/test_pwa_pick_filters.py` (Node, no browser), `tests/test_pwa_morning.py::test_pick_filter_chips_narrow_and_show_empty_state` (Playwright).

## Positions tab (WS5-7 managing-card overhaul, issue #337)

Signed out → a passphrase sign-in card (`posLogin` → `POST /auth/login` → bearer token in
`localStorage['fv_pos_token']`). Signed in → `GET /positions?state=open,managing,closing` renders a
state-driven **managing card** (`posCardHtml` → `posDerive` + `posHeroHtml`/`posStopMovedHtml`/
`posOverlaysHtml`/`posDetailsHtml`/`posActivityHtml`) for `state` in `open`/`managing`/`closing`
(`POS_VISIBLE_STATES`, also re-checked client-side as defense-in-depth — only `closed` drops off).
Design authority: `planning/ws5-7-positions-managing-card.md`, mock
`planning/mocks/ws5-7-positions-card.html`.

This replaced the phase-1 read-only card (fixed 2026-08-19), whose `risk = entry − current_stop`
math went to `$0` or **negative** once the engine trailed the stop to/past entry — the negative
number was literally the locked-in gain with its sign flipped. `posDerive(p)` (pure, DOM-free,
unit-tested) is the whole fix: per-share first, then × `remaining_qty`, every $ figure floored at
zero. See `planning/ws5-7-positions-managing-card.md` §2 for the formula table.

- **Hero (collapsed card), priority order:** no `last_close` yet → neutral "Planned risk $X ·
  first read tonight" (US-7, null-safe, never NaN/fake $0); `current_stop >= entry_price` → 🔒
  Risk-free (locked `+$L` once acked, an amber pill reading "once you raise your stop" (POS-CLEAN-2: one pill, no separate badge) until
  then, plain 🔒 alone at exact breakeven); else → P&L hero (`±$unrealized`, colored) + "Open
  risk $O ($/sh) to stop" subline. `closing` never reaches this hero — see the confirmation
  strip below.
- **Stop-moved banner + cross-device ack.** Renders whenever the position has a `stop_moved` event
  (sourced from that event's own `payload {from,to,basis}`, never `initial_stop`, so it can't
  misreport what happened). Un-acked → CTA + **✓ Updated** button → `posAckStop(tradeId)` →
  owner-bearer `POST /positions/<trade_id>/ack-stop` (`worker-positions/src/transitions.js::ackStop`,
  documented in `worker-positions/CLAUDE.md`). Acked → resolved "✓ Updated" text. The ack is
  **server-side by design** (`stop_ack_value` on the position row) — the owner trades on phone and
  laptop, so a localStorage ack (per-device) would desync between them. `posDerive`'s `acked` flag
  drives BOTH this banner's row2 AND the hero's pending-lock chip — one acknowledgement, both
  resolve together. A new engine stop-move automatically re-raises the banner (the acked value no
  longer matches `current_stop`) — no separate "unack" step.
- **Details ▾** (collapsed by default, same full row set on every card regardless of state — no
  thin/inconsistent Details): Entry, Stop (true basis — `trailed · <label>` when the stop has
  moved, not the stale initial `stop_basis`), 1R (initial), Open risk, Unrealized P&L (always shown
  on a live card), Locked-in (risk-free cards only), Qty (`N of M`, `(trimmed X)` when trimmed),
  today's O/H/L/C/%/volume bar (`avg` parsed defensively from `last_raw`'s `"Average Volume"` JSON
  field), and an Activity trail from `p.events` (newest-first, human-readable, dated). A **"show
  formulas"** checkbox in the summary reveals the arithmetic behind each row inline
  (`.pos-fx`/`.pos-formula`, CSS `:has()`-driven — see the `<style>` block; Tailwind's Play CDN
  can't express that selector as utility classes).
- **Overlays** (decorate a `managing`/`open` card, can co-occur): partial trim
  (`remaining_qty < initial_qty` — "✂ Trimmed N sh @ M× ATR · date — Q of I held") and caution
  (`caution_flag >= 1`, an integer counter, not a bool — "⚠ N of 2 closes (only on a trade whose own config sets TWO_CLOSE_EXIT) below the 20MA — exits on
  the next close below"). Earnings (`days_to_earnings` within `EARNINGS_CAUTION_DAYS`=10, red within
  `EARNINGS_IMMINENT_DAYS`=3; its own `>= 0` client guard so a past-earnings date never shows even if
  the engine signal regresses — the engine-side negative-days guard fix is #335 / advance.js).
  Flag-only copy, mirroring the engine's never-auto-exit-on-earnings rule.
- **Confirmation strip (WS5-4a, issue #264/#268, design authority
  `planning/mocks/ws5-needs-confirmation-surface.html` States A/B/C,
  `planning/trade-lifecycle-engine.md` §8):** `closing` positions no longer render as cards at
  all — `renderPositions()` partitions the fetch into `closingRows`/`cardRows` and hoists
  `closingRows` into `posConfirmStripHtml()`, a collapsed-by-default red-accented strip above
  the (subtly dimmed) card list. Zero `closing` rows → zero pixels (State A). Collapsed (State
  B, default): one header line (`● Needs your confirmation` + count + `show ▾`) plus a terse
  one-line summary (`POS_EXIT_REASON_SHORT`, e.g. "NVT stop hit · OUST gap-down"). Expanded
  (State C, `posStripItemHtml()` per item, sorted oldest `exit_signal_date` first — "order =
  urgency"): reason pill (`POS_EXIT_REASON_LABEL`), modeled fill + R, an editable actual-fill
  input pre-filled with `expected_exit_price` (stashed to `state.posConfirmFill` on `oninput`,
  no re-render — focus-preserving, same discipline as `manualRecompute`), an auto-close
  countdown from `auto_confirm_sessions − sessions_in_closing` (omitted entirely, never "NaN",
  when either field is missing), and the two actions: **Confirm this fill →**
  (`window.posConfirmExit` → `POST /positions/<id>/confirm-exit`, sending `exit_price` only if
  the user edited the field — an unedited fill lets the server default to
  `expected_exit_price`) and **Still holding** (`window.posStillHolding` → `POST
  /positions/<id>/still-holding`). Both re-fetch via `posLoadPositions()` on success rather than
  hand-mutating state — the closed/reopened row simply drops out of (or changes state within)
  the next `open,managing,closing` fetch.
- **POS-HUB (2026-12-18, owner ask: make the tab worry-free):** under the header (which now has a `＋ Log a trade` button, `posOpenLog()` → `manualOpenForm()`) sit pure `posSummaryModel(liveRows)` → `posSummaryHtml` (`.pos-summary`: open count, P&L and open risk over priced rows, open risk in R = Σ open risk ÷ each trade's planned 1R, locked-in) and `posTodoHtml` (`.pos-todo`: every un-acked stop move with its own ✓ Updated → `posAckStop`, else a calm line; `Copy stops` → pure `posStopsText`). The dashed "engine trails your stops" note is gone (the to-do replaces it). Closed section (header "Closed · your record") opens with `posRecordHtml(posRecordStats(rows), posEquityCurve(rows))` over history + grace rows deduped by `trade_id` (`.pos-record`: win rate, avg/total R, $, best/worst, avg win/loss, avg hold; `.pos-equity` cumulative-R SVG). R per closed trade = pure `posClosedOutcome` (same math as the closed card). Sign-in: Enter submits, `autocomplete` hints for password managers; sliding sign-in via `posMaybeRefreshToken()` (`POS_TOKEN_REFRESH_DAYS`, pure `posTokenAgeDays`, worker `POST /auth/refresh`). Facts only. Tests: `tests/test_pwa_pos_hub.py` (Node).
- **POS-WEEKLY-CARD (2026-12-19, owner: "Sunday report card"):** "Your week" for the last completed Mon–Fri ET week. Pure `posWeekRange(now)` (Sat/Sun → week just ended, Mon–Fri → previous full week; `from`/`to` = first/last NYSE trading day, `monday` labels it "Week of Dec 15"), `posWeekCardShowToday(now)` (Sat, Sun, Mon before `WEEK_CARD_TODAY_OPEN_MIN` 09:30 ET), `posWeekModel(closedRows, liveRows, range)` (opened by `entry_date`, closed by the ET date of `closed_at` within Mon–Sun, so Friday-evening and weekend confirms count (fixed 2026-12-19), wins/losses, total R/$, best/worst, avg hold via `posRecordStats`/`posClosedOutcome`; open count + P&L via `posSummaryModel`; `stopsRaised` = `stop_moved` events dated in range whose `to` > `from` (a widened trail lowers the stop; the worker sends only the newest 8 events per row, so a long week can read low), null when no row carries events; unavailable figures are null, never NaN). Positions: collapsed `<details id="pos-week-details">` "Last week" above Closed (`state.weekOpen`); Today: `#today-week` under the took strip, signed in only, × stores the week `to` date in `WEEK_CARD_SEEN_KEY` (`fvt_week_card_seen_v1`). Needs closed history: `posWeekEnsure()` lazy-calls `posLoadClosed()` once and re-renders only the card (`posRenderWeekCard`); a failed load shows Try again (`posWeekRetry`). Dates from ISO-UTC stamps go through pure `posEtDate(iso)` (ET YYYY-MM-DD), also used by `posRecordStats` hold days, `posRecordGroups` months and the closed card's date. Facts only. Tests: `tests/test_pwa_pos_week.py`.
- **POS-PASTE-FILL (2026-12-19):** Log a trade's "Paste from your broker" `<details>` (`#manual-paste`, paste/change → `manualPasteFill`) runs pure `parseBrokerFill(text)` → `{side, ticker, qty, price, date}` (Fidelity Activity detail rows, list line `(TICKER)`, preview "Buy N shares of X"; a preview's quote is not a fill → price null). Fills ticker, entry, Shares mode + qty, entry_date (if not today); `pasteNote` says what was filled. Tests: `tests/test_pwa_paste_fill.py` (Node, owner's samples), `tests/test_pwa_manual_entry.py`.
- **POS-TOOK-TODAY (2026-12-19):** `#today-took` at the top of Today (`renderTodayTook`, signed in only): pure `tookCandidates(state)` = Morning / pre-close rows with status in `TOOK_MOVED_STATUSES` + Top RS picks + watchlist, minus open positions; `TOOK_MAX` 10 chips + ＋ Other; tap = `tookOpen(sym)` → Log a trade prefilled. × hides until the next ET day (`TOOK_HIDE_KEY`). Loads each store once per session (`_tookTried`) — a failed load stays null and must not re-ask. Because Today may load positions first, `renderPositions`' loaded branch starts the pre-close advisory fetch once (`_precloseTriedHere`). Lists names to log only; no ranking or buy wording. Also at the top of Morning (`#morning-took`, `renderTodayTook(targetId)`; hide state and `_tookTried` shared). `tookOpen` asks `confirm('Replace the trade you were typing?')` when `manualFormDirty(m, sym)` (open form, something typed in any field or waiting on its review step, other ticker); an open form for the same ticker, or a log still sending, is kept as typed (fixed 2026-12-19: it was reset). **POS-CLOSE-ONE-TAP:** the collapsed confirmation strip shows a `Sold at $X` button per closing row (`posConfirmExit(id, true)`, sends no `exit_price`; omitted when `expected_exit_price` is missing or ≤ 0). A fill typed in the expanded view (`state.posConfirmFill`) shows and is sent instead. **POS-CLOSE-UNDO:** a successful confirm shows "Closed TICKER · Undo" (`posShowCloseUndo`, `POS_UNDO_MS`); Undo = `window.posUndoClose(id)` → `POST /positions/<id>/unconfirm` (worker `UNCONFIRM_WINDOW_MINUTES` 15), one request per tap. A 409 from confirm-exit (already auto-confirmed, or changed elsewhere) reloads positions instead of "try again" (`posApi` errors carry `status`); if a typed fill was sent, a toast says it wasn't saved. After a close or a 409, `posReloadClosedIfShown()` re-asks the closed history when Closed or Last week is open.
- **POS-SNAPSHOT (2026-12-19):** `posWithSnapshot(payload)` adds `meta.snapshot` (`POS_SNAPSHOT_VERSION` 1) at both POST /positions sites: picks row fields (`POS_SNAPSHOT_PICK_FIELDS`, raw Finviz text) + categories, radar name facts, Finviz themes, market_state indices, RMVP levels, today's Morning / pre-close read; `missing` lists what wasn't loaded. `posSnapshotPrefetch()` starts the loads when the ticket / form opens. Never blocks a log. **POS-STOP-DEFAULTS:** `manualStopRefs(ticker, entry)` → chips under Stop price (LoD = the newer Morning/pre-close read of `posSessionDate()` = today once a trading day opened, else the last trading day; tagged with its date when not today, prior-day low, 21EMA, 50SMA, RMVP low; levels ≥ entry dropped), tap = `manualPickStop` → `meta.stop_ref`; typing (`manualStopInput`) clears it.
- **POS-UNDO (2026-12-19):** both POST /positions sites call `posShowUndo(resp, ticker, markerKey, watch)` → fixed bottom toast `#pos-undo-toast` for `POS_UNDO_MS`; Undo = `window.posUndoLog(trade_id)` (void, re-fetch, clear the ws5 `taken:` marker; a log from a watch card's "I took it →" deleted that watch entry, so Undo re-adds it with `watchAddApi`, fresh TTL). The pending undo is cleared before the request, so a double tap sends one void. Backend: `worker-positions/CLAUDE.md`.
- **POS-FACTS (2026-12-19):** `posFactsHtml(ticker)` under the levels row: RS rating, TT n/8, % below 52w closing high, (close − 21EMA) ÷ ATR, from `radar_recent.json` (`state.radarData`, lazy `loadRadar()` in `renderPositions`; pure `posFactsModel(data, ticker)`, null when the file or ticker is missing). Plain slate text, no good/bad colours. Tests stub `radar_recent.json` 404 in `_base_routes` so a late re-render can't land mid `page.fill()`.
- **POS-EXPOSURE (2026-12-19, owner yes):** below `.pos-summary`, a closed-by-default `<details class="pos-exposure">` "Exposure" (open state session-only: `state.posExposureOpen`, `window.posExposureToggle`; opening lazy-loads taxonomy / `industry_members.json` / radar once and re-renders only `#pos-exposure-body`). Pure `posExposureModel(liveRows, ctx)` (ctx = picks/members/taxonomy/radar; value = last_close × remaining_qty, else entry; open risk = `posDerive().openRisk`; industry/sector from the picks row, else members + taxonomy, else "Unknown", shown as "Not mapped" and never flagged as shared; RS from radar) → `posExposureHtml`: roster, By sector, By industry (count, $, % of book, risk share; 2+ in an industry shows "N in <industry>", neutral colour, no advice; a row with no last close says "at entry" and the header says "k of n priced"). **POS-EXPOSURE-2 (2026-12-20):** By theme (the themes whose breadth counts the stock, via `stockThemes`/`posExposureThemes`: all of them for a stock in 3 or fewer, its 2 home themes for 4+; from `theme_members.json` + `breadth_recent_theme.json`, shown only once both are loaded; a stock its themes count nowhere reads "In Finviz themes, none counted"; a stock can count in more than one, so the list can add past 100%), and on By industry / By theme rows `rank r/n (1M)` (`posExposureRanks(radar)`, `EXPOSURE_RANK_WIN` 21, cached per radar object) and `NN% >21EMA` (newest `b21`, `posExposureGroupFacts`). Open/managing rows only. One load in flight at a time; the body refreshes when it lands and on every open (fixed 2026-12-19: a close-then-reopen showed every name as Unknown). Tests: `tests/test_pwa_pos_exposure.py`.
- **POS-CLEAN (2026-12-19, owner ask: 2x cleaner, charts open):** card = header (ticker `text-base`) → `posHeroHtml` (P&L + `posRChipHtml`, open R = pure `posOpenR(d)` = (last − entry) ÷ planned 1R) → `posLevelsHtml(d)` (`.pos-levels` Entry / Stop / Last / Shares) → **POS-LADDER** `posLadderHtml(d)` (pure `posLadderModel(d)`: stop / entry / +1R / +2R ticks and the last price as % of the bar; `LADDER_LABEL_GAP_PCT` 9 = min % between two shown labels, display only) → chips (`.pos-chip`, `.pos-chips` row: trim, 20MA caution, earnings; were full-width banners). Charts open by default: `state.posChartClosed` (was `posChartOpen`) holds trade_ids the owner closed. Earnings check uses `Number.isFinite` (global `isFinite(null)` is true → "Earnings in null days"); the manual form's earnings field is gone (picks row's Finviz `Earnings` if the ticker is in picks, else null; the sweep fills it nightly from the held-ticker quote). **POS-RECORD-SPLIT:** `posRecordGroupsHtml` → `posRecordGroups(closed, 'setup'|'month')` (setup = pure `posSetupLabel`: Top RS / Picks / Manual from `meta`), folded in `.pos-record-split` `<details>`. Details' vs-SPY row also waits on an in-flight SPY load (`state._posSpyWait`).
- **vs SPY since entry (RS-SINCE-ENTRY, 2026-12-16):** Details ▾ adds a row from pure `posVsSpy(p, spyBars)`: stock = `last_close` ÷ `entry_price` − 1, SPY = its close on `last_bar_date` ÷ its close on `entry_date` (last bar on or before each), RS = (1+stock)÷(1+SPY) − 1; SPY bars from the worker's `/bars` (`loadBars('SPY')`, once). Hidden when any input is missing. Tests: `tests/test_pwa_pos_vs_spy.py` (Node), `tests/test_pwa_card_chart.py`.
- **Recently-closed grace + Closed section (WS5-5, issue #332).** A `closed` position no longer
  vanishes from the tab the instant it settles. Two tiers: (1) it keeps rendering in the live
  list for `POS_GRACE_SESSIONS` (2) trading sessions — as a compact, **read-only**
  `posClosedCardHtml` card (no hero/stop-banner/overlays) under a muted "Recently closed"
  divider below the live cards, badge-marked "closed", showing exit price + realized $/R via
  `posDerive`; (2) a collapsible **Closed** section at the bottom of the tab, always rendered
  for a signed-in user, **lazy-loaded** — `posLoadClosed()` only fires `GET
  /positions?state=closed&closed_within_sessions=POS_CLOSED_HISTORY_SESSIONS` (60 sessions, ~3
  months) on first expand (`posToggleClosed()`), keeping the default tab payload light. The
  live fetch itself changed to `?state=open,managing,closing,closed&closed_within_sessions=
  POS_GRACE_SESSIONS` — `posIsLiveVisible(p)` gates what actually renders (open/managing/closing
  always; `closed` only while `sessions_since_close <= POS_GRACE_SESSIONS`), replacing the old
  bare `POS_VISIBLE_STATES.has()` check. The Closed section excludes rows already shown as grace
  cards (`sessions_since_close <= POS_GRACE_SESSIONS`) so nothing double-renders; a successful
  `posConfirmExit` invalidates `state.closedData` (set to `null`) so the next expand picks up
  the newly-closed trade. `posClosedCardHtml` is the single card renderer for both the grace
  block and the Closed section. **Out of scope (deferred, tracked separately):** the OS/app-icon
  push badge is WS5-4b. Hoisting an auto-closed-unconfirmed position into the confirmation strip
  with a `correct-exit` editor is a separate follow-up — WS5-5 renders it as a plain read-only
  closed card (with an amber "auto" cue from `confirmation_status === 'auto'`), no correction UI.
- Backend fields consumed (all null-safe, `worker-positions` GET `/positions`): `last_close`,
  `last_bar_date`, `last_open/high/low`, `last_change_pct`, `last_volume`, `last_raw` (JSON string),
  `events` (≤8, newest-first, `payload` pre-parsed to an object), `stop_ack_value` (server-computed
  from the full per-trade event history, robust to the 8-event display cap — use this for ack
  state, never re-derive it from the capped `events` array).
- Auth is a worker-native bearer token (not Cloudflare Access — the PWA is a cross-origin
  GitHub-Pages page); the whole auth surface is the swap seam `worker-positions/src/auth.js`.
  See `worker-positions/README.md` and ADR-012 for the backend contract.

### Pre-close read (WS5-8)

A ~15:40 ET advisory computed off a held scrape, so the owner can place broker orders
**in-hours** instead of learning at 17:30 that a stop was hit. Design authority:
`planning/mocks/ws5-8-preclose-read.html`. Source: owner-bearer `GET
/positions/preclose` on `finviz-positions`, returning `{ ran_at, n_checked, n_flagged,
items: [{ trade_id, ticker, category:"exit", severity:"act"|"close", signal, price,
ref_level }] }` (older rows may hold `"heads_up"`). Items of `category` `"trim"` (+3R suggestion) and
`"unchecked"` (no quote or averages for a held name) render on their own lines above the band
(`posPrecloseLinesHtml`), and unchecked names are taken off the all-clear count. `ran_at: null` means no read ran yet today (or the fetch failed/signed
out) — a null-safe empty shape.

- **Fetch:** `posLoadPreclose()` mirrors `posLoadPositions()` — fired alongside it from
  `renderPositions()`'s loading branch (`state.precloseData === null`), deduped by
  `state.precloseLoading`. Strictly best-effort: ANY failure (network, 401, 5xx) just
  leaves `state.precloseData = null`, never blocks or errors the positions render. Reset
  to `null` on sign-in/sign-out/retry (same convention as `positionsData`).
- **Render (`advisoryBandHtml`, pure function):** three states, mirroring
  `posConfirmStripHtml`'s collapsible shape but read-only (no confirm/still-holding
  buttons — those stay on the settled strip) —
  - `!ran_at` → renders nothing (zero pixels).
  - `ran_at` set, `items` empty → a single emerald-tinted receipt line: "✓ Pre-close
    checked at {time} · {n_checked} positions · nothing to act on before the close".
  - `items` non-empty → the **amber** band (`border-amber-500/40 bg-amber-500/5`,
    deliberately distinct from the **red** settled confirmation strip), collapsible via
    `state.precloseStripExpanded` / `window.posTogglePreclose()` (inline handlers go
    through `window.*`, not a bare `state.x=` attribute — see the `posSetConfirmFill`
    comment above `posStripItemHtml` for why). Items sort `act`, `close`, `heads_up` (`posPrecloseRank`). Each
    row: ticker, severity pill (`POS_PRECLOSE_SEVERITY_META`), copy using
    `POS_EXIT_REASON_SHORT`/reason phrasing, and an aside — green "place your order
    before the close" for `act`, "The close decides this exit" for `close`, muted "may firm up at the bell" for old `heads_up` rows.
    `price`/`ref_level` reuse `fmtPerSh`; a null `ref_level` omits the "· your stop
    $Y"/"vs $Y" clause rather than printing `$null`.
- **Slot order:** header → advisory band → the red confirm strip → cards (advisory sits
  above the settled strip — provisional first, settled second). Only wired into
  `renderPositions()`'s main loaded branch, not the empty-positions branch — a signed-in
  user with zero open/managing positions has nothing the compute could have flagged, so
  the band (or even the calm-day receipt) would be noise there.
- **Never writes position state** — no `POST`, no `last_advanced_date` stamp. The 17:30
  settled sweep (`advance()`) stays the sole writer; this is a read-only preview.

### Alerts page (ALERTS-PAGE, 2026-12-31)

The bell in the header opens `alertsHtml(alertsView())` in the peek sheet: this phone on / off / blocked / to install, a test push, every kind of alert with its last date
(`GET /push/status`) and its switch. Every "turn on" goes through `alertsTurnOn()`. `alertsUpkeep()` runs once after the first load and after sign-in: syncs the scans and, when
notifications are allowed and `ALERTS_OFF_KEY` isn't set, signs the device up again (a dropped sign-up used to leave "on" on the screen and nothing coming). Owner: "Alerts
probably should be default on". `_watchPushOn` is the one state all bell lines share; amber dot = signed in and off here. A new push gets a row here. Tests: `tests/test_pwa_alerts.py`.

### Exit alerts — VAPID web push (WS5-4b)

A quiet, set-once footer affordance on the Positions tab (`#pos-alerts`, `posRenderAlerts()` /
`posEnableAlerts()` / `posDisableAlerts()`), rendered after the closed section in every signed-in,
non-transient branch of `renderPositions()` — never above the confirmation strip. **Ticker-named
payload (PR-1, issue #348):** the worker now encrypts an RFC 8291 `aes128gcm` JSON payload
(`{title, body, ticker, tag, url}`, built by `worker-positions/src/push.js`'s
`buildExitPushPayload()`) into the Tier-1 exit push, so the notification names the ticker and reason
(e.g. "🚨 NVT — exit signal" / "Stop hit at 42.10. Confirm your fill."). The service worker
(`docs/sw.js` `push` handler) reads it via `event.data.json()` — the browser's push service does the
RFC 8291 decryption before the event fires, so the handler only ever sees plaintext JSON. A
data-less push (no `event.data`) still falls back to today's generic "Exit signal" notification —
kept for backward compatibility, not otherwise used going forward. The in-app confirmation strip
remains the source of truth for full detail (modeled fill, R, auto-close countdown); the push is
still just a nudge. There is no Tier-2 rich-payload UI (decaying-cadence reminders, earnings-approach
push) — that's a separate later PR. Tapping the notification (`notificationclick`) focuses an existing window
and `postMessage`s `{type:'OPEN_POSITIONS'}` (handled by the SW-message listener next to
`SW_RELOAD`), or falls back to `self.clients.openWindow('...#positions')` on a cold start, which
`index.html`'s boot code picks up via a `location.hash === '#positions'` check and calls
`switchTab('positions')`.

Subscribe/unsubscribe reuse `posApi` (Bearer + 401 handling) against the backend routes `POST
/push/subscribe` / `POST /push/unsubscribe` on `finviz-positions` (`worker-positions/`, PR A of
this workstream — not touched here). `VAPID_PUBLIC_KEY` (near `POSITIONS_API`) must stay in sync
with the worker's `VAPID_PUBLIC_KEY` secret/var; it's safe to ship client-side (the private key
never leaves the worker).

**iOS requirement:** Safari supports web push only for a Home-Screen-installed PWA (iOS ≥16.4) —
in a plain browser tab `window.PushManager` is undefined. `posIsIOS()` + `posIsStandalone()` gate
the affordance to show "Add to Home Screen first" guidance instead of a dead-end "not supported"
message in that case.

Earnings reminder (POS-EARNINGS-PUSH): the same push channel also sends one `📅 TICKER — earnings in N days` push (N 0–3) per held name; the Activity trail shows it as "Earnings reminder sent" (`earnings_notified` event, `posEventPhrase`); it is not a stop move and is not counted anywhere.

### Manual entry: "log a position on any ticker" (WS5 §8a)

Signed-in Positions tab opens the form from the header's "＋ Log a trade" button (POS-CLEAN-2,
2026-12-19: `posHeaderHtml()` = Log a trade · ＋ Watch · Sign out; the form renders below it;
the old dashed "Log a position manually" / "Add to watchlist" buttons are gone) (`manualEntryHtml()`, called from `renderPositions()` in every signed-in
branch — loading/error/empty/loaded — so it's always reachable regardless of fetch state). Expanded
form mirrors the ws4Ticket markup vocabulary (slate-900/slate-800 insets, sky-500 buttons, segmented
toggles) and freeze-confirms exactly like the Morning "I took it" flow (`manualConfirmHtml()` mirrors
`ws5ConfirmHtml()`), but is entirely standalone state (`state.manualEntry`) and payload builder
(`manualBuildPayload()`) — it does **not** touch `ws5BuildPayload`/the morning trade-ticket state.

- **Ticker resolve line**: typing debounces ~400ms (`manualTickerInput` → `manualResolveTicker`) then
  calls the existing `lookupTicker(sym)` (ticker-lookup worker, `WORKER_URL`). Success shows a green
  "✓ {company_name} · {finviz_sector}"; failure/unknown shows a muted "symbol not recognized — you can
  still log it" and **never blocks logging**. A sequence counter (`_manualLookupSeq`, module-level, not
  on `state`) guards against a stale earlier lookup overwriting a newer one.
- **Stop as** toggle: Price (direct stop input) or `% below` (computed `entry * (1 - pct/100)`).
- **Size by** toggle: `Risk $` (default `ws4RiskDefault()`, `qty = floor(risk / riskShare)`) or
  `Shares` (direct qty input, `risk = qty * riskShare`). Live "Risk / share" and "→ Position" readouts
  patch by id (`manual-riskshare`/`manual-position`) via `manualRecompute()` on every `oninput` — same
  focus-preserving discipline as `ws4Recompute` (never a full re-render on a keystroke; toggle clicks
  are the one case that does re-render, since a click doesn't lose input focus).
- **Optional fields**: `entry_date` (backdate — copy notes it's managed forward from the next bar, not
  replayed) and `days_to_earnings`. Both omitted from the payload (not sent as empty string/null-key)
  when left blank, except `days_to_earnings` which is explicitly `null` (matches `ws5BuildPayload`'s
  convention for the same field).
- **Payload shape** (`manualBuildPayload()`): `{ ticker, entry_price, initial_stop, qty,
  stop_basis: 'manual', meta: { source: 'manual' }, days_to_earnings, entry_date? }`. `stop_basis`
  is always the literal `'manual'` — already a valid `POS_STOP_BASIS_ENUM` fallback value, no worker
  change needed. Validates `entry>0`, `stop>0`, `stop<entry`, resulting `qty>=1`.
- **Lookup → Positions redirect**: the ticker-result view in `renderLookup()` shows "Open a position on
  {SYM} →" (`manualOpenFromLookup(sym)`), which prefills `state.manualEntry` (ticker + `resolved` from
  the already-fetched lookup data, no extra network call) and calls `switchTab('positions')`. If not
  signed in, the Positions tab's own sign-in gate handles it — the form only renders under the
  signed-in branch.
- Tests: `tests/test_pwa_manual_entry.py` (Playwright — runs in CI's `playwright-test`
  job, see `.claude/rules/branch-commit-discipline.md` § Playwright tests).

## Cutting a release ("What's New") — 3 steps, always together

The PWA's **What's New** hub reads `docs/releases.json`. Release versions use the
`YYYY.MM.DD` convention (human-scannable, monotonic, no semver to maintain). For multiple
releases on the same calendar day, append `.N` (e.g. `2026.06.21.1`, `2026.06.21.2`).
When you ship a user-facing change, do **all three** of these in the same PR:

1. **Prepend** a new entry to `releases.json` `releases[]` (newest-first) **or add to the recent
   entry on the same topic and move it to the top** (see § Writing What's New and Guide copy below): `version`
   (`YYYY.MM.DD` or `YYYY.MM.DD.N` for same-day releases), `date`, `title`, `tag`
   (`feature|fix|data|improvement`), optional
   `tab` (deep-links the entry to a tab), and a short user-facing `notes[]`; also `why`, `shots`,
   `demo`, `go`. The entry on top always carries the new `version`/`date`, so the dot fires.
2. **Update** the top-level `current` to the new `version` (this drives the unseen-update
   dot). `tests/test_guide_releases.py` asserts `current === releases[0].version`.
3. **Bump** `CACHE` in `docs/sw.js` (e.g. `finviz-v10` → `v11`) so the new shell +
   `releases.json` aren't served from a stale cache. It must end up above the default branch's
   number, and `current` above default's `current` (`check_pr_guards.py`): another PR that bumped
   to the same number merges with no conflict and no bump. `python3 scripts/dev/merge_drivers.py
   sync` fixes both when you bring default in (MERGE-DRIVERS, OPS.md § 3b).

> **Hard rule:** code change + `releases.json` entry + `sw.js` cache bump must all land in the
> same PR. Splitting them across PRs creates gaps where the feature ships with a stale cache,
> or the release dot fires before the code is live. If you catch yourself opening a separate PR
> for "just the cache bump", stop — that's the failure mode. The only exception: housekeeping
> PRs (typos, session notes, refactors) with no user-facing change skip the release surface
> entirely. Full checklist: `.claude/rules/branch-commit-discipline.md`.

**Pre-commit check**: if your diff touches `docs/index.html` with a user-facing change, confirm
`docs/releases.json` and `docs/sw.js` are also staged before committing.

> The in-app **Guide** glossary copy lives in the `GUIDE` constant in `docs/index.html`,
> copied **verbatim** from the User one-liners in `knowledge/moaty-metrics.md`. The legend
> reads the live threshold constants (`REGIME_THRESHOLD`, `ACCEL_*`, `SLOPE_*`) so it can't
> drift. If you add a metric, add its `GUIDE` entry too — the anti-drift test enforces that
> every "why this matters" link targets a real `GUIDE` id.

## Writing What's New and Guide copy (HUB-READ, owner 2026-12-14)

The owner stopped reading both: 135 release entries (8 on Dec 11 alone) and Guide details up
to 1,400 characters. Copy is for a trader glancing at a phone, not a changelog for engineers.
`tests/test_guide_releases.py` enforces the numbers below (constants at the bottom of the file).

**What's New: one entry per topic, and every bullet with its topic (WHATS-NEW-2, owner 2026-12-22).**
The owner: bullets were "packaged up with other sections in a miscellaneous fashion", and filling an
entry to 6 bullets before opening another caused "bad categorization". That rule is gone.
- **Where a bullet goes:** (1) an entry on the same topic from the last 7 days, *wherever it is in the
  list*: add it there, move that entry to the top, give it the new `version`/`date`; (2) else a new
  entry, if it's something a user would notice as new; (3) else (a lone fix or copy change) the newest
  entry, as a `Fixes:` bullet. A topic is a feature ("Rested legs", "Chart tools"), not a tab: a bullet
  about the feature's chip on Picks stays with the feature. Never put a bullet somewhere because there
  is room, and never start a grab-bag title ("X on Today; Y on charts" is two entries).
- **Tidy as you go. You may move, merge, split and reword bullets and entries** from the last ~2 weeks,
  yours or not, whenever they'd read better. The one condition: no information lost. Run
  `python3 scripts/dev/whatsnew.py`: it lists the last week's entries and pairs every bullet whose
  text changed with its closest match now; read the pairs. A superseded fact may go. A tidied entry
  with nothing new keeps its `version`; merged entries keep the newest one's. The app marks only
  bullets the user hasn't seen, so a move never shows as NEW (a rewording does if that entry is new).
- **Title** ≤ 60 chars, names the thing: "Rotation map on vs Mkt", not "Improvements".
- **Bullets** ≤ 6 per entry, ≤ 140 chars each, ≤ 4 entries per date (tests). Over 6 on one topic?
  Merge overlapping bullets, or split by sub-topic. One fact per bullet: what you'll see and where.
- **Tags:** start a bullet with one or more names and a colon: `"Picks: "`, `"Charts: "`,
  `"Picks, Morning: "`, `"Morning → Watchlist: "`. Names are the tabs (`RELEASE_NOTE_TABS`) plus
  `RELEASE_NOTE_AREAS`: **Charts** (anything on a price chart, whichever tab shows it), Guide, What's
  New, App (everywhere), Fixes. Tags open the screen and feed the topic filter. An unknown name in a
  list leaves the whole lead as plain text, and the test fails.
- **`why`** (≤ 160 chars; required on `feature` entries): the pitch, above the bullets. What the owner
  can do or see now that they couldn't, in their words. A fact about the app, not trading advice.
- **`shots`** (≤ 3; optional, use for anything visual): `{src, w, h, cap}`, plus `before` (same size)
  for a before/after slider when a screen changed. Make them with `scripts/dev/whatsnew_shot.js` (it
  prints the JSON); ≤ 90 KB each, 3 MB in all, in `docs/whatsnew/`, fetched only on tap. A new picture
  needs a new file name. **`docs/` is public: public market data only, never a signed-in screen**
  (Positions, watchlist). Open the picture and check it shows the feature, not an empty state.
- **`demo`** (optional): an id in `WN_DEMOS` that mounts the app's *real* component in the entry
  (`chart-tools` = the live SPY chart with Entry & stop open; `replay` = full-screen Replay on SPY). Don't build a look-alike; it goes stale.
  `everything` = the real ◎ card and edge lists on last night's files (`WN_TRY_STOCKS`, `WN_TRY_EDGES`, `WN_TRY_NAMES` 8). A demo
  with `inline: true` (taps only, nothing to drag) also opens inside Catch me up and on an intro slide (`WELCOME` `demo`).
- **`big`** (optional, `true`; owner 2026-12-31: "champion it, pitch it … show like before and after … an interactive view"): the
  update banner says "▶ Show me" and starts Catch me up at once. For a change that alters how he uses the app, not every feature.
  Give it a `why`, a before/after picture of the same screen, and an inline demo. Drop the flag once a newer entry sits on top.
- **`go`** (optional): the exact screen as a hash, `#themes/leaders`, `#lookup/NVDA`; beats `tab`.
- **Catch me up** plays the unseen entries (up to `WN_STORY_MAX` 6; the latest `WN_STORY_REPLAY` 3 when
  nothing is new) from the same fields: `why` and the first picture are what the owner sees first.
- **Leave out:** the why behind a bug ("the previous update stopped..."), internal names
  (`regime_short_long`, constants, phase/issue ids), exact thresholds unless the user sets or
  reads them, and examples longer than a few words. If it takes a paragraph, it belongs in the
  Guide entry, and the bullet can say "see Guide".
- **Fixes:** one bullet per entry, comma-separated: "Fixes: no false Stale after holidays, ...". A fix
  to the entry's own feature can keep the feature's tag.
- **Roll-up:** once entries are older than ~4 weeks, merge a week (or a month, once a month is
  over) into one entry titled "Week of Dec 7: ..." (or just the theme, under its month header),
  keeping the last `version` of that span; delete pictures no entry uses (test). Full pre-rewrite
  history: `knowledge/changelog/releases-full-2026-06-09_to_2026-12-14.json`.
- Notes stay plain strings, and new fields stay optional (an old app shell escapes notes as text and
  ignores fields it doesn't know).

**Guide: closed row = what it means; open = how it's worked out.**
- `oneLiner` ≤ 170 chars (shown on the closed row, clamped to 2 lines): what the number tells
  you, in words. Still copied verbatim from `knowledge/moaty-metrics.md`.
- `detail` = 1–3 bullets, ≤ 420 chars total (test): the formula in plain words and the limits
  that change how you read it. No column names, constants, phase tags or history ("replaces
  the old ..."); those live in `knowledge/moaty-metrics.md`.
- Each entry's `tabs[]` sets the chips it appears under and the "On [tab]" buttons. Metrics
  shown only on Morning cards go under `morning`.
- Facts only (root CLAUDE.md § The app shows facts): no advice. Study findings only where the
  owner said yes (run_rank, burst_3up).
- Legend: `guideLegendSections()`, one accordion per visual, tagged with its tabs. Thresholds
  read the live constants.
- **Today line (GUIDE-LIVE):** `GUIDE_LIVE` maps a metric to a getter over the latest
  industries delta rows; the opened entry shows today's highest and lowest industry (ties
  counted, not named). Add a row there when a new group-level number gets a Guide entry.

## "Start Here" intro — `WELCOME` constant and first-run carousel

The **Start Here** hub section and the first-run full-screen carousel both draw from the
`WELCOME` array constant in `docs/index.html` (defined near `GUIDE`). The two surfaces
share one content source; `renderWelcome(mode)` switches rendering between hub ('hub')
and carousel ('carousel') modes.

**Canonical copy source:** `knowledge/product-intro-copy.md` — all `body` and `desc`
strings in `WELCOME` must appear verbatim there. `tests/test_pwa_intro.py` enforces the
sync (same discipline as `moaty-metrics.md` ↔ `GUIDE`).

**First-run behavior:** on page boot, if `localStorage.getItem(INTRO_KEY)` is
not `'true'`, the carousel auto-opens. Dismissing (Skip / Get started) calls
`setIntroSeen()` which sets the key. Re-openable anytime: hub ⓘ → Start Here → Replay
intro.

**`INTRO_KEY` versioning (currently `fvt_intro_seen_v3`, `docs/index.html`):** bump the
suffix only when the intro content changes substantially enough that existing users
should see it again (e.g. a new tab added, a new slide, a major rewrite — v2 added the
Picks tab, v3 added the vs Mkt tab + the Focus-picks slide). Adding Morning and Positions
to the tour (2026-12-14) did not bump it: both tabs were already in use. Minor copy edits do **not**
warrant a bump — they don't justify re-nagging users who already dismissed it. Record
any bump as a `feat:` commit with an explicit rationale; do not bump silently. Keep this
note's version number current — it drifted out of sync with the code once already.

**Tab deep-links:** each item in the tabs-tour slide carries a `tab` field (one of the
real tab ids in `VALID_TAB_IDS`, `tests/test_pwa_intro.py`). Adding a new tab requires
updating `WELCOME` + `product-intro-copy.md` + `VALID_TAB_IDS` — the anti-drift test
will catch a mismatch.

## Functional testing with Playwright (headless, no deployment needed)

The PWA fetches CSVs from `raw.githubusercontent.com`. Playwright can **intercept those
requests** and return local fixture CSV data, so the full UI can be tested without deploying
to GitHub Pages and without live data. Before running this in a Claude Code cloud session,
read `knowledge/investigations/playwright-cloud-session-testing.md` for cloud-specific gotchas
(Chromium revision mismatch, CDN/raw.githubusercontent.com route-stubbing, glob boundary bug).

> **Since 2026-12-11** a cloud session's Chromium reaches the live app, its CDNs and
> `raw.githubusercontent.com` directly. To check what's **deployed**, just open
> `https://clarencelam2000.github.io/finviz-groups-tracker/` (Node: `require('playwright')`,
> `chromium.launch()`, no options; or the chrome-devtools MCP). For **unmerged** code, serve
> `docs/` on `127.0.0.1`: it now loads styled, with live data. Fixture interception is only
> needed when a test must control the data.
>
> **Smoke check:** `node scripts/dev/pwa_smoke.js [url]` clicks every tab and every sub-view
> (`data-view`/`data-mview`/`data-tview` buttons), runs Lookup searches, on a phone viewport, and
> reports console errors, NaN/undefined text, overflow and failed requests, with screenshots.
> Run it before a `docs/` PR (local) and after merge (live). See `.claude/rules/branch-commit-discipline.md`.

```python
# Pattern: serve the PWA locally, intercept GitHub raw CSV fetches
import subprocess, time
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    server = subprocess.Popen(['python3', '-m', 'http.server', '8080', '--directory', 'docs'])
    time.sleep(1)
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()

    # Intercept CSV fetches and return local fixture data. Use "**/filename.ext" (slash
    # immediately before the literal suffix) — "**domain**filename" silently never matches.
    page.route('**/snapshots.csv', lambda r: r.fulfill(
        body=open('tests/fixtures/sectors_snapshots.csv').read(), content_type='text/plain'
    ))
    page.route('**/deltas.csv', lambda r: r.fulfill(
        body=open('tests/fixtures/sectors_deltas.csv').read(), content_type='text/plain'
    ))

    page.goto('http://localhost:8080/', wait_until='networkidle')
    # Now assert on rendered cards, tab switching, sort behavior, etc.
    server.terminate()
```

What this lets us test: tab switching, card rendering, sort/filter, movers gainers/losers,
momentum scores, empty-data placeholders, pull-to-refresh state, search filtering — all of
it, headlessly, in cloud.
