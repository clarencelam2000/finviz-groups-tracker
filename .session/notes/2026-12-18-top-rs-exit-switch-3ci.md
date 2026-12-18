## 2026-12-18 — TOP-RS-EXIT-SWITCH (20SMA close until +5R, then 50SMA)

Status: built and committed locally, NOT pushed, no PR, migration NOT applied to prod.
Landed: `migrations/0008_peak_r.sql` (positions.peak_r); advance.js `EXIT_SWITCH_R` + `peak_r` tracking; sweep.js persists peak_r;
parity fixture (switch cases) + Python `_manage_engine` port (`ENGINE_EXIT_SWITCH_R`, `TOP_RS_SWITCH_PRESET`); PWA 3-way exit-rule choice on the
Top RS ticket + Positions card label; README / worker-positions README+CLAUDE / docs CLAUDE docs; release folded into 2026.12.18.1, sw.js v186.
Next: owner applies `wrangler d1 execute finviz-positions --remote --file migrations/0008_peak_r.sql` BEFORE the worker deploy; open PR; run pwa-check + Playwright CI.
