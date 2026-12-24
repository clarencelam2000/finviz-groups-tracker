# Bottom timer task (u23e0bd8ce88d455bf23f22bfb8c45524)
Ask: Clarence's own words: build our own version of TradeBeacon Omega Bottom Timer from his 3 screenshots; hillclimb autonomously; cross-compare with dates/signals in images. Research only.
Files: /mnt/project-files/bottom-timer/{code,data,results}. Markers read from charts: data/his_markers.csv (pixel calibration vs SPY, +-2 bars).
Data: FRED blocked (403) -> credit = HYG/JNK/LQD/EMB vs IEF total-return ratios via yfinance. Yahoo ETF bars lag a day vs indices.
Round 1 (train 2008-16, test 2017-26): best truth model test F1 0.70; simple rules ~0.5; random ~0.2. Fitting Omega dates 2015-21 does NOT generalize to 2022-26 (0.2-0.4).
His Omega markers vs hindsight bottoms 2017-26: precision 1.0, recall 0.5, fwd60 +13.7% (but marketing chart, possibly selected/repainted).
Round 2: robust objective (1991-2016, 3 subperiods + fwd20 t-stat) and hybrid (robust + Omega match). Then tops.py.
Rounds 3-6: major (best, test F1 0.64, ens top10 30% vote), wider bounds no gain (plateau). Tops: no edge (0.21 vs 0.27 random).
Main OOS: 25 sig, fwd20 +2.3% (84%) vs +1.1% base, fwd60 +2.6% vs +3.2% base. Matches 8 of 11 Omega dates within 10 bars; misses Jun 22, Oct 22, Dec 26.
Current (Dec 18): all 10 main members armed and would fire on Dec 17-18 bounce, but ensemble cooldown from Nov 11 signal blocks until ~Dec 24. Omega-style 3/10 vote (needs 5).
README.md has decisions + confidence. Task shown ready to mark done after report.
Dec 19 03:57 UTC: he asked for more detail (enough for another Claude to review/replicate) + a firm-style deck.
Made: Claude Doc https://claude.ai/artifact/8DHERGU6m5SJ7wBQaUYqgg (12 sections) and Slides deck https://claude.ai/artifact/SHAYeUvfqFsEa5fM5zGz4y (14 slides; sources in bottom-timer/deck/). Added stats.py (significance) and feature-group runs (credit only 0.62, vol only 0.35). No Chromium here, so no slide preview.
Dec 19 06:03 UTC round 2 ask (his words, summarized): zip for another Claude; rethink what we optimize (he doesn't DCA: drawdown, opportunity cost, max/median/avg/min gain/loss); get reviewers; keep going autonomously; stop at low confidence, wall, breakthrough or need.
Done: zip /mnt/project-files/bottom-timer-handoff.zip (v2 incl. reviews). 3 reviews in bottom-timer/reviews/. VERIFIED: random weights w/ tuned params -> test F1 median 0.66 (same as model); price-only rule dd>=5% & +3.4% off 5d low -> F1 0.74, 10/11 Omega. Grid of price rules 0.30-0.74. Regime-matched null p~0.14 (reviewer). So round-1 "p<0.001 / credit carries it" claims don't hold; doc+deck need correcting.
Next: switch-lift test on U&R setups across 13 ETFs: does credit/vol filter add lift over price-only rule? walk-forward, freeze 2023-26 holdout.
