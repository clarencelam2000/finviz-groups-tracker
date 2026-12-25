"""hand_models.py — hand-feature LightGBM baselines, walk-forward on the same test rows as chart_model.py (ours).

generic (same two-year walk-forward blocks as chart_model.py): 141 hand features (lg_features.read 135 incl. VIX + 6 industry-peer) -> each chart target; fold Y trains on
  t <= first session of Y - 63; two versions: 'full' (every training row) and 'cap' (the same 20k-row sample rule as the
  image model, seed 0) so the data size is equal.
events (ev15 = events_15b, ev10 = events_10b): the event table's own ~340 hand features (analyze_events.feature_cols),
  labels nh60 / nh120 / good250 (= 1 - final250) / leg2x_250 / rs90_at63, fold Y trains on events with t <= first
  session of Y - horizon.
Rerun: python3 -I hand_models.py      (~5 min)  -> out/hand_generic.parquet, out/hand_ev15.parquet, out/hand_ev10.parquet
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/chart/hand_models.py ...`; data
is read from and written to $LG_ROOT/next/chart/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import sys
sys.path.insert(0, str(CODE))
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
import analyze_events as ae

ROOT = Path(f"{LG}/next/chart")
HEADS = ["y_nh60", "y_race", "y_rs90_at63", "y_rank60"]
P = dict(n_jobs=2, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, subsample=0.8, max_bin=63,
         subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
FOLDS = [(2020, 2021), (2022, 2023), (2024, 2025), (2026, 2026)]  # same blocks as chart_model.py
EV_LABELS = {"nh60": 60, "nh120": 120, "good250": 250, "leg2x_250": 250, "rs90_at63": 63}


def fit_pred(Xtr, ytr, Xte, reg, params=P):
    if reg:
        m = lgb.LGBMRegressor(**params)
        m.fit(Xtr, ytr)
        return m.predict(Xte)
    m = lgb.LGBMClassifier(**params)
    m.fit(Xtr, ytr)
    return m.predict_proba(Xte)[:, 1]


def generic():
    m = pd.read_parquet(ROOT / "data/meta_generic.parquet", columns=["t", "date"] + HEADS)
    X = pd.read_parquet(ROOT / "data/feat_generic.parquet")
    yr = pd.to_datetime(m.date).dt.year.to_numpy()
    t = m.t.to_numpy()
    out = pd.DataFrame({"i": np.arange(len(m)), "year": yr})
    for ver in ("full", "cap"):
        for h in HEADS:
            col = np.full(len(m), np.nan)
            for Y, Y2 in FOLDS:
                tY = t[yr == Y].min()
                tr = np.where((t <= tY - 63) & m[h].notna().to_numpy() & m["y_nh60"].notna().to_numpy())[0]
                if ver == "cap" and len(tr) > 15000:
                    tr = np.sort(np.random.default_rng(100 + 0 + Y).choice(np.where((t <= tY - 63) & m["y_nh60"].notna().to_numpy())[0], 15000, replace=False))
                    tr = tr[m[h].notna().to_numpy()[tr]]
                te = np.where((yr >= Y) & (yr <= Y2))[0]
                col[te] = fit_pred(X.iloc[tr], m[h].to_numpy()[tr], X.iloc[te], h == "y_rank60")
            out[f"h{ver}_{h}"] = col
            print(ver, h, flush=True)
    out.to_parquet(ROOT / "out/hand_generic.parquet")


def events(name, src):
    E = pd.read_parquet(src)
    E["good250"] = 1 - E["final250"]
    feats = [c for c in ae.feature_cols(E) if c not in ("good250",)]
    yr = pd.to_datetime(E.date).dt.year.to_numpy()
    t = E.t.to_numpy()
    out = pd.DataFrame({"i": np.arange(len(E)), "year": yr})
    pe = dict(P, num_leaves=15, min_child_samples=40, n_estimators=300)
    for lab, hz in EV_LABELS.items():
        col = np.full(len(E), np.nan)
        y = E[lab].to_numpy(float)
        for Y in range(2020, 2027):
            if not (yr == Y).any():
                continue
            tY = t[yr == Y].min()
            tr = np.where((t <= tY - hz) & np.isfinite(y))[0]
            te = np.where(yr == Y)[0]
            if len(tr) < 200:
                continue
            col[te] = fit_pred(E[feats].iloc[tr], y[tr], E[feats].iloc[te], False, pe)
        out[f"hev_{lab}"] = col
        print(name, lab, flush=True)
    out.to_parquet(ROOT / f"out/hand_{name}.parquet")
    pd.Series(feats).to_csv(ROOT / f"out/hand_{name}_features.csv", index=False)


if __name__ == "__main__":
    if "--generic-only" not in sys.argv:
        events("ev15", f"{LG}/opt1/events_15b.parquet")
        events("ev10", f"{LG}/opt1/events_10b.parquet")
    generic()
