## 2026-12-23 — Reclaim study: buy the cross or the close, stocks off the list, a fairer luck test (RECLAIM-WATCH)

- Status: PR open from this branch (study, Lab section, past-undercut read shows the stop's width). Owner approved the study: "Sure proceed with the study".
- Buying the 21EMA cross made less than 3:30pm or the close (hourly bars since 2024; 9EMA and prior low about level on best-case fills); so `undercutNext` still buys the close.
- The U&R-21-BENT shuffle compared raw R gaps across cuts of very different sizes: too harsh. Corrected: 3% (app's exits), 11% (50-day exit); it didn't repeat on off-list stocks.
- Off-list reclaims pass the bar for a card. Next: RECLAIM-CARD waits for the owner's yes; NOISE-LINE-FAIR reruns two older searches with the corrected test.
- Fixed a wrong claim from #693: the past-undercut read uses the studies' exit, not their stop.
- Review: 12 findings; fixed (3:30 read by clock on 5-minute bars, best-case fills added, wording, 11–20 day row) or listed under Limits.
- Inputs (10y bars, trades.pkl, hourly and 5m bars) live in the session scratchpad only; Yahoo drops hourly bars after ~730 days.
