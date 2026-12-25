## 2026-12-25 — The app's R figures on companies as they were (DATED-UNIVERSE-RERUN, EARLY-CARD-FIX)

- Every leader, Top RS and Billboard figure in the app now comes from `knowledge/dated_universe/` and the rerun leader files: 23 edges, 15 keep their gap, 6 keep a smaller one, 2 lose it. 2008–17 sits beside each Top 30 edge (`EARLY_YEARS`).
- Guide lines read the cards' constants (`_gR`, `_gN`, `_gP`), so a new constant can't leave the Guide behind. `scripts/dated_universe/to_app.py` writes the Top 30 ones; the leader ones are copies of the studies' JSON, checked by each card's test.
- Live rules and `emergence_model.json` are unchanged.
- Traps: an industry index built from daily medians of small stocks compounds bounces (rank correlation came out at 0.2+); run the dated scripts one at a time, 4 to 6 GB each; a renamed company sits in the price file twice (`aliases.json`).
- Next: LEADER-CARDS-EARLY, RESTED-UNDER-1B, CHECKS-ALL-SIX, COMEBACK-RS75, DATED-REST; then HOLD-REENTRY.
- Contains PR 736. PRs 730 and 731 also edit `docs/index.html`, `docs/releases.json` and the cache name: the second to merge runs `python3 scripts/dev/merge_drivers.py sync`.
