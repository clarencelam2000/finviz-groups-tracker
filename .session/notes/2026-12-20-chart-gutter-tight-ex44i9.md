## 2026-12-20 — Price chart: tighter gutter, high/low labels back left (PC-GUTTER-TIGHT)

Status: PR open; safe to close once merged. Owner was shown both layouts and asked to pick.

Landed: gutter tags right-align to the plot edge (= range pills' edge, measured 365px both); `PC_GUTTER_REM` 2.6 -> 2.1. New `PC_AXIS_SIDE` ('left' default = view high/low in the plot's top/bottom-left corners; 'gutter' = under the RMVP/last tags in the right strip).
Next: if owner prefers the gutter layout, flip `PC_AXIS_SIDE` to 'gutter' (one word). Not run yet: full `pwa_smoke.js` (CI runs it on the PR).
