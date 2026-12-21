## 2026-12-21 — Lab tab page error (issue #643, LAB-NOTES-STR)

**Status:** safe to close once the PR is merged and the live smoke check passes.

**What happened:** the Market breadth section added to `data/research/lab.json` (PRs #634/#640)
had `notes` as one string, not a list. `labSectionHtml` called `sec.notes.map`, threw, and the
whole Lab tab rendered nothing (smoke check: `pageerror sec.notes.map is not a function`).
`validate_data.check_lab_shape` never checked `notes` or `paras`, so CI let it through.

**What landed:**
- `docs/index.html`: new pure helper `labList(v)` (list as-is minus null/empty; a non-blank string
  → one item; anything else → none), used for `paras` and `notes` in `labSectionHtml`.
- `data/research/lab.json`: Market breadth `notes` split into a 3-item list (same words).
- `scripts/validate_data.py`: `paras` / `notes` must be lists of strings (the old file now fails).
- Tests: `test_check_lab_shape_schema2` (+4 asserts), `test_lab_section_takes_string_notes_and_paras`.
- Release: folded one fix bullet into 2026.12.21 (→ 2026.12.21.3), CACHE v217.

**Verified:** Node render of the real lab.json: old code throws, new code renders all 19 sections
(old and new data). Local browser smoke not run (no Chromium in this container; downloads blocked);
CI `pwa_smoke.yml` runs it on the PR and on the live app after merge.

**Next:** none.
