# Widening the Closest-ETF universe (BASKET-ETF-UNIVERSE, 2026-12-15)

**Question:** do more candidate ETFs give the ~43 radar baskets with no listed Closest ETF
(r ≥ 0.8 and above SPY's r) a real one, or a closer one for baskets that already had one?

**Method:** `scripts/basket_etfs.build_payload` on the committed radar file (schema 2, mean-based
`idx`; tonight's schema-3 run uses the median, so absolute r values will move a little) with the
old ~150-name universe vs that plus ~130 candidates (equal-weight sector RSP*, small-cap PSC*,
AlphaDEX FX*, iShares IY*, KCE/IAT/KBWR, REM/MORT/REIT funds, PEJ/BETZ/AWAY, NUKZ, QTUM, AIRR,
commodity and country funds, size/style funds). Yahoo 1y daily, $5M/day floor.

**Result:**
- 273 fetched, 200 pass the $5M/day floor (73 niche funds trade less: BJK, PEJ, BETZ, EVX, all
  PSC* except PSCI, RSPC/RSPF/RSPM/RSPR, XHE, XHS, PJP, ...). Those that failed and were new were
  left out of `ETF_GROUPS`; ones already listed stay (they may become liquid).
- Baskets with a listed ETF: 122 → 125 of 176. Gained: REIT - Mortgage (REM r .98, MORT .94),
  Internet Content & Information (ARKF .84), Restaurants (RSPD .83).
- 42 baskets got a closer top ETF, mostly equal-weight or small-cap sector funds (RSPD ×5, PSCI ×4,
  RSPS, RSPT, FXU, FXH, KCE, IAT, AIRR, NUKZ). Makes sense: the basket is the median stock, so
  equal-weight funds match it better than cap-weighted XL* funds.
- Still unmatched: Advertising Agencies, Agricultural Inputs, Brewers, Chemicals, Consulting,
  Department Stores, Education, Gambling, Grocery, Lodging, Medical Care Facilities, Specialty
  Insurance, Staffing, Telecom Services, Thermal Coal, Tobacco, Waste Management, Water Utilities
  and a few more. Most have no liquid single-industry ETF in the US.

**Also changed:** equal r at 2 decimals now goes to the more-traded ETF (Semiconductors listed
XSD/SOXQ/FTXL at .99 before SOXX).
