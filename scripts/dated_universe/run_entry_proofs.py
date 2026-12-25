"""run_entry_proofs.py — the won-back, ex-leader-sort and checklist-account figures of scripts/entry_proofs on companies as they were (DATED-UNIVERSE-RERUN; ours).
Copies scripts/entry_proofs into DST/ep with its paths pointed at DST, then runs its own steps unchanged. Two inputs are rebuilt here:
  hourly.npz   the saved hourly bars (2024-09 on), re-ordered to this panel's names; a name without hourly bars has no hourly fill
  lab30f.pkl   the Top 30 U&R list with its checks, the trades checklist.py kept on this panel (the study read the Lab's file)
Rerun: python3 run_entry_proofs.py DST TRADES.pkl [HOURLY.npz of the study]   after build_leader_root.py + run_leaders.sh and checklist.py. ~10 minutes, 6 GB."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from patch import ROOT

HOURLY = "/mnt/project-files/entry-proofs/results/hourly.npz"
STUDY = "/mnt/project-files/leader-greens"


def py(d, *a, **k):
    env = {**os.environ, "EP_DIR": str(d / "work"), "LG_ROOT": str(d.parent)}
    with open(d / "log" / (a[0] + ".txt"), "w") as f:
        r = subprocess.run([sys.executable, *a], cwd=d / "code", env=env, stdout=f, stderr=subprocess.STDOUT)
    print(a[0], r.returncode, flush=True)
    return r.returncode


def top30_list(T):
    """The checklist's trades (checklist.py kept them) in the account's own columns."""
    return pd.DataFrame({"k": T.j, "sym": T.sym, "entry": T.entry, "stop": T.stop, "atr": T.atr, "R": T.r, "xi": T.xi, "xpx": T.xpx, "why": np.where(T.why == 3, "open", "x"), "pts": T.pts, "rs_prev": T.rs, "dvol": T.dv, "year": T.year})


def main(dst, trades, hourly=HOURLY):
    dst = Path(dst)
    d = dst / "ep"
    for x in ("code", "work", "log"):
        (d / x).mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "scripts" / "entry_proofs").glob("*.py"):
        t = f.read_text().replace('str(REPO/"scripts"/"leader_greens")', f'"{dst}/code"').replace("REPO = Path(__file__).resolve().parents[2]", f'REPO = Path("{d}/repo")')
        (d / "code" / f.name).write_text(t)
    (d / "code" / "pq.py").write_text("import pandas as pd\n_read = pd.read_parquet\n\n\ndef read(path, columns=None):      # pyarrow is here, so no polars\n    return _read(path, columns=columns)\n")
    (d / "repo" / "knowledge" / "entry_proofs").mkdir(parents=True, exist_ok=True)
    (d / "repo" / "scripts").mkdir(exist_ok=True)
    py(d, "build_base.py")
    b = np.load(d / "work" / "base.npz")
    dates, tick = pd.DatetimeIndex(b["dates"]), b["tick"].astype(str)
    old = pd.read_parquet(f"{STUDY}/panel/c.parquet")
    h = np.load(hourly)
    B, NB, d0 = h["B"], h["NB"], int(h["d0"])
    od = pd.DatetimeIndex(old.index)[d0:d0 + B.shape[1]]
    to = dates.searchsorted(od)
    assert (dates[to] == od).all()
    at = {t: i for i, t in enumerate(map(str, old.columns))}
    src = np.array([at.get(t, -1) for t in tick])
    B2 = np.full((len(tick), len(dates) - to[0], *B.shape[2:]), np.nan, B.dtype)
    N2 = np.zeros(B2.shape[:2], NB.dtype)
    m = src >= 0
    B2[np.ix_(m, to - to[0])], N2[np.ix_(m, to - to[0])] = B[src[m]], NB[src[m]]
    np.savez(d / "work" / "hourly.npz", B=B2, NB=N2, d0=to[0])
    del B, B2
    T = pd.read_pickle(trades)
    X = top30_list(T)
    X["k"], X["xi"] = dates.searchsorted(T.date), X.xi - X.k + dates.searchsorted(T.date)
    ix = {t: i for i, t in enumerate(tick)}
    X["j"] = X.sym.map(ix)
    X["rk1"] = X.groupby("k").rs_prev.rank(ascending=False, method="first")
    for c in ("lead_above50", "liq_above50", "vix", "q200", "ind_rank", "ent_mR10", "ent_mR20", "ent_win20", "ent_mR50", "r10_mR10", "r10_mR20", "r10_mR50", "r10_win20", "d5_win", "wk_win", "str_mR10", "str_mR20"):
        X[c] = np.nan       # the other sizing rules aren't rerun here
    X.sort_values(["k", "rk1"]).reset_index(drop=True).to_pickle(d / "work" / "lab30f.pkl")
    for f in ("rs_ranks.py", "after_break_triggers.py", "after_break_daily.py", "after_break_one_at_a_time.py", "after_break_account.py", "fallen_sort.py", "sizing_paths.py", "card_numbers.py"):
        py(d, f)
    out = d / "repo" / "knowledge" / "entry_proofs" / "card_numbers.json"      # its luck share is typed into card_numbers.py from fallen_sort.py's print: take this run's
    J = json.loads(out.read_text())
    J["fl"]["luck"] = round(float(re.search(r"rsl_share 0\.4 Rpl .*luck% within quarter (\S+)", (d / "log" / "fallen_sort.py.txt").read_text())[1]) / 100, 3)
    out.write_text(json.dumps(J, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
