"""run_replay.py — the edge board's ten-year yardstick (scripts/edge_board_replay.py) on companies as they were (DATED-UNIVERSE-RERUN; ours).
Same rules and same code; the ranking only sees that evening's $1B+ names, the panel and the ex-leader and take-off events come from DST
(build_leader_root.py, run_leaders.sh), and the rested legs from the rested-leg study's own table on this panel (run_script.py).
Rerun: python3 run_replay.py DST RESTED_TRADES.pkl OUT.json"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

dst, rested, out = sys.argv[1:4]
os.environ["LG_ROOT"] = dst
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import edge_board as eb
import theme_radar as tr

uni = pd.read_parquet(Path(dst) / "panel" / "uni.parquet")
score = tr.rs_score
tr.rs_score = lambda C: score(C).where(uni.reindex(index=C.index, columns=C.columns).fillna(False).astype(bool))      # rs_rating ranks what this gives it
import edge_board_replay as r

T = pd.read_pickle(rested)
T = T[T.in_rs20.astype(bool)]
days = sorted({str(d)[:10] for d in T.date})
syms = sorted(set(T.sym))
di, si = {d: i for i, d in enumerate(days)}, {s: i for i, s in enumerate(syms)}
lab = {"dates": days, "syms": syms, "cols": {"sym": [si[s] for s in T.sym], "j": [di[str(d)[:10]] for d in T.date], "rk0": [1] * len(T), "leg": [9] * len(T), "rest": [9] * len(T), "spk": [0] * len(T),
                                             "vdu": [None if pd.isna(v) else float(v) for v in T.vol_dry]}}
fake = Path(out).with_suffix(".rested.json")
fake.write_text(json.dumps(lab))
real_read = Path.read_text
Path.read_text = lambda self, *a, **k: real_read(fake if self.name == "lab_trades.json" else self, *a, **k)
r.OUT = Path(out)
r.main()
