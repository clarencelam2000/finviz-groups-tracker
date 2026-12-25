"""parity_edges.py — the app's nightly port (scripts/leader_edges.py) against the study's live rules, on the study's panel
(LEADER-EDGES, 2026-12-24).

  1. emergence: em_signal() vs emergence_rules.signal() at N random liquid (name, session) pairs from 2019 on, 2 years of
     bars each (as theme_radar holds them), every input, points, eligible and the logistic probability.
  2. fallen leaders: fl_signal() vs fallen_leader_rules.signal() at every firing bar of the study's scan plus N random bars,
     2 years of bars with RS masked to the last 253 sessions (the radar's RS history).
  3. group slope: group_slope() on the panel's last 2 years vs group_slope_rules on the 10-year panel (slope and rank on the
     last day, industries), and takeoffs() vs edge3_groups' rule on the 10-year ranks (every session from 2018; the rule as
     of the 2026-12-25 review fix, every one of the 63 sessions before ranked; the count under the old rule is printed too).
  4. radar-shaped inputs (2026-12-25 review): what the radar itself feeds the port. On RADAR_DATES end dates, the raw panel
     closes (no forward fill; the study's session filter), the last RADAR_BARS sessions (Yahoo's 2y range), RS worked out by
     theme_radar.rs_rating on that raw slice (so only the RS history the radar has); run emergence() and fallen_leaders()
     (the app's last 10 sessions) on it and compare with the same functions on the study's inputs (forward-filled closes, RS from 10 years):
     names on the list / watch tier / points, ex-leader triggers in the last 10 sessions and the armed list. Parts 1-2 already show the port equals the
     research rules on the same inputs, so any gap here is the radar's inputs, not the code.
Also writes tests/fixtures/leader_edges_rows.json: a few real rows (arrays + the research output) for tests/test_leader_edges.py.

Rerun: LG_ROOT=/mnt/project-files/leader-greens python3 scripts/leader_greens/edges/parity_edges.py   (~1-2 min; needs the
panel and numba for the fallen-leader scan)
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / "scripts")]
LG_ROOT = os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens")

import common as c  # noqa: E402
import emergence_rules as em  # noqa: E402
import fallen_leader_rules as fl  # noqa: E402
import group_slope_rules as gs  # noqa: E402
import leader_edges as le  # noqa: E402
import lg_core as g  # noqa: E402


def close(a, b, rtol=1e-6, atol=1e-6):
    if not np.isfinite(a) and not np.isfinite(b):
        return True
    return bool(np.isclose(a, b, rtol=rtol, atol=atol))


def main(n=400, fixture=True):
    D = c.load_D()
    names = list(D["C"].columns)
    Cn, Vn, RSn, Sn = (D[k].to_numpy(float) for k in ("C", "V", "RS", "spy"))
    _, t2i = g.industries()
    groups = {}
    for jj, tk in enumerate(names):
        if tk in t2i:
            groups.setdefault(t2i[tk], []).append(jj)
    rng = np.random.default_rng(7)
    fx = {"emergence": [], "fallen": []}
    # 1. emergence
    t0 = list(D["C"].index).index(pd.Timestamp("2019-01-02"))
    bad_em, n_em, n_flag = 0, 0, 0
    liq = D["liq"].to_numpy(bool)
    cand = np.argwhere(liq[t0:] & (RSn[t0:] >= 40) & (RSn[t0:] <= 89))
    for k in rng.choice(len(cand), 5 * n, replace=False):
        t, j = int(cand[k][0]) + t0, int(cand[k][1])
        sl = slice(max(0, t - 503), t + 1)
        peers = [p for p in groups.get(t2i.get(names[j], "?"), []) if p != j]
        pr = RSn[t, peers] if peers else []
        a = em.signal(Cn[sl, j], Vn[sl, j], RSn[sl, j], Sn[sl], pr)
        b = le.em_signal(Cn[sl, j], Vn[sl, j], RSn[sl, j], Sn[sl], pr)
        n_em += 1
        n_flag += int(a["flag"])
        ok = all(close(a[x], b[x]) for x in ("rs", "vol63", "off_low252", "rsl_dd252", "rs_rise63", "peers_rs90", "prob"))
        ok = ok and all(a[x] == b[x] for x in ("eligible", "points", "flag", "watch"))
        bad_em += int(not ok)
        if fixture and len(fx["emergence"]) < 3 and (a["points"] >= 4 or len(fx["emergence"]) < 1):
            fx["emergence"].append({"ticker": names[j], "date": str(D["C"].index[t].date()), "C": Cn[sl, j].round(3).tolist(),
                                    "V": Vn[sl, j].round(0).tolist(), "RS": RSn[sl, j].tolist(), "spy": Sn[sl].round(3).tolist(),
                                    "peers": list(np.asarray(pr, float)), "want": {k: (None if isinstance(v, float) and not np.isfinite(v) else v)
                                                                                   for k, v in a.items()}})
    print(f"emergence: {n_em} rows, {n_flag} on the list, mismatches {bad_em}")
    # 2. fallen leaders
    s200 = D["C"].rolling(200, min_periods=200).mean()
    D2 = dict(D)
    D2["s200"] = s200
    code, _ = fl.scan(D2)
    jj, tt = np.nonzero(code > 0)
    pick = rng.choice(len(jj), min(300, len(jj)), replace=False)
    neg_j = rng.integers(0, code.shape[0], n)
    neg_t = rng.integers(600, code.shape[1], n)
    bad_fl, n_fire = 0, 0
    for j, t in list(zip(jj[pick], tt[pick])) + list(zip(neg_j, neg_t)):
        sl = slice(max(0, t - 503), t + 1)
        rs = RSn[sl, j].copy()
        rs[:-253] = np.nan
        a = fl.signal(Cn[sl, j], None, None, Vn[sl, j], rs)
        b = le.fl_signal(Cn[sl, j], Vn[sl, j], rs)
        n_fire += int(b["fires"])
        ok = a["trigger"] == b["trigger"] and a["ex_leader"] == b["ex_leader"] and close(a["depth"], b["depth"])
        bad_fl += int(not ok)
        if not ok:
            print("  mismatch", names[j], D["C"].index[t].date(), a, b)
        if fixture and b["fires"] and len(fx["fallen"]) < 2:
            fx["fallen"].append({"ticker": names[j], "date": str(D["C"].index[t].date()), "C": Cn[sl, j].round(3).tolist(),
                                 "V": Vn[sl, j].round(0).tolist(), "RS": rs.tolist(),
                                 "want": {"trigger": a["trigger"], "ex_leader": a["ex_leader"], "depth": a["depth"]}})
    print(f"fallen leaders: {len(pick)} firing bars + {n} random bars ({n_fire} fire), mismatches {bad_fl}")
    # 3. group slope
    ind = json.load(open(LG_ROOT + "/panel/industry_members.json"))["industries"]
    C2 = D["C"].iloc[-504:]
    V2 = D["V"].iloc[-504:]
    R2 = D["RS"].iloc[-504:]
    blk = le.group_slope(C2, V2, R2, {"industry": ind}, recent=250)
    gi = pd.read_parquet(LG_ROOT + "/opt3/gidx.parquet")
    gi.index = pd.to_datetime(gi.index)
    idx = gi[[k for k in gi.columns if k.startswith("I:")]].reindex(D["C"].index)
    S = (idx.rolling(200, min_periods=200).mean() / idx.rolling(200, min_periods=200).mean().shift(21) - 1) * 100
    ref_s, ref_r = S.iloc[-1], S.iloc[-1].rank(pct=True)
    live = blk["kinds"]["industry"]
    common = [k for k in live if "I:" + k in ref_s.index and np.isfinite(ref_s["I:" + k])]
    ds = max(abs(live[k][0] - ref_s["I:" + k]) for k in common)
    dr = max(abs(live[k][1] - ref_r["I:" + k]) for k in common)
    print(f"group slope: {len(common)} industries, max |slope diff| {ds:.3f} pts, max |rank diff| {dr:.3f}"
          f" (the study's opt3 index counts a member only on sessions it has a bar; ours forward-fills 5, as edges' group_index)")
    # the rule on the study's own slopes (rank from gs.rank_groups / edge3 takeoff), every session from 2018
    rk = S.rank(axis=1, pct=True)
    ev_old = (rk >= 0.9) & ((rk >= 0.9).shift(1).rolling(63, min_periods=63).max() == 0)
    ev_ref = ev_old & (rk.shift(1).notna().rolling(63, min_periods=63).sum() == 63)   # edge3_groups.takeoff since the fix
    ev_live = le.takeoffs(rk)
    m = ev_ref.index >= pd.Timestamp("2018-01-02")
    print(f"takeoffs: study rule {int(ev_ref[m].to_numpy().sum())}, port {int(ev_live[m].to_numpy().sum())}, "
          f"differ on {int((ev_ref[m] != ev_live[m]).to_numpy().sum())} cells (before the 2026-12-25 fix the rule gave "
          f"{int(ev_old[m].to_numpy().sum())})")
    # group_slope_rules.takes_off (the per-group live rule) on the same ranks
    rka = rk.to_numpy(float)
    tt = [t for t in range(64, len(rk)) if rk.index[t] >= pd.Timestamp("2018-01-02")]
    bad_to = sum(int(gs.takes_off(rka[t - 63:t + 1, k]) != bool(ev_live.iat[t, k])) for t in tt for k in range(rka.shape[1]))
    print(f"takeoffs: group_slope_rules.takes_off vs the port, {len(tt) * rka.shape[1]:,} cells, differ on {bad_to}")
    rr = np.array([gs.slope21(idx[k].dropna().to_numpy()) for k in idx.columns])
    print("group_slope_rules.slope21 vs the frame read, max diff", float(np.nanmax(np.abs(rr - S.iloc[-1].to_numpy()))))
    radar_shaped(D, t2i)
    if fixture:
        out = REPO / "tests" / "fixtures" / "leader_edges_rows.json"
        out.write_text(json.dumps(fx, separators=(",", ":"), allow_nan=True))
        print("wrote", out, out.stat().st_size, "bytes")
    return bad_em, bad_fl


RADAR_BARS = 502            # Yahoo's range=2y on a daily chart: about 502 sessions
RADAR_DATES = ("2019-06-28", "2019-12-31", "2020-06-30", "2020-12-31", "2021-06-30", "2021-12-31", "2022-06-30",
               "2022-12-30", "2023-06-30", "2023-12-29", "2024-06-28", "2024-12-31", "2025-06-30", "2025-12-31",
               "2026-03-31", "2026-06-30", "2026-09-30", "2026-12-18")


def raw_panel(index):
    """The panel's raw bars (no forward fill) on the study's sessions (lg_core.load's thin-session filter)."""
    P = Path(LG_ROOT) / "panel"
    F = {k: pd.read_parquet(P / f"{k}.parquet") for k in "chv"}
    cols = F["c"].columns
    return {k: v.reindex(index=index, columns=cols) for k, v in F.items()}


def radar_shaped(D, t2i):
    import theme_radar as tr
    raw = raw_panel(D["C"].index)
    idx = list(D["C"].index)
    tot = {"em_names": 0, "em_diff": 0, "em_pts": 0, "fl_fire": 0, "fl_diff": 0, "rs_sessions": []}
    worst = []
    for ds in RADAR_DATES:
        t = idx.index(pd.Timestamp(ds))
        sl = slice(t - RADAR_BARS + 1, t + 1)
        Cr = raw["c"].iloc[sl].drop(columns=["SPY", "QQQ"])
        Vr, Hr = raw["v"].iloc[sl][Cr.columns], raw["h"].iloc[sl][Cr.columns]
        rs_r = tr.rs_rating(raw["c"].iloc[sl])[Cr.columns]
        spy_r = raw["c"]["SPY"].iloc[sl]
        tot["rs_sessions"].append(int(rs_r.notna().any(axis=1).sum()))
        Cs = D["C"].iloc[sl][Cr.columns]
        a = le.emergence(Cr, Vr, rs_r, spy_r, t2i, H=Hr)
        b = le.emergence(Cs, D["V"].iloc[sl][Cr.columns], D["RS"].iloc[sl][Cr.columns], D["spy"].iloc[sl], t2i)
        A, B = a["items"], b["items"]
        names = set(A) | set(B)
        diff = {k for k in names if (A.get(k) or {}).get("p") != (B.get(k) or {}).get("p")}
        cross = {k for k in diff if ((A.get(k) or {}).get("p", 0) >= 5) != ((B.get(k) or {}).get("p", 0) >= 5)}
        fa = le.fallen_leaders(Cr, Vr, rs_r)
        fb = le.fallen_leaders(Cs, D["V"].iloc[sl][Cr.columns], D["RS"].iloc[sl][Cr.columns])
        f_a, f_b = fa["items"], fb["items"]
        trig = lambda it: (it.get("ma200"), it.get("rs80"))  # noqa: E731
        fd = {k for k in set(f_a) | set(f_b) if trig(f_a.get(k, {})) != trig(f_b.get(k, {}))}
        tot["arm"] = tot.get("arm", 0) + abs(fa["n_armed"] - fb["n_armed"])
        tot["arm_n"] = tot.get("arm_n", 0) + fb["n_armed"]
        tot["em_names"] += len(names)
        tot["em_diff"] += len(diff)
        tot["em_pts"] += len(cross)
        tot["fl_fire"] += len(set(f_a) | set(f_b))
        tot["fl_diff"] += len(fd)
        worst += [(ds, k, (A.get(k) or {}).get("p"), (B.get(k) or {}).get("p")) for k in sorted(diff)][:3]
        print(f"  {ds}: RS sessions {tot['rs_sessions'][-1]}; emergence 4+ names {len(names)}, points differ {len(diff)} "
              f"(list 5+ in/out {len(cross)}: {sorted(cross)[:6]}); ex-leader triggers {len(set(f_a) | set(f_b))}, differ {len(fd)} "
              f"{sorted(fd)[:6]}; armed {fa['n_armed']} vs {fb['n_armed']}")
    print(f"radar-shaped ({len(RADAR_DATES)} dates, raw closes, RS from {min(tot['rs_sessions'])}-{max(tot['rs_sessions'])} "
          f"sessions of raw-close history): emergence {tot['em_diff']} of {tot['em_names']} listed names differ in points, "
          f"{tot['em_pts']} cross the 5-point line; ex-leader triggers (last 10 sessions) {tot['fl_diff']} of {tot['fl_fire']} differ; "
          f"armed counts differ by {tot['arm']} of {tot['arm_n']} in all")
    print("  examples (date, ticker, points radar-shaped, points study inputs):", worst[:12])
    return tot


if __name__ == "__main__":
    main()
