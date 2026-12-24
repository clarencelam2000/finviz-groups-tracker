## 2026-12-24 — Does "SPY lower low, stock higher low" change a trade? (RS-PAIR-STUDY, RS-PAIR-SCREEN)

**Status:** study done, PR open for the owner to merge. No app change. One decision open: OWN-MOVES-2008.

- Owner said go on ideas 1 and 3, plus swing sizes, weekly candles, closes vs wicks.
- Result: no edge on Top 30 undercuts, breakouts or off-list reclaims, in 16 versions, nor as a list. So no Picks mark and no Leaders screen (his go for the screen was only if the list passed).
- `scripts/spy_pairs.py` is a tested twin of the app's `rsPairs()`. Five new features in `feature_library.py` (family "spy pair").
- A strong lead (SPY breaks an old low, stock far above its own) was written down, then tried on 2008–Feb 2018 bars: failed. Those bars are new to this repo: `analyze_spy_pairs.py early-fetch`.
- Same bars, "Moves on its own" (live since today): opposite sign on the Top 30. Left in the app; owner decides.
- Next: OWN-MOVES-2008 (owner), MARKS-2008 (run the other live marks on 2008–18).
