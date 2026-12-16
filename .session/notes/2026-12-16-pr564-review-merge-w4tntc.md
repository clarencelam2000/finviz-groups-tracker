## 2026-12-16 — Deep review + merge of PR #564 (undercut MA tags, RMVP tuning study)

**Status:** safe to close once PR #564 merges.

- Review: no correctness bugs; Python/JS parity and live-vs-PR render agree (AMD 10→34 markers, SPY 19→53 on 6M;
  PR's "~23" understated). Review page with screenshots: claude.ai artifact "PR 564 review".
- Owner said merge as is. Default had moved (RS-line, Picks releases): merged default into the branch,
  releases current 2026.12.16.3 (undercut bullet folded into the 12.15.11 entry), sw v168.
- Recorded the owner's ruling (undercut counts as a tag) in `knowledge/swing-style-rulings.md`.
- New SPRINT: RMVP-STUDY-REPRO, MA-TAG-DEPTH-FMT. Existing: MA-TAG-CLUTTER, UR5-HISTORY, RMVP-PICKS/TICKET/SCAN.
- Sandbox note: Python Playwright tests can't launch here (chromium_headless_shell-1259 missing); CI runs them.
