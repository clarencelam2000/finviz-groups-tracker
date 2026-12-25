"""switch_card.py — the numbers the app shows for the washout switch (WASHOUT-SWITCH). Live rule (scripts/washout.py) = the study's: 35% or fewer of the $1B+
stocks above their 200-day within 126 sessions, and QQQ over its 200-day. Beside it the other ways to read a washout: `qqq` (QQQ 15%+ off its 252-session closing
high), `either`, `both`, `qqqonly` (that fall with the share never at the line) and `near` (share between 35% and 40%, QQQ 15%+ off).
For each: the basket account, every washout's list against QQQ over the next year, and the list bought while it is on and off.
Writes knowledge/washout_switch/tested.json; the app's WASHOUT_TESTED equals it (tests/test_pwa_billboard.py). Rerun: python3 -I switch_card.py (needs the panel)."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent))
import playbook as pb
from episodes import episodes
pb.setup(); W = pb.W; m = W.mk; q = m.qqq
br = m.uni200.rolling(126).min(); off = (q / q.rolling(252, min_periods=200).max() - 1).rolling(126, min_periods=1).min()
up = np.asarray(pb.q200, bool); a, b = (br <= .35).to_numpy(), (off <= -.15).to_numpy()
G = {"share": a, "qqq": b, "either": a | b, "both": a & b, "qqqonly": b & ~a, "near": (br <= .40).to_numpy() & b & ~a}
r1 = lambda x: round(float(x), 1)
fwd = lambda t, j: ((W.C[t + 253, j] / W.O[t + 1, j] - 1) * 100, (W.q[t + 253] / W.q[t + 1] - 1) * 100)


def fresh(gt):
    """[(t, j)] while on, and while off: a listed name in a top-40% industry, one buy a name in 252 sessions whichever side it falls on."""
    last, L = {}, {True: [], False: []}
    for t in range(pb.T0, W.T - 253):
        for j in np.where(pb.sg[t])[0]:
            if t - last.get(j, -9999) >= 252:
                last[j] = t; L[bool(gt[t])].append((t, j))
    return L[True], L[False]


def side(L):
    d = pd.DataFrame([(W.dates[t].year, *fwd(t, j)) for t, j in L], columns=["y", "r", "q"]).dropna()
    y = d.groupby("y").mean(); x = d[~d.y.isin([2020, 2025])]; o = d.sort_values("r").r.to_numpy()
    return {"n": len(d), "list": r1(d.r.mean()), "qqq": r1(d.q.mean()), "median": r1(d.r.median()), "x2": r1((d.r >= 100).mean() * 100), "years": f"{int((y.r > y.q).sum())} of {len(y)}",
            "beat": r1((d.r > d.q).mean() * 100), "noBig": [r1(x.r.mean()), r1(x.q.mean()), len(x)], "no10": r1(o[:-10].mean())}


out = {"asof": str(W.dates[-1].date()), "qqq_cagr": [r1(pb.row("q", pb.index(W.q))[f"cagr_{k}"]) for k in ("all", "h1", "h2")]}
for k, g in G.items():
    gt = g & up; ep = []
    for s, e, *_ in episodes(gt, pb.T0):
        seen = {}
        for t in range(s, e + 1):
            if gt[t]:
                for j in np.where(pb.sg[t])[0]: seen.setdefault(int(j), t)
        R = np.array([fwd(t, j) for j, t in seen.items() if t + 253 < W.T]); R = R[np.isfinite(R).all(1)] if len(R) else R
        if len(R): ep.append([W.dates[s].strftime("%Y-%m"), len(R), *map(r1, R.mean(0))])
    acct = {}
    for nm, n, st in (("a60", 60, .2), ("a20", 20, 0.)):
        r = pb.row(k, W.run(gate=gt, sig=pb.sg, nmax=n, stop=st, hold=252, park=1)); acct[nm] = [r1(r["cagr_all"]), r1(r["cagr_h1"]), r1(r["cagr_h2"]), r1(r["dd_all"])]
    out[k] = {**acct, "on_pct": r1(gt[pb.T0:].mean() * 100), "washouts": ep, "ahead": sum(x[2] > x[3] for x in ep), "avg": [r1(np.mean([x[2] for x in ep])), r1(np.mean([x[3] for x in ep]))],
              **dict(zip(("on", "off"), map(side, fresh(gt))))}
    print(k, {x: v for x, v in out[k].items() if x != "washouts"})
p = Path(__file__).resolve().parents[2] / "knowledge" / "washout_switch"; p.mkdir(exist_ok=True)
(p / "tested.json").write_text(json.dumps(out, indent=1) + "\n")
