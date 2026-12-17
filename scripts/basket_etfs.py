"""Closest-tracking ETFs for every Finviz industry and theme basket (BASKET-ETF, 2026-12-15).

For each basket in data/themes/radar_recent.json (industries + Finviz themes), correlate the
basket index's daily moves (`idx`: the median member's daily move, compounded) with the daily
moves of every liquid ETF in ETF_UNIVERSE over the last ETF_CORR_SESSIONS sessions, and keep
the top ETF_TOP_N. Also stores SPY's correlation with each basket, so a reader can see when the
"best" ETF tracks the basket no better than the market does.

Writes DERIVED data/themes/basket_etfs.json (rebuilt each run, never appended):
  {schema, generated_at, as_of, sessions, min_dollar_vol_m, etfs: {T: {dv, r1m}},
   baskets: {industry|theme: {name: {spy_r, etfs: [[T, r, beta], ...]}}}}
r = Pearson correlation of daily % moves, beta = ETF move per 1% basket move (cov / var basket).
Facts only: the app shows the numbers; nothing here says which one to trade.

The ETF universe is a hand-kept list of US-listed sector / industry / thematic equity ETFs.
A ticker that Yahoo doesn't know, or that trades under ETF_MIN_DOLLAR_VOL_M a day, is dropped,
so a stale entry costs one request, never a wrong row. Add tickers to ETF_UNIVERSE to widen it.

Run: python scripts/basket_etfs.py [--bars-cache DIR] [--dry-run]. Workflow: theme_breadth.yml,
after the radar step (continue-on-error). Tests: tests/test_basket_etfs.py.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import theme_radar as tr  # noqa: E402

OUT_JSON = tr.THEMES_DIR / "basket_etfs.json"
SCHEMA = 2   # 2 (2026-12-15): etfs[T] adds kind and tracks [[basket type, name, r]]

# Sessions of daily moves in each correlation (~3 months). Shorter (20) is noisy for small
# baskets; longer reaches back past rotations. Needs at least ETF_MIN_OVERLAP of them priced.
ETF_CORR_SESSIONS = 60
ETF_MIN_OVERLAP = 50
# ETFs kept per basket.
ETF_TOP_N = 3
# Average daily dollar volume (close x volume, last 20 sessions), $ millions, to be listed at all.
ETF_MIN_DOLLAR_VOL_M = 5.0
# Yahoo range pulled per ETF (needs > ETF_CORR_SESSIONS sessions).
ETF_RANGE = "1y"
# The market reference every basket is compared with.
MARKET_ETF = "SPY"
# Baskets listed per ETF ("tracks"), best r first: the reverse of the per-basket list, shown on
# Lookup for an ETF and on the ETF board. Only baskets where the ETF's r beats SPY's are kept;
# the app further shows r >= BASKET_ETF_MIN_R only.
ETF_TRACKS_N = 3

# ETF board (ETF-BOARD, 2026-12-15): DERIVED data/themes/etf_board.json, one row per liquid ETF
# with its closes for the last ETF_BOARD_SESSIONS sessions (the app ranks 1W/1M/3M returns and
# rank change vs 5/10/20 sessions from them: 63 + 20 + 1 = 84 levels), trend facts and the
# 52-week closing high. Needs ETF_RANGE >= 1y for the 200-day average and the 52-week high.
BOARD_JSON = tr.THEMES_DIR / "etf_board.json"
BOARD_SCHEMA = 2   # 2 (2026-12-16, RS-LINE-ETF): etfs[T] adds rsl, rse (RS line vs SPY)
ETF_BOARD_SESSIONS = 84
# Closes needed before a moving-average flag is stated (else null): EMA(21) waits for 63 like
# price_history.EMA_MIN_BARS; SMA(n) needs n closes. 52-week high window in sessions.
BOARD_EMA_SPAN = 21
BOARD_EMA_MIN_BARS = 63
BOARD_SMA_SPANS = (50, 200)
BOARD_HIGH_SESSIONS = 252
# RS line on the board (RS-LINE-ETF, 2026-12-16): the ETF's close ÷ MARKET_ETF's on the same day.
# rsl = % below the line's high over BOARD_HIGH_SESSIONS (0 = at a high), rse = line above its
# EMA(BOARD_EMA_SPAN). BOARD_RS_MIN_BARS — line values needed before either is stated, so "at a
# 1-year high" covers most of a year, not the first weeks of a young fund.
BOARD_RS_MIN_BARS = 200

# Hand-kept candidates, by kind (the ETF board's filter pills; BASKET-ETF-UNIVERSE widened it on
# 2026-12-15 from ~150 to ~250 names after measuring which ones fit a basket better: equal-weight
# sector funds (RSP*), small-cap industrials (PSCI), mortgage REITs (REM .98), capital markets (KCE),
# nuclear (NUKZ), country and commodity funds). Order doesn't matter; duplicates are ignored. A
# ticker in two kinds keeps the first. Kinds: market = broad / size / style; sector = one GICS
# sector (SPDR, Vanguard, iShares, equal-weight, AlphaDEX, small-cap); industry = one industry or
# theme; commodity = metals, energy, farm, crypto; country = one country or region.
ETF_GROUPS = {
    "market": """SPY QQQ IWM DIA RSP MDY QQQE QQEW IJR IWO IWF IWD MTUM XSMO SPMO""",
    "sector": """XLK XLF XLE XLV XLI XLY XLP XLU XLB XLRE XLC
        VGT VFH VDE VHT VIS VCR VDC VPU VAW VNQ VOX
        IYW IYG IYE IYH IYJ IYC IYK IDU IYR IYZ FSTA FUTY
        RSPT RSPH RSPN RSPD RSPS RSPU RSPG RSPF RSPM RSPR RSPC
        FXL FXH FXO FXN FXU PSCI PSCT PSCH PSCF PSCD PSCE PSCM PSCU PSCC""",
    "industry": """SMH SOXX XSD PSI SOXQ FTXL IGV IGM XSW CIBR HACK BUG IHAK WCLD CLOU SKYY FDN XT
        ARKK ARKW ARKG ARKQ ARKX ARKF BOTZ ROBO AIQ CHAT IGPT QTUM DTCR
        FINX IPAY BLOK WGMI DAPP KCE IAI KRE KBE KBWB IAT KBWD KIE KBWP IAK
        XBI IBB IHI XHE XHS IHF XPH PJP PPH IHE IDNA GNOM
        ITA XAR PPA SHLD UFO ROKT AIRR PAVE IFRA GRID
        XOP OIH XES IEO FCG AMLP MLPX MLPA TPYP FENY CRAK
        GDX GDXJ SIL SILJ SLVP RING SGDM COPX PICK XME REMX LIT URA URNM NLR NUKZ SLX
        TAN ICLN QCLN PBW FAN CNRG ACES
        JETS IYT XTN BOAT SEA ITB XHB PKB NAIL
        XRT IBUY ONLN PEJ BETZ HERO ESPO SOCL BJK PBJ VEGI MOO KXI EATZ MSOS
        REM MORT ICF RWR SCHH USRT REZ SRVR INDS KBWY NETL XTL
        DRIV IDRV KARS CARZ HAIL PHO FIW CGW WOOD""",
    "commodity": """GLD SLV CPER USO BNO UNG DBA DBC IBIT BITO ETHA""",
    "country": """KWEB FXI EEM EFA EWZ INDA EWJ EWY EWT EWW ARGT EWG EWU EWC EWA""",
}
ETF_KIND = {}
for _kind, _tickers in ETF_GROUPS.items():
    for _t in _tickers.split():
        ETF_KIND.setdefault(_t, _kind)
ETF_UNIVERSE = sorted(ETF_KIND)


def daily_moves(levels: pd.Series) -> pd.Series:
    """PURE. Level series → daily fractional moves (first value dropped)."""
    return levels.astype(float).pct_change(fill_method=None).iloc[1:]


def fit(basket: pd.Series, etf: pd.Series, min_overlap: int = ETF_MIN_OVERLAP):
    """PURE. (r, beta) of an ETF's daily moves on a basket's over their common dates, or None
    when fewer than `min_overlap` dates overlap or either side doesn't move."""
    df = pd.concat([basket.rename("b"), etf.rename("e")], axis=1, join="inner").dropna()
    if len(df) < min_overlap:
        return None
    vb, ve = df["b"].var(), df["e"].var()
    if not vb or not ve or np.isnan(vb) or np.isnan(ve):
        return None
    cov = df["b"].cov(df["e"])
    return float(cov / np.sqrt(vb * ve)), float(cov / vb)


def dollar_vol_m(bars: pd.DataFrame, window: int = tr.DOLLAR_VOL_WINDOW) -> float:
    """PURE. Average close x volume over the last `window` sessions, in $ millions."""
    t = bars.tail(window)
    dv = (t["close"] * t["volume"]).mean()
    return float(dv) / 1e6 if pd.notna(dv) else 0.0


def build_payload(radar: dict, etf_bars: dict[str, pd.DataFrame], generated_at: str,
                  sessions: int = ETF_CORR_SESSIONS, top_n: int = ETF_TOP_N,
                  min_dv_m: float = ETF_MIN_DOLLAR_VOL_M) -> dict:
    """PURE. Radar payload (dates + baskets[type][name].idx) + ETF bars → basket_etfs payload."""
    dates = list(radar.get("dates") or [])
    window = dates[-(sessions + 1):]          # sessions + 1 levels → `sessions` moves
    etfs, moves = {}, {}
    for t, b in sorted(etf_bars.items()):
        dv = dollar_vol_m(b)
        if dv < min_dv_m:
            continue
        c = b["close"].copy()
        c.index = [pd.Timestamp(d).strftime("%Y-%m-%d") for d in c.index]
        c = c[~c.index.duplicated(keep="last")]
        m = daily_moves(c.reindex(window))
        if m.notna().sum() < ETF_MIN_OVERLAP:
            continue
        moves[t] = m
        r1m = c.reindex(window).dropna()
        r1m = (r1m.iloc[-1] / r1m.iloc[-22] - 1) * 100 if len(r1m) >= 22 else None
        etfs[t] = {"dv": round(dv, 1), "r1m": None if r1m is None else round(float(r1m), 1)}

    out_b, tracks = {}, {}
    for btype, bs in (radar.get("baskets") or {}).items():
        out_b[btype] = {}
        for name, row in bs.items():
            idx = row.get("idx") or []
            if len(idx) != len(dates):
                continue
            bm = daily_moves(pd.Series(idx, index=dates).reindex(window))
            fits = []
            for t, m in moves.items():
                f = fit(bm, m)
                if f is not None:
                    fits.append((t, f[0], f[1]))
            if not fits:
                continue
            spy = next((f for f in fits if f[0] == MARKET_ETF), None)
            # Reverse list: only baskets this ETF tracks better than SPY does (else a broad ETF's
            # top 3 could all be SPY-like fits and hide a basket it is a listed Closest ETF for).
            for t, r, beta in fits:
                if spy is None or round(r, 2) > round(spy[1], 2):
                    tracks.setdefault(t, []).append([btype, name, round(r, 2)])
            # Ties at the stored 2 decimals go to the more-traded ETF (SMH/SOXX before FTXL at .99).
            best = sorted((f for f in fits if f[0] != MARKET_ETF),
                          key=lambda f: (-round(f[1], 2), -etfs[f[0]]["dv"], f[0]))[:top_n]
            out_b[btype][name] = {
                "spy_r": None if spy is None else round(spy[1], 2),
                "etfs": [[t, round(r, 2), round(b, 2)] for t, r, b in best],
            }
    for t, rows in tracks.items():
        if t in etfs and t != MARKET_ETF:
            etfs[t]["tracks"] = sorted(rows, key=lambda x: (-x[2], x[1]))[:ETF_TRACKS_N]
    for t in etfs:
        etfs[t]["kind"] = ETF_KIND.get(t)
    return {"schema": SCHEMA, "generated_at": generated_at,
            "as_of": window[-1] if window else None, "sessions": len(window) - 1 if window else 0,
            "min_dollar_vol_m": min_dv_m, "market": MARKET_ETF, "etfs": etfs, "baskets": out_b}


def _sig(x) -> float | None:
    """Close rounded to 5 significant digits (enough for a 0.01% return), None for NaN."""
    return None if x is None or pd.isna(x) else float(f"{float(x):.5g}")


def trend_facts(close: pd.Series) -> dict:
    """PURE. Settled daily closes (oldest first) → {a21, a50, a200: 1/0/None, h52: % below the
    52-week closing high (0 at a new high), None when too short}."""
    c = close.dropna().astype(float)
    out = {}
    last = c.iloc[-1] if len(c) else None
    ema = c.ewm(span=BOARD_EMA_SPAN, adjust=False).mean() if len(c) >= BOARD_EMA_MIN_BARS else None
    out["a21"] = None if ema is None else int(last > ema.iloc[-1])
    for n in BOARD_SMA_SPANS:
        out[f"a{n}"] = int(last > c.tail(n).mean()) if len(c) >= n else None
    hi = c.tail(BOARD_HIGH_SESSIONS).max() if len(c) else None
    out["h52"] = None if not hi else round(max(0.0, (1 - last / hi) * 100), 1)
    return out


def rs_facts(close: pd.Series, bench: pd.Series | None) -> dict:
    """PURE. Settled closes of one ETF and of the benchmark (same date index, oldest first) →
    {rsl: % below the RS line's BOARD_HIGH_SESSIONS high (0 at a high, else ≥ 0.1), rse: 1/0 RS
    line above its EMA(BOARD_EMA_SPAN)}; both None with < BOARD_RS_MIN_BARS line values or no
    benchmark. Days either side lacks a close are skipped."""
    none = {"rsl": None, "rse": None}
    if bench is None or not len(bench):
        return none
    b = bench.where(bench > 0)
    line = (close.astype(float) / b.reindex(close.index)).dropna()
    if len(line) < BOARD_RS_MIN_BARS:
        return none
    last, hi = float(line.iloc[-1]), float(line.tail(BOARD_HIGH_SESSIONS).max())
    below = (1 - last / hi) * 100
    ema = float(line.ewm(span=BOARD_EMA_SPAN, adjust=False).mean().iloc[-1])
    return {"rsl": 0.0 if last >= hi * (1 - 1e-9) else max(round(below, 1), 0.1),
            "rse": int(last > ema)}


def build_board(etf_bars: dict[str, pd.DataFrame], generated_at: str, names: dict | None = None,
                sessions: int = ETF_BOARD_SESSIONS, min_dv_m: float = ETF_MIN_DOLLAR_VOL_M) -> dict:
    """PURE. ETF bars → etf_board payload: {schema, generated_at, as_of, dates, market,
    etfs: {T: {kind, name, dv, c: [close|None per date], a21, a50, a200, h52, rsl, rse}}}
    (rsl/rse: rs_facts vs the market ETF, not on its own row). Dates are the
    market ETF's last `sessions` sessions; an ETF under the $ volume floor is left out."""
    spy = etf_bars.get(MARKET_ETF)
    if spy is None or not len(spy):
        return {"schema": BOARD_SCHEMA, "generated_at": generated_at, "as_of": None, "dates": [],
                "market": MARKET_ETF, "etfs": {}}
    days = lambda idx: [pd.Timestamp(d).strftime("%Y-%m-%d") for d in idx]  # noqa: E731
    dates = days(spy.index)[-sessions:]
    spy_c = spy["close"].copy()
    spy_c.index = days(spy_c.index)
    spy_c = spy_c[~spy_c.index.duplicated(keep="last")]
    out = {}
    for t, b in sorted(etf_bars.items()):
        dv = dollar_vol_m(b)
        if dv < min_dv_m:
            continue
        c = b["close"].copy()
        c.index = days(c.index)
        c = c[~c.index.duplicated(keep="last")]
        c = c[c.index <= dates[-1]]
        if not len(c):
            continue
        row = {"kind": ETF_KIND.get(t), "dv": round(dv, 1)}
        if names and names.get(t):
            row["name"] = names[t]
        row["c"] = [_sig(x) for x in c.reindex(dates).tolist()]
        row.update(trend_facts(c))
        if t != MARKET_ETF:
            row.update(rs_facts(c, spy_c))
        out[t] = row
    return {"schema": BOARD_SCHEMA, "generated_at": generated_at, "as_of": dates[-1],
            "dates": dates, "market": MARKET_ETF, "etfs": out}


def fund_name(payload) -> str | None:
    """PURE. Yahoo chart payload → the fund's longName (or shortName), None if absent."""
    try:
        meta = payload["chart"]["result"][0]["meta"]
    except (KeyError, IndexError, TypeError):
        return None
    n = meta.get("longName") or meta.get("shortName")
    return n.strip() if isinstance(n, str) and n.strip() else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars-cache", type=Path, help="dir of {SYM}.json chart payloads")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if not tr.RADAR_JSON.exists():
        print("::warning::basket_etfs: no radar file; nothing to do")
        return 0
    radar = json.loads(tr.RADAR_JSON.read_text())
    throttle = tr.Throttle()
    bars, names = {}, {}
    for t in ETF_UNIVERSE:
        p = tr.fetch_one(t, rng=ETF_RANGE, cache_dir=args.bars_cache, throttle=throttle)
        b = tr.bars_from_chart(p) if p else None
        if b is not None:
            bars[t] = tr.drop_unsettled(b, tr._now_et())
            names[t] = fund_name(p)
    print(f"ETF prices: {len(bars)} of {len(ETF_UNIVERSE)}")
    if MARKET_ETF not in bars:
        print(f"::error::basket_etfs: {MARKET_ETF} didn't load; keeping the old file")
        return 1
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = build_payload(radar, bars, stamp)
    board = build_board(bars, stamp, names=names)
    print(f"ETF board: {len(board['etfs'])} ETFs, {len(board['dates'])} sessions to {board['as_of']}")
    n = sum(len(v) for v in payload["baskets"].values())
    print(f"{len(payload['etfs'])} liquid ETFs; {n} baskets fitted as of {payload['as_of']}")
    for name in ("Semiconductors", "Gold", "Biotechnology", "Airlines"):
        print(" ", name, payload["baskets"].get("industry", {}).get(name))
    if args.dry_run:
        return 0
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    print(f"wrote {OUT_JSON} ({OUT_JSON.stat().st_size // 1024} KB)")
    BOARD_JSON.write_text(json.dumps(board, separators=(",", ":")) + "\n")
    print(f"wrote {BOARD_JSON} ({BOARD_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    t0 = time.time()
    rc = main()
    print(f"done in {time.time() - t0:.0f}s")
    sys.exit(rc)
