"""sizing.py (VARS-SLEEVE-SIZING, 2026-12-29): where the sleeve's 12 names and 2.5% slices come from, and what else was tried.
Owner (doc comment 2026-12-29): "12 names and 2.5% - talk to me about these magic numbers ... other options explored". All settings OURS.
Same list and exits as bigcap_account.py's sleeve ($5B+ RS 90+, top third by VARS days, out at RS < 80 or VARS days < 60, QQQ base).
  A  constant 0.5% risk a trade: slice x stop = 0.5% (1.5% x 33%, 2% x 25%, 2.5% x 20%, 3.33% x 15%, 5% x 10%), 4 to 20 names
  B  which names fill an open slot: most VARS days (the default), highest RS, calmest (lowest ATR%), most recent RS 90+ entry
     (fewest days since the name joined the list), at random (60 runs)
Rerun: EL=/tmp/el VOUT=/tmp/vars python3 -I sizing.py  (~4 min) -> $VOUT/sizing_grid.csv, sizing_fill.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from core import *  # noqa: F403
import variants as V
from account_engine import run, stats

liq, RS = np.asarray(feat("liq")), np.asarray(feat("RS"))
days = np.asarray(V.get("days_126")) * 126
cs = close()
mcap = np.asarray(raw("SHR")) * cs / 1e9
bench = np.isin(np.array(names), ["SPY", "QQQ", "IWM"])
big = liq & (RS >= 90) & (mcap >= 5) & ~bench[None, :]
r9 = pd.DataFrame(np.where(big, days, np.nan)).rank(axis=1, pct=True).to_numpy()
top = big & (r9 > 2 / 3)
ex = ~(RS >= 80) | ~(days >= 60)
C0 = np.asarray(raw("C"))
last = np.array([np.max(np.where(np.isfinite(C0[:, j]))[0], initial=-1) for j in range(N)], np.int64)
TRF = np.asarray(raw("TR"), np.float64)
Cc = np.nan_to_num(pd.DataFrame(C0 * TRF).ffill().to_numpy())
Oo, Hh, Ll = (np.nan_to_num(np.where(np.isfinite(raw(k)), np.asarray(raw(k), np.float64) * TRF, Cc)) for k in ("O", "H", "L"))
qj = IX["QQQ"]
q_o, q_c = Oo[:, qj].copy(), Cc[:, qj].copy()
rf = np.zeros(T)
D = dates[t0:]
qe = q_c[t0:]


def go(key, k, wv, stop, seed=-1):
    e, x, nh, mx, lg, tu = run(Oo, Hh, Ll, Cc, q_o, q_c, rf, True, top, np.nan_to_num(key, nan=-1e9).astype(np.float64), ex, last, t0, T, wv, k, stop, 0., 1, 0, seed)
    s = stats(e, D, qe)
    tr = lg[lg[:, 5] < 3]
    return dict(cagr=s["cagr"], dd=s["dd"], mar=s["mar"], excess=s["excess"], yrs_ahead=s["yrs_ahead"], c03_23=s["2003-23"], c24_26=s["2024-26"], in_stocks=x.mean() * 100,
                biggest=mx.max() * 100, stopped=(tr[:, 5] == 2).mean() * 100, over055=(tr[:, 4] < -0.0055).mean() * 100, worst=tr[:, 4].min() * 100, trades_yr=len(tr) / (len(D) / 252))


if __name__ == "__main__":
    rows = []
    for wv, stop in ((.015, .333), (.02, .25), (.025, .20), (.0333, .15), (.05, .10)):
        for k in (4, 6, 8, 10, 12, 16, 20):
            rows.append(dict(slice=wv * 100, stop=stop * 100, names=k, max_in_stocks=wv * k * 100, **go(days, k, wv, stop)))
            print(rows[-1], flush=True)
    A = pd.DataFrame(rows)
    A.round(2).to_csv(VOUT / "sizing_grid.csv", index=False)
    print(A.pivot_table(index="names", columns="slice", values="cagr").round(1).to_string())
    print(A.pivot_table(index="names", columns="slice", values="c03_23").round(1).to_string())
    # B: how an open slot is filled
    atrp = np.asarray(V.atrp())
    since = np.zeros_like(RS, dtype=np.float64)
    run_len = np.zeros(N)
    for t in range(T):
        on = RS[t] >= 90
        run_len = np.where(on, run_len + 1, 0)
        since[t] = run_len
    rows = []
    for lab, key in (("most VARS days (default)", days), ("highest RS", RS.astype(float)), ("calmest (lowest ATR%)", -atrp), ("newest to RS 90+", -since)):
        for k in (8, 12):
            rows.append(dict(fill=lab, names=k, **go(key, k, .025, .20)))
    for k in (8, 12):
        L = pd.DataFrame([go(days, k, .025, .20, seed=s) for s in range(60)])
        rows.append(dict(fill="random inside the top third (60 runs, median)", names=k, **L.median(numeric_only=True).to_dict(), best=L.cagr.max()))
    B = pd.DataFrame(rows)
    B.round(2).to_csv(VOUT / "sizing_fill.csv", index=False)
    print(B.round(1).to_string())
