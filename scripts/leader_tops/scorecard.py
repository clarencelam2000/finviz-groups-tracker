"""Break-day scorecard: pick a few simple flags on 2017-2020 breaks, check on 2022+ breaks.
Also case studies and leader lists. Usage: python3 -I scorecard.py <rows.parquet> <episodes.csv> <timeline_events.csv> <out dir>

Copied unchanged into the repo 2026-12-24 (FINDINGS-AUDIT) from the quant-2 channel's leader-tops/code/.
Study doc: knowledge/leader-tops-2026-12.md."""
import sys, os, itertools, json
import numpy as np, pandas as pd
rows, epf, tlf, outd = sys.argv[1:5]
df = pd.read_parquet(rows).drop_duplicates(["ticker", "date"])
EP = pd.read_csv(epf, parse_dates=["peak_date", "break_date"])
B = EP.merge(df, left_on=["ticker", "break_date"], right_on=["ticker", "date"], how="inner")
B = B[B.break_date >= "2017-12-01"].copy()
B["y"] = (B.outcome == "final").astype(float)
cl = B[B.outcome.isin(["final", "recovered"])]
tr, te = cl[cl.break_date < "2021-01-01"], cl[cl.break_date >= "2022-01-01"]
# candidate flags: direction from the univariate screen, threshold = train quantile
CAND = {"thin_cushion_200": ("dist_sma200_pct", "<="), "weak_peers": ("peer_med_rs", "<="), "heavy_volume_break": ("vol_v50", ">="),
        "rs_score_near_1yr_low": ("pos252_rs_raw", "<="), "6mo_trend_faded": ("ret_126", "<="), "rs_rank_falling_fast": ("rs_chg10", "<="),
        "200day_flattening": ("slope_sma200_10", "<="), "fast_drop": ("maxdown_atr_n10", "<="), "rsl_near_150day": ("rsl_dist_sma150", "<=")}
QS = (0.25, 0.33, 0.5)
best = []
for k in (3, 4):
    for combo in itertools.combinations(CAND, k):
        for qs in itertools.product(QS, repeat=k):
            ths = {}
            for c, q in zip(combo, qs):
                f, d = CAND[c]
                ths[c] = float(np.nanquantile(tr[f], q if d == "<=" else 1 - q))
            def score(D, ths=ths, combo=combo):
                return sum(((D[CAND[c][0]] <= ths[c]) if CAND[c][1] == "<=" else (D[CAND[c][0]] >= ths[c])).astype(int) for c in combo)
            s = score(tr)
            hi = s >= 2
            if hi.mean() < 0.15 or hi.mean() > 0.6:
                continue
            gap_tr = tr.y[hi].mean() - tr.y[~hi].mean()
            best.append((gap_tr, combo, qs, ths))
best.sort(key=lambda x: -x[0])
print("combos tried", len(best))
out = []
for gap_tr, combo, qs, ths in best[:15]:
    def score(D, ths=ths, combo=combo):
        return sum(((D[CAND[c][0]] <= ths[c]) if CAND[c][1] == "<=" else (D[CAND[c][0]] >= ths[c])).astype(int) for c in combo)
    st = score(te)
    out.append({"flags": combo, "thresholds": ths, "train_gap": gap_tr, "test_final_if_2plus": float(te.y[st >= 2].mean()),
                "test_final_if_0_1": float(te.y[st < 2].mean()), "test_cov_2plus": float((st >= 2).mean())})
O = pd.DataFrame(out); print(O.drop(columns="thresholds").to_string())
O.to_csv(os.path.join(outd, "scorecard_search.csv"), index=False)
# pre-registered simple card (chosen before looking at test): three flags with round thresholds
CARD = {"Thin cushion: close under 10% above the 200-day": B.dist_sma200_pct <= 0.10,
        "Weak group: 10 closest peers' median RS under 75": B.peer_med_rs < 75,
        "Heavy break: volume 2x+ its 50-day average on the break day": B.vol_v50 >= 2.0,
        "Faded trend: 6-month return under 30%": B.ret_126 < 0.30}
B["card"] = sum(v.astype(int) for v in CARD.values())
res = {}
for part, P in (("2017-2020", (B.break_date < "2021-01-01")), ("2022-2025", (B.break_date >= "2022-01-01"))):
    X = B[P & B.outcome.isin(["final", "recovered"])]
    g = X.groupby(np.minimum(X.card, 3)).agg(n=("y", "size"), final_rate=("y", "mean"))
    res[part] = g.to_dict()
    print(part, "base", round(X.y.mean(), 3)); print(g.round(3).to_string())
    for k, v in CARD.items():
        v = v[X.index]
        print(f"   {k}: on {int(v.sum())} final {X.y[v].mean():.3f} | off final {X.y[~v].mean():.3f}")
# all outcomes incl mixed, by card: forward path from break
B["fwd_low"] = B.fmaxdd126; B["fwd_hi"] = B.fmaxgain126
print(B[B.outcome != "open"].groupby(np.minimum(B.card, 3)).agg(n=("y", "size"), med_maxdd126=("fwd_low", "median"), med_maxgain126=("fwd_hi", "median"), xr126=("xr126", "median")).round(3).to_string())
B[["ticker", "peak_date", "break_date", "outcome", "run_gain", "trough_vs_peak", "card", "dist_sma200_pct", "peer_med_rs", "vol_v50", "ret_126"]].to_csv(os.path.join(outd, "break_card.csv"), index=False)
# case studies at break
cs = B[B.ticker.isin(["DELL", "HPE", "SNDK", "MU", "ANF", "NVDA", "SMCI", "CELH", "PLTR", "APP", "VST"]) & (B.break_date >= "2021-01-01")]
print(cs[["ticker", "peak_date", "break_date", "outcome", "trough_vs_peak", "card", "dist_sma200_pct", "peer_med_rs", "vol_v50", "ret_126"]].round(2).to_string())
# leader lists
EP2 = EP[EP.peak_date >= "2018-01-01"]
big = EP2.sort_values("run_gain", ascending=False).drop_duplicates("ticker").head(40)
big.to_csv(os.path.join(outd, "biggest_leader_runs.csv"), index=False)
fin = EP2[EP2.outcome == "final"].sort_values("run_gain", ascending=False).head(40)
fin.to_csv(os.path.join(outd, "biggest_final_tops.csv"), index=False)
print(fin[["ticker", "peak_date", "peak_close", "run_gain", "trough_vs_peak"]].round(2).head(30).to_string())
op = EP[(EP.outcome == "open")].sort_values("run_gain", ascending=False).head(30)
print(op[["ticker", "peak_date", "break_date", "run_gain", "trough_vs_peak"]].round(2).to_string())
json.dump(res, open(os.path.join(outd, "scorecard_card.json"), "w"), default=str, indent=1)
