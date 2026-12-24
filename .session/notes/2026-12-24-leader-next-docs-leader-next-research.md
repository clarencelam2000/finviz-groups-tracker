## 2026-12-24 — Leader-greens next steps brought into the repo (LEADER-NEXT)

- Owner ask (2026-12-24, rule 18): every method documented, replicable from scratch, committed; no alpha lost.
- Five follow-on studies from the quant-3 channel folder `/mnt/project-files/leader-greens/next/` (account sim, dynamic
  sizing, fundamentals, chart models, tsfresh) → `knowledge/leader-next-2026-12.md`, reports and small tables in
  `knowledge/leader_greens/next/`, scripts in `scripts/leader_greens/next/` (data location `LG_ROOT`). The score study is in
  PR #720 and is linked, not copied.
- Re-checked from the repo copy: portfolio sim, sizing tables, chart tape split all identical to the channel outputs.
- New here: `fund/followup_honest_fill.py`. The fundamentals study's emergence / top-RS R used option 2's hindsight E1
  fill; on the honest prior-day-high entry, earnings-day volume keeps +0.10R (emergence) / +0.14R (RS 90+) within strata.
- Ledger rows 247–260; alpha-register, findings-index rows; sprint LEADER-NEXT-LAB, SIZING-CARD-CHECKS, EARNINGS-REACTION-LINE.
- Not told to the owner yet (the channel session tells him).
- Review pass (same day, after a fresh reviewer's findings on PR #722): the account sims and the stop-width sizing rule
  size on the E5 fill day's full low, known only at its close (72% of fills open at / above the prior low, so the low comes
  after the fill). Sized on a width known at the fill: 3+ greens 38.8% → 11–14% CAGR, all breaks 27.4% → 1–8% (QQQ 17.6%);
  the stop-width rule matches flat (MAR 0.83 vs 0.81). Lab breadth / checklist sizing hold (drop-top-3 bug fixed: it was a
  no-op on the Lab list; now MAR 0.54 / 0.44 vs flat 0.27). After-hours report-date fix in `build_fund.py` (176 quarters):
  earnings-day volume among RS 90+ names +0.14 → +0.12R, 2022–26 only. Third blend control: the hand score alone as a
  per-date rank reaches 0.768 on RS 90. Checks: `sizing/review_checks.py`, `tsfresh/seed_control3.py`; doc rows marked
  *(review)*.
