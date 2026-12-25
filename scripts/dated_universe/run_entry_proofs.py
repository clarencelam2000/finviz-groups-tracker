"""run_entry_proofs.py — the won-back, ex-leader-sort and checklist-account figures of scripts/entry_proofs on companies as they were (DATED-UNIVERSE-RERUN; ours).
Copies scripts/entry_proofs into DST/ep with its paths pointed at DST, then runs its own steps unchanged. Two inputs are rebuilt here:
  hourly.npz   the saved hourly bars (2024-09 on), re-ordered to this panel's names; a name without hourly bars has no hourly fill
  lab30f.pkl   the Top 30 U&R list with its checks, from build_lab.py's table on this panel (the study read the Lab's file)
Rerun: python3 run_entry_proofs.py DST TRADES.pkl [HOURLY.npz of the study]   after build_leader_root.py + run_leaders.sh and build_lab.py. ~10 minutes, 6 GB."""
import os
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


def top30_list(T, dates, top30_now):
    """The checklist's trades in the account's own columns. xpx is worked back from R, so costs aren't charged twice."""
    N = T[T.now]
    u = N[top30_now(N) & N.setup.str.startswith("uar_").to_numpy() & N.e9_up.to_numpy() & N.e21_up.to_numpy() & (N.stop_atr <= 1).to_numpy()]
    u = u.sort_values("stop_atr").drop_duplicates(["sym", "date"])
    k = dates.searchsorted(u.date)
    slip = .04 * u.atr
    risk = u.entry - u.stop + slip
    R = u.r_s50
    xi = k + u.hold_s50.to_numpy()
    return pd.DataFrame({"k": k, "sym": u.sym.to_numpy(), "entry": u.entry.to_numpy(), "stop": u.stop.to_numpy(), "atr": u.atr.to_numpy(), "R": R.to_numpy(), "xi": xi, "xpx": (R * risk + u.entry + slip).to_numpy(),
                         "why": np.where(xi >= len(dates) - 1, "open", "x"), "pts": u.checks.to_numpy(), "rs_prev": u.rs.to_numpy(), "dvol": u.dvol.to_numpy(), "year": u.year.to_numpy()}).dropna(subset=["R"])


def main(dst, trades, hourly=HOURLY):
    dst = Path(dst)
    d = dst / "ep"
    for x in ("code", "work", "log"):
        (d / x).mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "scripts" / "entry_proofs").glob("*.py"):
        t = f.read_text().replace('str(REPO/"scripts"/"leader_greens")', f'"{dst}/code"').replace("REPO = Path(__file__).resolve().parents[2]", f'REPO = Path("{d}/repo")')
        (d / "code" / f.name).write_text(t)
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
    from analyze_rank_volume import app_list
    F = {n: pd.read_parquet(dst / "panel" / f"{k}.parquet") for k, n in (("c", "close"), ("h", "high"), ("l", "low"), ("v", "volume"))}
    import theme_radar as tr
    uni = pd.read_parquet(dst / "panel" / "uni.parquet").drop(columns=["SPY", "QQQ"])
    F = {k: v.drop(columns=["SPY", "QQQ"]) for k, v in F.items()}
    s = tr.rs_score
    tr.rs_score = lambda C: s(C).where(uni.reindex(index=C.index, columns=C.columns))
    L = app_list(F, 30).fillna(False).to_numpy(bool)
    ci = F["close"].columns
    T = pd.read_pickle(trades)
    X = top30_list(T, dates, lambda N: L[dates.searchsorted(N.date) - 1, ci.get_indexer(N.sym)])
    ix = {t: i for i, t in enumerate(tick)}
    X["j"] = X.sym.map(ix)
    X["rk1"] = X.groupby("k").rs_prev.rank(ascending=False, method="first")
    for c in ("lead_above50", "liq_above50", "vix", "q200", "ind_rank", "ent_mR10", "ent_mR20", "ent_win20", "ent_mR50", "r10_mR10", "r10_mR20", "r10_mR50", "r10_win20", "d5_win", "wk_win", "str_mR10", "str_mR20"):
        X[c] = np.nan       # the other sizing rules aren't rerun here
    X.sort_values(["k", "rk1"]).reset_index(drop=True).to_pickle(d / "work" / "lab30f.pkl")
    for f in ("rs_ranks.py", "after_break_triggers.py", "after_break_daily.py", "after_break_one_at_a_time.py", "after_break_account.py", "fallen_sort.py", "sizing_paths.py", "card_numbers.py"):
        py(d, f)


if __name__ == "__main__":
    main(*sys.argv[1:])
