## 2026-12-14 — Autonomous sweep: rotation map, phone tab bar, Movers overlap, copy fixes

**Status:** PR #530 open (owner merges). Safe to close once it merges.

**Found by using the live app on an iPhone 13 viewport (`pwa_smoke.js` screenshots), then built:**
- **ROTMAP (feature):** vs Mkt → Map. Each group at (long-term, recent) month-scaled RS vs SPY, the same numbers as `rsQuadrant()`, so the corners are the existing four labels. Trail 5/10/20 sessions (thinned to ~6 dots), sector chips for industries ("All" = dots only), tap a dot to highlight its trail, a strip that opens Lookup, and a "changed quadrant since <date>" list. **ROTMAP-PICKS:** sky ring on industries with picks today; "N picks →" uses `showPicksForGroup()`. Client-side from `deltaAll`, nothing stored. Example on 12-11 data: Aerospace & Defense went Lagging → Leading in 10 sessions, with 46 picks.
- **TAB-SCROLL (bug):** 10 `flex-1` tabs on 390px: labels ran together, "vs Mkt" wrapped, "Positions" was cut off. The bar now scrolls sideways and `scrollActiveTabIntoView()` brings the active tab into view.
- **MOVERS-SPLIT (bug):** with 11 sectors the top-10/bottom-10 slices overlapped, so the same sector appeared as both gainer and loser. Now moved-up / moved-down only, an unchanged count, and singular "spot".
- **COPY-PICKS-50MA:** the Picks intro claimed every name is above its 50MA. 43 of 238 weren't; the wide screener dropped `ta_sma50_pa` on 06-24, and the base filter also passes names above the 200MA. Guide/moaty `atr_ext_50` said ≤5× actionable; the app uses 4×.
- Reviewer subagent found no correctness bugs. Its three nits are fixed (the sector chip scrolls back into view, the moved list only includes groups present at the trail start, the release note wording).
- **Caught before merge:** an unescaped apostrophe in a GUIDE `detail` string was a syntax error that would have blanked the app. `check_static` (CI lint) catches it. Lesson: run `python3 scripts/check_static.py` after every edit to a GUIDE string, not only at PR time.
- Preview page for the owner: https://claude.ai/artifact/XX8Fok1MpgpGeHKYvLVryb (source in `planning/mocks/rotmap-2026-12-14/`).

**Open (tracked):** ROTMAP-LIVE (owner's read on trail zig-zag; a taste call). Industry labels overlap in a sector with 20+ industries (Industrials has 24); accepted for now.

**Next:** after merge, run `node scripts/dev/pwa_smoke.js` on the live app, check that release is 2026.12.14, and open vs Mkt → Map on the phone.
