"""leader_health.py — a top RS leader's 15% pullback: green flags, red flags, the tested entry (LEADER-HEALTH, 2026-12-24).

Owner green light (2026-12-24): "Leader health card in the app: when a top RS leader breaks 15%, show its green-flag
count next to the quant-2 red flags. Same kind of card as the rested leg, with signs and results only." And the live
tally: "log every green-flag signal from today onward... true out-of-sample results" (issue #630's pattern).

Study: knowledge/leader-greens-2026-12.md option 1. Every definition below is the study's (ours, not the owner's), copied
from scripts/leader_greens/build_opt1.py (find_events), opt1_green_flags.py and addon_opt1_fills.py (E5), so the card's
numbers (knowledge/leader_greens/card_numbers.json) describe exactly what is listed. Change one and the study must be rerun.

  break   a liquid name (50-day average $ volume >= LH_LIQ_DV_M, close >= LH_LIQ_PRICE) with RS rating >= LH_RS_MIN closes
          at a LH_HIGH_SESSIONS-session closing high (a "qualifying high"); later, within LH_WITHIN sessions of the last
          qualifying high and while liquid, it closes LH_DEPTH or more under its highest close since then. One break per
          qualifying run: the next qualifying high re-arms it.
  flags   read at the break close. G1 close more than LH_G1_S200_PCT % above the 200SMA; G2 LH_RET_SESSIONS-session return
          >= LH_G2_RET_PCT %; G3 break-day volume under LH_G3_VOL_X x its LH_VOL_AVG-day average (today included); G4 the
          median RS of the other stocks in its Finviz industry (LH_PEER_MIN or more) >= LH_G4_PEER_RS. A flag with no read
          counts as not green, as in the study. Red = 4 - green: the complements at the quant-2 tops study's own thresholds
          (knowledge/leader-tops-2026-12.md item 3). G1-G3 are its first three red flags flipped exactly; its weak-group
          flag read the 10 most-correlated peers, while G4 reads the Finviz industry peers (the green-flag study's
          definition), so G4 is the same threshold on a different peer set. `heavy` = break-day volume >= LH_G3_VOL_X x
          average, the tops study's best single red flag.
  after   read from the break day to tonight (the tops study's post-break confirmations, definitions as relayed in the
          follow-on brief): `rt` failed 50-day retest = LH_RETEST_CLOSES+ closes under the 50SMA since the break, then a
          session whose high comes within LH_RETEST_PCT % of the 50SMA (or above it) and closes under it; `u50` =
          LH_UNDER50_RUN closes in a row under the 50SMA.
  entry   the study's E5 ("p" fill): the first session within LH_ENTRY_SESSIONS after the break whose low is under the
          prior session's low and whose high reaches it, filled at that prior low; stop LH_STOP_ATR x ATR (Wilder 14) under
          that session's low (the owner's U&R stop); exit the first later close under the 50SMA. Each session the stop is
          checked first and a gap through it fills at the open; R counts LH_SLIP_ATR per side.
  won     (ENTRY-PROOFS, 2026-12-25, knowledge/entry-proofs-2026-12.md; ours) the share of the drop won back, read at each close:
          (close - lowest low since the break, break day included) / (old peak - that low). Item `lo` = that low, `won` = the
          share (0..1), `h` = tonight's high and `a` = tonight's ATR; `won`, `h` and `a` are null without a bar tonight. The study's
          entry is the next session's break of `h`, stop 1 ATR under the fill. The study's rec (scripts/entry_proofs/after_break_triggers.py) at the prior close.
  listed  from the break until a close above the old peak (resumed) or LH_TRACK_SESSIONS sessions; a name that left stays
          in `gone` LH_GONE_SESSIONS sessions with why.
  score   (item `sc` tonight, `sp` the close before, `sb` at the break) the leader-health score (LH, the score study: knowledge/leader-greens-2026-12.md § The leader-health score; ours),
          read at any session's close, the same rules at the break and every later session: +1 close >= LH_SCORE_S200_FAR_PCT %
          above the 200SMA; +1 the industry peers' median RS (as G4) >= LH_SCORE_PEER_RS; +1 close above the 50SMA; -1 close
          below the 200SMA; -1 RS rating below LH_SCORE_RS_WEAK. Range LH_SCORE_MIN..LH_SCORE_MAX. An input with no read
          scores 0, as in the study. Item `sb` = the score at the break close, `sc` = tonight's, `si` tonight's five inputs
          (1/0), `sv` tonight's values [200SMA %, peers' RS, 50SMA %]; the tested entry's `se` = the score at the close
          before its fill (the study's pullback rows: tonight's score, tomorrow's order). Parity with the study's own code
          (scripts/leader_greens/score/score_rules.py): tests/test_leader_health.py and scripts/leader_greens/parity_score.py.

Window: theme_radar pulls 2 years, and RS needs a year of closes, so breaks whose qualifying high is within the last ~250
sessions read exactly as on 10 years of bars (every listed name: a break is within 126 sessions of its qualifying high and
is listed for at most LH_TRACK_SESSIONS more).
Everything here is pure except append_signals (one CSV append).
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

import numpy as np
import pandas as pd

LH_RS_MIN = 90              # RS rating at the qualifying high (study RS_LEADER)
LH_LIQ_DV_M = 20.0          # $M, 50-day average of close x volume (study LIQ_DV)
LH_LIQ_DV_SESSIONS = 50
LH_LIQ_PRICE = 5.0
LH_HIGH_SESSIONS = 252      # closing-high window; the study's rolling max allows 200 sessions at the start
LH_HIGH_MIN_SESSIONS = 200
LH_WITHIN = 126             # the break must come within this many sessions of the last qualifying high
LH_DEPTH = 0.15             # the break: a close this far under the highest close since the qualifying high
LH_TRACK_SESSIONS = 126     # listed this long after the break unless it resumes first (ours)
LH_GONE_SESSIONS = 5        # a name that left stays in `gone` this many sessions (as RL_GONE_SESSIONS)
LH_G1_S200_PCT = 10.0       # G1: close more than 10% above the 200SMA
LH_G2_RET_PCT = 30.0        # G2: 6-month return >= 30%
LH_RET_SESSIONS = 126
LH_G3_VOL_X = 2.0           # G3: break-day volume < 2x the 50-day average; heavy = >= 2x
LH_VOL_AVG = 50
LH_VOL_AVG_MIN = 20         # the study's average starts after 20 sessions
LH_G4_PEER_RS = 75          # G4: industry peers' median RS >= 75
LH_PEER_MIN = 3
LH_RETEST_CLOSES = 5        # failed 50-day retest: 5+ closes under the 50SMA first...
LH_RETEST_PCT = 1.0         # ...then a high within 1% of the 50SMA and a close under it
LH_UNDER50_RUN = 10         # ten closes in a row under the 50SMA
LH_ENTRY_SESSIONS = 40      # the tested U&R must come within 40 sessions of the break
LH_STOP_ATR = 0.1           # owner's U&R stop: 0.1 ATR under the entry day's low
LH_SLIP_ATR = 0.02          # = SLIPPAGE_ATR, per side
LH_MAX_HOLD = 250
LH_ATR_PERIOD = 14
LH_SMA_MID, LH_SMA_LONG = 50, 200
# The leader-health score (LH; ours, the score study 2026-12-24). Every threshold is the study's: change one and the study
# (scripts/leader_greens/score/) and knowledge/leader_greens/lh_score_card_table.json must be rerun.
LH_SCORE_S200_FAR_PCT = 10.0    # +1: close at least 10% above the 200SMA (>=; G1 is "more than")
LH_SCORE_PEER_RS = 75           # +1: the industry peers' median RS (G4's peers: 3+ other members) at least 75
LH_SCORE_RS_WEAK = 80           # -1: RS rating below 80 (the tops study's post-break red confirmation)
# points per input, in this order: 200SMA far, peers, above the 50SMA, below the 200SMA, RS weak
LH_SCORE_POINTS = (1, 1, 1, -1, -1)
LH_SCORE_MIN, LH_SCORE_MAX = -2, 3
# The live track record (owner: "from today onward"): breaks on or after LH_LIVE_FROM, and their tested U&R entries,
# are appended to LH_SIGNALS_CSV once each and never rewritten. The study's bars end 2026-12-18 (a Friday), so the record
# starts with the next session, 2026-12-21: every break is in the backtest or in the live record, none in neither.
LH_LIVE_FROM = "2026-12-21"
# A break (or a tested fill) is logged only while it is within LH_CATCHUP sessions of the run's last session: that covers
# a missed night or two, and keeps out a "past" break that only appears later because the bars changed (the RS
# cross-section shifts as names join or leave the radar; a split adjustment rewrites old closes). The first run (no log
# file yet) is exempt and catches up every break since LH_LIVE_FROM once.
LH_CATCHUP = 3
LH_SIGNALS_CSV = Path(__file__).resolve().parent.parent / "data" / "themes" / "leader_health_signals.csv"
LH_SIGNAL_COLS = ["kind", "date", "ticker", "break_date", "peak_date", "peak", "close", "depth", "g1", "g2", "g3", "g4",
                  "greens", "red", "heavy", "s200_pct", "ret126", "vol_x", "peer_rs", "rs", "entry", "stop", "stop_atr",
                  "atr", "lh_break", "lh_entry", "logged_at"]
# lh_break = the LH score at the break close; lh_entry = the LH score at the close before the tested fill (ur rows only).
# Outcomes the live tally scores (the study's labels): a new closing high above the old peak within LH_NH_SESSIONS;
# final = none within LH_FINAL_SESSIONS.
LH_NH_SESSIONS = 120
LH_FINAL_SESSIONS = 250


def _sig(x, digits=5):
    if x is None or not np.isfinite(x):
        return None
    if x == 0:
        return 0.0
    return float(round(x, -int(math.floor(math.log10(abs(x)))) + digits - 1))


def _rd(x, nd=1):
    return None if x is None or not np.isfinite(x) else round(float(x), nd)


def frames(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, V: pd.DataFrame, O: pd.DataFrame | None = None) -> dict:
    """PURE. date x symbol frames → the study's inputs as numpy arrays (lg_core.load + base): closes forward-filled up to
    5 sessions, missing high/low/open = the close, missing volume = 0; Wilder ATR, 50/200 SMA, liquidity, 252 closing high,
    volume ÷ 50-day average, 126-session return."""
    Cf = C.ffill(limit=5)
    Hf, Lf = H.reindex_like(C).fillna(Cf), L.reindex_like(C).fillna(Cf)
    Of = O.reindex_like(C).fillna(Cf) if O is not None else Cf
    Vf = V.reindex_like(C).fillna(0)
    pc = Cf.shift(1)
    tr = np.maximum(Hf - Lf, np.maximum((Hf - pc).abs(), (Lf - pc).abs()))
    tr = pd.DataFrame(np.asarray(tr), index=C.index, columns=C.columns)
    atr = tr.ewm(alpha=1 / LH_ATR_PERIOD, adjust=False, min_periods=LH_ATR_PERIOD).mean()
    dv = (Cf * Vf).rolling(LH_LIQ_DV_SESSIONS, min_periods=LH_LIQ_DV_SESSIONS).mean()
    v50 = Vf.rolling(LH_VOL_AVG, min_periods=LH_VOL_AVG_MIN).mean()
    a = lambda x: x.to_numpy(float)  # noqa: E731
    return {"dates": [d.strftime("%Y-%m-%d") for d in C.index], "cols": list(C.columns),
            "c": a(Cf), "h": a(Hf), "bar": np.isfinite(a(C)) & np.isfinite(a(H.reindex_like(C))), "l": a(Lf), "o": a(Of), "atr": a(atr),
            "s50": a(Cf.rolling(LH_SMA_MID, min_periods=LH_SMA_MID).mean()),
            "s200": a(Cf.rolling(LH_SMA_LONG, min_periods=LH_SMA_LONG).mean()),
            "liq": ((dv >= LH_LIQ_DV_M * 1e6) & (Cf >= LH_LIQ_PRICE)).to_numpy(bool),
            "hi": a(Cf.rolling(LH_HIGH_SESSIONS, min_periods=LH_HIGH_MIN_SESSIONS).max()),
            "vr": a(Vf / v50), "r126": a((Cf / Cf.shift(LH_RET_SESSIONS) - 1) * 100)}


def breaks(c, rs, liq, hi, depth: float = LH_DEPTH, within: int = LH_WITHIN) -> list[tuple]:
    """PURE. One symbol's arrays → [(t, peak_i, qual_i, peak)] for every break: the study's find_events, line for line."""
    out = []
    qi, pk, pki, fired = -1, math.nan, -1, True
    c, rs, liq, hi = list(c), list(rs), list(liq), list(hi)
    for t, ct in enumerate(c):
        if not math.isfinite(ct):
            continue
        h = hi[t]
        if liq[t] and rs[t] >= LH_RS_MIN and math.isfinite(h) and ct >= h:
            qi, fired = t, False
            if not (math.isfinite(pk) and pk > ct and pki > qi - within):
                pk, pki = ct, t
        if qi < 0:
            continue
        if math.isfinite(pk) and ct > pk:
            pk, pki = ct, t
        if not fired and t - qi <= within and ct <= pk * (1 - depth) and liq[t]:
            out.append((t, pki, qi, pk))
            fired = True
    return out


def peer_rs(rs_row: np.ndarray, j: int, peers: dict[int, list[int]]) -> float:
    """PURE. Median RS of the other members of column j's industry that session (study group_features), NaN with fewer
    than LH_PEER_MIN of them or no industry."""
    p = [k for k in peers.get(j, []) if k != j]
    if len(p) < LH_PEER_MIN:
        return math.nan
    v = rs_row[p]
    v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else math.nan


def flags_at(F: dict, rs: np.ndarray, t: int, j: int, peers: dict[int, list[int]]) -> dict:
    """PURE. The four flags at the break close: values v [200SMA %, 126-session return %, volume x, peers' median RS],
    g [1/0/None each], n greens, red = 4 - n, heavy (1/0/None)."""
    s200 = F["s200"][t, j]
    v = [(F["c"][t, j] / s200 - 1) * 100 if s200 > 0 else math.nan, F["r126"][t, j], F["vr"][t, j],
         peer_rs(rs[t], j, peers)]
    tests = [lambda x: x > LH_G1_S200_PCT, lambda x: x >= LH_G2_RET_PCT, lambda x: x < LH_G3_VOL_X,
             lambda x: x >= LH_G4_PEER_RS]
    g = [None if not np.isfinite(x) else int(bool(f(x))) for x, f in zip(v, tests)]
    n = sum(1 for x in g if x == 1)
    return {"v": [_rd(v[0]), _rd(v[1]), _rd(v[2], 2), _rd(v[3])], "g": g, "n": n, "red": 4 - n,
            "heavy": None if g[2] is None else 1 - g[2]}


def lh_score(F: dict, rs: np.ndarray, i: int, j: int, peers: dict[int, list[int]]) -> dict:
    """PURE. The leader-health score at session i's close: {"sc": score, "si": [five inputs, 1/0, in LH_SCORE_POINTS
    order], "sv": [close vs the 200SMA %, peers' median RS, close vs the 50SMA %]}. An input with no read is 0 (the study:
    NaN comparisons are false, a missing peer median counts as under 75)."""
    c, s50, s200, r = F["c"][i, j], F["s50"][i, j], F["s200"][i, j], rs[i, j]
    d200 = (c / s200 - 1) * 100 if np.isfinite(c) and s200 > 0 else math.nan
    d50 = (c / s50 - 1) * 100 if np.isfinite(c) and s50 > 0 else math.nan
    pm = peer_rs(rs[i], j, peers)
    si = [int(np.isfinite(d200) and d200 >= LH_SCORE_S200_FAR_PCT), int(np.isfinite(pm) and pm >= LH_SCORE_PEER_RS),
          int(np.isfinite(d50) and d50 > 0), int(np.isfinite(d200) and d200 < 0),
          int(np.isfinite(r) and r < LH_SCORE_RS_WEAK)]
    return {"sc": int(sum(p * x for p, x in zip(LH_SCORE_POINTS, si))), "si": si,
            "sv": [_rd(d200), _rd(pm), _rd(d50)]}


def after_break(F: dict, t: int, j: int, end: int) -> dict:
    """PURE. Post-break reads from the break day through `end`: closes under the 50SMA (cu), the first failed 50-day retest
    (rt, an index) and the first 10th straight close under the 50SMA (u50, an index); None when not seen."""
    c, h, s50 = F["c"][:, j], F["h"][:, j], F["s50"][:, j]
    under = run = 0
    rt = u50 = None
    for i in range(t, end + 1):
        if not (np.isfinite(c[i]) and np.isfinite(s50[i])):
            continue
        if rt is None and under >= LH_RETEST_CLOSES and h[i] >= s50[i] * (1 - LH_RETEST_PCT / 100) and c[i] < s50[i]:
            rt = i
        if c[i] < s50[i]:
            under += 1
            run += 1
            if u50 is None and run >= LH_UNDER50_RUN:
                u50 = i
        else:
            run = 0
    return {"cu": under, "rt": rt, "u50": u50}


def ur_trade(F: dict, t: int, j: int, end: int) -> dict:
    """PURE. The tested entry after a break at t, read through session `end` (the study's E5 + lg_core.sim2):
    {"st": "watch", "lv", "left"} while it can still trigger (lv = tonight's low, the level the next session must dip under
    and trade back up to), {"st": "none"} when the window passed with no trigger, else
    {"st": "open"|"stopped"|"exit", "k": entry index, "e", "s", "sa" (stop width in ATR), "a" (ATR), "x" (exit index),
    "r" (R; for an open trade, at tonight's close), "ou" (1 = the entry day opened under the prior low, 0 = at or above it),
    "sf" (the width seen at the fill, in ATR: prior low - open + LH_STOP_ATR, when it opened under; else None: the day's
    low, and so the width, came after the fill)}. sa reads the width from the day's whole low (known at the close); sf is
    the PR #722 review's "width seen at the fill" (knowledge/leader_greens/stop_width.json `reclaim`)."""
    c, h, l, o, a, s50 = (F[k][:, j] for k in ("c", "h", "l", "o", "atr", "s50"))
    k = None
    for i in range(t + 1, min(end, t + LH_ENTRY_SESSIONS) + 1):
        if l[i] < l[i - 1] and h[i] >= l[i - 1]:
            k = i
            break
    if k is None:
        if end - t < LH_ENTRY_SESSIONS:
            return {"st": "watch", "lv": _sig(l[end]), "left": LH_ENTRY_SESSIONS - (end - t)}
        return {"st": "none"}
    e, a0 = l[k - 1], a[k]
    s = l[k] - LH_STOP_ATR * a0
    cost = 2 * LH_SLIP_ATR * a0
    risk = e - s + cost
    ou = int(o[k] < e) if np.isfinite(o[k]) else None
    out = {"k": k, "e": _sig(e), "s": _sig(s), "sa": _rd((e - s) / a0, 2) if a0 > 0 else None, "a": _sig(a0), "ou": ou,
           "sf": _rd((e - o[k]) / a0 + LH_STOP_ATR, 2) if ou and a0 > 0 else None}
    if not (np.isfinite(risk) and risk > 0):
        return {**out, "st": "open", "x": None, "r": None}
    last = min(end, k + LH_MAX_HOLD)
    for i in range(k + 1, last + 1):
        if l[i] <= s:
            px = min(s, o[i]) if np.isfinite(o[i]) else s
            return {**out, "st": "stopped", "x": i, "r": _rd((px - e - cost) / risk, 2)}
        if np.isfinite(s50[i]) and c[i] < s50[i]:
            return {**out, "st": "exit", "x": i, "r": _rd((c[i] - e - cost) / risk, 2)}
    if last - k >= LH_MAX_HOLD:
        return {**out, "st": "exit", "x": last, "r": _rd((c[last] - e - cost) / risk, 2)}
    return {**out, "st": "open", "x": None, "r": _rd((c[end] - e - cost) / risk, 2)}


def peers_of(cols: list[str], industry_of: dict[str, str]) -> dict[int, list[int]]:
    """PURE. column index → the column indices of its industry (itself included; peer_rs leaves it out)."""
    groups: dict[str, list[int]] = {}
    for j, t in enumerate(cols):
        g = industry_of.get(t)
        if g is not None:
            groups.setdefault(g, []).append(j)
    return {j: groups[industry_of[t]] for j, t in enumerate(cols) if industry_of.get(t) is not None}


def all_breaks(F: dict, rs: np.ndarray) -> dict[int, list[tuple]]:
    """PURE. column → its breaks; columns that never make a qualifying high are skipped."""
    with np.errstate(invalid="ignore"):
        qual = F["liq"] & (rs >= LH_RS_MIN) & np.isfinite(F["hi"]) & (F["c"] >= F["hi"])
    out = {}
    for j in np.flatnonzero(qual.any(axis=0)):
        ev = breaks(F["c"][:, j], rs[:, j], F["liq"][:, j], F["hi"][:, j])
        if ev:
            out[int(j)] = ev
    return out


def won_back(F: dict, t: int, j: int, pk: float, end: int) -> tuple[float, float]:
    """PURE. (lowest low from the break session t through `end`, share of the drop from the peak pk to that low won back at
    `end`'s close). The share is NaN when a read is missing; a listed name has not closed over pk, so it stays at or under 1."""
    lo = F["l"][t:end + 1, j]
    lo = lo[np.isfinite(lo)]
    c = F["c"][end, j]
    if not len(lo) or not np.isfinite(c) or not pk > lo.min():
        return (float(lo.min()) if len(lo) else math.nan), math.nan
    return float(lo.min()), float((c - lo.min()) / (pk - lo.min()))


def _status(F: dict, j: int, t: int, pk: float, end: int) -> tuple[str, int | None]:
    """PURE. ("listed", None), ("resumed", index of the first close above the peak) or ("aged", index of the first session
    past LH_TRACK_SESSIONS), read through `end`."""
    c = F["c"][:, j]
    stop = min(end, t + LH_TRACK_SESSIONS)
    for i in range(t + 1, stop + 1):
        if np.isfinite(c[i]) and c[i] > pk:
            return "resumed", i
    if end - t > LH_TRACK_SESSIONS:
        return "aged", t + LH_TRACK_SESSIONS + 1
    return "listed", None


def item(F: dict, rs: np.ndarray, j: int, ev: tuple, end: int, peers: dict[int, list[int]]) -> dict:
    """PURE. One listed name's item on session `end` (see the module docstring for the fields)."""
    t, pki, _, pk = ev
    d = F["dates"]
    c = F["c"][:, j]
    fl = flags_at(F, rs, t, j, peers)
    ab = after_break(F, t, j, end)
    ur = ur_trade(F, t, j, end)
    day = lambda i: None if i is None else d[i]  # noqa: E731
    if "k" in ur:
        ur = {"st": ur["st"], "d": d[ur["k"]], "e": ur["e"], "s": ur["s"], "sa": ur["sa"], "ou": ur["ou"], "sf": ur["sf"],
              "x": day(ur.get("x")),
              "r": ur.get("r"), "se": lh_score(F, rs, ur["k"] - 1, j, peers)["sc"]}
    rs_now = rs[end, j]
    fl.pop("red")    # = 4 - n; the app works it out (kept small: this block is copied to radar_waves.json)
    now = lh_score(F, rs, end, j, peers)
    lo, won = won_back(F, t, j, pk, end)
    bar = bool(F["bar"][end, j])    # a name with no bar tonight shows no share, no high and no ATR (F fills them forward)
    return {"bd": d[t], "pk": [d[pki], _sig(pk)], "ses": end - t, "dep": _rd((c[end] / pk - 1) * 100),
            **fl, "rs": None if not np.isfinite(rs_now) else int(rs_now),
            "cu": ab["cu"], "rt": day(ab["rt"]), "u50": day(ab["u50"]), "ur": ur, "s50": _sig(F["s50"][end, j]),
            "lo": _sig(lo), "won": _rd(won, 3) if bar else None, "h": _sig(F["h"][end, j]) if bar else None,
            "a": _sig(F["atr"][end, j]) if bar else None,
            "sb": lh_score(F, rs, t, j, peers)["sc"], "sp": lh_score(F, rs, end - 1, j, peers)["sc"], **now}   # sp: the close before


def leader_health(C: pd.DataFrame, H: pd.DataFrame, L: pd.DataFrame, V: pd.DataFrame, rs: pd.DataFrame,
                  industry_of: dict[str, str], d=None, O: pd.DataFrame | None = None) -> dict:
    """PURE. The radar's `leader_health` block on session d (default: the last): {date, items: {ticker: item},
    gone: {ticker: {last, why, day, n, bd}}, rules}. rs: the radar's RS rating frame (same shape as C)."""
    if d is not None:
        C, H, L, V = (x.loc[:d] for x in (C, H, L, V))
        O = O.loc[:d] if O is not None else None
    F = frames(C, H, L, V, O)
    R = rs.reindex(index=C.index, columns=C.columns).to_numpy(float)
    end = len(C) - 1
    peers = peers_of(F["cols"], industry_of)
    items, gone = {}, {}
    for j, evs in all_breaks(F, R).items():
        ev = evs[-1]
        st, i = _status(F, j, ev[0], ev[3], end)
        tk = F["cols"][j]
        if st == "listed":
            items[tk] = item(F, R, j, ev, end, peers)
        elif i is not None and end - i < LH_GONE_SESSIONS:
            fl = flags_at(F, R, ev[0], j, peers)
            gone[tk] = {"last": F["dates"][i - 1], "why": st, "day": F["dates"][i] if st == "resumed" else None,
                        "n": fl["n"], "bd": F["dates"][ev[0]], "sb": lh_score(F, R, ev[0], j, peers)["sc"],
                        "sl": lh_score(F, R, i - 1, j, peers)["sc"]}
    return {"date": F["dates"][end] if F["dates"] else None, "items": dict(sorted(items.items())),
            "gone": dict(sorted(gone.items())), "rules": rules()}


def rules() -> dict:
    return {"rs_min": LH_RS_MIN, "depth": LH_DEPTH, "within": LH_WITHIN, "track": LH_TRACK_SESSIONS,
            "g1_s200_pct": LH_G1_S200_PCT, "g2_ret_pct": LH_G2_RET_PCT, "g3_vol_x": LH_G3_VOL_X, "g4_peer_rs": LH_G4_PEER_RS,
            "entry_sessions": LH_ENTRY_SESSIONS, "stop_atr": LH_STOP_ATR, "liq_dv_m": LH_LIQ_DV_M,
            "retest_closes": LH_RETEST_CLOSES, "retest_pct": LH_RETEST_PCT, "under50_run": LH_UNDER50_RUN,
            "live_from": LH_LIVE_FROM, "score_s200_far_pct": LH_SCORE_S200_FAR_PCT, "score_peer_rs": LH_SCORE_PEER_RS,
            "score_rs_weak": LH_SCORE_RS_WEAK, "score_points": list(LH_SCORE_POINTS)}


# ── the live track record ──────────────────────────────────────────────────────
def signal_rows(C, H, L, V, rs, industry_of, existing: set, logged_at: str | None, live_from: str = LH_LIVE_FROM,
                O=None, catch_up_all: bool = False) -> list[list]:
    """PURE. New LH_SIGNALS_CSV rows: one "break" row per break on or after live_from and one "ur" row when its tested
    entry triggered, each whose (kind, break_date, ticker) isn't in `existing`. Every break in the bars counts, listed or
    not, but only while it is within LH_CATCHUP sessions of the last session (a night or two the radar didn't run is caught
    up; a break that appears in the past only because the bars changed is not logged). A "ur" row needs its break logged
    (now or before) and its fill within LH_CATCHUP sessions too. catch_up_all (the first run, no log yet) lifts the
    LH_CATCHUP limit so every break since live_from is logged once."""
    F = frames(C, H, L, V, O)
    R = rs.reindex(index=C.index, columns=C.columns).to_numpy(float)
    end = len(C) - 1
    peers = peers_of(F["cols"], industry_of)
    d = F["dates"]
    out = []
    for j, evs in all_breaks(F, R).items():
        tk = F["cols"][j]
        for ev in evs:
            t, pki, _, pk = ev
            if d[t] < live_from:
                continue
            fresh = catch_up_all or end - t <= LH_CATCHUP
            logged = ("break", d[t], tk) in existing
            if not (logged or fresh):
                continue
            fl = flags_at(F, R, t, j, peers)
            base = [tk, d[t], d[pki], _sig(pk), _sig(F["c"][t, j]), _rd((F["c"][t, j] / pk - 1) * 100),
                    *["" if g is None else g for g in fl["g"]], fl["n"], fl["red"], "" if fl["heavy"] is None else fl["heavy"],
                    *["" if v is None else v for v in fl["v"]], "" if not np.isfinite(R[t, j]) else int(R[t, j])]
            sb = lh_score(F, R, t, j, peers)["sc"]
            if not logged:
                out.append(["break", d[t], *base, "", "", "", "", sb, "", logged_at])
            ur = ur_trade(F, t, j, end)
            if "k" in ur and ("ur", d[t], tk) not in existing and (catch_up_all or end - ur["k"] <= LH_CATCHUP):
                out.append(["ur", d[ur["k"]], *base, *("" if x is None else x for x in (ur["e"], ur["s"], ur["sa"], ur["a"])),
                            sb, lh_score(F, R, ur["k"] - 1, j, peers)["sc"], logged_at])
    return sorted(out, key=lambda r: (r[1], r[2], r[0]))


def read_signals(path: Path = LH_SIGNALS_CSV) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def append_signals(rows: list[list], path: Path = LH_SIGNALS_CSV) -> int:
    """Append rows to the signal log (header on first write, even with no rows: the file's existence marks that the
    first run's catch-up is done, see LH_CATCHUP). Returns rows added."""
    new = not path.exists()
    if not rows and not new:
        return 0
    with path.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(LH_SIGNAL_COLS)
        w.writerows([["" if x is None else x for x in r] for r in rows])
    return len(rows)


def score(signals: list[dict], C: pd.DataFrame, L: pd.DataFrame, O: pd.DataFrame | None = None) -> dict:
    """PURE. The live tally from the logged rows and tonight's bars: per green count (`by`) and per LH score at the break
    (`by_lh`), breaks and their new-high outcome, final tops, and the tested trades with the logged entry and stop: closed
    ones through eval_harness.distribution (EV notes), open ones counted apart with their R at tonight's close (never as
    0R); per LH score at the close before the fill (`trades_lh`: closed n, mean, win, 10R+ share; open n). Rows logged
    without a score count under "na". Rows whose ticker has no bars are counted as `nobars`; a row that can't be read
    (a blank or bad number) is counted as `bad` and skipped, so one bad row never drops the tally.
    Outcome counts per group: `hit` = a new high within LH_NH_SESSIONS so far, `miss` = LH_NH_SESSIONS passed with none,
    `open` = neither yet. A hit is known at once but a miss only after LH_NH_SESSIONS, so hit ÷ (hit + miss) reads high
    while breaks are young. The rate to quote is the full-window one: `n_full` = breaks with LH_NH_SESSIONS sessions since
    them, `hit_full` = those that made the new high in time (the backtest counts the same way). Final tops the same:
    `f_full` = breaks with LH_FINAL_SESSIONS sessions since them, `final_full` = those with no new high in that time;
    `final` / `not_final` are the early counts.
    The radar pulls 2 years of bars, so a row older than that can't be rescored and lands in `nobars`; before the first
    rows reach that age (late 2028) their settled outcomes need a file of their own (sprint row to add: LH-LIVE-ARCHIVE)."""
    from eval_harness import distribution
    dates = [x.strftime("%Y-%m-%d") for x in C.index]
    pos = {x: i for i, x in enumerate(dates)}
    end = len(dates) - 1
    Cf = C.ffill(limit=5)
    by: dict[str, dict] = {}
    by_lh: dict[str, dict] = {}
    lh_closed: dict[str, list] = {}
    lh_open: dict[str, int] = {}
    closed, opened, years, nobars, bad = [], [], [], 0, 0
    first = None
    for row in signals:
        tk, bd = row.get("ticker"), row.get("break_date")
        if tk not in C.columns or bd not in pos:
            nobars += 1
            continue
        if row.get("kind") == "ur" and row.get("date") not in pos:
            nobars += 1
            continue
        try:
            out = _score_row(row, pos, end, C, Cf, L, O)
        except (TypeError, ValueError, KeyError):
            bad += 1
            continue
        first = bd if first is None or bd < first else first
        if out[0] == "break":
            for g in (by.setdefault(str(row.get("greens")), _tally()), by_lh.setdefault(_lvl(row.get("lh_break")), _tally())):
                for k, v in out[1].items():
                    g[k] += v
        else:
            r, yr = out[1], out[2]
            lv = _lvl(row.get("lh_entry"))
            if out[0] == "open":
                opened.append(r)
                lh_open[lv] = lh_open.get(lv, 0) + 1
            else:
                closed.append(r)
                years.append(yr)
                lh_closed.setdefault(lv, []).append(r)
    ev = distribution(np.array(closed), years=np.array(years)) if closed else {"n": 0}
    keep = ("n", "mean", "median", "win", "avg_win", "avg_loss", "share_10r", "max", "min")
    return {"from": first, "date": dates[end] if dates else None, "by": dict(sorted(by.items())),
            "breaks": sum(g["n"] for g in by.values()),
            "trades": {"closed": {k: (round(v, 3) if isinstance(v, float) and math.isfinite(v) else v) for k, v in ev.items() if k in keep},
                       "open": len(opened), "open_r": [round(float(x), 2) for x in opened]},
            "by_lh": dict(sorted(by_lh.items())), "trades_lh": _lh_trades(lh_closed, lh_open), "nobars": nobars, "bad": bad}


def _score_row(row: dict, pos: dict, end: int, C: pd.DataFrame, Cf: pd.DataFrame, L: pd.DataFrame, O) -> tuple:
    """PURE. One logged row scored on tonight's bars: ("break", counts to add to its groups), or ("closed" | "open", R,
    year). Raises ValueError / TypeError / KeyError on a row it can't read (score() counts it as bad)."""
    t, j = pos[row["break_date"]], C.columns.get_loc(row["ticker"])
    c = Cf.iloc[:, j].to_numpy(float)
    if row["kind"] == "break":
        pk = float(row["peak"])
        if not math.isfinite(pk):
            raise ValueError("peak")
        up = next((i for i in range(t + 1, end + 1) if np.isfinite(c[i]) and c[i] > pk), None)
        n = {k: 0 for k in _tally()}
        n["n"] = 1
        if up is not None and up - t <= LH_NH_SESSIONS:
            n["hit"] = 1
        elif end - t >= LH_NH_SESSIONS:
            n["miss"] = 1
        else:
            n["open"] = 1
        if end - t >= LH_NH_SESSIONS:
            n["n_full"] = 1
            n["hit_full"] = int(up is not None and up - t <= LH_NH_SESSIONS)
        if up is not None and up - t <= LH_FINAL_SESSIONS:
            n["not_final"] = 1
        elif end - t >= LH_FINAL_SESSIONS:
            n["final"] = 1
        if end - t >= LH_FINAL_SESSIONS:
            n["f_full"] = 1
            n["final_full"] = int(not (up is not None and up - t <= LH_FINAL_SESSIONS))
        return "break", n
    if row["kind"] != "ur":
        raise ValueError("kind")
    k = pos[row["date"]]
    e, s, a0 = float(row["entry"]), float(row["stop"]), float(row["atr"])
    cost = 2 * LH_SLIP_ATR * a0
    risk = e - s + cost
    if not (math.isfinite(risk) and risk > 0):
        raise ValueError("risk")
    lo = L.reindex_like(C).iloc[:, j].fillna(Cf.iloc[:, j]).to_numpy(float)
    o = O.reindex_like(C).iloc[:, j].fillna(Cf.iloc[:, j]).to_numpy(float) if O is not None else c
    s50 = pd.Series(c).rolling(LH_SMA_MID, min_periods=LH_SMA_MID).mean().to_numpy()
    r = None
    for i in range(k + 1, min(end, k + LH_MAX_HOLD) + 1):
        if lo[i] <= s:
            r = (min(s, o[i]) - e - cost) / risk
            break
        if np.isfinite(s50[i]) and c[i] < s50[i]:
            r = (c[i] - e - cost) / risk
            break
    if r is None and end - k >= LH_MAX_HOLD:
        r = (c[k + LH_MAX_HOLD] - e - cost) / risk
    if r is None:
        return "open", (c[end] - e - cost) / risk, None
    return "closed", r, int(row["date"][:4])


def _tally() -> dict:
    return {"n": 0, "hit": 0, "miss": 0, "open": 0, "final": 0, "not_final": 0, "n_full": 0, "hit_full": 0, "f_full": 0,
            "final_full": 0}


def _lvl(x) -> str:
    """A logged LH score as its key ("-2".."3"), or "na" when the row has none."""
    try:
        return str(int(float(x)))
    except (TypeError, ValueError):
        return "na"


def _lh_trades(closed: dict[str, list], opened: dict[str, int]) -> dict:
    """PURE. Tested trades per LH level at the close before the fill: closed n, mean R, win share, share at 10R+; open n."""
    out = {}
    for k in sorted(set(closed) | set(opened)):
        r = np.array(closed.get(k, []), float)
        out[k] = {"n": len(r), "mean": round(float(r.mean()), 3) if len(r) else None,
                  "win": round(float((r > 0).mean()), 3) if len(r) else None,
                  "share_10r": round(float((r >= 10).mean()), 3) if len(r) else None, "open": opened.get(k, 0)}
    return out
