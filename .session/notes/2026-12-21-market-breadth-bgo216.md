## 2026-12-21 — Market breadth: DeanFi advance-decline data, Nasdaq-100 washouts, Today card

**Status:** PR open (owner tier: docs/ + new workflow step). Safe to close once merged; check the first
evening `theme_breadth.yml` run writes `data/market/breadth.json` (step "Market breadth").

**Ask (owner, 2026-12-21):** deep look at DeanFi's `advance-decline/` folder, every data set, every use;
his idea: Nasdaq-100 members under their 50-day < 20 / teens / 10 as a washout. Run autonomously, report
coverage, our decisions, low-confidence items, one surprise.

**What landed:**
- `scripts/market_breadth.py` (definitions), `scripts/market_breadth_live.py` (evening file
  `data/market/breadth.json`, member refresh, DeanFi cross-check), step in `theme_breadth.yml`,
  freshness store `market_breadth`, validate_data parses `data/market/*.json`.
- `data/market/ndx_membership.csv` (jmccarrell/n100tickers, 2003→) and `sp500_membership.csv`
  (fja05680/sp500), point-in-time.
- PWA: Today → Market breadth card (`BREADTH_*`, `renderTodayBreadth`, live DeanFi S&P 500 line), Guide
  `market_breadth`, release 2026.12.21.2, sw CACHE bump. Lab section `market-breadth`.
- Research: `scripts/breadth_bars.py`, `scripts/analyze_market_breadth.py` (--build / --trades / events),
  `scripts/analyze_market_breadth_gates.py`; outputs `knowledge/market_breadth/`; study
  `knowledge/market-breadth-study-2026-12.md`; ledger rows 148–155.

**Findings:** late overheat (NDX % above 50 ≥ 80, no washout in 120) → Top 20 RS U&R −0.44R (1,261),
pdh −0.29R; washout marks the zone not the low (QQQ MAE20 −6.0%); entries within 20 sessions of a washout
+0.18R vs +0.09R, a QQQ 8%-off-high rule does as well; deeper (<10) is worse; thrust 20→60 in 15 best index
signal; no index-level sell signal from overheat; plain overheat flips positive on the radar list.

**Caches (not in git):** bars `/tmp/bcache` (lost with the container; rebuild with breadth_bars.py),
panels + trades `/mnt/project-files/breadth-study/`.

**Next:** SPRINT BREADTH-INTRADAY, BREADTH-DIVERGENCE, BREADTH-ENTRY-GATE (owner call), DEANFI-IV/FLOWS,
BREADTH-PIT-SURVIVORSHIP.

**Update 2026-12-21 (after owner yes):** PR #634 description rewritten to the template and merged; PR #635
(harness market-wide gate rules) merged after syncing default into it. Tracking issues #636
(PIT-MEMBERS-EPIC, rerun studies on dated members) and #637 (MARKET-BOTTOM-PACKAGE, breadth + DeanFi +
VIX/VIX3M) opened; SPRINT rows added; BREADTH-ENTRY-GATE marked blocked until BREADTH-LATE-OVERHEAT-CHECK.
Next: reviewer follow-up PR (late overheat on the radar Top RS list, price-only twin, harness pillars).

**Update 2026-12-21, review follow-up (BREADTH-LATE-OVERHEAT-CHECK):** `scripts/analyze_late_overheat.py`
reruns late overheat on the radar Top RS lists the app picks from (Top 30 = selector v9, Top 20) via
`analyze_picks_sources.build_sets` `live_rs_top*`, plus a price twin (QQQ RSI > 70, no 8% drawdown in 120),
dose rows and harness pillars (MAE, E-ratio 20d, summed-R drawdown, trades a month, robustness suite).
Every trade's R is rebuilt from bars and matched the list builders exactly. Result: late overheat is mixed on
the app's list (Top 30 U&R +0.23R vs +0.23R, +0.09R without one +61R trade); −0.44R holds on index members. The twin is negative on every
list, setup and exit (Top 30 U&R −0.19R, pdh −0.57R; all 6 years below the list). Study § 4b, Lab, ledger
rows 156–163, CLAUDE.md row updated; BREADTH-ENTRY-GATE stays an owner call, now pointing at the twin.
Outputs `knowledge/market_breadth/late_overheat.{md,json}`; cache `/mnt/project-files/breadth-study/overheat/`.
Reviewer subagent on PR #639: 1 must-fix (Lab chart breakout bar used the Top 20 value) + 4 should-fix ("didn't hurt" wording rested on one trade -> "mixed"; "matched" -> "also negative"; MAE counted the stop bar's low after the fill -> fixed + test; by-year numbers now printed by the script, committed JSON = what the run writes) + nits, all fixed.

**Update 2026-12-21, TWIN-SWEEP (owner ask: monotonic tests of the twin's settings):** PRs 639 + 640 merged
(640 carried the review fix commit that missed 639's merge). `scripts/analyze_overheat_twin_sweep.py` crosses
QQQ RSI 55–80 × calm 0–250 sessions × drop 6–12% × radar Top 10/20/30/50 with a circular-shift noise line.
Breakouts: worse step by step as RSI rises on every Top N (clears noise at RSI 65–75 / calm 30–120 on
Top 30; calm length matters mainly at Top 20/30); U&R negative from RSI 60 up but noisier. Study § 4c; outputs `knowledge/market_breadth/
twin_sweep.{md,csv}`. Rested leg: twin covers 2 of 522 Top 20 RS label trades; plain QQQ RSI > 70 covers 50, −0.29R vs +3.65R (low confidence). Outputs `knowledge/market_breadth/rested_twin.md`.

**Update 2026-12-21 15:54 UTC (owner):** wants the twin in the app as more than a fact line. Thread proposed the
fact / more-than-fact split and a "shift left" reading (graded ladder from RSI 60–65, shown on Morning, pre-close
and Picks); waiting on his confirmation before a mock. Why the twin barely overlaps the rested leg (checked):
rested-leg trades cluster in post-correction rebounds (2020 101, 2025 104, 2026 92 trades; twin on 0 sessions in
2025–26, 2020's twin sessions were Jan–Feb pre-crash); ~16 overlaps expected if independent, 2 seen (ACMR Feb 2020);
RSI > 70 rested trades came a median 48 sessions after an 8% QQQ drop. Committed as `rested_overlap()` in
`scripts/analyze_overheat_twin_sweep.py`, output at the end of `knowledge/market_breadth/rested_twin.md`.

**Update 2026-12-21 17:42 UTC (owner):** "shift left" = process: future sessions decide at study time how a
finding shows in the app. He confirmed the restatement ("yes you got it nice", inferences "mostly good"), added
the Thaddeus Young test (cherry-picked / unclear-direction / random-mix stats can't be fact lines; "Either it
makes it as more than fact line or it doesn't go on the app at all"; RS is the opposite), the billboard idea,
tap targets on fact lines, and a top detector. Done in PR #641: working agreement rule 15, CLAUDE.md § facts
rewritten around it, harness § 4 App display section, owner-question patterns 20–21, the study's App display
section (§ 4c, the twin as first case), issue #646 (TOP-DETECTOR), sprint rows FACT-BAR, TOP-DETECTOR,
BILLBOARD, FACT-TAP, FACT-AUDIT, TWIN-DISPLAY. Open owner question: whether the billboard ever says "hold off" /
"size down" (his rule bars sizing copy; our pick: no, until the cluster count is tested).

**Update 2026-12-21 18:13 UTC (owner):** billboard tags name the reading, not a verdict ("st overbought doesn't
really make sense to call a top"); he wants more tags (short-term overbought / oversold to start), what to do with
signs that fit no tag, tags and counts on the board; "No it shouldn't say hold off or size down. At least not
yet." Situational reads like "short term overbought" are what he infers from (he shared a trader's post reading
breadth as little edge for new longs after 3 up days; added to #646 as a claim to test). Done: rule 15 billboard
text, BILLBOARD sprint row, issue #647 CHIP-MEANING (chips/markers he can't read; holds FACT-AUDIT and FACT-TAP),
#646 comment.

**Update 2026-12-21 18:25 UTC:** owner said "Merge": PR #641 merged (873ffa6b), FACT-BAR rule checked on default.
Mock of the twin card and billboard made as a canvas artifact (three phone screens, example day 2024-07-10:
QQQ RSI 79.6, 0.0% below its high, 172 sessions since an 8% drop, twin on 6 sessions); source committed in
`planning/mocks/twin-billboard-2026-12-21/`. Next: owner's look at the mock, then the TWIN-DISPLAY build (data:
add QQQ RSI / % off high / sessions since an 8% drop / twin state to `data/market/breadth.json` or
`market_state.json`, both derived; no ground-truth CSV change).
