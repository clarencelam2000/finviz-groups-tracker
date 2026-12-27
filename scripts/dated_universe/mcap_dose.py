"""mcap_dose.py — market-cap floor dose curve summary (MCAP-FLOOR-DOSE, 2026-12-27). The method is OURS.

Reads per-gate outputs under OUT/{1b,2b,5b,10b} (checklist.json, dated_pub/lab.json + app.json,
rest_dated/triage_trades.pkl, el/entries_wide.parquet) plus the wide panel in $EL, and writes
knowledge/dated_universe/mcap_dose.json + mcap_dose.csv: universe size, checklist, QQQ pullback,
best box, quiet rested leg and early leaders at each dated gate ($1B/$2B/$5B/$10B, strict: no
$20M/day stand-in for a missing share count), plus within-$1B-gate market-cap band splits.

Rested leg: analyze_rested_leg_features.py OOMs at $1B/$2B on a 6GB host, so quiet rested is
rebuilt from triage_trades.pkl (label + in_rs20 + U&R setup + e9/e21 rising + stop <= 1 ATR +
vdu_add <= 0.8 + QQQ over its 200-day). That rebuild reproduces the study's own rl_trades
exactly where both exist ($5B: 193 trades +2.38R; $10B: 116 +3.24R) and PR #737's $1B figure
(303, +1.33R).

Rerun: EL=<panel> python3 scripts/dated_universe/mcap_dose.py OUT
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
GATES = [("1b", 1e9), ("2b", 2e9), ("5b", 5e9), ("10b", 1e10)]
BANDS = [1, 2, 5, 10, 1e5]          # $B, entry-evening market cap


def r2(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 2)


def shape(r):
    """PURE. {n, r, win, avgWin, avgLoss, noBest3, no2020-ready} for an R series."""
    r = np.asarray(r, float)
    r = r[np.isfinite(r)]
    if not len(r):
        return {"n": 0, "r": None}
    s = np.sort(r)
    return {"n": int(len(r)), "r": r2(r.mean()), "win": round(float((r > 0).mean() * 100), 1),
            "avgWin": r2(r[r > 0].mean()) if (r > 0).any() else None,
            "avgLoss": r2(r[r <= 0].mean()) if (r <= 0).any() else None,
            "noBest3": r2(s[:-3].mean()) if len(r) > 3 else None,
            "big10": round(float((r >= 10).mean() * 100), 2)}


def bands(mc, r, years=None):
    """PURE. shape() per market-cap band ($B), plus no2020 when years given."""
    out = {}
    for lo, hi in zip(BANDS[:-1], BANDS[1:]):
        m = (mc >= lo) & (mc < hi)
        s = shape(np.asarray(r)[m])
        if years is not None:
            s["no2020"] = shape(np.asarray(r)[m & (np.asarray(years) != 2020)])
        out[f"{lo:g}-{hi:g}" if hi < 1e4 else f"{lo:g}+"] = s
    return out


def universe(el: Path):
    m = pd.read_pickle(el / "wide_meta.pkl")
    dates, names = pd.DatetimeIndex(m["dates"]), list(m["names"])
    aliases = json.loads((ROOT / "knowledge/dated_universe/aliases.json").read_text())
    old = np.zeros(len(names), bool)
    at = {n: i for i, n in enumerate(names)}
    for o in aliases:
        if o in at:
            old[at[o]] = True
    C = np.load(el / "wide_C.npy", mmap_mode="r")
    S = np.load(el / "wide_SHR.npy", mmap_mode="r")
    idx = np.where((dates >= "2018-01-01") & (dates <= "2026-12-18"))[0]
    out = {}
    for g, gate in GATES:
        counts, ever = [], np.zeros(len(names), bool)
        for a in range(0, len(idx), 250):
            ii = idx[a:a + 250]
            c = np.asarray(C[ii], float)
            mc = np.asarray(S[ii], float) * c
            member = np.isfinite(c) & (mc >= gate) & ~old[None, :]
            counts.append(member.sum(1))
            ever |= member.any(0)
        n = np.concatenate(counts)
        yrs = dates[idx].year
        out[g] = {"gate_b": gate / 1e9, "median_daily": int(np.median(n)), "mean_daily": r2(n.mean()),
                  "median_2018": int(np.median(n[yrs == 2018])), "median_2026": int(np.median(n[yrs == 2026])),
                  "ever_members_2018_26": int(ever.sum())}
    return out, m, dates, names


def mcap_at(el, dates, names, syms, when):
    """Dated market cap ($B) the evening before each trade date."""
    C = np.load(el / "wide_C.npy", mmap_mode="r")
    S = np.load(el / "wide_SHR.npy", mmap_mode="r")
    at = {s: i for i, s in enumerate(names)}
    out = np.full(len(syms), np.nan)
    for k, (s, d) in enumerate(zip(syms, when)):
        if s in at:
            j = dates.get_loc(pd.Timestamp(d)) - 1
            if j >= 0:
                out[k] = float(C[j, at[s]]) * float(S[j, at[s]]) / 1e9
    return out


def rested(out: Path, g: str, el, dates, names):
    T = pd.read_pickle(out / g / "rest_dated" / "triage_trades.pkl")
    L = T[T.gate & (T.leg40 >= 1.9) & (T.since_hi10 >= 3) & ~(T.spike40 >= 0.6) & T.in_rs20
          & T.r_s50.notna() & (T.setup != "flag_bo") & T.e9_up & T.e21_up & (T.stop_atr <= 1)]
    L = L.sort_values(["sym", "date"]).drop_duplicates(["sym", "date"]).copy()
    V = np.load(el / "wide_V.npy", mmap_mode="r")
    C = np.load(el / "wide_C.npy", mmap_mode="r")
    at = {s: i for i, s in enumerate(names)}
    q = pd.Series(np.asarray(C[:, at["QQQ"]], float), index=dates).ffill()
    qup = (q > q.rolling(200).mean()).to_numpy()
    vdu, up = [], []
    for s, d in zip(L.sym, L.date):
        j = dates.get_loc(pd.Timestamp(d)) - 1
        v = np.asarray(V[max(0, j - 19):j + 1, at[s]], float)
        vdu.append(np.nanmean(v[-5:]) / np.nanmean(v[:15]) if len(v) == 20 else np.nan)
        up.append(bool(qup[j]))
    L["vdu"], L["qup"] = vdu, up
    quiet = L[(L.vdu <= 0.8) & L.qup]
    heavy = L[L.vdu > 0.8]
    res = {"quiet_up": shape(quiet.r_s50), "heavy": shape(heavy.r_s50), "all_label": shape(L.r_s50),
           "quiet_no2020": shape(quiet[quiet.year != 2020].r_s50),
           "quiet_top": [[r.sym, int(r.year), r2(r.r_s50)] for r in quiet.nlargest(3, "r_s50").itertuples()]}
    return res, L, quiet


def leaders(out: Path, g: str):
    E = pd.read_parquet(out / g / "el" / "entries_wide.parquet")
    res = {}
    for col, key in (("pdh_st_01atr_daylow_x_s50", "daylow_stop"), ("pdh_st_prior_low_x_s50", "prior_low_stop")):
        d = E[E.pdh_bar >= 0]
        f = d[d.pts >= 5].drop_duplicates(["j", "pdh_bar"])
        r = d[d.pts < 5].drop_duplicates(["j", "pdh_bar"])
        res[key] = {"flag": shape(f[col]), "rest": shape(r[col]),
                    "gap": r2(f[col].mean() - r[col].mean()),
                    "flag_no2020": shape(f[f.yr != 2020][col]),
                    "flag_by_year": {int(y): [r2(x[col].mean()), int(len(x))] for y, x in f.groupby("yr")}}
    return res, E


def main(out_dir):
    out = Path(out_dir)
    el = Path(os.environ.get("EL", "/tmp/el"))
    uni, _m, dates, names = universe(el)
    J = {"about": "mcap_dose.py — dated market-cap floor dose curve (MCAP-FLOOR-DOSE); strict gates, 2018-26 unless noted",
         "universe": uni, "gates": {}}
    rows = []
    for g, gate in GATES:
        d = out / g
        ck = json.loads((d / "checklist.json").read_text())["dated_pub"]
        lab = json.loads((d / "dated_pub" / "lab.json").read_text())
        rest, _L, _q = rested(out, g, el, dates, names)
        lead, _E = leaders(out, g)
        pull = lab["QQQ pullback above 200-day"]
        box_u = lab["stack"]["grid"]["undercuts"]["lead10"]["with"]
        box_b = lab["stack"]["grid"]["breaks"]["lead10"]["with"]
        J["gates"][g] = {
            "checklist_5_6": ck["app"]["hi"], "checklist_lo": ck["app"]["lo"], "checklist_count": ck["count"],
            "checklist_account": ck["app_account"], "checklist_only56": ck["only56"], "checklist_best": ck["best"],
            "qqq_pullback_breaks": pull["pdh"]["all"], "qqq_pullback_undercuts": pull["uar_pdl"]["all"],
            "qqq_overbought_breaks": lab["QQQ overbought"]["pdh"]["all"],
            "best_box_undercuts": box_u, "best_box_breaks": box_b, "top30": lab["top30"],
            "reclaim_off_list": lab["reclaim off the list"], "link": lab["link"],
            "sign40": lab["sign 40% follow SPY"], "place": lab["place"],
            "rested": rest, "early_leaders": lead}
        rows += [
            [g, "checklist 5-6 of 6", ck["app"]["hi"]["r"], ck["app"]["hi"]["n"], ck["app"]["hi"]["win"]],
            [g, "checklist 6 of 6", ck["count"]["6"][1], ck["count"]["6"][0], None],
            [g, "QQQ pullback breaks", pull["pdh"]["all"][0], pull["pdh"]["all"][1], None],
            [g, "QQQ pullback undercuts", pull["uar_pdl"]["all"][0], pull["uar_pdl"]["all"][1], None],
            [g, "best box undercuts", box_u[0], box_u[1], None],
            [g, "best box breaks", box_b[0], box_b[1], None],
            [g, "quiet rested, QQQ up", rest["quiet_up"]["r"], rest["quiet_up"]["n"], rest["quiet_up"]["win"]],
            [g, "early leaders daylow stop", lead["daylow_stop"]["flag"]["r"], lead["daylow_stop"]["flag"]["n"], lead["daylow_stop"]["flag"]["win"]],
            [g, "early leaders prior-low stop", lead["prior_low_stop"]["flag"]["r"], lead["prior_low_stop"]["flag"]["n"], lead["prior_low_stop"]["flag"]["win"]],
            [g, "reclaim off list", lab["reclaim off the list"]["r"], lab["reclaim off the list"]["n"], None],
            [g, "QQQ overbought breaks", lab["QQQ overbought"]["pdh"]["all"][0], lab["QQQ overbought"]["pdh"]["all"][1], None],
            [g, "moves on own breaks", lab["link"]["breaks under 0.2"]["all"][0], lab["link"]["breaks under 0.2"]["all"][1], None],
            [g, "40% leaders linked breaks", lab["sign 40% follow SPY"]["breaks"]["all"][0], lab["sign 40% follow SPY"]["breaks"]["all"][1], None]]
    # within-$1B-gate band splits (fixed RS pool; entry-evening market cap)
    T = pd.read_pickle(out / "1b" / "checklist_trades.pkl")
    hi = T[T.pts >= 5]
    J["bands_1b"] = {"checklist_5_6": bands(mcap_at(el, dates, names, hi.sym, hi.date), hi.r, hi.year)}
    _r, L, quiet = rested(out, "1b", el, dates, names)
    J["bands_1b"]["quiet_rested"] = bands(mcap_at(el, dates, names, quiet.sym, quiet.date), quiet.r_s50, quiet.year)
    E = pd.read_parquet(out / "1b" / "el" / "entries_wide.parquet")
    meta = pd.read_pickle(out / "1b" / "el" / "sigmeta_wide.pkl")
    f = E[(E.pdh_bar >= 0) & (E.pts >= 5)].drop_duplicates(["j", "pdh_bar"]).copy()
    f["sym"] = [meta["names"][j] for j in f.j]
    # signal-evening market cap (where uni was gated): mcap_at reads the evening before its date arg
    f["date"] = [meta["dates"][min(t + 1, len(meta["dates"]) - 1)] for t in f.t]
    J["bands_1b"]["early_leaders_daylow"] = bands(mcap_at(el, dates, names, f.sym, f.date), f.pdh_st_01atr_daylow_x_s50, f.yr)
    dst = ROOT / "knowledge" / "dated_universe"
    (dst / "mcap_dose.json").write_text(json.dumps(J, indent=1) + "\n")
    pd.DataFrame(rows, columns=["gate", "edge", "r", "n", "win"]).to_csv(dst / "mcap_dose.csv", index=False)
    print(pd.DataFrame(rows, columns=["gate", "edge", "r", "n", "win"]).to_string(index=False))
    print(json.dumps(J["bands_1b"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
