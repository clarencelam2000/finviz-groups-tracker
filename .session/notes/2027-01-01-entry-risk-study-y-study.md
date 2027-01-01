## 2027-01-01 — Entry risk study (ENTRY-RISK): earnings landmine and same-bet Picks

**Status:** research-only PR; owner said to merge it once done (2027-01-01).

- Landed: `knowledge/entry-risk-2027-01.md`, scripts in `scripts/entry_risk/` (run outside the repo on a frozen yfinance panel of 2,153 listed US stocks),
  SEC 8-K item 2.02 dates in `knowledge/entry_risk/sec_8k_item202_dates.csv.gz` (reuse them; don't refetch), plans and results JSON beside them.
- Finding: report due within 15 days → 5.37% of breakouts gap 1.5R+ through the stop vs 0.96%; 2.6R average when it happens. A 3-input rule matches a 13-input model; no skill without earnings.
- Same-bet badge: not built (owner "Maybe not yet then"); lift 1.19 on v4–v10 over 11 dates.
- Next: EARN-LANDMINE (app wording needs his look). 2025–26 still unread for this study.
