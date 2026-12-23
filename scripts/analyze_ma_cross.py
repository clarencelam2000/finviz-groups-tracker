"""analyze_ma_cross.py — buy an undercut as price crosses back over the average, or wait for the close? (MA-CROSS, 2026-12-23)

Research only. Owner ask (2026-12-23): "Should the rule buy it as it's moving through the MA? Plus some slippage?"
The entries study could only buy the day's close, because a daily bar can't say when the level was crossed, and it
could only see the days that DID close back above. This walks each day's hourly bars (Yahoo keeps about 3 years) and
counts the days that crossed and then failed. The same code reads 5-minute bars (about 60 days) as a check.

LEVELS  yesterday's 9EMA, 21EMA, 50SMA and low (known before the open).  LISTS  `now`, `recent`: analyze_entries_exits.
WAYS TO BUY, first one of the day only, on every day that traded under the level:
  cross   the bar before closed under the level (or the day opened under it, from bar 2 on): buy stop at the level,
          filled at the level or the bar's open if higher. A dip and recovery inside ONE bar is bought at that bar's
          close, the first moment these bars show it. Bought whether or not the day later closes above.
  best    cross, but a day that opened under the level and reached it in its first bar is bought AT the level with that
          bar's low as the stop, held or not. Kind to the cross: the low may have come after the buy.
  bar     the first bar that closes above the level after the undercut, at its close.
  close   the day's close, only when it is above the level (the entries study's same-day U&R).
  read330 at 3:30pm ET (the app's pre-close read) when price is above the level after an undercut. Full sessions only.
STOPS   lod = the day's low so far (close: the whole day's low). base = lowest low since the first close under the
          average, minus 0.1 ATR (the stop the chart's big triangle shows).
  In the bar that is bought at the level, a low at or under the stop counts as stopped: the order isn't known.
EXITS   s50a and eng_no2c as in analyze_entries_exits.py, from the next day on; the stop also counts for the rest of day 1.
COST    0.02 ATR on the way out; on the way in 0.02, 0.05 or 0.10 ATR (`SLIPS`).

Rerun (after analyze_entries_exits.py fetch / build; hourly bars ~3 min once, build ~1 min):
    python3 scripts/analyze_ma_cross.py fetch --out /tmp/ee/top30 --bars /tmp/bars60m
    python3 scripts/analyze_ma_cross.py fetch --out /tmp/ee/top30 --bars /tmp/bars5m --interval 5m
    python3 scripts/analyze_ma_cross.py run --cache /tmp/bars10y --out /tmp/ee/top30 --bars /tmp/bars60m --bars5 /tmp/bars5m --md knowledge/entries_exits/ma_cross.md
Hourly bars roll off at Yahoo, so a later rerun starts later. Study: knowledge/reclaim-study-2026-12.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_entries_exits import ENGINES, ema, engine, next_true, sma, streak  # noqa: E402
from analyze_radar_stages import MAX_HOLD, load_bars  # noqa: E402
from theme_radar import CHART_URL, Throttle, _get_json  # noqa: E402

RANGES = {"60m": "730d", "5m": "60d"}
SLIPS = (0.02, 0.05, 0.10)     # ATR paid over the price on the way in
SLIP_OUT = 0.02
SCALE_TOL = 0.02               # a day whose last bar is further than this from the daily close is skipped (split basis, bad data)
LEVELS = ("e9", "e21", "s50", "pdl")
G: dict = {}


def walk(o, h, l, c, lev: float, pre: int = -1) -> dict:
    """PURE. One day's bars against one level -> {way: (bar, fill, low so far = stop, stopped in that bar)}.
    `pre` = the bar that ends at 3:30pm (-1 = none)."""
    out: dict = {}
    low, under = np.inf, False            # under = the last finished bar closed under the level
    for i in range(len(c)):
        if "cross" not in out and under and h[i] >= lev:
            out["cross"] = (i, max(o[i], lev), low, bool(l[i] <= low))
        low = min(low, l[i])
        if low < lev and c[i] > lev:
            out.setdefault("cross", (i, c[i], low, False))
            out.setdefault("bar", (i, c[i], low, False))
        under = c[i] < lev
        if len(out) == 2:
            break
    if "cross" in out or (o[0] < lev <= h[0]):
        out["best"] = (0, lev, l[0], False) if o[0] < lev <= h[0] else out["cross"]
    if 0 <= pre < len(c) and min(l[:pre + 1]) < lev and c[pre] > lev:
        out["read330"] = (pre, c[pre], float(min(l[:pre + 1])), False)
    if min(l) < lev and c[-1] > lev:
        out["close"] = (len(c) - 1, c[-1], float(min(l)), False)
    return out


def rest_of_day(o, l, i: int, stop: float):
    """PURE. Exit price if the stop trades in the bars after i, else None."""
    for k in range(i + 1, len(o)):
        if l[k] <= stop:
            return min(o[k], stop)
    return None


def intraday(path: Path) -> dict:
    """{ET date: (o, h, l, c, minute the bar starts)} of regular-hours bars."""
    r = json.loads(path.read_text())["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")},
                     index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna()
    m = d.index.hour * 60 + d.index.minute
    d = d[(m >= 570) & (m < 960)]
    return {k: (*(g[x].to_numpy() for x in ("open", "high", "low", "close")), (g.index.hour * 60 + g.index.minute).to_numpy()) for k, g in d.groupby(d.index.date)}


def work(sym: str) -> list[dict]:
    p = G["bars"] / f"{sym}.json"
    if not p.exists():
        return []
    days, F = intraday(p), {k: v[sym] for k, v in G["F"].items()}
    ok = np.isfinite(F["close"].to_numpy())
    first = int(np.argmax(ok))
    ix = F["close"].index[first:]
    o, h, l, c = (F[k].iloc[first:].ffill().to_numpy() for k in ("open", "high", "low", "close"))
    ma = {"e9": ema(c, 9), "e21": ema(c, 21), "s50": sma(c, 50)}
    s20 = sma(c, 20)
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[np.nan, c[:-1]]), abs(l - np.r_[np.nan, c[:-1]])))
    watr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    with np.errstate(invalid="ignore"):
        run = {k: streak(c < v) for k, v in ma.items()}
        n50, nab = next_true(c < ma["s50"]), next_true(c > ma["s50"])
    lists = [x.tolist() for x in (o, h, l, c, s20, ma["s50"], watr)]
    n, rows, pos = len(c), [], {d.date(): i for i, d in enumerate(ix)}
    for t in G["days"][sym]:
        j = pos.get(t["date"].date())
        b = days.get(t["date"].date())
        if b is None or j is None or j >= n - 1 or len(b[3]) < G["minbars"] or abs(b[3][-1] / c[j] - 1) > SCALE_TOL:
            continue
        pre = np.nonzero(b[4][:-1] == 930 - G["step"])[0]      # the bar that ends at 3:30pm, by its clock; none = no read
        pre = int(pre[0]) if len(pre) else -1
        end, a = min(n - 1, j + MAX_HOLD), t["atr"]

        def managed(stop, en, j=j, end=end):
            """(exit price by rule) for a trade still open at the close of day j."""
            hit = np.nonzero(l[j + 1:end + 1] <= stop)[0]
            hs = j + 1 + int(hit[0]) if len(hit) else n + 1
            arm = int(nab[j])
            e = min(int(n50[max(arm, j + 1)]) if arm < n else end, end)
            v = engine(j, en, stop, *lists, ENGINES["eng_no2c"])[0]
            return {"s50a": min(o[hs], stop) if hs <= e else c[e], "eng_no2c": v}
        for lv in LEVELS:
            lev = l[j - 1] if lv == "pdl" else ma[lv][j - 1]
            if not lev > 0 or min(b[2]) >= lev:
                continue
            under = 0 if lv == "pdl" else int(run[lv][j - 1])
            for way, (i, en, low, dead) in walk(*b[:4], lev, pre).items():
                stops = {"lod": low}
                if under:
                    stops["base"] = min(low, l[j - under:j].min()) - .1 * a
                for sn, st in stops.items():
                    if not en > st:
                        continue
                    # filled at the level: a low at or under the stop in that same bar counts as stopped
                    hit0 = dead if sn == "lod" else way == "cross" and en == max(b[0][i], lev) != b[3][i] and b[2][i] <= st
                    x = st if hit0 else rest_of_day(b[0], b[2], i, st)
                    px = {"s50a": x, "eng_no2c": x} if x is not None else managed(st, en)
                    row = {"sym": sym, "date": t["date"], "level": lv, "way": way, "stopat": sn, "bar": i, "under": under,
                           "under9": int(run["e9"][j - 1]), "held": bool(c[j] > lev), "day1": x is not None, "now": t["now"], "recent": t["recent"],
                           "stop_atr": (en - st) / a, "inside": way == "cross" and en != max(b[0][i], lev), "e21_up": ma["e21"][j - 1] > ma["e21"][max(0, j - 6)]}
                    for k, v in px.items():
                        for s in SLIPS:
                            row[f"r_{k}_{int(s * 100):02d}"] = (v - en - (s + SLIP_OUT) * a) / (en + s * a - st)
                        row[f"a_{k}"] = (v - en) / a - SLIPS[0] - SLIP_OUT
                    rows.append(row)
    return rows


def build(cache: Path, trades: Path, bars: Path, minbars: int, step: int) -> pd.DataFrame:
    T = pd.read_pickle(trades)
    T = T[T.setup == "any"][["sym", "date", "atr", "now", "recent"]]
    have = {p.stem for p in bars.glob("*.json")}
    T = T[T.sym.isin(have) & (T.date >= "2024-01-30")]
    G.update(F=load_bars(cache, sorted(T.sym.unique()), "10y"), bars=bars, minbars=minbars, step=step,
             days={s: d.to_dict("records") for s, d in T.groupby("sym")})
    with Pool() as pool:
        R = pd.DataFrame([r for part in pool.imap_unordered(work, sorted(G["days"]), chunksize=8) for r in part])
    R["year"] = R.date.dt.year
    return R


HEAD = "| {} | Trades | R/trade | with 0.05 ATR | with 0.10 ATR | Win % | Stop, ATR (median) | ATR/trade | Total R | R minus top 3 | 2024 / 25 / 26 | App's exits |\n|" + "---|" * 12


def line(name: str, d: pd.DataFrame) -> str:
    if len(d) < 5:
        return f"| {name} | {len(d)} |" + " – |" * 10
    r = d.r_s50a_02
    y = " / ".join(f"{r[d.year == k].mean():+.2f}" for k in (2024, 2025, 2026))
    return (f"| {name} | {len(d):,} | {r.mean():+.2f} | {d.r_s50a_05.mean():+.2f} | {d.r_s50a_10.mean():+.2f} | {(r > 0).mean() * 100:.0f} | {d.stop_atr.median():.2f} | "
            f"{d.a_s50a.mean():+.2f} | {r.sum():+,.0f} | {np.sort(r)[:-3].mean():+.2f} | {y} | {d.r_eng_no2c_02.mean():+.2f} |")


def tables(R: pd.DataFrame, tag: str, step: int) -> list[str]:
    from entries_exits_report import month_edge
    out = [f"## {tag}: {R.date.min():%Y-%m-%d} to {R.date.max():%Y-%m-%d}, {R.sym.nunique()} stocks"]
    L = R[R.stopat == "lod"]
    for ls in ("now", "recent"):
        for lv in LEVELS:
            d = L[L[ls] & (L.level == lv)]
            key = ["sym", "date"]
            shut = d[d.way == "close"].set_index(key).index
            x = d[d.way == "cross"]
            same = x[x.set_index(key).index.isin(shut)]
            out += ["", f"### {lv}, list {ls}, stop at the day's low", "", HEAD.format("Buy")]
            out += [line("on the cross", x), line("on the cross, best-case fills", d[d.way == "best"]), line("at the first bar close above", d[d.way == "bar"]), line("at 3:30pm if above", d[d.way == "read330"]), line("at the day's close", d[d.way == "close"]),
                    line("cross, days that closed back above", same), line("cross, days that closed under", x.drop(same.index)),
                    line("cross, stop 0.1 ATR or wider", x[x.stop_atr >= .1]), line("close, stop 0.1 ATR or wider", d[(d.way == "close") & (d.stop_atr >= .1)])]
            lo, hi = month_edge(x, d[d.way == "close"], "r_s50a_02")
            la, ha = month_edge(x, d[d.way == "close"], "a_s50a")
            out += ["", f"Cross minus close, 5-95% of resampled months: {lo:+.2f} to {hi:+.2f}R a trade; {la:+.2f} to {ha:+.2f} ATR. "
                    f"{x.inside.mean() * 100:.0f}% of the cross buys dipped and recovered inside one bar (bought at that bar's close)."]
    out += ["", "### Which stop, on days after 1+ closes under the average (list recent)", "", HEAD.format("Buy, stop")]
    for lv in ("e9", "e21", "s50"):
        for w in ("cross", "close"):
            for s in ("lod", "base"):
                out.append(line(f"{lv} {w}, {'low of the day' if s == 'lod' else 'low of the dip - 0.1 ATR'}",
                                R[R.recent & (R.level == lv) & (R.way == w) & (R.stopat == s) & R.under.between(1, 10)]))
    out += ["", "### 21EMA undercut after a close under the 9EMA, or straight down (list now, 21EMA rising, stop <= 1 ATR)", "", HEAD.format("Buy")]
    d = L[L.now & (L.level == "e21") & L.e21_up & (L.stop_atr <= 1)]
    for w in ("cross", "read330", "close"):
        for n, m in (("after 1+ closes under the 9EMA", d.under9 >= 1), ("straight down", d.under9 == 0)):
            out.append(line(f"{w}, {n}", d[m & (d.way == w)]))
    out += ["", "### By the time of the cross (each level once per stock-day, list recent)", "", HEAD.format("Crossed in bar")]
    d = L[L.recent & (L.way == "cross")]
    m = d.bar * step
    for lo, hi in ((0, 60), (60, 120), (120, 240), (240, 360), (360, 999)):
        out.append(line(f"{lo}-{hi if hi < 999 else 390} min after the open: {d[(m >= lo) & (m < hi)].held.mean() * 100:.0f}% closed above", d[(m >= lo) & (m < hi)]))
    return out


def fetch(trades: Path, bars: Path, interval: str) -> None:
    T = pd.read_pickle(trades)
    since = "2024-01-30" if interval == "60m" else (T.date.max() - pd.Timedelta(days=62)).strftime("%Y-%m-%d")
    syms = sorted(T[(T.setup == "any") & (T.date >= since)].sym.unique())
    bars.mkdir(parents=True, exist_ok=True)
    th = Throttle()

    def one(s):
        p = bars / f"{s}.json"
        for _ in range(3):
            if p.exists() or th.aborted:
                return
            th.wait()
            try:
                x = _get_json(CHART_URL.format(sym=s, rng=RANGES[interval]).replace("interval=1d", f"interval={interval}"))
                if x["chart"]["result"][0].get("timestamp"):
                    p.write_text(json.dumps(x))
                return
            except Exception as e:  # noqa: BLE001
                if getattr(e, "code", 0) in (429, 403):
                    th.rate_limited(None)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, syms))
    print(f"{len(list(bars.glob('*.json')))} of {len(syms)} files, aborted={th.aborted}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("fetch", "run"))
    ap.add_argument("--cache", type=Path)
    ap.add_argument("--out", type=Path, required=True, help="folder holding trades.pkl")
    ap.add_argument("--bars", type=Path, required=True)
    ap.add_argument("--bars5", type=Path)
    ap.add_argument("--interval", choices=tuple(RANGES), default="60m")
    ap.add_argument("--md", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fetch(a.out / "trades.pkl", a.bars, a.interval)
        return 0
    R = build(a.cache, a.out / "trades.pkl", a.bars, 3, 60)
    R.to_pickle(a.out / "ma_cross.pkl")
    out = tables(R, "Hourly bars", 60)
    if a.bars5:
        F = build(a.cache, a.out / "trades.pkl", a.bars5, 38, 5)
        F.to_pickle(a.out / "ma_cross5.pkl")
        days = F[["sym", "date"]].drop_duplicates()
        out += ["", *tables(F, "5-minute bars", 5), "", *tables(R.merge(days, on=["sym", "date"]), "Hourly bars, the same stock-days as the 5-minute table", 60)]
    text = "\n".join(out) + "\n"
    if a.md:
        a.md.write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
