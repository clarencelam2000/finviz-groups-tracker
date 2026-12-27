## 2026-12-27 — Selling and buying back while holding a leader (HOLD-REENTRY)

- `knowledge/hold-reentry-2026-12.md`, `scripts/early_leaders_hold/reentry.py`, results in `knowledge/hold_reentry/`. Research only: no app, rule or data change.
- Sell when the stock's industry leaves the top half by 200-day trend, buy back when it returns, QQQ in between: better than holding on all four lists since 2015, and on second-wave leaders before it too. As an account inside the owner's 0.5% rule 19.4% a year vs 18.3% held and QQQ 15.6%.
- The six checks sort days on early and second-wave leaders already held, in both windows, though they didn't sort swing trades in 2008–17.
- Traps: any rule that is out half the time halves the distance to QQQ, so read the median beside the placebo (other industries' ranks); `checklist.py` rewrites its JSON on each run.
- Contains PR 737. PR 730 adds an open HOLD-REENTRY row to the sprint: keep the done one. Next: INDUSTRY-EXIT, CHECKS-ADD, EARLY-BASKET-VIEW.
