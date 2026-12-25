"""leader_edges.py — three study edges read each evening for the radar (LEADER-EDGES, 2026-12-24).

Study: knowledge/leader-edges-2026-12.md (research folder knowledge/leader_greens/edges/, REPORT.md; scripts
scripts/leader_greens/edges/). Every definition and threshold below is the study's own (OURS, not the owner's), copied line
for line from its live rules (scripts/leader_greens/edges/emergence_rules.py, fallen_leader_rules.py, group_slope_rules.py),
so the app's numbers describe exactly what is listed. Change one and the study must be rerun.
Parity with the research code: tests/test_leader_edges.py and scripts/leader_greens/edges/parity_edges.py.

1. EARLY EMERGENCE (EM_*). A liquid name (50-day average $ volume >= EM_LIQ_DV, close >= EM_LIQ_PX) with RS EM_RS_LO..EM_RS_HI
   that has not been RS 90+ on any of the last EM_FRESH sessions scores one point for each input that passes:
     1 RS rating >= EM_CUT_RS
     2 63-session stdev of daily log returns (%) >= EM_CUT_VOL63
     3 close % above its 252-session closing low >= EM_CUT_OFF_LOW
     4 RS line (close / SPY) % under its 252-session high <= EM_CUT_RSL_DD (it came from far down)
     5 RS minus its lowest RS of the last 63 sessions >= EM_CUT_RS_RISE
     6 industry peers (its first Finviz industry, itself left out) at RS 90+ >= EM_CUT_PEERS90
   5 or 6 points = the list ("flag"); 4 = the watch tier. The frozen logistic on the same six inputs (`EM_MODEL_JSON`) sorts
   names inside the list. Needs 63 sessions of RS history: theme_radar pulls 2 years of bars and RS needs a year of closes,
   so the radar holds about 250 sessions of RS.
2. FALLEN LEADER (FL_*). An ex-leader comeback fires on session t when: the highest close of the last FL_LOOK sessions (P,
   session p) is above today's close; a "leader day" (liquid, RS >= FL_RS_LEADER, close at its 252-session closing high) came
   in the FL_LEAD_PRE sessions up to p (inside the window); the lowest close since p is FL_DEPTH or more under P; RS was under
   FL_RS_LOST on some session from p to yesterday; the name is liquid today; and today is the FIRST trigger since that low:
   "ma200" the close crosses back above the 200SMA (the card's main trigger) or "rs80" RS crosses up through FL_RS_TRIG
   (shown as stage 2). When both cross the same day the study's rule reads it as rs80.
   `armed` = the same ex-leader conditions with no 200SMA reclaim yet since the low (the card lists them with the 200-day).
3. GROUP 200-DAY SLOPE RANK (GS_*). Group index = 100 x the compounded MEDIAN member daily return over today's Finviz members
   with bars (>= GS_MIN_MEMBERS); slope = % change of its 200-day SMA over GS_SLOPE_N sessions; rank = percentile of the
   slope among groups of the same kind (industries with industries, themes with themes). "Takes off" = rank >= GS_TOP today
   and a computed rank under it on each of the previous GS_OUT sessions (a session with no rank doesn't count as outside;
   2026-12-25 review fix); its top 3 = the 3 liquid members with the highest RS that close
   (the group needs GS_TOP3_MIN liquid members with RS). Takeoffs are read for industries only (the study tested them there).

Everything here is pure; theme_radar.build_payload calls emergence(), fallen_leaders() and group_slope(), each in a try.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

# ── 1. early emergence (emergence_rules.py; cuts fit on 2018-2025 labelled rows by edge1_emergence.py) ──
EM_MODEL_JSON = ROOT / "knowledge" / "leader_greens" / "edges" / "emergence_model.json"
EM_CUT_RS = 70.0            # 1 RS rating >= 70 (strong, not yet a leader)
EM_CUT_VOL63 = 2.4889       # 2 63-session stdev of daily log returns, % (the kind of name that can double)
EM_CUT_OFF_LOW = 60.9194    # 3 % above the 252-session closing low (already well off the lows)
EM_CUT_RSL_DD = -19.7211    # 4 RS line % under its 252-session high, <= (the "early" part)
EM_CUT_RS_RISE = 36.0       # 5 RS minus its 63-session low (RS climbing fast)
EM_CUT_PEERS90 = 3.0        # 6 industry peers at RS 90+ (its group already leads)
# (input key, cut, direction): +1 = pass at >= cut, -1 = pass at <= cut. Order = the card's order.
EM_INPUTS = (("rs", EM_CUT_RS, 1), ("vol63", EM_CUT_VOL63, 1), ("off_low252", EM_CUT_OFF_LOW, 1),
             ("rsl_dd252", EM_CUT_RSL_DD, -1), ("rs_rise63", EM_CUT_RS_RISE, 1), ("peers_rs90", EM_CUT_PEERS90, 1))
EM_FLAG_POINTS = 5          # the list
EM_WATCH_POINTS = 4         # the watch tier (exactly 4)
EM_LIQ_DV = 20e6            # $, 50-day average of close x volume
EM_LIQ_PX = 5.0
EM_RS_LO, EM_RS_HI = 40, 89  # RS window of the universe
EM_FRESH = 63               # RS < 90 on each of the last 63 sessions (not a returning ex-leader)
EM_PEERS_MIN = 3            # fewer peers than this: the peers input reads 0
_EM_MODEL = json.loads(EM_MODEL_JSON.read_text())


def _roll_max(x, n, minp):
    v = x[-n:]
    v = v[np.isfinite(v)]
    return v.max() if len(v) >= minp else np.nan


def em_inputs(C, V, RS, spy_c, peer_rs_today) -> dict:
    """PURE. One name's arrays (oldest first, last = tonight) → the six inputs (emergence_rules.inputs, line for line)."""
    C = np.asarray(C, float)
    RS = np.asarray(RS, float)
    S = np.asarray(spy_c, float)
    lr = np.diff(np.log(C[-64:]))
    vol63 = np.std(lr, ddof=1) * 100 if np.isfinite(lr).all() and len(lr) == 63 else np.nan
    lo = C[-252:]
    lo = lo[np.isfinite(lo)]
    off_low = (C[-1] / lo.min() - 1) * 100 if len(lo) >= 200 else np.nan
    with np.errstate(all="ignore"):
        rl = C / S
    rlmax = _roll_max(rl, 252, 126)
    rsl_dd = (rl[-1] / rlmax - 1) * 100
    r63 = RS[-63:]
    r63 = r63[np.isfinite(r63)]
    rs_rise = RS[-1] - r63.min() if len(r63) >= 10 else np.nan
    peers = np.asarray(peer_rs_today, float)
    return dict(rs=RS[-1], vol63=vol63, off_low252=off_low, rsl_dd252=rsl_dd, rs_rise63=rs_rise,
                peers_rs90=float(np.nansum(peers >= 90)) if len(peers) >= EM_PEERS_MIN else 0.0)


def em_passes(x: dict) -> list[int]:
    """PURE. 1/0 per input in EM_INPUTS order (a missing read is 0)."""
    out = []
    for k, cut, d in EM_INPUTS:
        v = x[k]
        out.append(int(bool(np.isfinite(v) and ((v >= cut) if d > 0 else (v <= cut)))))
    return out


def em_points(x: dict) -> int:
    return int(sum(em_passes(x)))


def em_logit_prob(x: dict, model: dict | None = None) -> float:
    """PURE. The frozen logistic's probability (emergence_rules.logit_prob); a missing input adds nothing."""
    L = (model or _EM_MODEL)["logit"]
    tr = dict(rs=x["rs"] / 100, vol63=np.log(np.clip(x["vol63"], 0.3, 30)),
              off_low252=np.log1p(np.clip(x["off_low252"], 0, 500) / 100),
              rsl_dd252=np.clip(x["rsl_dd252"], -90, 0) / 100, rs_rise63=np.clip(x["rs_rise63"], 0, 99) / 100,
              peers_rs90=np.log1p(np.clip(x["peers_rs90"], 0, 50)))
    z = L["intercept"] + sum(L["coef"][k] * ((tr[k] - L["mean"][k]) / L["sd"][k]) for k in tr if np.isfinite(tr[k]))
    return float(1 / (1 + np.exp(-z)))


def em_eligible(C, V, RS) -> bool:
    """PURE. The universe gate (emergence_rules.eligible)."""
    C = np.asarray(C, float)
    V = np.asarray(V, float)
    RS = np.asarray(RS, float)
    with np.errstate(all="ignore"):
        dv50 = np.nanmean((C * V)[-50:]) if len(C) >= 50 and np.isfinite((C * V)[-50:]).any() else np.nan
    r = RS[-EM_FRESH:]
    return bool(dv50 >= EM_LIQ_DV and C[-1] >= EM_LIQ_PX and EM_RS_LO <= RS[-1] <= EM_RS_HI
                and np.all(np.nan_to_num(r, nan=0) < 90))


def em_signal(C, V, RS, spy_c, peer_rs_today) -> dict:
    """PURE. emergence_rules.signal: {eligible, points, flag, watch, prob, the six inputs}."""
    x = em_inputs(C, V, RS, spy_c, peer_rs_today)
    p = em_points(x)
    ok = em_eligible(C, V, RS)
    return dict(eligible=ok, points=p, flag=ok and p >= EM_FLAG_POINTS, watch=ok and p == EM_WATCH_POINTS,
                prob=em_logit_prob(x), **x)


def _rd(x, nd=1):
    if x is None or not np.isfinite(x):
        return None
    return int(round(float(x))) if nd == 0 else round(float(x), nd)


def _prep(C: pd.DataFrame, V: pd.DataFrame | None = None) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    """The study's panel conventions (lg_core.load): closes forward-filled up to 5 sessions, missing volume = 0."""
    Cf = C.ffill(limit=5)
    Vf = V.reindex_like(C).fillna(0) if V is not None else None
    return Cf, Vf


def _groups(cols: list[str], industry_of: dict[str, str]) -> dict[str, list[int]]:
    g: dict[str, list[int]] = {}
    for j, t in enumerate(cols):
        k = industry_of.get(t)
        if k is not None:
            g.setdefault(k, []).append(j)
    return g


def _last_high(H: pd.DataFrame | None, C: pd.DataFrame) -> np.ndarray:
    """Tonight's high per column of C (raw: NaN where the name has no bar tonight), or all NaN without H."""
    if H is None:
        return np.full(len(C.columns), np.nan)
    return H.reindex(index=C.index, columns=C.columns).iloc[-1].to_numpy(float) if len(C) else np.full(len(C.columns), np.nan)


def emergence(C: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame, spy: pd.Series | None,
              industry_of: dict[str, str], H: pd.DataFrame | None = None) -> dict:
    """PURE. The radar's `emergence` block for the last session: {date, items: {ticker: item}, n, rules}. Items are the names
    on the list (5-6 points) and the watch tier (4): `p` points, `pr` the frozen logistic's probability, `x` the six inputs
    [RS, vol63 %, % over the 252-day low, RS line % under its high, RS rise, peers at RS 90+], `ok` 1/0 per input, `h`
    tonight's high (null without a bar tonight or without H): the study's tested entry (pdh) is the first session in the next
    20 whose high breaks the prior day's, so tonight's high is the price that entry would fill at or above.
    `n` = {flag, watch, eligible}. spy: the benchmark's closes (indexed like C); without it input 4 reads 0."""
    Cf, Vf = _prep(C, V)
    R = rs.reindex(index=C.index, columns=C.columns).to_numpy(float)
    Ca, Va = Cf.to_numpy(float), Vf.to_numpy(float)
    S = (spy.reindex(C.index).ffill(limit=5).to_numpy(float) if spy is not None
         else np.full(len(C), np.nan))
    cols = list(C.columns)
    groups = _groups(cols, industry_of)
    hi = _last_high(H, C)
    items, n = {}, {"flag": 0, "watch": 0, "eligible": 0}
    for j, tk in enumerate(cols):
        c = Ca[:, j]
        if not np.isfinite(c[-1]) or not np.isfinite(R[-1, j]):
            continue
        if not em_eligible(c, Va[:, j], R[:, j]):
            continue
        n["eligible"] += 1
        g = groups.get(industry_of.get(tk), [])
        peers = [p for p in g if p != j]
        s = em_signal(c, Va[:, j], R[:, j], S, R[-1, peers] if peers else [])
        if s["points"] < EM_WATCH_POINTS:
            continue
        n["flag" if s["flag"] else "watch"] += 1
        x = [s["rs"], s["vol63"], s["off_low252"], s["rsl_dd252"], s["rs_rise63"], s["peers_rs90"]]
        items[tk] = {"p": s["points"], "pr": _rd(s["prob"], 3),
                     "x": [_rd(x[0], 0), _rd(x[1], 3), _rd(x[2], 1), _rd(x[3], 1), _rd(x[4], 0), _rd(x[5], 0)],
                     "ok": em_passes(s), "h": _rd(hi[j], 2)}
    return {"date": C.index[-1].strftime("%Y-%m-%d") if len(C) else None, "items": dict(sorted(items.items())),
            "n": n, "rules": em_rules()}


def em_rules() -> dict:
    return {"cuts": [c for _, c, _ in EM_INPUTS], "flag_points": EM_FLAG_POINTS, "watch_points": EM_WATCH_POINTS,
            "liq_dv_m": EM_LIQ_DV / 1e6, "rs": [EM_RS_LO, EM_RS_HI], "fresh": EM_FRESH, "model": _EM_MODEL.get("version")}


# ── 2. fallen leader (fallen_leader_rules.py) ──
FL_DEPTH = 0.35            # the fall: lowest close since the peak 35%+ under it
FL_LOOK = 252              # peak window = the RS history the app holds
FL_LEAD_PRE = 126          # a leader day within 126 sessions before the peak (option 4)
FL_RS_LEADER = 90
FL_RS_LOST = 50
FL_RS_TRIG = 80            # stage 2: RS crosses up through 80
FL_LIQ_DV = 20e6
FL_LIQ_PX = 5.0
FL_RECENT = 10             # the card lists triggers from the last 10 sessions (ours: about 3.5 fire a week)
FL_ARMED_MAX = 40          # armed names written, nearest to their 200-day first (ours; size cap)
FL_PDH_LOOK = 20           # the tested entry: the first prior-day-high break within 20 sessions of the trigger (common.py pdh)


def _sma(x, n):
    x = np.asarray(x, float)
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        ok = np.isfinite(x)
        cs = np.cumsum(np.insert(np.where(ok, x, 0.0), 0, 0.0))
        cn = np.cumsum(np.insert(ok.astype(float), 0, 0.0))
        s = (cs[n:] - cs[:-n]) / n
        full = (cn[n:] - cn[:-n]) == n
        out[n - 1:] = np.where(full, s, np.nan)
    return out


def fl_arrays(C, V) -> dict:
    """PURE. One name's helper series as fallen_leader_rules.signal builds them (liquid, 252-session closing high, 200SMA)."""
    C = np.asarray(C, float)
    V = np.asarray(V, float)
    dv50 = _sma(C * V, 50)
    with np.errstate(invalid="ignore"):
        liq = (dv50 >= FL_LIQ_DV) & (C >= FL_LIQ_PX)
    # the study's per-bar nanmax of C[max(0, k-251):k+1] from bar 199 on, as one rolling max (NaN-skipping)
    hi252 = np.array(pd.Series(C).rolling(252, min_periods=1).max(), dtype=float)
    hi252[:199] = np.nan
    return {"liq": liq, "hi252": hi252, "s200": _sma(C, 200)}


def fl_signal(C, V, RS, A: dict | None = None) -> dict:
    """PURE. The live read for the LAST bar of one name (fallen_leader_rules.signal, line for line; A = fl_arrays(C, V),
    passed in when the caller reads several sessions of one name). Adds `lo` (index of the post-peak low), `p` (peak index),
    `armed` (every condition but the trigger holds, and no 200SMA reclaim has come since the low) and `liq`."""
    C = np.asarray(C, float)
    RS = np.asarray(RS, float)
    t = len(C) - 1
    out = dict(fires=False, trigger=None, ex_leader=False, depth=np.nan, peak=np.nan, armed=False, p=None, lo=None)
    if t < FL_LOOK + 1:
        return out
    A = A or fl_arrays(C, V)
    liq, hi252, s200 = A["liq"][:t + 1], A["hi252"][:t + 1], A["s200"][:t + 1]
    w0 = t - FL_LOOK + 1
    p = w0 + int(np.argmax(C[w0:t + 1]))   # as the study: a NaN in the window wins argmax and ends the read below
    P = C[p]
    out["peak"], out["p"] = P, p
    if not (C[t] < P) or p >= t:
        return out
    lo_i = p + int(np.argmin(C[p:t + 1]))
    depth = 1 - C[lo_i] / P
    out["depth"], out["lo"] = depth, lo_i
    k0 = max(p - FL_LEAD_PRE, w0)
    ks = np.arange(k0, p + 1)
    with np.errstate(invalid="ignore"):
        lead = liq[ks] & (RS[ks] >= FL_RS_LEADER) & (C[ks] >= hi252[ks])
    out["ex_leader"] = bool(np.nansum(lead) > 0)
    with np.errstate(all="ignore"):
        lost = bool(np.nanmin(RS[p:t]) < FL_RS_LOST) if t > p and np.isfinite(RS[p:t]).any() else False
    if depth < FL_DEPTH or not lost or not liq[t]:
        return out
    seg = np.arange(max(lo_i + 1, 1), t + 1)
    if len(seg) == 0:
        out["armed"] = bool(C[t] <= s200[t])
        return out
    with np.errstate(invalid="ignore"):
        x80 = (RS[seg] >= FL_RS_TRIG) & (RS[seg - 1] < FL_RS_TRIG)
        x200 = (C[seg] > s200[seg]) & (C[seg - 1] <= s200[seg - 1])
    if x80[-1] and x80.sum() == 1:
        out.update(trigger="rs80")
    elif x200[-1] and x200.sum() == 1:
        out.update(trigger="ma200")
    out["fires"] = out["trigger"] is not None
    out["armed"] = not bool(x200.any()) and bool(C[t] <= s200[t])
    return out


def fl_rsl_share(c, spy, t: int, p: int) -> float:
    """PURE. How much of its own drop the RS line (close / SPY) has won back at session t (ENTRY-PROOFS, 2026-12-25, ours;
    scripts/entry_proofs/fallen_sort.py `rsl_share`): (tonight - its low since the price peak p) / (its high of the
    FL_LOOK-session window up to p - that low). NaN when a read is missing."""
    with np.errstate(all="ignore"):
        r = np.asarray(c, float)[t - FL_LOOK + 1:t + 1] / np.asarray(spy, float)[t - FL_LOOK + 1:t + 1]
    q = p - (t - FL_LOOK + 1)
    if q < 0 or not np.isfinite(r[-1]) or not np.isfinite(r[q:]).any() or not np.isfinite(r[:q + 1]).any():
        return np.nan
    lo, hi = np.nanmin(r[q:]), np.nanmax(r[:q + 1])
    return float((r[-1] - lo) / (hi - lo)) if hi > lo else np.nan


def fallen_leaders(C: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame, H: pd.DataFrame | None = None,
                   recent: int = FL_RECENT, O: pd.DataFrame | None = None, spy: pd.Series | None = None) -> dict:
    """PURE. The radar's `fallen` block: {date, items, armed, n_armed, rules}.
    items {ticker: {ma200: date|null, rs80: date|null, dep: % fall, pk: [peak date, close], lo: low date, rs, c, s200, h, pe}}:
    ex-leaders whose first 200SMA reclaim or RS-80 cross since the post-peak low came in the last `recent` sessions. h = tonight's
    high (raw; null without a bar or without H). pe = the 200-day trigger's tested entry (the first session within FL_PDH_LOOK
    after it whose high broke the prior day's, filled at max(open, prior high)): [date, fill price, 0] once it came, [null, h,
    sessions left] while it can still come (then a break of tonight's high is that entry), [null, null, 0] when the window
    passed with none; null without an ma200 trigger or without H.
    rsl = the share of its own drop the RS line (close / SPY) had won back, read at the 200-day reclaim (tonight without one);
    null without spy. The study's sort (knowledge/entry-proofs-2026-12.md).
    armed {ticker: {dep, pk, s200, gap (% the 200-day is above the close), rs, c, h, rsl (tonight)}}: ex-leaders that fell 35%+ and lost RS 50,
    not back over the 200-day since the low (the FL_ARMED_MAX nearest to it). (The study's QQQ-over-its-200-day split is quoted
    on the card from the study; the radar carries no QQQ read: field dropped 2026-12-25, it was always null.)"""
    Cf, Vf = _prep(C, V)
    Hr = H.reindex(index=C.index, columns=C.columns).to_numpy(float) if H is not None else None
    Oa = O.reindex(index=C.index, columns=C.columns).to_numpy(float) if O is not None else None
    R = rs.reindex(index=C.index, columns=C.columns).to_numpy(float)
    Ca, Va = Cf.to_numpy(float), Vf.to_numpy(float)
    S = spy.reindex(C.index).ffill(limit=5).to_numpy(float) if spy is not None else None
    dates = [d.strftime("%Y-%m-%d") for d in C.index]
    end = len(C) - 1
    items, armed = {}, {}
    for j, tk in enumerate(C.columns):
        c = Ca[:, j]
        if not np.isfinite(c[-1]):
            continue
        A = fl_arrays(c, Va[:, j])
        now = fl_signal(c, None, R[:, j], A)
        rec = {}
        for t in range(max(FL_LOOK + 1, end - recent + 1), end + 1):
            s = now if t == end else fl_signal(c[:t + 1], None, R[:t + 1, j], A)
            if s["fires"] and s["ex_leader"]:
                rec[s["trigger"]] = (t, s)
        h = _rd(Hr[end, j], 2) if Hr is not None else None
        if rec:
            t_last, s_last = max(rec.values(), key=lambda v: v[0])
            p, lo = s_last["p"], s_last["lo"]
            t_rsl, p_rsl = (rec["ma200"][0], rec["ma200"][1]["p"]) if "ma200" in rec else (end, s_last["p"])
            items[tk] = {"ma200": dates[rec["ma200"][0]] if "ma200" in rec else None,
                         "rs80": dates[rec["rs80"][0]] if "rs80" in rec else None,
                         "dep": _rd(s_last["depth"] * 100), "pk": [dates[p], _rd(s_last["peak"], 2)], "lo": dates[lo],
                         "rs": None if not np.isfinite(R[end, j]) else int(R[end, j]), "c": _rd(c[end], 2),
                         "s200": _rd(A["s200"][end], 2), "h": h,
                         "rsl": _rd(fl_rsl_share(c, S, t_rsl, p_rsl), 3) if S is not None and p_rsl is not None else None,
                         "pe": fl_pdh_entry(Hr[:, j], Oa[:, j] if Oa is not None else None, rec["ma200"][0], dates)
                         if "ma200" in rec and Hr is not None else None}
        elif now["armed"] and now["ex_leader"] and np.isfinite(A["s200"][end]):
            armed[tk] = {"dep": _rd(now["depth"] * 100), "pk": [dates[now["p"]], _rd(now["peak"], 2)],
                         "lo": dates[now["lo"]], "s200": _rd(A["s200"][end], 2),
                         "gap": _rd((A["s200"][end] / c[end] - 1) * 100),
                         "rs": None if not np.isfinite(R[end, j]) else int(R[end, j]), "c": _rd(c[end], 2), "h": h,
                         "rsl": _rd(fl_rsl_share(c, S, end, now["p"]), 3) if S is not None else None}
    near = sorted(armed, key=lambda k: (armed[k]["gap"] if armed[k]["gap"] is not None else 1e9, k))[:FL_ARMED_MAX]
    return {"date": dates[-1] if dates else None, "items": dict(sorted(items.items())),
            "armed": {k: armed[k] for k in sorted(near)}, "n_armed": len(armed), "rules": fl_rules()}


def fl_pdh_entry(H, O, t_sig: int, dates: list[str], look: int | None = None):
    """PURE. The 200-day trigger's tested entry (common.py pdh, look FL_PDH_LOOK): the first session k in (t_sig, t_sig + look]
    with H[k] > H[k-1], filled at max(O[k], H[k-1]) (the prior high when O is None). → [date, fill, 0] once it came; [None,
    tonight's high, sessions left] while the window is open; [None, None, 0] when it passed with none. A missing bar never
    breaks."""
    look = FL_PDH_LOOK if look is None else look
    H = np.asarray(H, float)
    end = len(H) - 1
    for k in range(t_sig + 1, min(end, t_sig + look) + 1):
        if np.isfinite(H[k]) and np.isfinite(H[k - 1]) and H[k] > H[k - 1]:
            o = O[k] if O is not None else np.nan
            return [dates[k], _rd(max(o, H[k - 1]) if np.isfinite(o) else H[k - 1], 2), 0]
    left = t_sig + look - end
    return [None, _rd(H[end], 2), left] if left > 0 else [None, None, 0]


def fl_rules() -> dict:
    return {"depth": FL_DEPTH, "look": FL_LOOK, "lead_pre": FL_LEAD_PRE, "rs_leader": FL_RS_LEADER, "rs_lost": FL_RS_LOST,
            "rs_trig": FL_RS_TRIG, "recent": FL_RECENT, "liq_dv_m": FL_LIQ_DV / 1e6}


# ── 3. group 200-day slope rank (group_slope_rules.py) ──
GS_SLOPE_N = 21            # % change of the 200-day SMA over 21 sessions (10 / 42 / 63 gave the same IC)
GS_SMA = 200
GS_MIN_MEMBERS = 5         # members with bars
GS_TOP, GS_STRONG, GS_WEAK = 0.9, 0.7, 0.2
GS_OUT = 63                # "takes off": under GS_TOP on each of the previous 63 sessions
GS_TOP3_MIN = 4            # liquid members with an RS read needed to name a top 3 (study)
GS_TAKEOFF_RECENT = 10     # takeoffs from the last 10 sessions are written (ours: ~28 a year)
GS_LIQ_DV = 20e6
GS_LIQ_PX = 5.0


def group_index(close) -> np.ndarray:
    """PURE. sessions x members closes (NaN where no bar) → the median member's daily return, compounded (first valid day
    = 100). group_slope_rules.group_index, line for line."""
    close = np.asarray(close, float)
    with np.errstate(all="ignore"):
        r = close[1:] / close[:-1] - 1
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            med = np.nanmedian(r, axis=1) if r.shape[1] else np.full(len(r), np.nan)
    med = np.concatenate([[np.nan], med])
    idx = np.nancumprod(1 + np.nan_to_num(med, nan=0.0)) * 100
    idx[np.cumsum(np.isfinite(med)) == 0] = np.nan
    return idx


def slope_series(idx: pd.DataFrame, n: int = GS_SLOPE_N) -> pd.DataFrame:
    """PURE. Group indices (sessions x groups) → slope_n per session (edge3_groups.slopes)."""
    s200 = idx.rolling(GS_SMA, min_periods=GS_SMA).mean()
    return (s200 / s200.shift(n) - 1) * 100


def gs_zone(rank) -> str | None:
    if rank is None or not np.isfinite(rank):
        return None
    return "top" if rank >= GS_TOP else "strong" if rank >= GS_STRONG else "weak" if rank < GS_WEAK else "middle"


def takeoffs(rank: pd.DataFrame) -> pd.DataFrame:
    """PURE. Ranks (sessions x groups) → True where a group enters the top decile after GS_OUT sessions out of it
    (edge3_groups.takeoff: top & the previous GS_OUT sessions all ranked and all under GS_TOP). A session with no rank (the
    slope not yet computable, too few members) is not "outside": without this the first sessions after a group's slope
    becomes computable read as take-offs (19 of the 22 the fix removed, 2018-26, were late 2018, the panel's warm-up)."""
    top = (rank >= GS_TOP)
    prev = top.astype(float).shift(1).rolling(GS_OUT, min_periods=GS_OUT).max()
    ranked = rank.shift(1).notna().rolling(GS_OUT, min_periods=GS_OUT).sum() == GS_OUT
    return top & (prev == 0) & ranked


def group_slope(C: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame, baskets: dict[str, dict[str, list[str]]],
                sym=lambda t: t, recent: int = GS_TAKEOFF_RECENT) -> dict:
    """PURE. The radar's `group_slope` block: {date, kinds: {kind: {group: [slope %, rank 0-1]}}, takeoff: [...], rules}.
    baskets: {kind: {group: [tickers]}} (today's Finviz lists); sym maps a list ticker to a column of C.
    takeoff (industries): [{g, d (the takeoff session), s (sessions ago), top: [[ticker, RS then, RS tonight], …]}]."""
    Cf, Vf = _prep(C, V)
    R = rs.reindex(index=C.index, columns=C.columns)
    out = {"date": C.index[-1].strftime("%Y-%m-%d") if len(C) else None, "kinds": {}, "takeoff": [], "rules": gs_rules()}
    dv50 = (Cf * Vf).rolling(50, min_periods=50).mean()
    liq = (dv50 >= GS_LIQ_DV) & (Cf >= GS_LIQ_PX)
    for kind, groups in baskets.items():
        idx = {}
        mem = {}
        for g, tickers in groups.items():
            cols = [c for c in dict.fromkeys(sym(t) for t in tickers) if c in Cf.columns and c not in ("SPY", "QQQ")]
            if len(cols) >= GS_MIN_MEMBERS:
                idx[g] = group_index(Cf[cols].to_numpy(float))
                mem[g] = cols
        if not idx:
            continue
        I = pd.DataFrame(idx, index=C.index)
        S = slope_series(I)
        rk = S.rank(axis=1, pct=True)
        last_s, last_r = S.iloc[-1], rk.iloc[-1]
        out["kinds"][kind] = {g: [_rd(last_s[g], 2), _rd(last_r[g], 3)] for g in sorted(idx)
                              if np.isfinite(last_s[g])}
        if kind != "industry":
            continue
        ev = takeoffs(rk)
        end = len(C) - 1
        for t in range(max(0, end - recent + 1), end + 1):
            for g in sorted(ev.columns[ev.iloc[t].to_numpy(bool)]):
                jj = [c for c in mem[g] if bool(liq.iat[t, Cf.columns.get_loc(c)]) and np.isfinite(R.iat[t, R.columns.get_loc(c)])]
                if len(jj) < GS_TOP3_MIN:
                    continue
                top = sorted(jj, key=lambda c: (-R.at[C.index[t], c], mem[g].index(c)))[:3]
                out["takeoff"].append({"g": g, "d": C.index[t].strftime("%Y-%m-%d"), "s": end - t,
                                       "top": [[c, int(R.at[C.index[t], c]),
                                                None if not np.isfinite(R.at[C.index[end], c]) else int(R.at[C.index[end], c])]
                                               for c in top]})
    out["takeoff"].sort(key=lambda e: (e["s"], e["g"]))
    return out


def gs_rules() -> dict:
    return {"n": GS_SLOPE_N, "sma": GS_SMA, "min_members": GS_MIN_MEMBERS, "top": GS_TOP, "strong": GS_STRONG,
            "weak": GS_WEAK, "out": GS_OUT, "recent": GS_TAKEOFF_RECENT}
