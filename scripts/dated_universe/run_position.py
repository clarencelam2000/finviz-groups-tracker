"""run_position.py — the Positions line's health table (scripts/leader_greens/position_health.py) on companies as they were (DATED-UNIVERSE-RERUN; ours).
Same code; the ranking only sees that evening's $1B+ names. Rerun: python3 run_position.py DST OUT.json   after build_leader_root.py. ~2 minutes, 4 GB."""
import os
import sys
from pathlib import Path

import pandas as pd

dst, out = sys.argv[1:3]
os.environ["LG_ROOT"] = dst
S = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(S), str(S / "leader_greens")]
import theme_radar as tr

uni = pd.read_parquet(Path(dst) / "panel" / "uni.parquet")
score = tr.rs_score
tr.rs_score = lambda C: score(C).where(uni.reindex(index=C.index, columns=C.columns).fillna(False).astype(bool))
import position_health as ph

ph.OUT = Path(out)
ph.main()
