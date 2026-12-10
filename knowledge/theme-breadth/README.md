# Theme / industry breadth research (2026-12-10)

Research code and data snapshots behind `knowledge/theme-breadth-overheat-2026-12.md`.
**Research only:** not pipeline code, not tested, not imported by anything in `scripts/`.

| File | What |
|---|---|
| `tb_core.py` | Breadth (% above 10 SMA / 21 EMA), equal-weight basket index, thrust, broad episodes, early-thruster test. Constants at the top. |
| `fetch_finviz_themes.py` | Pulls every Finviz screener Theme (41) and Sub-theme (268) member list over plain HTTP (~20 min). |
| `finviz_themes_2026-12-10.json` | Output of the above on 2026-12-10: 953 unique tickers. |
| `hand_themes_2026-12-10.json` | 21 hand-built pure-play theme baskets (Claude's list, owner said "use your list"). |
| `industry_members_fasiha_stale.json` | 55 Finviz industries, members ≥ $1B (top 40) from the fasiha `map-sec_all.json`. Stale: 77 tickers delisted. |

Re-run sketch (from a scratch directory; bars cache ~1,700 Yahoo files, ~10 min to fetch):

```python
import sys, json; sys.path.insert(0, "<repo>/knowledge/theme-breadth"); import tb_core as tb
J = json.load(open("<repo>/knowledge/theme-breadth/finviz_themes_2026-12-10.json"))
tick = {v["label"]: [t.replace(".", "-") for t in v["tickers"]] for v in J["theme"].values()}
tb.fetch(sorted({t for v in tick.values() for t in v}))
D = {k: tb.basket_stats(tb.load(v)) for k, v in tick.items()}
DI = {k: tb.basket_stats(tb.load(v)) for k, v in json.load(open("<repo>/knowledge/theme-breadth/industry_members_fasiha_stale.json")).items()}
ep, share = tb.broad_episodes(DI); print(tb.early_thrusters(D, ep))
```

Gotchas found:
- Yahoo returns today's partial bar during market hours. Drop it for "current" readings.
- Finviz themes share mega-caps (AMZN in 21 of 41, GOOGL 20, MSFT 18, NVDA 17), so theme
  indices correlate 0.62 vs ~0.42 for industries. Remove shared names before comparing themes.
