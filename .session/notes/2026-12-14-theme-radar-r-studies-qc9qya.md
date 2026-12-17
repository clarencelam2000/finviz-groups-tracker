## 2026-12-14 — Theme radar tail / R test ported to scripts + Picks ⚡ wave chip (THEME-RADAR-TAILS step 1, THEME-RADAR-PICKS)

**Status:** PR #539 open (owner merges, touches `docs/` → owner tier). Safe to close.

**Owner corrections this session:** (1) judge the scans on the tail, not pp; (2) tight stops are the point, not "fake tails". The low-of-entry-day stop (unclamped) is now the main read; the working agreement rule 7 says so (both radar R tests had floored or sidelined tight stops).

**What (2):** changed: with the low-of-day stop the plain fast scan ties the top-N baseline (−0.29R vs −0.27R) and loses to random liquid names (−0.08R); with a 1-ATR stop it beat the baseline. Fresh burst holds under both stops (+0.50R, 10R+ 4.3% vs random 2.4%; same-date vs a lone burst +0.28R). Edges are tail-driven: median per-date difference ≈ 0, 40–51% of dates positive.

**Picks chip (owner yes):** "⚡ wave M/D" on a Picks row when the pick's industry started a burst wave ≤5 sessions ago (`radarGroupWave`, same rule as Today's "New burst waves"), neutral, display-only, Guide `group_wave` synced to moaty-metrics. Release 2026.12.14.7 (folded), sw v145. No picks qualified on the 12/11 data, so the chip shows nothing until one does. Tests `tests/test_pwa_group_wave.py` (3 Node + 1 Playwright).

**Sandbox:** browser tests ran after symlinking `/opt/pw-browsers/chromium_headless_shell-1259` → `-1243` (not committed).



**Why:** owner review of PR #538: the study judged the article's scans by pp average return; swing trading is paid by the tail. A parallel session got the same correction, ran a scratch "hottest name" R probe + 10y rerun, added working-agreement rule #8 and merged with #538. This session's work was rebased onto that and folded in, not duplicated.

**Landed:**
- `scripts/analyze_radar_tails.py` + `tests/test_analyze_radar_tails.py` (7 tests): every scanned name as a trade (close of t+1, 1-ATR or low-of-day stop, 21EMA exit, 60-session cap, 0.02 ATR slippage, R uncapped), top-N baseline + random control, regime split, group tail capture (recall / lift), `--picks`.
- Study doc § Follow-up gets a "Ported script" subsection. Fast scan +0.01R / 1.6% at 10R+ vs −0.13R / 0.9% for the same burst alone. Same-date paired: +0.17R for group company, while fresh burst's extra is mostly the day (+0.05R paired, agrees with the probe). Surge clusters show no extra tail. Picks in a new wave −0.04R vs −0.33R, 3× the 5R+ rate. Fresh burst lift 1.21 as a group alarm; plain burst day 0.78.
- README constants table, CLAUDE.md row, SPRINT THEME-RADAR-TAILS → in progress (step 1).

**Gotchas fixed while testing:** a run's start took the first of tied lows; "a run starts after the fire" penalised scans that fire just off the bottom (precision now = fire lands in the early window). Low-of-day stops are under 0.25 ATR ~30% of the time → fake 100R+ tails, so not used for conclusions.

**Next:** rest of THEME-RADAR-TAILS (narrow themes, top-1 in-play theme, probe-then-add, longer holds); THEME-RADAR-PICKS ("group new wave" now supported on pp, probe and this test).


---
## 2026-12-14 — Theme radar three-stage study on 10 years of daily bars (THEME-RADAR-STAGES)

**Status:** safe to close once PR #539 is reviewed. Research only, no app change in this step.

**What landed (PR #539, same branch as the ⚡ wave chip):**
- `scripts/analyze_radar_stages.py` + `tests/test_analyze_radar_stages.py` (11 tests). The owner's framing: a group flag says where to look; stage 2 = which stock (MA distance incl. up to 1+ ATR under, ATR3/ATR14, $ volume tier, group rank, distance to 52W high); stage 3 = setup (PDH break, U&R of prior low / 10 EMA / 21 EMA / 50 SMA) and exit (10/21/50 trail). Every trigger is its own lot. Per-year results.
- Results in `knowledge/theme-radar-study-2026-12.md` § Three-stage study. Headline: burst-day / fresh-burst groups have more members giving a 3R+ trade within 20 sessions (+4.8 / +3.6pp vs unflagged, positive every year 2017–2026); surge5, slow trigger, Bonde 3+ only in 2025–26. A random trade inside a flag is no better than outside. U&R setups ~1.8× the 10R+ rate of a PDH break. 50 SMA exit = fattest tail.

**Data reuse:** the 10-year Yahoo cache is in gitignored `exports/bars_10y/` (547 MB, 2,307 names) and the trade table in `exports/bars_10y_trades.csv.gz` (173 MB). Both go when the container does. A refetch takes ~6 min (4 workers, polite pace): `fetch_one(sym, rng="10y", cache_dir=Path("exports/bars_10y"))` over the industry + theme member list. Not persisted: ADR-015 keeps daily bars out of the repo.

**Next:** THEME-RADAR-STAGES follow-ups in SPRINT.md.

**Run 2 (same session, owner: "Sure let's do it" + article screenshots):** stage 2 by year and in pairs, plus the article's traits as features: `lin20` (signed R² of 20-day log closes), `er20` (efficiency ratio), `worst5`, `range5`, `x10s`, `rs20_gap`, `adr`, breadth (NH−NL, SPY > 50 SMA), follow-through (`gbursts20`). Trade floor lowered to $15M/day. Pairs ranked by the worse half against a shuffled noise line (floor 0.128R). Only two pairs clear it, both 50 SMA U&R (with ≥ 1 ATR above the 10 SMA, or with 7+ group burst days). Linear / strong-vs-group / near-high carry fatter 10R+ tails but worse averages in most years. Breadth on: fatter tail, not a better 21 EMA average. Trade table saved to `exports/bars_10y_trades.pkl` (3.4M trades) for reruns with `--trades-in`.

**Run 3 (owner "Yes please"): probe-then-add as one position** — `scripts/analyze_radar_position.py` + `tests/test_analyze_radar_position.py` (7 tests). 26,435 positions over 10 years. Playbook R per unit of risk +0.064 (21 EMA) / +0.095 (50 SMA) vs +0.043 / +0.038 for one full-size entry; beats it in 4/10 and 6/10 years (wins in big-theme years, loses less in 2018/2022). Sensitivity: cut session and add count don't matter much; the follow-through bar does (3 burst days peaks; 2 or 4 ≈ no gain). Results in the study doc § Probe, then add.

**Run 4 (owner: "group participation, several ways; better follow-through; better orderliness; definitions matter")** — new `scripts/radar_measures.py` (one written definition per measure: 10 group participation/strength/money-flow measures, 13 orderliness measures with speed and noise separated, 9 follow-through gates × 3 thresholds), `scripts/analyze_radar_measures.py` (where to look by group-measure quintile; per-trade quintiles + pair cuts vs the noise line; follow-through gates in the position sim), `tests/test_radar_measures.py` (12 tests). `simulate_position` now takes a boolean gate or a count; `search_cuts` takes `conds_fn`. Findings (facts only, study doc § Definitions… run 3): participation adds a little to burst days and doubles the 10R+ tail; participation-based follow-through ≥ burst-day count and smoother across thresholds; price-based follow-through (basket up, stock up X ATR) is worse than no gate; `lin20` was ~a speed number (ρ 0.98 with slope); the orderly traits that carry the tail are few support breaks, shallow pullbacks, quiet down days, not low chop. Rerun: `python scripts/analyze_radar_measures.py --bars-cache exports/bars_10y --trades-in exports/bars_10y_trades.pkl --json OUT` (~25 min, parts 2 and 3 can run in parallel with `--parts`). Next: owner reads the run-3 tables; nothing for the app unless asked.

**Rebase note (2026-12-14):** #543 (another session) merged its own Picks ⚡ wave chip (`pickWaveStart`, release .9 / sw v147) first, so this PR dropped its chip, Guide entry and `test_pwa_group_wave.py` and now carries research only (no `docs/` change).
