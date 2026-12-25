"""eval_lead.py - how early do the fundamentals show, next to RS 90? (FUND-EARLY, 2026-12-25). All choices OURS.

Leader start (day 0) = a liquid name's first RS >= 90 close at a 252-session closing high after 126 sessions without one, 2018-2025.
  big   = its high within the next 252 sessions is at least twice that close;     other = the starts that did not double.
At 252, 189, 126, 84, 63, 42, 21 and 0 sessions before day 0 (and 63 after) we read each flag with what was public that day and
compare the share of big-leader starts showing it with (a) the other starts and (b) every liquid name on the same dates.
Outputs: lead_curves.csv, lead_first.csv (how long before day 0 a flag was first on, while still on at day 0), lead_starts.parquet.
Rerun: python3 -I scripts/leader_greens/fundamentals/eval_lead.py      (~2 min)
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / "edges")]
import numpy as np
import pandas as pd

import common as c
import fund_attach as fa

OUT = Path(os.environ.get("FUND_ROOT", "/mnt/project-files/fundamentals"))
OFF = [-252, -189, -126, -84, -63, -42, -21, 0, 63]


def flags(a):
    n = lambda x, ok: x.astype(float).where(ok)  # noqa: E731
    g, g1, acc = a.fs_rev_g0, a.fs_rev_g1, a.fs_rev_acc1
    f = pd.DataFrame(index=a.index)
    f["Sales up 25%+"] = n(g >= 25, g.notna())
    f["Sales up 25%+ and speeding up"] = n((g >= 25) & (acc > 0), acc.notna())
    f["Sales up 40%+"] = n(g >= 40, g.notna())
    f["Sales up 25%+ two quarters running"] = n((g >= 25) & (g1 >= 25), g1.notna())
    f["Sales speeding up two quarters running"] = n((acc > 0) & (a.fs_rev_acc2 > 0), a.fs_rev_acc2.notna())
    f["Sales speeding up and margin rising"] = a.fs_acc_margin
    f["Operating margin up 5+ points"] = n(a.fs_om_chg >= 5, a.fs_om_chg.notna())
    f["Losing money"] = a.fs_loss
    f["Loss to profit"] = a.fs_ni_turn
    f["Group: 60%+ of peers' sales speeding up"] = n(a.fg_acc_share >= 60, a.fg_acc_share.notna())
    f["Group: median peer sales up 15%+"] = n(a.fg_rev_g_med >= 15, a.fg_rev_g_med.notna())
    f["Funds: net new holders 10%+"] = n(a.fh_net_new >= 10, a.fh_net_new.notna())
    f["Funds: holders up 25%+ in a year"] = n(a.fh_n_yoy >= 25, a.fh_n_yoy.notna())
    f["Three or more insiders bought in 90 days"] = a.fi_cluster
    return f


def main():
    D = c.load_D()
    C, H, RS, liq, hi = (D[k].to_numpy(float) for k in ("C", "H", "RS", "liq", "hi252"))
    idx, names = D["C"].index.astype("datetime64[ns]"), D["C"].columns
    lead = (RS >= 90) & (C >= hi) & (liq > 0)
    st = []
    for j, t in enumerate(names):
        if t in ("SPY", "QQQ"):
            continue
        prev = -10**9
        for i in np.flatnonzero(lead[:, j]):
            if i - prev > 126 and i >= 260 and idx[i] >= pd.Timestamp("2018-01-01") and i + 252 < len(idx):
                st.append((i, j, t, idx[i], float(np.nanmax(H[i + 1:i + 253, j]) / C[i, j])))
            prev = i
    s = pd.DataFrame(st, columns=["i", "j", "ticker", "day0", "mult"])
    s["big"] = s.mult >= 2
    s["era"] = np.where(s.day0 < "2022-01-01", 1, 2)
    print(len(s), "leader starts,", int(s.big.sum()), "doubled", s.groupby("era").big.agg(["size", "sum"]).to_dict())
    rows, keep = [], []
    for k in OFF:
        x = s.copy()
        x["r"] = x.i + k
        x = x[(x.r >= 0) & (x.r < len(idx))]
        x["date"] = idx[x.r]
        F = flags(fa.attach(x[["date", "ticker"]], own=True))
        F["RS 90+"] = (RS[x.r, x.j] >= 90).astype(float)
        F["RS 80+"] = (RS[x.r, x.j] >= 80).astype(float)
        # same dates, every liquid name: sample 40 names a date (ours) to keep it quick
        rng = np.random.default_rng(5)
        ur = []
        for r in np.unique(x.r):
            js = np.flatnonzero(liq[r] > 0)
            for j in rng.choice(js, min(40, len(js)), replace=False):
                ur.append((r, j))
        u = pd.DataFrame(ur, columns=["r", "j"])
        u["date"], u["ticker"] = idx[u.r], names[u.j]
        w = x.groupby("r").big.sum().reindex(u.r).fillna(0).to_numpy()
        U = flags(fa.attach(u[["date", "ticker"]], own=True))
        U["RS 90+"], U["RS 80+"] = (RS[u.r, u.j] >= 90).astype(float), (RS[u.r, u.j] >= 80).astype(float)
        for f in F.columns:
            v, uv = F[f].to_numpy(), U[f].to_numpy()
            ok = np.isfinite(uv) & (w > 0)
            r = dict(flag=f, offset=k, n_big=int((np.isfinite(v) & x.big).sum()), big=np.nanmean(v[x.big]) * 100, other=np.nanmean(v[~x.big]) * 100,
                     market=np.average(uv[ok], weights=w[ok]) * 100)
            for e in (1, 2):
                r[f"big_e{e}"], r[f"other_e{e}"] = np.nanmean(v[(x.big & (x.era == e)).to_numpy()]) * 100, np.nanmean(v[(~x.big & (x.era == e)).to_numpy()]) * 100
            rows.append(r)
        keep.append(pd.concat([x[["ticker", "day0", "mult", "big", "era"]].reset_index(drop=True), F.reset_index(drop=True)], axis=1).assign(offset=k))
    t = pd.DataFrame(rows).round(1)
    t.to_csv(OUT / "lead_curves.csv", index=False)
    K = pd.concat(keep)
    K.to_parquet(OUT / "lead_starts.parquet")
    pd.set_option("display.width", 250)
    for v in ("big", "other", "market"):
        print(v, "\n", t.pivot(index="flag", columns="offset", values=v).to_string())
    # of the big leaders with the flag on at day 0, how long had it been on without a break (in the offsets read)?
    out = []
    for f in [c0 for c0 in K.columns if c0 not in ("ticker", "day0", "mult", "big", "era", "offset")]:
        p = K[K.big].pivot_table(index=["ticker", "day0"], columns="offset", values=f)
        p = p.reindex(columns=[o for o in OFF if o <= 0])
        on = p[p[0] == 1]
        lead_on = []
        for _, r in on.iterrows():
            L = 0
            for o in sorted([o for o in OFF if o <= 0], reverse=True):
                if r[o] == 1:
                    L = -o
                else:
                    break
            lead_on.append(L)
        out.append(dict(flag=f, on_at_day0=len(on), share_on=len(on) / max(1, p[0].notna().sum()) * 100, median_lead=np.median(lead_on) if lead_on else np.nan,
                        on_63_before=np.mean(np.array(lead_on) >= 63) * 100 if lead_on else np.nan))
    o = pd.DataFrame(out).round(1)
    o.to_csv(OUT / "lead_first.csv", index=False)
    print(o.to_string())


if __name__ == "__main__":
    main()
