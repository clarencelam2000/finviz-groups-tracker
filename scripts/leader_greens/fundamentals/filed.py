"""filed.py - the growth and new-shares rules read the way the app reads them (GROWTH-LIST, DILUTION-FLAG, 2026-12-25). Every choice is OURS.

dated.py takes each quarter from 105 days after its end and from SEC's latest values. The app reads a report the evening it is filed, with
what that filing said (scripts/sec_growth.py history(), the nightly job's own code, run here on every filing). Same names, evenings and
breaks as dated.py: worth $1B+ and trading $20M+ a day on the date, every 5th session, 2011-2026.
  grower     sales up 25%+ on the year in both of the last two quarters, share count up less than 10% in the year
  issuer     the same sales growth, share count up 10%+
The share count is the basic one (shares really out there; the diluted count also jumps when a company turns profitable) and the diluted one
where a filing has no basic count. `count` = "diluted" rows repeat the main reads on the diluted count, the study's first choice.
Outputs: filed_reads.csv (doubled, falls of 40%+ at any close within a year), filed_trades.csv (next prior-day-high break), filed_steps.csv.
Inputs: dated.py's dated_panel.parquet and dated_breaks.parquet, facts/part_*.parquet (fetch_sec.py), cik_map.csv, EL (as dated.py).
Rerun: EL=/tmp/el python3 -I scripts/leader_greens/fundamentals/filed.py       (~4 min)
"""
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import numpy as np
import pandas as pd

import fetch_sec as s
import sec_growth as sg

warnings.simplefilter("ignore")
EL, OUT = Path(os.environ.get("EL", "/tmp/el")), s.OUT
ERAS = {"2011-17": (2011, 2017), "2018-21": (2018, 2021), "2022-26": (2022, 2026)}
STALE, GROW, NEW, DRAWS = 200, 25, 10, 2000


def one_part(path):
    """Every quarter of every company in one facts file, as filed."""
    bank = set(pd.read_csv(OUT / "cik_map.csv").query("6000 <= sic <= 6499").cik)
    d = pd.read_parquet(path, columns=["cik", "tag", "start", "end", "val", "accn", "form", "filed"])
    d = d[d.tag.isin(sg.TAG_OF) & d.start.notna()]
    d[["tag", "accn", "form"]] = d[["tag", "accn", "form"]].astype(str)
    out = []
    for c, g in d.groupby("cik"):
        facts = {}
        for tag, z in g.groupby("tag"):
            facts[tag] = {"units": {"shares" if sg.TAG_OF[tag][0] == "shares" else "USD": z[["start", "end", "val", "accn", "form", "filed"]].to_dict("records")}}
        rows = sg.history({"facts": {"us-gaap": facts}}, c in bank)
        for i, r in enumerate(rows):
            b = next((x for x in rows[max(0, i - 3):i] if 75 <= r["end"] - x["end"] <= 110), None)
            out.append((c, r["end"], r["filed"], r["g"], b["g"] if b else None, r["sh"], r["bs"]))
    return pd.DataFrame(out, columns=["cik", "qend", "filed", "g0", "g1", "sh", "bs"])


def gap(z, on, col, keys, rng):
    """Gap inside each cell of `keys`, weighted by the flagged rows; 5-95% from redrawing whole companies; years ahead."""
    z = z[z[col].notna()]
    d = z[col] - z.groupby(keys)[col].transform("mean")
    a = d.groupby([z.ticker, z[on]]).agg(["sum", "count"]).unstack(fill_value=0)
    w = rng.multinomial(len(a), np.ones(len(a)) / len(a), DRAWS)
    S, N = w @ a["sum"].to_numpy(), w @ a["count"].to_numpy()
    b = S[:, 1] / N[:, 1] - S[:, 0] / N[:, 0]
    yy = z.groupby(["year", on])[col].mean().unstack().dropna()
    return dict(gap=d[z[on]].mean() - d[~z[on]].mean(), p5=np.percentile(b, 5), p95=np.percentile(b, 95), years_higher=f"{(yy[True] > yy[False]).sum()}/{len(yy)}")


def main():
    with ProcessPoolExecutor(4) as ex:
        Q = pd.concat(ex.map(one_part, sorted((OUT / "facts").glob("part_*.parquet"))))
    Q["filed"] = [pd.Timestamp.fromordinal(x) for x in Q.filed]
    Q["filed"] = Q.filed.astype("datetime64[ns]")
    m = pd.read_csv(OUT / "cik_map.csv")[["ticker", "cik"]]
    Q = Q.merge(m, on="cik").sort_values("filed")
    e = pd.read_parquet(OUT / "dated_panel.parquet", columns=["t", "j", "date", "ticker", "year", "rs", "grs", "vol", "volq", "rsb", "pts", "x2"])
    n, C = None, pd.DataFrame(np.load(EL / "wide_C.npy")).ffill().to_numpy(float)
    n = len(C)
    low = pd.DataFrame(C[::-1]).rolling(252, min_periods=1).min().to_numpy()[::-1]
    tt, jj = e.t.to_numpy(), e.j.to_numpy()
    e["fell"] = np.where(tt + 252 < n, (low[np.minimum(tt + 1, n - 1), jj] / C[tt, jj] <= 0.6) * 100.0, np.nan)      # 40%+ under that evening at any close within a year
    e = e.merge(pd.read_parquet(OUT / "dated_breaks.parquet"), on=["t", "j"], how="left")
    e["date"] = e.date.astype("datetime64[ns]")
    e = pd.merge_asof(e.sort_values("date"), Q, left_on="date", right_on="filed", by="ticker", allow_exact_matches=False)
    e["new"] = e.bs.fillna(e.sh)
    e = e[((e.date - e.filed).dt.days <= STALE) & e.g0.notna() & e.g1.notna() & e.new.notna() & e.sh.notna()]
    up = (e.g0 >= GROW) & (e.g1 >= GROW)
    print(f"{len(e)} evenings x names with a filed report, {e.ticker.nunique()} companies; {up.mean() * 100:.1f}% with the sales growth")
    strong = (e.grs >= 0.7) & (e.grs < 0.9)
    quiet, lead = e.pts.between(0, 3), e.rs >= 90
    rng, reads, trades = np.random.default_rng(0), [], []
    for count in ("basic", "diluted"):
        k = e.new if count == "basic" else e.sh
        flags = {"grower": up & (k < NEW), "issuer": up & (k >= NEW)}
        for who, on in flags.items():
            e["on"] = on
            groups = {"quiet": quiet, "all": lead | ~lead, "RS under 40": e.rs < 40, "RS 40-69": e.rs.between(40, 69), "RS 70-89": e.rs.between(70, 89), "RS 90+": lead, "early list, 4+ points": e.pts >= 4}
            for g, mask in groups.items():
                for read in ("x2", "fell"):
                    z = e[mask]
                    r = z[z[read].notna()]
                    top = [r[r.on == b][r[r.on == b][read] == 100].ticker.value_counts().index[:10] for b in (True, False)]
                    without = [r[(r.on == b) & ~r.ticker.isin(x)][read].mean() for b, x in zip((True, False), top)]
                    reads.append(dict(count=count, flag=who, stocks=g, read=read, n=int(r.on.sum()), companies=r[r.on].ticker.nunique(), flagged=r[r.on][read].mean(), others=r[~r.on][read].mean(), without_top10=without[0], others_without_top10=without[1],
                                      **{f"{a}{x}": r[(r.on == b) & r.year.between(*ERAS[a])][read].mean() for a in ERAS for x, b in (("", True), (" others", False))}, **gap(r, "on", read, ["t", "volq", "rsb"], rng)))
            groups = {"quiet": quiet, "RS 90+": lead, "RS 90+, industry rank 0.7-0.9": lead & strong, "RS 90+, industry rank under 0.7": lead & (e.grs < 0.7), "RS 90+, industry rank 0.9+": lead & (e.grs >= 0.9)}
            for g, mask in groups.items():
                z = e[mask & e.own.notna()].drop_duplicates(["j", "bar"])
                a, b = z[z.on], z[~z.on]
                top = [x.groupby("ticker").own.sum().nlargest(3).index for x in (a, b)]
                trades.append(dict(count=count, flag=who, stocks=g, n=len(a), companies=a.ticker.nunique(), r=a.own.mean(), others=b.own.mean(), prior_low=a.pl.mean(), others_prior_low=b.pl.mean(), win=(a.own > 0).mean() * 100, avg_win=a.own[a.own > 0].mean(),
                                   without_top3=a[~a.ticker.isin(top[0])].own.mean(), others_without_top3=b[~b.ticker.isin(top[1])].own.mean(), r10=(a.own >= 10).mean() * 100, others_r10=(b.own >= 10).mean() * 100,
                                   **{f"{y}{x}": q[q.year.between(*ERAS[y])].own.mean() for y in ERAS for x, q in (("", a), (" others", b))}, **gap(z, "on", "own", ["t"], rng)))
    pd.DataFrame(reads).round(2).to_csv(OUT / "filed_reads.csv", index=False)
    pd.DataFrame(trades).round(2).to_csv(OUT / "filed_trades.csv", index=False)
    z = e[up & lead & e.own.notna()].drop_duplicates(["j", "bar"])
    st = []
    for count, k in (("basic", z.new), ("diluted", z.sh)):
        for nm, (a, b) in {"under 0%": (-100, 0), "0-5%": (0, 5), "5-10%": (5, 10), "10-20%": (10, 20), "20-50%": (20, 50), "50%+": (50, 1e9)}.items():
            q = z[(k >= a) & (k < b)]
            st.append(dict(count=count, new_shares=nm, n=len(q), companies=q.ticker.nunique(), r=q.own.mean(), prior_low=q.pl.mean()))
    pd.DataFrame(st).round(2).to_csv(OUT / "filed_steps.csv", index=False)
    with pd.option_context("display.width", 300, "display.max_columns", 60):
        for x in ("reads", "trades", "steps"):
            print(pd.read_csv(OUT / f"filed_{x}.csv").to_string())


if __name__ == "__main__":
    main()
