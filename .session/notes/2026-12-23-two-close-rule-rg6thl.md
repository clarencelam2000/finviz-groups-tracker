## 2026-12-23 — Two-close exit dropped; long tails reworded

**Status:** see the PR; safe to close once merged and the positions worker deploy is green.

**Landed**
- TWO-CLOSE-RULE (owner approved): `TWO_CLOSE_EXIT` 2 → 999 (off) in `worker-positions/src/advance.js`, the PWA mirror and the Python port. Applies to held trades through the default. No count and no `caution` event while off. `2` still works per position (`meta.config`).
- The Top RS preset now equals the standard rules, so the ticket offers Standard or the 20-then-50 switch, and new trades send no preset. Older trades that carry it still read right.
- `ENGINE_RULES=v1` includes `TWO_CLOSE_EXIT: 2`, and `knowledge/picks-sources/engine10y.py` pins 2, so published studies rerun to their numbers. In `analyze_entries_exits.py`, `eng` stays the rules the study tested; the live ones are `eng_no2c`.
- Long tails (owner: "stop framing long tails as some big issue"): study doc and Lab section reworded, rule 7 of the working agreement and root CLAUDE.md updated.

**Next:** chart features (owner's ask); study leftovers on SPRINT: U&R-21-BENT, RECLAIM-WATCH, RECLAIM-INTRADAY.
