## 2026-12-10 — PR #482 review + merge (PICK-FILTERS-MORE)

Status: safe to close.
- Reviewed #482 (earnings / MA-distance / Focus ≥ filters). Checked: `parseEarningsInfo` always returns a numeric `daysUntil` (no null>=0 trap), Focus is scored once on the pre-filter pool and reused by the filter, badges and ranking, Morning re-derives distances on the live row. CI green. Squash-merged.
- SPRINT: PICK-FILTERS-MORE → Done; new PICK-FILTERS-NEXT backlog lists next filter candidates (group/sector, overhead, price, bucket), waiting on the owner's pick.
