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
SCHEMA = 1

# Sessions of daily moves in each correlation (~3 months). Shorter (20) is noisy for small
# baskets; longer reaches back past rotations. Needs at least ETF_MIN_OVERLAP of them priced.
ETF_CORR_SESSIONS = 60
ETF_MIN_OVERLAP = 50
# ETFs kept per basket.
ETF_TOP_N = 3
# Average daily dollar volume (close x volume, last 20 sessions), $ millions, to be listed at all.
ETF_MIN_DOLLAR_VOL_M = 5.0
# Yahoo range pulled per ETF (needs > ETF_CORR_SESSIONS sessions).
ETF_RANGE = "6mo"
# The market reference every basket is compared with.
MARKET_ETF = "SPY"

# Hand-kept candidates. Order doesn't matter; duplicates are ignored.
ETF_UNIVERSE = sorted(set("""
SPY QQQ IWM DIA RSP MDY
XLK XLF XLE XLV XLI XLY XLP XLU XLB XLRE XLC
VGT VFH VDE VHT VIS VCR VDC VPU VAW VNQ VOX
SMH SOXX XSD PSI IGV CIBR HACK BUG WCLD CLOU SKYY FDN ARKK ARKW ARKG ARKQ BOTZ ROBO AIQ IRBO
FINX IPAY BLOK IBIT BITO WGMI DAPP
XBI IBB ARKG IHI XHE XHS IHF XPH PJP IDNA GNOM
ITA XAR PPA SHLD UFO ROKT
XOP OIH XES IEO FCG AMLP MLPX TPYP FENY CRAK
GDX GDXJ SIL SILJ RING SGDM COPX PICK XME REMX LIT URA URNM NLR SLX
TAN ICLN QCLN PBW FAN CNRG ACES GRID
JETS IYT XTN BOAT SEA
KRE KBE KBWB IAI KIE KBWP IAK
ITB XHB PKB NAIL
PAVE IFRA XLI
XRT IBUY ONLN PEJ BETZ HERO ESPO SOCL BJK
PBJ VEGI MOO KXI
IYZ VOX NETL SRVR INDS REZ KBWY
XTL FIVG
TIP
XSW XITK
IGM IYW
DRIV IDRV KARS
CARZ
HAIL
PHO FIW CGW
WOOD
MSOS
EATZ
""".split()) - {"TIP"})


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

    out_b = {}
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
            best = sorted((f for f in fits if f[0] != MARKET_ETF), key=lambda f: -f[1])[:top_n]
            out_b[btype][name] = {
                "spy_r": None if spy is None else round(spy[1], 2),
                "etfs": [[t, round(r, 2), round(b, 2)] for t, r, b in best],
            }
    return {"schema": SCHEMA, "generated_at": generated_at,
            "as_of": window[-1] if window else None, "sessions": len(window) - 1 if window else 0,
            "min_dollar_vol_m": min_dv_m, "market": MARKET_ETF, "etfs": etfs, "baskets": out_b}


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
    bars = {}
    for t in ETF_UNIVERSE:
        p = tr.fetch_one(t, rng=ETF_RANGE, cache_dir=args.bars_cache, throttle=throttle)
        b = tr.bars_from_chart(p) if p else None
        if b is not None:
            bars[t] = tr.drop_unsettled(b, tr._now_et())
    print(f"ETF prices: {len(bars)} of {len(ETF_UNIVERSE)}")
    if MARKET_ETF not in bars:
        print(f"::error::basket_etfs: {MARKET_ETF} didn't load; keeping the old file")
        return 1
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = build_payload(radar, bars, stamp)
    n = sum(len(v) for v in payload["baskets"].values())
    print(f"{len(payload['etfs'])} liquid ETFs; {n} baskets fitted as of {payload['as_of']}")
    for name in ("Semiconductors", "Gold", "Biotechnology", "Airlines"):
        print(" ", name, payload["baskets"].get("industry", {}).get(name))
    if args.dry_run:
        return 0
    OUT_JSON.write_text(json.dumps(payload, separators=(",", ":")) + "\n")
    print(f"wrote {OUT_JSON} ({OUT_JSON.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    t0 = time.time()
    rc = main()
    print(f"done in {time.time() - t0:.0f}s")
    sys.exit(rc)
