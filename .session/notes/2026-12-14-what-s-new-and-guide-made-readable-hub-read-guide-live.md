## 2026-12-14 — What's New and Guide made readable (HUB-READ, GUIDE-LIVE)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** What's New and Guide are verbose and cramped; small changes shouldn't get their own entries; set rules for later.

**Landed (one PR):**
- **What's New:** 135 entries → 8 (Dec by week, Jun–Sep one per month; notes text 59k → 3.7k chars). Full old history kept in `knowledge/changelog/releases-full-2026-06-09_to_2026-12-14.json`. Rows are accordions (dot + title + date), month headers, only the newest open. NEW marks entries newer than the seen version captured at hub open (`hubSeenBefore`, versions compared numerically, so a seen version that no longer exists still works). A note starting `"Picks: "` (labels in `RELEASE_NOTE_TABS`) renders a button that opens the tab.
- **Guide:** closed row shows label + one-liner (clamped to 2 lines); open shows ≤3 detail bullets + "On [tab]" buttons. Details rewritten (Guide text 20.7k → 11.6k chars): internal names, phase ids and stale lines removed (avg $ volume said the Focus floor was "a planned follow-up"). Six long one-liners shortened, synced to `knowledge/moaty-metrics.md`. Legend split into per-visual accordions tagged with tabs, filtered by the chip (`guideLegendSections()`); tab intro line from the Start Here tour; new Morning chip (opening_range moved to it).
- **GUIDE-LIVE (the surprise):** opened group metrics show "Today (Dec 11) · highest Advertising Agencies +10.8pp · lowest Solar −12.7pp" from the loaded industries deltas; ties are counted ("20 industries at 100%"), quadrant/map show counts, 20d high/cross list names. A name opens Lookup.
- **Start Here:** tour said "Your 8 tabs"; now lists all 10 (Morning, Positions added to `WELCOME` + `product-intro-copy.md`). `test_pwa_intro` now requires every tab instead of a count of 8. `INTRO_KEY` not bumped.
- **Rules + tests:** `docs/CLAUDE.md` § Writing What's New and Guide copy (fold small changes into the newest entry, caps, roll-up). Caps tested in `test_guide_releases.py` (title 60, ≤6 notes × 140, ≤2 entries per date, Guide one-liner 170, detail ≤3 bullets / 420 chars). Pointers in root CLAUDE.md and branch-commit-discipline.md. Two Playwright tests in `TestPWAHub`.

**Tests:** 1787 non-browser + browser files pass locally; the Streamlit lookback test still can't start in the sandbox (same on base).

Preview for the owner: https://claude.ai/artifact/LapCjVq1pEaZEW8Y8kb5Ve (source `planning/mocks/hub-read-2026-12-14/`).

**Next:** after merge, `node scripts/dev/pwa_smoke.js` on live, release should read 2026.12.14.1; open ⓘ on the phone. Each later release: fold small changes (see the new rules).
