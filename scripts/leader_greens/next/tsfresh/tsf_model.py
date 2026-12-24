"""tsf_model.py — does a generic tsfresh feature set add to our hand features and the chart models? (ours, 2026-12-24)

Same rows / folds as the chart study (next/chart):
  generic: the chart study's walk-forward blocks 2020-21, 2022-23, 2024-25, 2026; a block trains on rows with
           t <= its first session - 63 (label-horizon purge). Rows = tsf_build's subsample (every 2nd sample date).
  events : option 1 breaks (events_15b / events_10b), yearly walk-forward 2020-26, purge = label horizon (as
           chart/hand_models.py).
Models (LightGBM, same params as chart/hand_models.py; ours):
  hand      : the 141 hand features (generic) / the event table's ~340 features (events)
  tsf       : tsfresh features only, SELECTED INSIDE EACH TRAINING FOLD with tsfresh.select_features (FDR 0.05,
              Mann-Whitney / Kendall), capped to the 300 with the smallest p (ours, for time)
  hand_tsf  : hand + the same selected tsfresh features
  also reused from the chart study (same rows): hand_full (all training rows, out/hand_generic.parquet),
  seq120 (1D-CNN, mean of 3 seeds), greens4 (events), hev_* (event LightGBM).
  blends (per-date / per-year percentile-rank mean, no fitting) and a 2022+ stack (hand + tsf + seq120 score).
Rerun:  python3 -I tsf_model.py events ev15 && python3 -I tsf_model.py bag ev15 ; (same for ev10) ; python3 -I tsf_model.py generic
        (needs tsf_build.py output in $LG_SCRATCH/tsfdata). Writes out/*.parquet, out/*.csv, out/*.json.
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/tsfresh/tsf_model.py ...`; data
is read from and written to $LG_ROOT/next/tsfresh/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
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
import sys, re, json, glob, time, warnings
sys.path.insert(0, str(CODE))
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
warnings.filterwarnings("ignore")
from tsfresh.feature_selection.relevance import calculate_relevance_table
import lg_core as g  # noqa: F401 (repo lint; kept as run)
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
import analyze_events as ae

ROOT = Path(f"{LG}/next/tsfresh")
O = ROOT / "out"
CH = Path(f"{LG}/next/chart")
BIG = Path(f"{SCRATCH}/tsfdata")
HEADS = ["y_nh60", "y_race", "y_rs90_at63", "y_rank60"]
FOLDS = [(2020, 2021), (2022, 2023), (2024, 2025), (2026, 2026)]
import os
NJ = int(os.environ.get("TSF_JOBS", "2"))
P = dict(n_jobs=NJ, n_estimators=200, learning_rate=0.06, num_leaves=31, min_child_samples=100, subsample=0.8, max_bin=63,
         subsample_freq=1, colsample_bytree=0.5, reg_lambda=5, verbose=-1)
EV_LABELS = {"nh60": 60, "nh120": 120, "good250": 250, "leg2x_250": 250, "rs90_at63": 63}
MAXSEL = 300
IMP = {}  # (set, head, model) -> gain importance summed over folds


def load_tsf(s):
    fs = sorted(glob.glob(str(BIG / f"tsf_{s}_*.parquet")))
    X = pd.concat([pd.read_parquet(f) for f in fs])
    X = X.replace([np.inf, -np.inf], np.nan)
    keep = X.columns[X.notna().mean() > 0.95]
    X = X[keep]
    X = X.loc[:, X.std() > 0]
    new = [re.sub(r"[^0-9A-Za-z_.\-]", "", c) for c in X.columns]  # LightGBM refuses quotes/commas in names
    assert len(set(new)) == len(new)
    X.columns = new
    return X


def select(Xtr, ytr, reg, seed=0):
    """tsfresh relevance table on training rows only (sampled to 20k for time); top MAXSEL relevant by p."""
    m = np.isfinite(ytr)
    Xs, ys = Xtr[m], ytr[m]
    if len(ys) > 20000:
        ii = np.random.default_rng(seed).choice(len(ys), 20000, replace=False)
        Xs, ys = Xs.iloc[ii], ys[ii]
    Xs = Xs.fillna(Xs.median())
    rt = calculate_relevance_table(Xs.reset_index(drop=True), pd.Series(ys), ml_task="regression" if reg else "classification",
                                   n_jobs=NJ, fdr_level=0.05)
    rt = rt[rt.relevant].sort_values("p_value")
    return list(rt.feature[:MAXSEL]), len(rt)


def fit_pred(Xtr, ytr, Xte, reg, params=P, key=None, seed=None):
    if seed is not None:
        params = dict(params, random_state=seed)
    M = lgb.LGBMRegressor(**params) if reg else lgb.LGBMClassifier(**params)
    M.fit(Xtr, ytr)
    if key is not None:
        imp = pd.Series(M.booster_.feature_importance("gain"), index=Xtr.columns)
        IMP[key] = IMP.get(key, 0) + imp / imp.sum()
    return M.predict(Xte) if reg else M.predict_proba(Xte)[:, 1]


# ------------------------------------------------------------------------------------------------ generic
def generic():
    t0 = time.time()
    Xt = load_tsf("generic")
    idx = Xt.index.to_numpy()
    m = pd.read_parquet(CH / "data/meta_generic.parquet").loc[idx]
    Xh = pd.read_parquet(CH / "data/feat_generic.parquet").loc[idx]
    yr = pd.to_datetime(m.date).dt.year.to_numpy()
    t = m.t.to_numpy()
    out = pd.DataFrame(index=idx)
    out["year"] = yr
    nsel = {}
    print("generic loaded", Xt.shape, Xh.shape, round(time.time() - t0), flush=True)
    for h in HEADS:
        reg = h == "y_rank60"
        y = m[h].to_numpy(float)
        cols = {k: np.full(len(m), np.nan) for k in ("hand", "tsf", "hand_tsf", "hand_bag")}
        for Y, Y2 in FOLDS:
            tY = t[yr == Y].min()
            tr = np.where((t <= tY - 63) & np.isfinite(y))[0]
            te = np.where((yr >= Y) & (yr <= Y2))[0]
            sel, nrel = select(Xt.iloc[tr], y[tr], reg, seed=Y)
            nsel[f"{h}_{Y}"] = dict(relevant=nrel, used=len(sel), train_rows=len(tr))
            cols["hand"][te] = fit_pred(Xh.iloc[tr], y[tr], Xh.iloc[te], reg, key=("generic", h, "hand"))
            # control for blending: the same hand model with other seeds (a blend gains from noise averaging alone)
            cols["hand_bag"][te] = np.mean([fit_pred(Xh.iloc[tr], y[tr], Xh.iloc[te], reg, seed=sd) for sd in (11, 12)], axis=0)
            cols["tsf"][te] = fit_pred(Xt[sel].iloc[tr], y[tr], Xt[sel].iloc[te], reg, key=("generic", h, "tsf"))
            XX = pd.concat([Xh, Xt[sel]], axis=1)
            cols["hand_tsf"][te] = fit_pred(XX.iloc[tr], y[tr], XX.iloc[te], reg, key=("generic", h, "hand_tsf"))
            print(h, Y, "relevant", nrel, "train", len(tr), round(time.time() - t0), flush=True)
        for k, v in cols.items():
            out[f"{k}_{h}"] = v
    out.to_parquet(O / "pred_generic.parquet")
    json.dump(nsel, open(O / "nsel_generic.json", "w"), indent=1)
    save_imp("generic")


def save_imp(tag):
    rows = []
    for (s, h, mdl), v in IMP.items():
        if s != tag:
            continue
        for f, x in v.items():
            rows.append(dict(set=s, head=h, model=mdl, feature=f, gain_share=x))
    pd.DataFrame(rows).to_csv(O / f"imp_{tag}.csv", index=False)


# ------------------------------------------------------------------------------------------------ events
def events(name):
    t0 = time.time()
    d = int(name[2:])
    E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet")
    E["good250"] = 1 - E["final250"]
    Xt = load_tsf(name).reindex(E.index)
    feats = [c for c in ae.feature_cols(E) if c != "good250"]
    yr = pd.to_datetime(E.date).dt.year.to_numpy()
    t = E.t.to_numpy()
    pe = dict(P, num_leaves=15, min_child_samples=40, n_estimators=300)
    out = pd.DataFrame(index=E.index)
    out["year"] = yr
    nsel = {}
    for lab, hz in EV_LABELS.items():
        y = E[lab].to_numpy(float)
        cols = {k: np.full(len(E), np.nan) for k in ("hand", "tsf", "hand_tsf")}
        for Y in range(2020, 2027):
            if not (yr == Y).any():
                continue
            tY = t[yr == Y].min()
            tr = np.where((t <= tY - hz) & np.isfinite(y))[0]
            te = np.where(yr == Y)[0]
            if len(tr) < 200:
                continue
            sel, nrel = select(Xt.iloc[tr], y[tr], False, seed=Y)
            nsel[f"{lab}_{Y}"] = dict(relevant=nrel, used=len(sel), train_rows=len(tr))
            cols["hand"][te] = fit_pred(E[feats].iloc[tr], y[tr], E[feats].iloc[te], False, pe, key=(name, lab, "hand"))
            if len(sel) >= 3:
                cols["tsf"][te] = fit_pred(Xt[sel].iloc[tr], y[tr], Xt[sel].iloc[te], False, pe, key=(name, lab, "tsf"))
                XX = pd.concat([E[feats], Xt[sel]], axis=1)
                cols["hand_tsf"][te] = fit_pred(XX.iloc[tr], y[tr], XX.iloc[te], False, pe, key=(name, lab, "hand_tsf"))
            else:  # nothing relevant in training: the tsf model has no input; hand_tsf = hand
                cols["hand_tsf"][te] = cols["hand"][te]
            print(name, lab, Y, "relevant", nrel, round(time.time() - t0), flush=True)
        for k, v in cols.items():
            out[f"{k}_{lab}"] = v
    out.to_parquet(O / f"pred_{name}.parquet")
    json.dump(nsel, open(O / f"nsel_{name}.json", "w"), indent=1)
    save_imp(name)


def events_bag(name):
    """control: the event hand model with 3 other seeds, averaged (added to out/pred_<name>.parquet as hand_bag_*)."""
    d = int(name[2:])
    E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet")
    E["good250"] = 1 - E["final250"]
    feats = [c for c in ae.feature_cols(E) if c != "good250"]
    yr = pd.to_datetime(E.date).dt.year.to_numpy(); t = E.t.to_numpy()
    pe = dict(P, num_leaves=15, min_child_samples=40, n_estimators=300)
    out = pd.read_parquet(O / f"pred_{name}.parquet")
    for lab, hz in EV_LABELS.items():
        y = E[lab].to_numpy(float); col = np.full(len(E), np.nan)
        for Y in range(2020, 2027):
            if not (yr == Y).any():
                continue
            tY = t[yr == Y].min()
            tr = np.where((t <= tY - hz) & np.isfinite(y))[0]; te = np.where(yr == Y)[0]
            if len(tr) < 200:
                continue
            col[te] = np.mean([fit_pred(E[feats].iloc[tr], y[tr], E[feats].iloc[te], False, pe, seed=sd) for sd in (11, 12, 13)], axis=0)
        out[f"hand_bag_{lab}"] = col
        print(name, "bag", lab, flush=True)
    out.to_parquet(O / f"pred_{name}.parquet")


if __name__ == "__main__":
    if sys.argv[1] == "bag":
        events_bag(sys.argv[2]); sys.exit()
    if sys.argv[1] == "generic":
        generic()
    else:
        events(sys.argv[2])
