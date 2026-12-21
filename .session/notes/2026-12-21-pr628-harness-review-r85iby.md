## 2026-12-21 — Review of PR #628 (metrics harness) and fixes

Status: fixes pushed to `claude/stockbee-v2-harness`; rerun pending (STOCKBEE-V2-RERUN).

- Review: the harness fits the working agreement (managed R decides; § 5 maps the rule conflicts). Problems found:
  § B gated § C on |NW t| ≥ 2 (contradicts harness § 5 / rule 4); the worked example's R sets didn't pass
  years/dates (§ 4 rule); % return sets got R tail fields by default; `ev()` vs `distribution()` key names differ.
- Fixed: t no longer a gate (sign in both halves only); § F R sets pass years/dates; % sets `tail_r=()`;
  name map added to `knowledge/eval-metrics-harness.md` Pillar 1.
- Not run here: the script needs `bars10y` + `rl_trades.pkl` (project files folder, not in this container).
  Headline numbers can't move (same trades, same formulas); § C may add a pair; JSON gains halves/streak.
