## 2026-12-11 — Autonomous sweep: picks report headline, browser-test hygiene, issue triage

**Status:** PR open on `claude/focused-turing-yl093v`; safe to close once CI is green and it merges.

**What landed:**
- **#403 (picks report):** `evaluate_picks.py --report` now leads with exMED / exNONSEL, prints a per-horizon "SPY vs median group" gap table (`benchmark_gap()`), and puts exSPY last with a flag. Real data: at h=10 exSPY −0.99, of which +0.45 is SPY beating the median group; exMED −0.42. Low-sample caveat reworded to the owner's language. README row updated.
- **PW-CI-FOLLOWUPS (1)–(4), #509–#512** (done by a subagent, reviewed here): `/watchlist` stubbed in every signed-in `_mock_worker`; repo guard checks the shard regex; stale `--ignore=` advice removed from planning docs/docstrings; new `tests/static_server.py` free-port server in every browser test except `test_pwa_focus_parity.py` (#475 touches it); Tailwind/PapaParse CDNs stubbed in `test_functional_playwright.py` (Tailwind stub = a `.hidden` rule, the intro tests need it). Verified here: 80 browser tests across 5 converted files pass; the Streamlit selector test can't start in the sandbox (fails on base too).
- **Issues:** closed #389 (test exists), #414 (capture aged out, `eval_ai --all` green), #406 (both parts resolved); closed #401/#402 not-planned (working agreement rejects intervals / "underpowered" framing); #405 got the 103-date update (emerging's edge didn't hold; leaders still 13 of ~27 slots and lag).
- **SPRINT:** stale PLAN-1, BENCH-ETF-1, AI-EVAL-EXCLUDE, WS5-2 rows moved to Done (each re-checked live).
- **Live check:** FINVIZ-GRID-WAIT fix confirmed — today's 10:05 morning run scraped 77 tickers in ~56 s.

**Needs owner:** #405 / ADR-007 slot caps — leaders hold 13 of ~27 daily slots and lag the average group (−0.89 at 10 sessions on 103 dates) while regime ranks 1–10 lead (+1.25). Trading call, not mechanics.

**Next:** after #475 merges: reword the port rule in branch-commit-discipline.md to point at `tests/static_server.py`, convert `test_pwa_focus_parity.py`. Tonight: AI-STALE-SHA first live check (EOD AI run uses the fresh snapshot).
