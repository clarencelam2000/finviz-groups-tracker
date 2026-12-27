"""signals.py — the live early-leaders rule and the stacking inputs, computed every session on a panel (EARLY-BASKET, 2026-12-25).

The rule is the app's own (scripts/leader_edges.py EM_*, frozen cuts of 2026-12-24): one point each for RS >= 70, vol63 >= 2.4889,
close >= 60.92% over its 252-session closing low, RS line <= -19.72% from its 252-session high, RS >= 36 over its 63-session low,
>= 3 industry peers at RS 90+. Gate: $20M+ a day, $5+ (price printed that day), RS 40-89, RS < 90 on each of the last 63 sessions.
Two panels:
  wide  = the dated $1B+ universe (build_wide_panel.py): RS and peers are ranked among names that were $1B+ THAT day.
  radar = the leader-greens panel (today's 2,308 radar names), as the published study; used to check parity and size survivorship.
Look-ahead: every array at row t uses rows <= t. Writes $EL/sig_{panel}.npz + feat_{panel}/*.npy.   Rerun: python3 -I signals.py wide ; ... radar
"""
import os, sys, json, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.simplefilter("ignore")
EL = Path(os.environ.get("EL", "/tmp/el")); LG = Path(os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
CUT = dict(rs=70.0, vol=2.4889, off=60.9194, rsl=-19.7211, rise=36.0, peers=3.0)
MCAP = float(os.environ.get("MCAP_GATE", 1e9))   # dose curve (MCAP-FLOOR-DOSE)
STRICT = os.environ.get("MCAP_STRICT") == "1"
W, WT = (63, 126, 189, 252), (2, 1, 1, 1)


def roll(X, n, fn, minp=None):
    r = pd.DataFrame(X).rolling(n, min_periods=minp or n)
    return getattr(r, fn)().to_numpy(np.float32)


def load(panel):
    if panel == "wide":
        m = pd.read_pickle(EL / "wide_meta.pkl"); X = {k: np.load(EL / f"wide_{k}.npy") for k in "OHLCV"}
        if os.environ.get("ALIAS_DEDUP") == "1":   # renamed companies once, as patch.py (MCAP-FLOOR-DOSE)
            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dated_universe"))
            from patch import one_column_each
            X["SHR"] = np.load(EL / "wide_SHR.npy"); one_column_each(X, list(m["names"]), json.loads((Path(__file__).resolve().parents[2] / "knowledge/dated_universe/aliases.json").read_text())); shr0 = X.pop("SHR")
        C = pd.DataFrame(X["C"]).ffill(limit=5).to_numpy(np.float32)
        raw = pd.DataFrame(np.load(EL / "wide_RAW.npy")).ffill(limit=5).to_numpy(np.float32)
        shr = shr0 if os.environ.get("ALIAS_DEDUP") == "1" else np.load(EL / "wide_SHR.npy"); mcap = shr * C
        ind, dates, names = m["industry"], m["dates"], m["names"]
        bench = np.isin(names, ["SPY", "QQQ", "IWM"])
        dv = roll(C * np.nan_to_num(X["V"]), 50, "mean")
        # member that day: $1B+ by dated shares; where no share count exists (some ADRs), $20M+ a day stands in (ours)
        uni = (np.isfinite(mcap) & (mcap >= MCAP) if STRICT else np.where(np.isfinite(mcap), mcap >= MCAP, dv >= 20e6)) & np.isfinite(C) & ~bench
        return dict(C=C, V=np.nan_to_num(X["V"]), raw=raw, uni=uni, dv=dv, ind=ind, dates=dates, names=names, mcap=mcap)
    F = {k: pd.read_parquet(LG / f"panel/{k}.parquet") for k in "cv"}
    cov = F["c"].notna().sum(axis=1) / F["c"].notna().sum(axis=1).rolling(20, min_periods=1).median(); keep = cov > 0.8
    Cd = F["c"][keep].ffill(limit=5); V = F["v"].reindex(index=Cd.index, columns=Cd.columns).fillna(0).to_numpy(np.float32)
    j = json.load(open(LG / "panel/industry_members.json"))["industries"]; t2i = {}
    for g, ms in j.items():
        for x in ms: t2i.setdefault(x, g)
    C = Cd.to_numpy(np.float32)
    return dict(C=C, V=V, raw=C, uni=np.isfinite(C), dv=roll(C * V, 50, "mean"), ind=[t2i.get(x) for x in Cd.columns], dates=Cd.index, names=list(Cd.columns), mcap=None)


def rs_rank(C, uni):
    """app rs_rating, ranked among that session's members; names outside get the percentile they'd have had."""
    T, N = C.shape; sc = np.zeros((T, N), np.float64)
    for w, k in zip(W, WT):
        r = np.full((T, N), np.nan); r[w:] = C[w:] / C[:-w] - 1; sc += k * r
    out = np.full((T, N), np.nan, np.float32)
    for t in range(T):
        s = sc[t]; ok = np.isfinite(s); m = ok & uni[t]
        if m.sum() < 100: continue
        a = np.sort(s[m]); n = len(a)
        lo = np.searchsorted(a, s[ok], "left"); hi = np.searchsorted(a, s[ok], "right")
        rk = np.where(hi > lo, (lo + 1 + hi) / 2, lo + 0.5)      # average rank for ties; outsiders sit between
        out[t, ok] = np.clip(np.round(rk / n * 99), 1, 99)
    return out


def main(panel):
    D = load(panel); C, uni, dv = D["C"], D["uni"], D["dv"]; T, N = C.shape; names = D["names"]
    spy = C[:, names.index("SPY")].astype(float)
    RS = rs_rank(C, uni)
    lr = np.full_like(C, np.nan); lr[1:] = np.log(C[1:] / C[:-1])
    vol = roll(lr, 63, "std") * 100
    lo = roll(C, 252, "min", 200); hi = roll(C, 252, "max", 200); off = (C / lo - 1) * 100
    rl = (C / spy[:, None]).astype(np.float32); rlh = roll(rl, 252, "max", 126); rsl = (rl / rlh - 1) * 100
    rise = RS - roll(RS, 63, "min", 10)
    ind = pd.Series(D["ind"]); codes, labels = pd.factorize(ind); G = len(labels)
    top = (RS >= 90) & uni; peers = np.zeros((T, N), np.float32); hasp = np.zeros((T, N), bool)
    for g in range(G):
        js = np.where(codes == g)[0]
        n = top[:, js].sum(1); peers[:, js] = n[:, None] - top[:, js]; hasp[:, js] = (uni[:, js].sum(1) >= 4)[:, None]
    peers = np.where(hasp, peers, 0)
    pts = ((RS >= CUT["rs"]).astype(np.int8) + (vol >= CUT["vol"]) + (off >= CUT["off"]) + (rsl <= CUT["rsl"]) + (rise >= CUT["rise"]) + (peers >= CUT["peers"]))
    fresh = roll(RS, 63, "max", 63) < 90
    liq = (dv >= 20e6) & (D["raw"] >= 5) & uni
    ok = liq & (RS >= 40) & (RS <= 89) & fresh
    L = json.load(open(Path(__file__).resolve().parents[2] / "knowledge" / "leader_greens" / "edges" / "emergence_model.json"))["logit"]
    tr = dict(rs=RS / 100, vol63=np.log(np.clip(vol, .3, 30)), off_low252=np.log1p(np.clip(off, 0, 500) / 100), rsl_dd252=np.clip(rsl, -90, 0) / 100,
              rs_rise63=np.clip(rise, 0, 99) / 100, peers_rs90=np.log1p(np.clip(peers, 0, 50)))
    z = np.full((T, N), L["intercept"], np.float32)
    for k in tr: z += L["coef"][k] * np.nan_to_num((tr[k] - L["mean"][k]) / L["sd"][k])
    # stacking inputs
    s50, s200 = roll(C, 50, "mean"), roll(C, 200, "mean")
    r21 = np.full_like(C, np.nan); r21[21:] = (C[21:] / C[:-21] - 1) * 100
    r5 = np.full_like(C, np.nan); r5[5:] = (C[5:] / C[:-5] - 1) * 100
    px_dd = (C / hi - 1) * 100
    rl63 = roll(rl, 63, "max"); c63 = roll(C, 63, "max")
    rslead63 = ((rl >= rl63) & (C < c63)); rsl_new63 = (rl >= rl63)
    rl126 = roll(rl, 126, "max"); c126 = roll(C, 126, "max")
    # group 200-day slope rank (app rule): median member return index, members of that day, slope of its 200SMA over 21 sessions
    ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1; ret = np.where(uni, ret, np.nan)
    idx = np.full((T, G), np.nan)
    for g in range(G):
        X = ret[:, codes == g]; n = np.isfinite(X).sum(1); md = np.nanmedian(X, axis=1); md = np.where(n >= 5, md, np.nan)
        x = np.cumprod(1 + np.nan_to_num(md)) * 100; x[np.cumsum(np.isfinite(md)) == 0] = np.nan; x[n < 5] = np.nan; idx[:, g] = x
    gm = pd.DataFrame(idx).rolling(200, min_periods=200).mean(); sl = (gm / gm.shift(21) - 1) * 100
    gr = sl.rank(axis=1, pct=True).to_numpy(np.float32)
    grs = np.where(codes[None, :] >= 0, gr[:, np.maximum(codes, 0)], np.nan).astype(np.float32)
    # market reads (known at the close)
    q = C[:, names.index("QQQ")].astype(float); qs = pd.Series(q)
    ub = np.where(uni, C > s50, False).sum(1) / np.maximum((uni & np.isfinite(s50)).sum(1), 1)
    ub200 = np.where(uni, C > s200, False).sum(1) / np.maximum((uni & np.isfinite(s200)).sum(1), 1)
    ld = top & liq; lb = (ld & (C > s50)).sum(1) / np.maximum(ld.sum(1), 1)
    mk = pd.DataFrame(dict(date=D["dates"], qqq=q, spy=spy, q50=qs.rolling(50).mean(), q200=qs.rolling(200).mean(), uni50=ub, uni200=ub200, lead50=lb,
                           n_uni=uni.sum(1), n_ok=ok.sum(1), n_flag=(ok & (pts >= 5)).sum(1), n_lead=ld.sum(1)))
    mk.to_pickle(EL / f"mkt_{panel}.pkl")
    out = EL / f"feat_{panel}"; out.mkdir(exist_ok=True)
    for k, v in dict(pts=np.where(ok, pts, -1).astype(np.int8), z=z, RS=RS, vol=vol, off=off, rsl=rsl, rise=rise, peers=peers, r21=r21, r5=r5, px_dd=px_dd,
                     x50=(C / s50 - 1) * 100, x200=(C / s200 - 1) * 100, grs=grs, rslead63=rslead63, rsnew63=rsl_new63,
                     rslead126=((rl >= rl126) & (C < c126)), liq=liq, uni=uni).items():
        np.save(out / f"{k}.npy", v)
    pd.to_pickle(dict(dates=D["dates"], names=names, ind=D["ind"], codes=codes, labels=list(labels)), EL / f"sigmeta_{panel}.pkl")
    print(panel, C.shape, "flag rows", int((ok & (pts >= 5)).sum())); print(mk.groupby(pd.DatetimeIndex(mk.date).year)[["n_uni", "n_ok", "n_flag", "lead50"]].median())


if __name__ == "__main__":
    main(sys.argv[1])
