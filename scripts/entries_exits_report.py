"""entries_exits_report.py — tables for analyze_entries_exits.py (ENTRY-EXIT-WIDE). Run through its `report` command.

Every row: trades, R per trade, win %, average win / loss, 10R+ share, R without the 3 biggest winners, the move in
ATR per trade (comparable across stop widths), years above zero, worst year; `before` = same row on the unseen years.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

UAR = ["uar_pdl", "uar_e9", "uar_e21", "uar_s50"]   # today's same-day undercut and rally set
EXITS = ["s50", "s50a", "e21", "e9", "s20", "e21x2", "w10", "hold", "ext7", "rs_dn", "macd_dn", "div_bear",
         "coil_lost", "gap_lost", "eng_v1", "eng", "eng_no2c", "eng_nobe", "eng_t15", "eng_noatr", "eng_arm", "eng_sw"]
MIN_N = 40           # rows under this many trades are not ranked
NOISE_RUNS = 400     # month resamples for the entry-vs-control interval
DAY_BINS = [0, 1, 3, 10, 20]
SLOPE_BINS = [-9, -.5, -.25, 0, .25, .5, 1, 9]   # 9EMA change over 5 sessions, in ATR
STOP_BINS = [0, .1, .25, .5, 1, 1.5, 2, 3, 99]


def ev(T: pd.DataFrame, ex: str) -> dict:
    """PURE. EV notes for one exit column."""
    r = T[f"r_{ex}"].dropna()
    if not len(r):
        return {"n": 0}
    w, y = r[r > 0], r.groupby(T.loc[r.index, "year"]).mean()
    s = np.sort(r.to_numpy())
    return {"n": len(r), "R": r.mean(), "win": (r > 0).mean() * 100, "aw": w.mean(), "al": r[r <= 0].mean(),
            "ten": (r >= 10).mean() * 100, "x3": s[:-3].mean() if len(s) > 3 else np.nan,
            "atr": (r * T.loc[r.index, "stop_atr"]).mean(), "yp": f"{(y > 0).sum()}/{len(y)}", "wy": y.min()}


HEAD = ("| {} | Trades | R/trade | Win % | Avg win | Avg loss | 10R+ | R minus top 3 | ATR/trade | Years > 0 | Worst year | Before: R (n) |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|")


def row(name: str, T: pd.DataFrame, mask, ex: str, main_from: int) -> str:
    d = T.loc[mask, [f"r_{ex}", "year", "stop_atr"]]
    e, b = ev(d[d.year >= main_from], ex), ev(d[d.year < main_from], ex)
    if not e["n"]:
        return f"| {name} | 0 |" + " – |" * 10
    old = f"{b['R']:+.2f} ({b['n']:,})" if b["n"] else "–"
    return (f"| {name} | {e['n']:,} | {e['R']:+.2f} | {e['win']:.0f} | {e['aw']:.1f} | {e['al']:.2f} | {e['ten']:.1f}% | "
            f"{e['x3']:+.2f} | {e['atr']:+.2f} | {e['yp']} | {e['wy']:+.2f} | {old} |")


def table(title: str, T: pd.DataFrame, rows: list[tuple], first: str) -> list[str]:
    """rows = (label, boolean mask over T, exit)."""
    from analyze_entries_exits import MAIN_FROM
    return ["", f"### {title}", "", HEAD.format(first)] + [row(n, T, m, ex, MAIN_FROM) for n, m, ex in rows]


def one_per_day(T: pd.DataFrame) -> pd.Series:
    """PURE. True on one undercut-and-rally row per stock-day: a day that undercuts several levels has the same
    entry and stop on each row, so pooled U&R rows would count it up to four times."""
    u = T.setup.isin(UAR)
    return u & ~T[u].duplicated(["sym", "j"]).reindex(T.index, fill_value=False)


def next_open(T: pd.DataFrame, slip=0.02) -> pd.Series:
    """PURE. The 50-day-exit trade filled at the next session's open, same stop (NaN when it opens at or under it).
    A trade the entry-day bar already stopped keeps its result."""
    risk = T.entry - T.stop + slip * T.atr
    out = (T.r_s50a * risk - T.next_gap) / (risk + T.next_gap)
    return out.where(T.entry + T.next_gap > T.stop)


def month_edge(a: pd.DataFrame, b: pd.DataFrame, col: str, runs=NOISE_RUNS, seed=7) -> tuple[float, float]:
    """PURE. 5th-95th percentile of mean(a) - mean(b) when whole months are resampled together."""
    ga, gb = (x.groupby(x["date"].dt.strftime("%Y-%m"))[col].agg(["sum", "count"]) for x in (a, b))
    m = ga.index.union(gb.index)
    ga, gb = (g.reindex(m, fill_value=0).to_numpy(float) for g in (ga, gb))
    ix = np.random.default_rng(seed).integers(0, len(m), (runs, len(m)))
    sa, sb = ga[ix].sum(1), gb[ix].sum(1)
    d = sa[:, 0] / np.maximum(sa[:, 1], 1) - sb[:, 0] / np.maximum(sb[:, 1], 1)
    return float(np.percentile(d, 5)), float(np.percentile(d, 95))


def report(T: pd.DataFrame, md: Path | None = None) -> str:
    from analyze_entries_exits import MAIN_FROM
    T["r_open"] = next_open(T)
    T = T[["e9_s3", "e9_s5", "e9_s10", "sym", "j", "r_open", "rs", "ext50", "setup", "date", "year", "now", "recent", "days", "stop_atr", "checks", "m_both", "e9_up", "e21_up",
           *(f"r_{x}" for x in EXITS)]].copy()
    T["rise"] = T.e9_up & T.e21_up
    cap = T.stop_atr <= 1
    setups = sorted(T.setup.unique())
    out = [f"Data {T.date.min():%Y-%m-%d} to {T.date.max():%Y-%m-%d}. Main = {MAIN_FROM} on, `before` = earlier years."]
    chk = T[(T.setup == "uar_pdl") & T.now & (T.year >= 2022)]
    out.append(f"Check figure: uar_pdl, list now, s50, 2022+ = {chk.r_s50.mean():+.2f}R on {len(chk):,}; "
               f"before = {T[(T.setup == 'uar_pdl') & T.now & (T.year < 2022)].r_s50.mean():+.2f}R.")
    S = {k: (T.setup == k).to_numpy() for k in setups}
    any_uar = one_per_day(T).to_numpy()
    rec = [k for k in setups if k.startswith(("rec_", "brk_"))]
    base = any_uar & T.now & T.rise & cap
    good = T.m_both & (T.checks >= 5)
    out += table("Exits on today's entry (U&R once per stock-day, list now, 9 & 21 rising, stop <= 1 ATR)", T, [(x, base, x) for x in EXITS], "Exit")
    out += table("Exits, same trades with 5-6 checks and the market up", T, [(x, base & good, x) for x in EXITS], "Exit")
    slow = T.setup.isin(rec) & T.recent
    out += table("Exits on delayed reclaims and base breaks (list recent, any stop)", T, [(x, slow, x) for x in EXITS], "Exit")
    # s50a = the 50-day exit that waits until the stock has closed above it: many delayed entries start under it
    for lab, m in (("list now, no filter", T.now), ("list recent, no filter", T.recent),
                   ("list recent, 9EMA rising", T.recent & T.e9_up), ("list recent, 9EMA not rising", T.recent & ~T.e9_up),
                   ("list recent, stop <= 1 ATR", T.recent & cap), ("list now, 9 & 21 rising, stop <= 1 ATR", T.now & T.rise & cap),
                   ("list now, 9 & 21 rising, stop <= 1 ATR, market up, 5-6 checks", T.now & T.rise & cap & good),
                   ("list recent, market up, 5-6 checks", T.recent & good),
                   ("list recent, stop 0.1 ATR or wider", T.recent & (T.stop_atr >= .1))):
        out += table(f"Entries, exit close < 50-day: {lab}", T, [(k, S[k] & m, "s50a") for k in setups], "Entry")
    out += table("Entries, live engine exit: list recent, no filter", T, [(k, S[k] & T.recent, "eng") for k in setups], "Entry")
    out += table("Reclaims by days under the average (list recent, 50-day exit)", T, [
        (f"{k}, {a + 1}-{b} days", S[k] & T.recent & (T.days > a) & (T.days <= b), "s50a")
        for k in rec for a, b in zip(DAY_BINS, DAY_BINS[1:])], "Entry")
    out += table("By stop width (50-day exit)", T, [
        (f"{name}, {a}-{b} ATR", sel & (T.stop_atr > a) & (T.stop_atr <= b), "s50a")
        for name, sel in (("U&R", any_uar & T.now), ("reclaim, day-low stop", T.setup.str.match("rec_.*_lod") & T.recent),
                          ("reclaim, base-low stop", T.setup.str.match("rec_.*_base") & T.recent),
                          ("base break, base-low stop", T.setup.str.match("brk_.*_base") & T.recent))
        for a, b in zip(STOP_BINS, STOP_BINS[1:])], "Entry, stop")
    out += table("Checks and market (50-day exit)", T, [
        (f"{name}, {lab}", sel & m, "s50a")
        for name, sel in (("U&R", any_uar & T.now), *((k, S[k] & T.recent) for k in rec))
        for lab, m in (("5-6 checks", T.checks >= 5), ("<= 4 checks", T.checks <= 4), ("market up", T.m_both),
                       ("market not up", ~T.m_both))], "Entry")
    # delayed reclaims in detail
    under = {ma: S[f"rec_{ma}_lod"] & T.recent for ma in ("e9", "e21", "s50")}
    uar_rows = T.loc[T.setup.isin(UAR), ["sym", "j", "setup"]].assign(hit=True)
    rows = []
    for ma, m in under.items():
        hit = T.loc[m, ["sym", "j"]].merge(uar_rows[uar_rows.setup == f"uar_{ma}"], on=["sym", "j"], how="left").hit.notna().to_numpy()
        is_uar = pd.Series(False, index=T.index)
        is_uar[T.index[m]] = hit
        rows += [(f"{ma} reclaim, also counts as a same-day U&R", m & is_uar, "s50a"),
                 (f"{ma} reclaim, not a U&R (low stayed above yesterday's level)", m & ~is_uar, "s50a"),
                 (f"{ma} U&R on the list, prior close above the average", S[f"uar_{ma}"] & T.now & (T.days == 0), "s50a"),
                 (f"{ma} U&R on the list, after closes under", S[f"uar_{ma}"] & T.now & (T.days > 0), "s50a")]
    out += table("Is a delayed reclaim already a U&R? (50-day exit)", T, rows, "Entry")
    out += table("Neighbouring day ranges (first close back above, stop = that day's low, 50-day exit)", T, [
        (f"{ma}, {a}-{b} closes under", under[ma] & T.days.between(a, b), "s50a") for ma in ("e9", "e21")
        for a, b in ((1, 1), (2, 3), (3, 5), (3, 8), (4, 6), (4, 8), (4, 10), (5, 10), (5, 12), (6, 10), (8, 15), (11, 20))], "Reclaim")
    k = under["e9"] & T.days.between(4, 10)
    top = T[k & (T.year >= MAIN_FROM)].groupby("sym").r_s50a.sum().nlargest(5).index
    out += table("The 9EMA reclaim after 4-10 closes under, cut by cut", T, [(n, k & m, x) for n, m, x in (
        ("all", T.recent, "s50a"), ("opens above its stop next day, filled at the close", T.r_open.notna(), "s50a"), ("same trades, filled at the next open", T.r_open.notna(), "open"),
        ("opens at or under its stop next day", T.r_open.isna(), "s50a"), ("still on the list", T.now, "s50a"),
        ("dropped off the list", ~T.now, "s50a"), ("9EMA rising", T.e9_up, "s50a"), ("9EMA not rising", ~T.e9_up, "s50a"),
        ("21EMA rising", T.e21_up, "s50a"), ("21EMA not rising", ~T.e21_up, "s50a"), ("market up", T.m_both, "s50a"),
        ("market not up", ~T.m_both, "s50a"), ("5-6 checks", T.checks >= 5, "s50a"), ("<= 4 checks", T.checks <= 4, "s50a"),
        ("stop <= 1 ATR", cap, "s50a"), ("stop > 1 ATR", ~cap, "s50a"), ("stop >= 0.1 ATR", T.stop_atr >= .1, "s50a"),
        ("close above the 50-day", T.ext50 > 0, "s50a"), ("close under the 50-day", T.ext50 <= 0, "s50a"),
        ("without the 5 best stocks", ~T.sym.isin(top), "s50a"))], "Cut")
    out += table("Do the 9EMA and 21EMA need to be rising? (U&R, list now, stop <= 1 ATR, 50-day exit)", T, [
        (f"{n}, {lab}", m & T.now & cap & d, "s50a") for n, m in (("any U&R", any_uar), *((u, S[u]) for u in UAR))
        for lab, d in (("both rising", T.e9_up & T.e21_up), ("9 falling, 21 rising", ~T.e9_up & T.e21_up), ("both falling", ~T.e9_up & ~T.e21_up))], "Entry")
    bent = T.now & cap & T.e21_up
    rows = [(f"{u}, 9EMA slope {lo} to {hi} ATR", S[u] & bent & (T.e9_s5 > lo) & (T.e9_s5 <= hi), "s50a") for u in ("uar_e21", "uar_pdl")
            for lo, hi in zip(SLOPE_BINS, SLOPE_BINS[1:])]
    rows += [(f"{u}, 9EMA {lab} over {n} sessions", S[u] & bent & m, "s50a") for u in ("uar_e21", "uar_pdl") for n in (3, 5, 10)
             for lab, m in (("falling", T[f"e9_s{n}"] <= 0), ("rising", T[f"e9_s{n}"] > 0))]
    out += table("How far the 9EMA has bent (U&R, list now, 21EMA rising, stop <= 1 ATR, 50-day exit; slope over 5 sessions)", T, rows, "Entry")
    out += ["", "### 9EMA falling minus rising, same trades as above (R/trade; 5-95% from resampled months)", "",
            "| U&R | Main | 5-95% | Before | 5-95% | All years | 5-95% | Years falling was better |", "|---|---|---|---|---|---|---|---|"]
    for u in ("uar_e21", "uar_pdl"):
        d = T[S[u] & bent]
        cells = []
        for q in (d[d.year >= MAIN_FROM], d[d.year < MAIN_FROM], d):
            dn, up = q[~q.e9_up], q[q.e9_up]
            lo, hi = month_edge(dn, up, "r_s50a")
            cells += [f"{dn.r_s50a.mean() - up.r_s50a.mean():+.2f}", f"{lo:+.2f} to {hi:+.2f}"]
        y = d.groupby(["year", "e9_up"]).r_s50a.mean().unstack()
        out.append(f"| {u} | " + " | ".join(cells) + f" | {(y[False] > y[True]).sum()}/{len(y)} |")
    out += ["", "### Without the 5 best stocks of each period (R/trade, 50-day exit)", "",
            "| Entry | Main: all | Main: without | Before: all | Before: without |", "|---|---|---|---|---|"]
    for n, m in (("today's U&R rules", base), ("prior-low U&R, same rules", base & S["uar_pdl"]), ("9EMA reclaim, 1-10 closes under", under["e9"] & T.days.between(1, 10)),
                 ("9EMA reclaim, 4-10 closes under", k), ("21EMA reclaim, 1-10 closes under", under["e21"] & T.days.between(1, 10)),
                 ("21EMA U&R, 9EMA falling, 21EMA rising", S["uar_e21"] & T.now & cap & ~T.e9_up & T.e21_up),
                 ("any close, list now", S["any"] & T.now)):
        cells = []
        for y in (T.year >= MAIN_FROM, T.year < MAIN_FROM):
            d = T.loc[m & y, ["sym", "r_s50a"]]
            best = d.groupby("sym").r_s50a.sum().nlargest(5).index
            cells += [f"{d.r_s50a.mean():+.2f}", f"{d[~d.sym.isin(best)].r_s50a.mean():+.2f}"]
        out.append(f"| {n} | " + " | ".join(cells) + " |")
    U9, can = S["uar_pdl"] & T.now & T.rise & cap, T.r_open.notna()
    out += table("Next-open fill on matched trades (50-day exit; a next open at or under the stop can't be filled)", T, [
        (f"{n}, {fill}", m & f, x) for n, m in (("today's U&R rules, prior low", U9), ("9EMA reclaim 1-10", under["e9"] & (T.days <= 10)),
                                                ("9EMA reclaim 4-10", k), ("any close, list now", S["any"] & T.now))
        for fill, f, x in (("at the close", can, "s50a"), ("next open", can, "open"), ("can't be filled, at the close", ~can, "s50a"))], "Entry")
    out += ["", "### Exits against a plain 50-day close, same trades (R/trade difference; 5-95% from resampled months)", "",
            "| Exit | U&R: main | 5-95% | U&R: before | 9EMA reclaim 4-10: main | 5-95% | before |", "|---|---|---|---|---|---|---|"]
    for x in EXITS:
        if x in ("s50", "s50a"):
            continue
        cells = []
        for m in (base, k):
            d = T.loc[m, ["date", "year"]].assign(d=T.loc[m, f"r_{x}"] - T.loc[m, "r_s50a"])
            mn = d[d.year >= MAIN_FROM]
            lo, hi = month_edge(mn, mn.assign(d=0.0), "d")
            cells += [f"{mn.d.mean():+.2f}", f"{lo:+.2f} to {hi:+.2f}", f"{d[d.year < MAIN_FROM].d.mean():+.2f}"]
        out.append(f"| {x} | " + " | ".join(cells) + " |")
    out += ["", "### Live exit rules, one change at a time (R/trade difference from `eng`, same trades)", "",
            "| Exit | Trades | Main | 5-95% | Before | Years better |", "|---|---|---|---|---|---|"]
    for lab, m in (("U&R", base), ("U&R, 5-6 checks, market up", base & good), ("9EMA reclaim 4-10", k)):
        for x in ("eng_v1", "eng_no2c", "eng_nobe", "eng_t15", "eng_noatr", "eng_sw", "s50a"):
            d = T.loc[m, ["date", "year"]].assign(d=T.loc[m, f"r_{x}"] - T.loc[m, "r_eng"])
            mn, y = d[d.year >= MAIN_FROM], d.groupby("year").d.mean()
            lo, hi = month_edge(mn, mn.assign(d=0.0), "d")
            out.append(f"| {lab}: {x} | {len(d):,} | {mn.d.mean():+.2f} | {lo:+.2f} to {hi:+.2f} | {d[d.year < MAIN_FROM].d.mean():+.2f} | {(y > 0).sum()}/{len(y)} |")
    # every entry against buying any close of the same list, in R and ATR
    M = T[(T.year >= MAIN_FROM)].copy()
    M["a_x"] = M.r_s50a * M.stop_atr
    B = T[(T.year < MAIN_FROM)].copy()
    B["a_x"] = B.r_s50a * B.stop_atr
    out += ["", "### Entry minus buying any close of the same list (50-day exit; 5-95% from resampled months)", "",
            "| Entry | List | Trades | ATR edge | 5-95% | R edge | 5-95% | ATR edge before | 5-95% |", "|---|---|---|---|---|---|---|---|---|"]
    for lst in ("now", "recent"):
        ctl, ctb = M[M[lst] & (M.setup == "any")], B[B[lst] & (B.setup == "any")]
        for s in setups:
            a, b = M[M[lst] & (M.setup == s)], B[B[lst] & (B.setup == s)]
            if s == "any" or len(a) < MIN_N:
                continue
            cuts = [(s, a, b)]
            if s in ("rec_e9_lod", "rec_e21_lod"):
                cuts += [(f"{s}, {lo}-{hi} closes under", a[a.days.between(lo, hi)], b[b.days.between(lo, hi)]) for lo, hi in ((1, 10), (4, 10))]
            for n, x, y in cuts:
                ci = ["{:+.2f} to {:+.2f}".format(*month_edge(v, w, col)) if len(v) >= MIN_N else "–"
                      for v, w, col in ((x, ctl, "a_x"), (x, ctl, "r_s50a"), (y, ctb, "a_x"))]
                out.append(f"| {n} | {lst} | {len(x):,} | {x.a_x.mean() - ctl.a_x.mean():+.2f} | {ci[0]} | "
                           f"{x.r_s50a.mean() - ctl.r_s50a.mean():+.2f} | {ci[1]} | {y.a_x.mean() - ctb.a_x.mean():+.2f} | {ci[2]} |")
    out += ["", "### Years, 50-day exit (R/trade, trades)", "", "| Entry | " + " | ".join(map(str, sorted(T.year.unique()))) + " |",
            "|---|" + "---|" * T.year.nunique()]
    for s, sel in (("U&R today's rules", T.setup.isin(UAR) & T.now & T.rise & cap), ("9EMA reclaim, 4-10 closes under", k), *((s, (T.setup == s) & T.recent) for s in setups)):
        g = T[sel].groupby("year").r_s50a.agg(["mean", "count"]).reindex(sorted(T.year.unique()))
        out.append(f"| {s} | " + " | ".join("–" if not x["count"] > 0 else f"{x['mean']:+.2f} ({int(x['count'])})" for _, x in g.iterrows()) + " |")
    text = "\n".join(out) + "\n"
    if md:
        md.parent.mkdir(parents=True, exist_ok=True)
        md.write_text(text)
    print(text)
    return text


def sizes(dirs: dict[int, Path], md: Path | None = None) -> str:
    """The headline rows on each list size: {N: directory holding that build's trades.pkl}."""
    from analyze_entries_exits import MAIN_FROM
    out = ["### Headline rows by list size (50-day exit unless named; R/trade main / before, trades main)", "",
           "| Row | " + " | ".join(f"Top {n}" for n in dirs) + " |", "|---|" + "---|" * len(dirs)]
    cells: dict[str, list[str]] = {}
    for d in dirs.values():
        T = pd.read_pickle(Path(d) / "trades.pkl")
        cap, r = T.stop_atr <= 1, T.recent
        u = one_per_day(T) & T.now & T.e9_up & T.e21_up & cap
        e9, e21, bent = (T.setup == "rec_e9_lod") & r, (T.setup == "rec_e21_lod") & r, T.now & cap & T.e21_up
        for name, m, ex in (
                ("any close, recent list", (T.setup == "any") & r, "s50a"), ("9EMA reclaim, 1-10 closes under", e9 & (T.days <= 10), "s50a"),
                ("9EMA reclaim, 4-10", e9 & T.days.between(4, 10), "s50a"), ("9EMA reclaim, 11-20", e9 & (T.days > 10), "s50a"),
                ("21EMA reclaim, 1-10", e21 & (T.days <= 10), "s50a"), ("today's U&R rules", u, "s50a"), ("same, old engine", u, "eng_v1"),
                ("same, live engine", u, "eng"), ("same, live without two-close", u, "eng_no2c"),
                *((f"U&R {w}, 9EMA {g}", bent & (T.setup == k) & (T.e9_up == v), "s50a") for w, k in (("prior low", "uar_pdl"), ("21EMA", "uar_e21"))
                  for g, v in (("rising", True), ("falling", False)))):
            a, b = ev(T[m & (T.year >= MAIN_FROM)], ex), ev(T[m & (T.year < MAIN_FROM)], ex)
            ra, rb = (f"{e['R']:+.2f}" if e["n"] else "–" for e in (a, b))
            cells.setdefault(name, []).append(f"{ra} / {rb} ({a['n']:,})")
    text = "\n".join(out + [f"| {k} | " + " | ".join(v) + " |" for k, v in cells.items()]) + "\n"
    if md:
        md.write_text(text)
    print(text)
    return text
