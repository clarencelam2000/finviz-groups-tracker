"""edge_card_numbers.py — the numbers the app's three edge cards quote (LEADER-EDGES, 2026-12-24), pulled from the study's own
tables in knowledge/leader_greens/edges/ (copied from the study folder; REPORT.md there). Writes
knowledge/leader_greens/edges/card_numbers.json; the PWA constant LEADER_EDGES in docs/index.html is that file, compacted
(tests/test_pwa_leader_edges.py checks they're equal). Rerun this, and paste the output into LEADER_EDGES, whenever the
study is rerun.

Keys (R = R a trade under the study's exits: 50SMA close exit, 0.02 ATR slippage a side; "owner" stop = 0.1 ATR under the
entry day's low; "pl" = prior-day-low stop; entries: pdh = the next prior-day-high break within 20 sessions, close = the
signal-day close, urc = U&R of the prior-day low filled at the close, e21 = close back over the 21EMA):
  em  early emergence (walk-forward 2020-26). base / flag / six: 2x model-book leader rate (big), doubled within a year (x2),
      RS 90 at a high within 63 sessions (l63), names a night (night, p10, p90), share of future 2x rows flagged in the 13
      weeks before vs other rows (early). dose[points] = {n, big, x2, mfe (median max gain 252)}. e[entry] = {flag, rest}
      rows (n, r, md, win, aw, al, r10 % at 10R+, max, t1 / t3 without the best 1 / 3, h1 / h2 = 2017-21 / 2022-26, up / down =
      QQQ over / under its 200SMA, pl / a1 / p7 = prior-low / 1 ATR / 7% stops, m = matched lift vs the same date and RS
      bucket). years = [[year, flag, rest]] (pdh). noise = shuffle inside date x RS bucket. sw = stop width rows [lo, hi, R, n].
      rank = walk-forward AUC (points, LightGBM, raw RS) and p@20.
  fl  fallen leader (2018-26). t[trigger][entry_stop] = {exl, never} rows; tape = {trigger: {up/down: [exl, never, n]}};
      years[trigger] = [[year, exl, never, ex-leader trades]]; noise p; dose = depth bins; per_week; opt4 second-wave labels.
  gs  group 200-day slope rank (weekly dates 2018-26). ind / th: IC at 63 / 126 sessions, t, share of dates > 0, halves,
      years IC > 0, dec = excess over the median group by slope decile at 63 (and 126), halves by decile. mem: member trades by
      the member's industry decile (RS >= 90 / 80, pdh owner stop; mean R and n per decile), top 20% / top 10% vs rest.
      to: takeoff top 3 vs the same groups' other members, other groups' top 3 and top-decile groups' top 3.
"""
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[3]
K = REPO / "knowledge" / "leader_greens" / "edges"


def r2(x, n=2):
    return None if x is None or pd.isna(x) else round(float(x), n)


def em():
    res = json.loads((K / "edge1_results.json").read_text())
    ls = res["list_size"]
    e = pd.read_csv(K / "edge1_entries.csv")
    dose = pd.read_csv(K / "edge1_points_dose.csv")
    rank = pd.read_csv(K / "edge1_ranking.csv")

    def row(d):
        return {"n": int(d.n), "r": r2(d["mean"]), "md": r2(d["median"]), "win": r2(d.win / 100, 3), "aw": r2(d.avg_win),
                "al": r2(d.avg_loss), "r10": r2(d.r10 / 100, 3), "max": r2(d["max"], 0), "pf": r2(d.pf), "t1": r2(d.drop1),
                "t3": r2(d.drop3), "h1": r2(d.h1), "h2": r2(d.h2), "up": r2(d.tape_up), "down": r2(d.tape_down),
                "pl": r2(d.prior_low_x_s50), "a1": r2(d["1atr_x_s50"]), "p7": r2(d["7pct_x_s50"]), "m": r2(d.matched_diff)}
    E = {}
    for entry in ("pdh", "close", "urc", "e21"):
        f = e[(e.entry == entry) & (e.flag == "F_PTS5")]
        six = e[(e.entry == entry) & (e.flag == "F_PTS6") & (e.side == "flag")].iloc[0]
        E[entry] = {"flag": row(f[f.side == "flag"].iloc[0]), "rest": row(f[f.side == "rest"].iloc[0]),
                    "six": {"n": int(six.n), "r": r2(six["mean"])}}
    lg = e[(e.entry == "pdh") & (e.flag == "F_LGBM") & (e.side == "flag")].iloc[0]
    yrs = res["years_F_PTS5_pdh"]
    nz = res["noise_F_PTS5_pdh"]
    sw = [[0, 0.25], [0.25, 0.5], [0.5, 1.0], [1.0, None]]
    rk = {s: rank[(rank.label == "lbl_big") & (rank.score == s)].iloc[0] for s in ("PTSt", "LGBM", "RAWRS", "LOGIT")}
    return {"first": "2020", "last": "2026",
            "base": {"big": ls["base"]["big_rate"], "x2": ls["base"]["x2"], "l63": ls["base"]["leader63"],
                     "night": ls["base"]["names_per_night"]},
            "flag": {"big": ls["F_PTS5"]["big_rate"], "x2": ls["F_PTS5"]["x2_rate"], "l63": ls["F_PTS5"]["leader63_rate"],
                     "night": ls["F_PTS5"]["median_per_night"], "p10": ls["F_PTS5"]["p10"], "p90": ls["F_PTS5"]["p90"],
                     "early": ls["F_PTS5"]["early13w_big_vs_rest"], "names": ls["F_PTS5"]["distinct_flag_tickers"],
                     "bignames": ls["F_PTS5"]["distinct_big_tickers"]},
            "watch": {"night": ls["F_PTS4"]["median_per_night"], "early": ls["F_PTS4"]["early13w_big_vs_rest"],
                      "big": ls["F_PTS4"]["big_rate"], "x2": ls["F_PTS4"]["x2_rate"]},
            "six": {"big": ls["F_PTS6"]["big_rate"], "x2": ls["F_PTS6"]["x2_rate"], "night": ls["F_PTS6"]["median_per_night"]},
            "dose": [{"p": int(d.PTS), "n": int(d.n), "big": r2(d.big * 100, 1), "x2": r2(d.x2 * 100, 1), "mfe": r2(d.mfe, 0)}
                     for d in dose.itertuples()],
            "e": E, "lgbm": {"r": r2(lg["mean"]), "m": r2(lg.matched_diff), "n": int(lg.n)},
            "years": [[int(y["year"]), r2(y["flag"]), r2(y["rest"])] for y in yrs],
            "noise": {"p": r2(nz["p_value"], 3), "real": r2(float(nz["real_diff"])), "p95": r2(float(nz["shuffle_p95"]))},
            "sw": [[lo, hi, r2(float(s["mean"])), int(s["size"])] for (lo, hi), s in zip(sw, res["stop_width_PTS5_pdh"])],
            "rank": {"auc": r2(rk["PTSt"].auc, 3), "lgbm": r2(rk["LGBM"].auc, 3), "rs": r2(rk["RAWRS"].auc, 3),
                     "p20": r2(rk["PTSt"]["p@20"], 1), "p20_lgbm": r2(rk["LGBM"]["p@20"], 1), "p20_rs": r2(rk["RAWRS"]["p@20"], 1)}}


def fl():
    g = pd.read_csv(K / "edge2_live_grid.csv")
    res = json.loads((K / "edge2_results.json").read_text())

    def row(trig, tape, entry, stop, grp):
        d = g[(g.trig == trig) & (g.tape == tape) & (g.entry == entry) & (g.stop == stop) & (g.grp == grp)]
        if not len(d):
            return None
        d = d.iloc[0]
        return {"n": int(d.n), "r": r2(d["mean"]), "md": r2(d["median"]), "win": r2(d.win / 100, 3), "aw": r2(d.avg_win),
                "al": r2(d.avg_loss), "r10": r2(d.r10 / 100, 3), "max": r2(d["max"], 0), "pf": r2(d.pf), "t1": r2(d.drop1),
                "t3": r2(d.drop3), "h1": r2(d.h1), "h2": r2(d.h2), "yp": int(d.yrs_pos), "yn": int(d.yrs)}
    st = {"owner": "01atr_daylow_x_s50", "pl": "prior_low_x_s50"}
    T = {}
    for trig in ("ma200", "rs80"):
        T[trig] = {f"{e}_{s}": {"exl": row(trig, "all", e, st[s], "exl"), "never": row(trig, "all", e, st[s], "never")}
                   for e in ("pdh", "close") for s in st}
        for e in ("urc", "e21"):
            T[trig][f"{e}_owner"] = {"exl": row(trig, "all", e, st["owner"], "exl"), "never": row(trig, "all", e, st["owner"], "never")}
    tape = {}
    for trig, (e, s) in (("ma200", ("pdh", "pl")), ("rs80", ("close", "owner"))):
        tape[trig] = {}
        for tp in ("up", "down"):
            a, b = row(trig, tp, e, st[s], "exl"), row(trig, tp, e, st[s], "never")
            tape[trig][tp] = [a["r"], b["r"], a["n"]]
    years = {}
    for trig, f, col in (("ma200", "edge2_live_years_ma200.csv", "pdh_R_st_prior_low_x_s50"),
                         ("rs80", "edge2_live_years_rs80.csv", "close_R_st_01atr_daylow_x_s50")):
        y = pd.read_csv(K / f, header=[0, 1], index_col=0)
        years[trig] = [[int(i), r2(y.loc[i, (col, "exl")]), r2(y.loc[i, (col, "never")]), int(y.loc[i, ("n_exl", "Unnamed: 7_level_1")])]
                       for i in y.index if str(i).isdigit()]
    dd = pd.read_csv(K / "edge2_live_dose_depth.csv", header=[0, 1], index_col=[0, 1])
    dose = {trig: [[str(b), int(dd.loc[(trig, b), ("pdh_R_st_prior_low_x_s50", "size")]),
                    r2(dd.loc[(trig, b), ("pdh_R_st_prior_low_x_s50", "mean")])]
                   for b in dd.loc[trig].index] for trig in ("ma200", "rs80")}
    nz = res["live_noise"]
    # EDGE-STRICT-STOP (2026-12-29): the 200-day trigger's tested entry, with a day that touched entry and stop counted as stopped
    X = json.loads((K / "fallen_strict.json").read_text())
    T["ma200"]["pdh_pl"], tape["ma200"], years["ma200"], dose["ma200"] = X["row"], X["tape"], X["years"], X["dose"]
    ov = res["overlap_with_study"]
    return {"first": "2018", "last": "2026", "t": T, "tape": tape, "years": years, "dose": dose,
            "noise": {"ma200": X["noise"], "ma200_close": r2(nz["ma200_all_close"]["p"], 2),
                      "rs80": r2(nz["rs80_all_close"]["p"], 3), "rs80_pl": r2(nz["rs80_all_pdh_priorlow"]["p"], 3)},
            "per_week": res["live_per_week"]["mean"],
            "caught": {"ma200": ov["T200"]["caught"], "rs80": ov["Trs80"]["caught"]},
            # option 4 (labels, not R): second-wave and 2x odds after an RS-80 cross, ex-leaders vs never-leaders
            "opt4": {"wave": [56, 46], "x2": [17, 10]}}


def gs():
    ic = pd.read_csv(K / "edge3_group_ic.csv")
    th = json.loads((K / "edge3_themes.json").read_text())
    icc = json.loads((K / "edge3_ic_check.json").read_text())
    res = json.loads((K / "edge3_results.json").read_text())
    md = pd.read_csv(K / "edge3_member_dose.csv")
    to = pd.read_csv(K / "edge3_takeoff.csv")
    ex = pd.read_csv(K / "edge3_takeoff_examples.csv")
    i63 = ic[(ic.N == 21) & (ic.h == 63)].iloc[0]
    i126 = ic[(ic.N == 21) & (ic.h == 126)].iloc[0]
    dec = lambda d: [r2(d[str(float(k))]) for k in range(1, 11)]  # noqa: E731
    I, T = th["industries"], th["themes"]
    yrs_t = T["63_top_minus_rest_by_year"]

    def mem(uni):
        d = md[(md.uni == uni) & (md.entry == "pdh")].sort_values("dec")
        return {"r": [r2(x) for x in d["mean"]], "n": [int(x) for x in d.n], "pl": [r2(x) for x in d.prior_low]}

    def trow(kind, who):
        d = to[(to.kind == kind) & (to.who == who)].iloc[0]
        return {"n": int(d.n_rows), "ev": int(d.n_events), "fwd": r2(d.fwd126_mean, 1), "fwdmd": r2(d.fwd126_med, 1),
                "mfe": r2(d.mfe126_med, 1), "x2": r2(d.x2_252, 1), "rs90": r2(d.rs90_63, 1), "pdh": r2(d.pdh_R),
                "close": r2(d.close_R), "closepl": r2(d.close_priorlow), "urc": r2(d.urc_R)}
    tv = res["member_top_vs_rest"]
    nz = res["member_noise"]["pdh"]
    return {"first": "2018", "last": "2026", "n": 21,
            "ind": {"n": 122, "ic": r2(i63.ic, 3), "t": r2(i63.t, 1), "pos": r2(i63.pos), "ic126": r2(i126.ic, 3),
                    "h1": r2(i63.h1, 3), "h2": r2(i63.h2, 3), "up": r2(i63.up, 3), "down": r2(i63.down, 3),
                    "yp": int(i63.yrs_pos), "yn": int(i63.yrs), "dec": dec(I["63"]), "dec126": dec(I["126"]),
                    "dh1": dec(I["63_halves"]["h1"]), "dh2": dec(I["63_halves"]["h2"])},
            "th": {"n": 40, "ic": r2(icc["themes_2018_h63"]["ic"], 3), "pos": r2(icc["themes_2018_h63"]["pos"]),
                   "ic126": r2(icc["themes_2018_h126"]["ic"], 3), "dec": dec(T["63"]), "dec126": dec(T["126"]),
                   "dh1": dec(T["63_halves"]["h1"]), "dh2": dec(T["63_halves"]["h2"]),
                   "yp": sum(1 for v in yrs_t.values() if v > 0), "yn": len(yrs_t)},
            "mix": r2(icc["all_2018_h63"]["ic"], 3),
            "mem": {"rs90": mem("rs90"), "rs80": mem("rs80"),
                    "top20": {"sel": r2(float(tv["pdh_top20"]["sel"])), "rest": r2(float(tv["pdh_top20"]["rest"])),
                              "ya": tv["pdh_top20"]["yrs_ahead"], "yn": tv["pdh_top20"]["yrs"], "p": r2(nz["p"])},
                    "top10": {"sel": r2(float(tv["pdh_top10"]["sel"])), "rest": r2(float(tv["pdh_top10"]["rest"])),
                              "ya": tv["pdh_top10"]["yrs_ahead"], "yn": tv["pdh_top10"]["yrs"]}},
            "to": {"top3": trow("takeoff", "top3"), "rest": trow("takeoff", "rest"), "other3": trow("other", "top3"),
                   "already3": trow("already_top", "top3"), "per_year": res["takeoff_events_per_year"],
                   "ex": [[e.ticker, str(e.date)[:7], r2(e.fwd126, 0)] for e in ex.head(6).itertuples()]}}


def build():
    return {"version": "2026-12-29", "em": em(), "fl": fl(), "gs": gs()}


if __name__ == "__main__":
    out = K / "card_numbers.json"
    out.write_text(json.dumps(build(), indent=1) + "\n")
    print("wrote", out)
    print("LEADER_EDGES =", json.dumps(build(), separators=(",", ":")))
