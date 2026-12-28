"""examples.py (step 12): worked examples with dates, and tonight's RS 90+ names sorted. One reading a name and quarter; the pairs are picked by
rule, not by outcome: `pairs` lists, for each year, the highest-RS name with 57%+ VARS days and the highest-RS name with 44% or fewer, on the first
session of each half-year. `calls` are well-known names on the dates they turned up.
Rerun: python3 -I examples.py  (~40 s) -> $VOUT/examples_*.csv"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ev import *  # noqa: F403

if __name__ == "__main__":
    RS, liq, lead = np.asarray(feat("RS")), np.asarray(feat("liq")), np.asarray(w("lead"))
    days, pct, js, sl, at, r126 = (np.asarray(w(f"fin_{k}")) for k in ("days126", "pct126", "js50", "js_slope", "atrp", "roc126"))
    rkp, rkr, rkj = np.asarray(w("rk_pct126")), np.asarray(w("rk_rs")), np.asarray(w("rk_js50"))
    x126, x63, f252, dn, db = (w(k) for k in ("x126", "x63", "f252", "dn30", "dbl"))
    C = np.asarray(raw("RAW"))
    big = lambda t, j: int((np.abs(np.asarray(raw("C"))[t - 125:t + 1, j] / np.asarray(raw("C"))[t - 126:t, j] - 1) > .1).sum())  # noqa: E731

    def row(t, j):
        return dict(date=dates[t].date(), name=names[j], price=C[t, j], RS=RS[t, j], ret126=r126[t, j] * 100, atrp=at[t, j], days=days[t, j] * 100, n_ahead=np.round(days[t, j] * 126), moves10=big(t, j), pct_rank=rkp[t, j] * 100,
                    js50=js[t, j], js_above_avg=bool(sl[t, j] > 0), next126_vs_qqq=x126[t, j] * 100, next252=f252[t, j] * 100, doubled=db[t, j], fell30=dn[t, j])
    P = []
    for y in range(2015, 2027):
        for md in ("01-01", "07-01"):
            t = dates.searchsorted(pd.Timestamp(f"{y}-{md}"))
            if t >= T:
                continue
            for lab, m in (("steady", days[t] >= .57), ("jumpy", days[t] <= .44)):
                k = np.flatnonzero(lead[t] & m)
                if len(k):
                    P.append(dict(side=lab, **row(t, k[np.argmax(rkr[t, k])])))
    P = pd.DataFrame(P)
    tab(P)
    print(P.groupby("side")[["RS", "days", "atrp", "next126_vs_qqq", "next252", "doubled", "fell30"]].agg(["mean", "median"]).round(1).to_string())
    P.to_csv(VOUT / "examples_pairs.csv", index=False)
    Q = []
    for n, d in (("NVDA", "2023-05-26"), ("NVDA", "2024-01-08"), ("SMCI", "2023-05-15"), ("APP", "2024-05-15"), ("APP", "2024-09-20"), ("PLTR", "2024-09-23"), ("LITE", "2025-09-02"), ("HOOD", "2024-11-06"), ("GE", "2023-06-01"), ("FICO", "2023-06-01"),
                 ("CVNA", "2023-07-20"), ("CVNA", "2024-05-15"), ("GME", "2021-03-10"), ("MRNA", "2021-08-10"), ("AFRM", "2021-11-08"), ("UPST", "2021-10-15"), ("PTON", "2020-12-15"), ("BYND", "2019-07-26"), ("TLRY", "2018-10-01"), ("IONQ", "2025-01-06"), ("QUBT", "2025-01-06"), ("RGTI", "2025-10-15"), ("OKLO", "2025-10-15"), ("TSLA", "2020-06-10"), ("AXON", "2024-06-03")):
        if n in IX:
            Q.append(row(dates.searchsorted(pd.Timestamp(d)), IX[n]))
    print("\nwell-known names"); tab(Q)
    pd.DataFrame(Q).to_csv(VOUT / "examples_calls.csv", index=False)
    t = T - 1
    k = np.flatnonzero(lead[t])
    Z = pd.DataFrame([row(t, j) for j in k]).drop(columns=["next126_vs_qqq", "next252", "doubled", "fell30"])
    Z["industry"] = [M["ind"][j] for j in k]
    Z = Z.sort_values("days", ascending=False)
    print("\ntonight", dates[t].date(), "RS 90+:", len(Z), "median days", round(Z.days.median(), 1), "| 47% or fewer:", int((Z.days <= 47).sum()), "| 55%+:", int((Z.days >= 55).sum()))
    tab(Z.head(30)); tab(Z.tail(25))
    top = Z[Z.RS >= 98]
    print("RS 98-99"); tab(top)
    Z.to_csv(VOUT / "examples_tonight.csv", index=False)
    tb = np.flatnonzero(np.asarray(w("top_rs"))[t])
    print("Top 30 by RS vs by VARS %:", sorted(names[j] for j in tb), "|", [names[j] for j in np.argsort(-np.nan_to_num(rkp[t]))[:30]])
