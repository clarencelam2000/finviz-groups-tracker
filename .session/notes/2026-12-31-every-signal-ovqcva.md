## 2026-12-31 — Everything on a stock, and every edge by name (EVERY-SIGNAL)

**Status:** PR open, waiting on the owner to merge (owner tier: app change).

**Asked:** can we go from HNGE / GKOS / PANW to every edge, near miss, rank, list, scan and study? Answer before: no, each screen joined pieces by hand and nothing checked.

**Landed**
- `SIGNALS` registry + readers in `docs/index.html` (beside the bottom-sheet code, on purpose: many Node tests lift long stretches of the file, so don't move it up): Lookup card, ◎ Everything on every chart, edge pages, index, search, Today "Your names tonight".
- Scanner switches `box`, `flags3`, `growlead`, `growquiet`, `newshares`; `scan_alerts.js --growth`.
- `tests/test_signals.py`: claims, real-data check, near rules, rule copies. Working agreement rule 23, CLAUDE.md pointer.

**Worth knowing**
- `gap_checks.json` only lists Top 30 stocks within 4 ATR of the 50-day: a missing name is not "not in the Top 30".
- The radar's `atr` is Wilder, the stack's `ext` uses a plain 14-day ATR; the sheet uses the stack's 50-day distance when there is one.
- A Live edges row can outlast its list (early leaders: 20 sessions after 5 points), so a board row always counts as on.
- Review caught: "now support" claimed +0.67R under RS 90, an old sales list showed old prices, and "on" counted entries already over. All fixed; past entries have their own count.
- Browser tests here need `PLAYWRIGHT_BROWSERS_PATH` at a scratch folder with symlinks named for the pinned revision.

**Next:** SIGNAL-NEAR-STUDY, SIGNAL-NEAR-ALERT, SIGNAL-NEAR-NIGHTLY, SIGNAL-UNCOVERED (SPRINT).

**Follow-up PR (after #784 merged on the owner's word, live checks passed):** he asked to champion the change in What's New and the
intro. Shipped: `big` entries (banner "▶ Show me" → Catch me up), the `everything` live demo in What's New, Catch me up and a new intro
slide, HNGE before/after slider, and the Lab's checklist callouts now carry the companies-as-they-were result. `INTRO_KEY` not bumped.

**Third PR, CLOSE-NAMES (he said "yes merge 785, then run the close stock study"; #785 merged, live checks passed):** `scripts/analyze_close_names.py`, `knowledge/close-names-2026-12.md`, odds on every close row (`SIG_TURNED`).
- The dated panel rebuilds in about 5 minutes now: the Hugging Face files (490 MB) download in seconds.
- Slips caught: "on before the fill" counted the fill day's own close (made buying reclaims early look like +0.3 to +0.6R). Review of #786: pullback odds counted stocks already on the list (18 → 25 in 100 at 1 point); odds rounded to tenths flattered them, so the app says "in 100"; still-on signals are slightly ahead inside the same edge, not a coin flip.
- Waiting on him: SIGNAL-NEAR-ALERT (changes the live worker), and the merge.

### Later the same day: the evening push (SIGNAL-NEAR-ALERT)
- #786 merged by the owner. He asked how the push differs from the ones we have; if it adds value, "go ahead and build it". It does: scans = whole market, levels = a price crossed in the day, gap = the open, position pushes = exits/trims/earnings. None says that a stock he owns or watches has a tested entry waiting.
- The nightly job runs twice some evenings (about 5:30pm and 11pm ET), so the worker remembers what it sent in each row's `meta.sig`. No migration.
- The replay needs `git fetch --deepen` in a cloud checkout. Dec 28-30: 6, 18 and 7 new names in the whole market.
- Next: watch the first live evening; then SIGNAL-NEAR-LOG.
