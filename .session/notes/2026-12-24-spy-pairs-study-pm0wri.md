## 2026-12-24 — Does "SPY lower low, stock higher low" change a trade? (RS-PAIR-STUDY, RS-PAIR-SCREEN)

**Status:** study done, PR open for the owner to merge. No app change.

- Owner said go on ideas 1 and 3, plus swing sizes, weekly candles, closes vs wicks.
- Result: not proven on Top 30 undercuts, breakouts or off-list reclaims, in 16 versions, nor as a list (Top 30 undercuts did do better on 2008–18). So no Picks mark and no Leaders screen (his go for the screen was only if the list passed).
- `scripts/spy_pairs.py` is a tested twin of the app's `rsPairs()`. Five new features in `feature_library.py` (family "spy pair").
- A strong lead (SPY breaks an old low, stock far above its own) was written down, then tried on 2008–Feb 2018 bars: failed. Those bars are new to this repo: `analyze_spy_pairs.py early-fetch`.
- Same bars, "Moves on its own": leans the same way within month and day, too noisy alone; stays. My first read ("reversed") was a calendar effect, caught by the PR review.
- Next: RS-PAIR-PLAIN, MARKS-2008 (the other live marks on 2008–2016).
