"""tsf_build.py — tsfresh features on the chart study's rows (leader-greens next/tsfresh, 2026-12-24). All choices OURS.

Rows: the chart study's generic set (data/meta_generic.parquet: every 5th session, liquid, app RS >= 80), SUBSAMPLED to
every 2nd sample date (= every 10th session; whole cross-section kept on each date so per-date ranks/quintiles work),
plus every option 1 break event (events_15b, events_10b). Decision at the close of t; every series ends at t.

Five series per row, each over the last 120 and the last 60 sessions (windows end at t):
  ret : log close return, log(C_i / C_{i-1})
  chi : close relative to the window's own closing high, log(C_i / max C over the window)
  vol : volume vs its own 50-day average that day, log((V_i + 1) / (SMA50(V)_i + 1))
  rng : day range in ATR, (H_i - L_i) / ATR14_{i-1}  (Wilder ATR, lg_core.atr)
  rs  : RS line vs SPY, log((C_i / SPY_i) / (C_t / SPY_t))  (ends at 0; owner's RS line = close / SPY)
Calculators: a curated subset of tsfresh 0.22's EfficientFCParameters (CURATED below). Dropped for time (full Efficient
set is ~70 ms per series here, ~0.7 s a row): friedrich_coefficients, max_langevin_fixed_point, augmented_dickey_fuller,
ar_coefficient, number_cwt_peaks, query_similarity_count, has_duplicate*, value_count, sum_of_reoccurring*, benford.
Thinned: change_quantiles (60 -> 16 combos), agg_linear_trend (48 -> 12), fft_coefficient (400 -> abs of coeffs 1-10),
cwt_coefficients (60 -> 8), symmetry_looking / large_standard_deviation (to 3 each).
Output: $LG_SCRATCH/tsfdata/tsf_<set>_<chunk>.parquet (float32; local disk; read by tsf_model.load_tsf). Calculators are
called directly (multiprocessing, 2 workers) instead of through extract_features, and change_quantiles / agg_linear_trend
are vectorised over rows; `check` proves the values equal tsfresh.extract_features.
Rerun:  nohup python3 -I scripts/leader_greens/next/tsfresh/tsf_build.py all > out/build.log 2>&1 &
        (~45 min on 2 processes; resumable: finished chunks are skipped). `python3 -I tsf_build.py check` verifies
        the direct + vectorised calculators equal tsfresh.extract_features (750 of 750 columns, 0 mismatches on 2026-12-24).
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/tsfresh/tsf_build.py ...`; data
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
import sys, time, warnings
sys.path.insert(0, str(CODE))
from pathlib import Path
import numpy as np, pandas as pd

warnings.filterwarnings("ignore")
import lg_core as g
g.PANEL = LG / "panel"; sys.path.append(str(REPO / "scripts"))  # repo copy: follow LG_ROOT
from tsfresh import extract_features
from tsfresh.feature_extraction import feature_calculators as fc
from multiprocessing import Pool

CH = Path(f"{LG}/next/chart/data")
BIG = Path(f"{SCRATCH}/tsfdata")
BIG.mkdir(exist_ok=True)
SERIES = ["ret", "chi", "vol", "rng", "rs"]
WINS = [120, 60]
CHUNK = 1500

CURATED = {
    "mean": None, "median": None, "standard_deviation": None, "skewness": None, "kurtosis": None, "minimum": None,
    "maximum": None, "root_mean_square": None, "abs_energy": None, "variation_coefficient": None,
    "quantile": [{"q": q} for q in (0.1, 0.2, 0.8, 0.9)],
    "mean_change": None, "mean_abs_change": None, "absolute_sum_of_changes": None, "mean_second_derivative_central": None,
    "autocorrelation": [{"lag": k} for k in range(1, 10)],
    "partial_autocorrelation": [{"lag": k} for k in range(1, 6)],
    "agg_autocorrelation": [{"f_agg": f, "maxlag": 40} for f in ("mean", "median", "var")],
    "binned_entropy": [{"max_bins": 10}],
    "permutation_entropy": [{"tau": 1, "dimension": d} for d in (3, 4, 5)],
    "lempel_ziv_complexity": [{"bins": b} for b in (2, 3, 5, 10)],
    "fourier_entropy": [{"bins": b} for b in (5, 10)],
    "fft_coefficient": [{"coeff": k, "attr": "abs"} for k in range(1, 11)],
    "fft_aggregated": [{"aggtype": a} for a in ("centroid", "variance", "skew", "kurtosis")],
    "spkt_welch_density": [{"coeff": k} for k in (2, 5, 8)],
    "change_quantiles": [{"ql": ql, "qh": qh, "isabs": ia, "f_agg": fa}
                         for ql, qh in ((0.0, 0.2), (0.8, 1.0), (0.2, 0.8), (0.0, 1.0))
                         for ia in (False, True) for fa in ("mean", "var")],
    "linear_trend": [{"attr": a} for a in ("pvalue", "rvalue", "intercept", "slope", "stderr")],
    "agg_linear_trend": [{"attr": a, "chunk_len": c, "f_agg": f} for a in ("slope", "rvalue") for c in (5, 10)
                         for f in ("max", "min", "mean")],
    "cwt_coefficients": [{"widths": (2, 5, 10, 20), "coeff": c, "w": w} for c in (0, 5) for w in (2, 5, 10, 20)],
    "count_above_mean": None, "count_below_mean": None, "longest_strike_above_mean": None,
    "longest_strike_below_mean": None, "count_above": [{"t": 0}], "count_below": [{"t": 0}],
    "number_crossing_m": [{"m": m} for m in (0, -1, 1)],
    "number_peaks": [{"n": n} for n in (1, 3, 5, 10)],
    "ratio_beyond_r_sigma": [{"r": r} for r in (1, 1.5, 2, 3)],
    "large_standard_deviation": [{"r": r} for r in (0.1, 0.25, 0.4)],
    "symmetry_looking": [{"r": r} for r in (0.05, 0.15, 0.3)],
    "range_count": [{"min": -1, "max": 1}],
    "first_location_of_maximum": None, "last_location_of_maximum": None, "first_location_of_minimum": None,
    "last_location_of_minimum": None, "index_mass_quantile": [{"q": q} for q in (0.1, 0.5, 0.9)],
    "energy_ratio_by_chunks": [{"num_segments": 6, "segment_focus": k} for k in range(6)],
    "c3": [{"lag": k} for k in (1, 2, 3)], "time_reversal_asymmetry_statistic": [{"lag": k} for k in (1, 2, 3)],
    "cid_ce": [{"normalize": True}, {"normalize": False}],
    "mean_n_absolute_max": [{"number_of_maxima": 5}],
    "percentage_of_reoccurring_datapoints_to_all_datapoints": None,
}


def panel():
    D = g.load()
    C, H, L, V = D["C"], D["H"], D["L"], D["V"]
    A, _ = g.atr(H, L, C)
    v50 = g.sma(V, 50)
    spy = C["SPY"].to_numpy(float)
    Cn = C.to_numpy(float)
    P = dict(
        ret=np.log(Cn / C.shift(1).to_numpy(float)),
        lc=np.log(Cn),
        vol=np.log((V.to_numpy(float) + 1) / (v50.to_numpy(float) + 1)),
        rng=(H.to_numpy(float) - L.to_numpy(float)) / A.shift(1).to_numpy(float),
        lrs=np.log(Cn / spy[:, None]),
    )
    return P, C.index


def series(P, T, J, W):
    """returns dict name -> (n, W) arrays ending at t (inclusive)."""
    off = np.arange(-W + 1, 1)
    I = T[:, None] + off[None, :]
    I = np.clip(I, 0, None)
    Jm = J[:, None]
    out = {}
    out["ret"] = P["ret"][I, Jm]
    lc = P["lc"][I, Jm]
    out["chi"] = lc - np.nanmax(lc, axis=1, keepdims=True)
    out["vol"] = P["vol"][I, Jm]
    out["rng"] = P["rng"][I, Jm]
    lrs = P["lrs"][I, Jm]
    out["rs"] = lrs - lrs[:, -1:]
    for k, x in out.items():  # fill gaps: forward then backward along time, then 0
        x = pd.DataFrame(x.T).ffill().bfill().fillna(0.0).to_numpy().T
        out[k] = np.clip(x, -50, 50)
    return out


FAST = {"change_quantiles", "agg_linear_trend"}  # vectorised re-implementations below (checked == tsfresh in --check)


def _pname(calc, p):
    q = lambda v: f'"{v}"' if isinstance(v, str) else v
    return calc + "__" + "__".join(f"{k}_{q(v)}" for k, v in sorted(p.items()))


def _one(x):
    """all CURATED calculators except FAST on one 1-D series -> (names, values)."""
    names, vals = [], []
    for calc, prm in CURATED.items():
        if calc in FAST:
            continue
        f = getattr(fc, calc)
        if prm is None:
            names.append(calc); vals.append(f(x))
        elif getattr(f, "fctype", "") == "combiner":
            for nm, v in f(x, prm):
                names.append(f"{calc}__{nm}"); vals.append(v)
        else:
            for p in prm:
                names.append(_pname(calc, p)); vals.append(f(x, **p))
    return names, np.asarray(vals, float)


def _block(X):
    out = [_one(x) for x in X]
    return out[0][0], np.vstack([o[1] for o in out])


def change_quantiles_vec(X, ql, qh, isabs, f_agg):
    lo = np.quantile(X, ql, axis=1, keepdims=True)
    hi = np.quantile(X, qh, axis=1, keepdims=True)
    inside = (X >= lo) & (X <= hi)
    ind = inside[:, 1:] & inside[:, :-1]
    d = np.diff(X, axis=1)
    if isabs:
        d = np.abs(d)
    cnt = ind.sum(1)
    s1 = np.where(ind, d, 0).sum(1)
    mean = np.where(cnt > 0, s1 / np.maximum(cnt, 1), 0.0)
    if f_agg == "mean":
        r = mean
    else:
        s2 = np.where(ind, (d - mean[:, None]) ** 2, 0).sum(1)
        r = np.where(cnt > 0, s2 / np.maximum(cnt, 1), 0.0)
    r = np.where((ql >= qh) | (lo[:, 0] == hi[:, 0]), 0.0, r)
    return r


def agg_linear_trend_vec(X, attr, chunk_len, f_agg):
    n, W = X.shape
    k = W // chunk_len  # W is a multiple of 5 and 10 here, so no partial chunk
    A = getattr(X[:, : k * chunk_len].reshape(n, k, chunk_len), f_agg)(axis=2)
    t = np.arange(k, dtype=float); tc = t - t.mean()
    Ac = A - A.mean(1, keepdims=True)
    slope = (Ac * tc).sum(1) / (tc ** 2).sum()
    if attr == "slope":
        return slope
    den = np.sqrt((tc ** 2).sum() * (Ac ** 2).sum(1))
    return np.where(den > 0, (Ac * tc).sum(1) / np.where(den > 0, den, 1), 0.0)


def _fast(X):
    names, cols = [], []
    for p in CURATED["change_quantiles"]:
        names.append(_pname("change_quantiles", p)); cols.append(change_quantiles_vec(X, **p))
    for p in CURATED["agg_linear_trend"]:
        names.append(f'agg_linear_trend__attr_"{p["attr"]}"__chunk_len_{p["chunk_len"]}__f_agg_"{p["f_agg"]}"')
        cols.append(agg_linear_trend_vec(X, **p))
    return names, np.column_stack(cols)


_POOL = None


def extract(P, T, J):
    global _POOL
    if _POOL is None:
        _POOL = Pool(2)
    frames = []
    for W in WINS:
        S = series(P, T, J, W)
        for k in SERIES:
            X = S[k]
            parts = np.array_split(X, 8)
            res = _POOL.map(_block, parts)
            nm = res[0][0]
            V = np.vstack([r[1] for r in res])
            n2, V2 = _fast(X)
            df = pd.DataFrame(np.hstack([V, V2]), columns=[f"w{W}_{k}__{c}" for c in nm + n2])
            frames.append(df.astype(np.float32))
    return pd.concat(frames, axis=1)


def check():
    """compares the direct/vectorised features with tsfresh.extract_features on 40 rows."""
    P, idx = panel()
    I, T, J = rows("ev15")
    T, J = T[:40], J[:40]
    mine = extract(P, T, J)
    S = series(P, T, J, 120)
    df = pd.DataFrame({"id": np.repeat(np.arange(40), 120), "time": np.tile(np.arange(120), 40)})
    for k in SERIES:
        df[k] = S[k].ravel()
    ref = extract_features(df, column_id="id", column_sort="time", default_fc_parameters=CURATED, n_jobs=0,
                           disable_progressbar=True).sort_index()
    ref.columns = [f"w120_{c}" for c in ref.columns]
    common = [c for c in ref.columns if c in mine.columns]
    miss = [c for c in ref.columns if c not in mine.columns]
    a, b = mine[common].to_numpy(float), ref[common].to_numpy(float)
    bad = ~np.isclose(a, b, rtol=1e-3, atol=1e-5, equal_nan=True)
    print("common", len(common), "missing names", len(miss), miss[:5])
    print("mismatching cells", bad.sum(), "cols", [common[i] for i in np.where(bad.any(0))[0]][:10])


def rows(which):
    if which == "generic":
        m = pd.read_parquet(CH / "meta_generic.parquet", columns=["t", "j"])
        ts = np.sort(m.t.unique())
        keep = set(ts[::2])  # every 2nd sample date (ours)
        m = m[m.t.isin(keep)]
        return m.index.to_numpy(), m.t.to_numpy(np.int64), m.j.to_numpy(np.int64)
    d = int(which[2:])
    E = pd.read_parquet(f"{LG}/opt1/events_{d}b.parquet", columns=["t", "j"])
    return E.index.to_numpy(), E.t.to_numpy(np.int64), E.j.to_numpy(np.int64)


def main():
    sets = sys.argv[1:] or ["all"]
    if sets == ["all"]:
        sets = ["ev15", "generic", "ev10"]
    if sets == ["check"]:
        check(); return
    if sets == ["bench"]:
        P, idx = panel()
        I, T, J = rows("ev15")
        t0 = time.time()
        X = extract(P, T[:300], J[:300])
        print("bench 300 rows", X.shape, round(time.time() - t0, 1), "s", flush=True)
        return
    t0 = time.time()
    P, idx = panel()
    print("panel", round(time.time() - t0), flush=True)
    for s in sets:
        I, T, J = rows(s)
        print(s, "rows", len(I), flush=True)
        for c0 in range(0, len(I), CHUNK):
            fn = BIG / f"tsf_{s}_{c0 // CHUNK:04d}.parquet"
            if fn.exists():
                continue
            sl = slice(c0, c0 + CHUNK)
            X = extract(P, T[sl], J[sl])
            X.index = I[sl]
            X.to_parquet(fn)
            print(s, c0, X.shape, round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main()
