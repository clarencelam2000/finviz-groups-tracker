## 2026-12-31 — Rested legs and take-offs on companies as they were, and the positions worker's deploy repaired

**Status:** PR #783, ready, waits for the owner's merge. Earlier rounds: `2026-12-30-gap-trade-dated-l887dr.md`.

- **#781's deploy failed after its merge**: my `wrangler.toml` edit put a second `[vars]` in the file. The old worker kept running, but the 9:20 / 9:35 gap alerts and the worker logs are not live until #783 merges. Fixed, and `tests.yml` dry-runs each worker's deploy. After the merge: check the Deploy Cloudflare Workers run.
- **EDGES-DATED-REST** (`knowledge/rest-takeoff-2026-12.md`): quiet rested legs +1.06R (194) since 2018, heavy −0.27R; the card said +6.47R / +0.78R. Take-offs add nothing over equal RS. The Nasdaq zone holds on RS ranks 51–100, where it had not been tried: +0.26 / +0.42 / +0.61R vs about 0.
- **YARDSTICK-DATED**: `backtest.json` is rebuilt with `edge_board_replay.py --dated`. A plain run puts today's companies back: don't commit one.
- Live edges now runs in the order of R in the zone; the rested card is about half as long.
- First scheduled `gap_checks` run (Dec 30 close) was good: QQQ 11.9% below its high, the turn ended Dec 29.
- **Next:** GAP-PUSH-LIVE (first morning with the bell on), ZONE-LIVE, RESTED-SMALL, ZONE-WIDE (ideas).
