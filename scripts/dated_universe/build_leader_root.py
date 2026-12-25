"""build_leader_root.py — a copy of the leader-study folder that runs on companies as they were (DATED-UNIVERSE-RERUN, 2026-12-25; ours).

Copies scripts/leader_greens into $DST with every study path pointed at $DST, writes the panel from patch.panel(arm, window) in the study's own format,
and changes lg_core.base() in two places only: a name is liquid only on days it was worth $1B+ (panel/uni.parquet), and RS is ranked among those names
(a name outside gets the rating it would have had, so an ex-leader that sank keeps a reading). Then the study's scripts run unchanged.
A name that stopped trading is carried at its last price, so a trade in it ends there instead of dropping out.
Rerun: python3 build_leader_root.py dated|today pub $DST ; then run_leaders.sh $DST"""
import json
import os
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import ROOT, panel

SRC = ROOT / "scripts" / "leader_greens"
STUDY = "/mnt/project-files/leader-greens"
BASE_OLD = '''    D["liq"] = (D["DV50"] >= LIQ_DV) & (C >= LIQ_PRICE)
    D["RS"] = rs_rating(C)
'''
BASE_NEW = '''    U = pd.read_parquet(PANEL / "uni.parquet").reindex(index=C.index, columns=C.columns).fillna(False).astype(bool)
    D["uni"] = U
    D["liq"] = (D["DV50"] >= LIQ_DV) & (C >= LIQ_PRICE) & U
    sys.path.insert(0, str(REPO / "scripts" / "early_leaders_hold"))
    from signals import rs_rank
    D["RS"] = pd.DataFrame(rs_rank(C.to_numpy(np.float32), U.to_numpy()).astype(float), index=C.index, columns=C.columns)
'''


def main(arm, window, dst):
    dst = Path(dst)
    for a, b in ((".", "code"), ("opt2", "opt2"), ("opt3", "opt3"), ("opt4", "opt4"), ("opt5", "opt5"), ("score", "next/score"), ("edges", "next/edges")):
        (dst / b).mkdir(parents=True, exist_ok=True)
        for f in (SRC / a).glob("*.py"):
            t = f.read_text().replace(STUDY, str(dst)).replace('REPO = Path("/home/claude/finviz-groups-tracker")', f'REPO = Path("{ROOT}")').replace("/tmp/edges_cache_D.pkl", str(dst / "edges_cache_D.pkl"))
            if f.name == "lg_core.py":
                assert BASE_OLD in t
                t = t.replace(BASE_OLD, BASE_NEW)
            (dst / b / f.name).write_text(t)
    P = panel(arm, window)
    F, uni = P["F"], P["uni"]
    p = dst / "panel"
    p.mkdir(exist_ok=True)
    for k, n in (("c", "close"), ("o", "open"), ("h", "high"), ("l", "low"), ("v", "volume")):
        x = pd.concat([F[n], pd.DataFrame({s: P["ix"][s][n] for s in ("SPY", "QQQ")})], axis=1)
        if k == "c":
            c = x.ffill()
        x = x.fillna(0) if k == "v" else x.where(x.notna(), c)      # flat at the last close once trading stops
        x.to_parquet(p / f"{k}.parquet")
    pd.concat([uni, pd.DataFrame(True, index=uni.index, columns=["SPY", "QQQ"])], axis=1).to_parquet(p / "uni.parquet")
    g = {}
    for s, i in P["ind"].items():
        g.setdefault(i, []).append(s)
    (p / "industry_members.json").write_text(json.dumps({"industries": g}))
    lg = Path(os.environ.get("LG_ROOT", STUDY))
    for f in ("theme_members.json", "vix.parquet"):
        shutil.copy(lg / "panel" / f, p / f)
    print(arm, window, F["close"].shape, "members a day", int(uni.sum(axis=1).median()))


if __name__ == "__main__":
    main(*sys.argv[1:4])
