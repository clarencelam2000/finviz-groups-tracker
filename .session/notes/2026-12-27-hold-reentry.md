## 2026-12-27 — Selling and buying back while holding a leader (HOLD-REENTRY)

- `knowledge/hold-reentry-2026-12.md`, `scripts/early_leaders_hold/reentry.py`, results in `knowledge/hold_reentry/`. Research only: no app, rule or data change.
- The industry's 200-day trend rank decides. At the buy: second-wave leaders in a top-half industry +2.9% vs QQQ over a year, −6.5% in a weak one, both halves. While holding: selling when it leaves the top half paid since 2015, not before. Buying the same name back pays only in the washout basket (19.4% a year vs 18.8% sold for good, 18.3% held, QQQ 15.6%).
- The six checks sort days on early and second-wave leaders already held, in both windows, though they didn't sort swing trades in 2008–17.
- Traps: any rule that is out half the time halves the distance to QQQ, so read the median beside a placebo with the same days out (`matched`); split by the first night before calling a rule an exit; `checklist.py` rewrites its JSON on each run.
- Contains PR 737. PR 730 adds an open HOLD-REENTRY row to the sprint: keep the done one. Next: SECOND-WAVE-GROUP, INDUSTRY-EXIT, CHECKS-ADD, EARLY-BASKET-VIEW.
