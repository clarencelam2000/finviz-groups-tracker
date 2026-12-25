"""edge3_themes.py — group-level dose of the 200-day slope rank for Finviz THEMES (vs industries), weekly 2018-2026.
Ours. Theme lists are today's (curated with hindsight: names that ran are more likely to be in a theme), so treat theme
numbers as upper bounds. Rerun: python3 -I edge3_themes.py (~20 s)."""

# Repo copy (2026-12-24, LEADER-EDGES): paths go through LG_ROOT (default /mnt/project-files/leader-greens, the study's
# folder); the repo's scripts/leader_greens (lg_core.py) and this folder are on sys.path, so the scripts run from a checkout
# once LG_ROOT holds the panel (panel/*.parquet) and the opt2 / opt3 / opt4 outputs. Outputs go to $LG_ROOT/next/edges.
import os as _os, sys as _sys  # noqa: E401,E402
LG_ROOT = _os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")
_sys.path[:0] = [_os.path.dirname(_os.path.abspath(__file__)), _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".."),
                 LG_ROOT + "/code"]

import numpy as np, pandas as pd, json
gi = pd.read_parquet(LG_ROOT + "/opt3/gidx.parquet"); gi.index = pd.to_datetime(gi.index)
out = {}
for kind in ("I:", "T:"):
    x = gi[[c for c in gi if c.startswith(kind)]]
    s200 = x.rolling(200, min_periods=200).mean(); sl = (s200 / s200.shift(21) - 1) * 100
    rk = sl.rank(axis=1, pct=True); dec = np.ceil(rk * 10).clip(1, 10)
    dates = [d for i, d in enumerate(x.index) if d >= pd.Timestamp("2018-01-02") and i % 5 == 0]
    rows = {}
    for h in (63, 126):
        f = x.shift(-h) / x - 1; xs = f.sub(f.median(axis=1), axis=0) * 100
        st = pd.DataFrame({"dec": dec.loc[dates].stack(), "xs": xs.loc[dates].stack()}).dropna()
        st["half"] = np.where(st.index.get_level_values(0).year <= 2021, "h1", "h2")
        st["year"] = st.index.get_level_values(0).year
        rows[h] = st.groupby("dec").xs.mean().round(2).to_dict()
        rows[f"{h}_halves"] = st.groupby(["half", "dec"]).xs.mean().unstack(0).round(2).to_dict()
        rows[f"{h}_top_minus_rest_by_year"] = st.groupby("year").apply(lambda d: d["xs"][d.dec == 10].mean() - d["xs"][d.dec < 10].mean()).round(2).to_dict()
        rows[f"{h}_top2_minus_rest_by_year"] = st.groupby("year").apply(lambda d: d["xs"][d.dec >= 9].mean() - d["xs"][d.dec < 9].mean()).round(2).to_dict()
    out["industries" if kind == "I:" else "themes"] = rows
json.dump(out, open(LG_ROOT + "/next/edges/edge3_themes.json", "w"), indent=1, default=str)
for k, v in out.items():
    print(k, "63:", v[63]); print("   126:", v[126]); print("   top-rest by year 63:", v["63_top_minus_rest_by_year"]); print("   halves63", v["63_halves"])
