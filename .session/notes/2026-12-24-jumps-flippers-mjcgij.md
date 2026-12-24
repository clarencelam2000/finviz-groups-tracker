## 2026-12-24 — Links that land wrong, more chart flippers

- Status: see the PR; safe to close once merged and the live smoke is clear.
- **JUMP-TO:** `openLab()` scrolled once, with the title behind the sticky header, and the trade files then grew the open findings above it (368px off in a repro with a 1.5 s delay; Chromium's scroll anchoring hides part of this, iPhone Safari has none). Every page-level jump now uses `jumpTo()`; `switchTab(tab, true)` for links. Same bug fixed on Radar waves / groups, Participation thrust names, Morning's status row (it also stuck behind the header), the trade form, and links into Themes / Picks / Positions that opened at an old scroll position. The Guide's ⓘ links were checked and were fine.
- **LAB-FLIP:** decks listed in `docs/CLAUDE.md` (`CARD_CHART_SRC_KEY` row). Past trades and examples use Lab's own trade viewer, which already had ‹ ›.
- Running the browser tests in cloud: Python playwright 1.66 wants browser revision 1260, the image has 1243. Symlink `chromium_headless_shell-1260` to it in a scratch folder and set `PLAYWRIGHT_BROWSERS_PATH`.
- Review (PR #705) fixed: the trade form jump targets `#manual-form` (its price box had the ticker behind the header), Lookup decks rebuild on tap (`deck.live`), repeated tickers in a deck count once when marked, and a scroll without a touch ends the hold.
- Next: FLIP-MORE-2 (SPRINT). Owner to confirm the Lab link on the iPhone.
