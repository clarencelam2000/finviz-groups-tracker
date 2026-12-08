"""One-off repair of the 2026-07-16/17 truncated tickers (SPRINT PICKS-TICKER-TRUNC).

WHY
---
On 2026-07-16 and 2026-07-17, `probe_picks._parse_table()` read the Ticker cell's first
anchor, a decorative avatar, so every row on those dates was written with a one-letter
ticker ("HSBC" -> "H"). RCA: knowledge/investigations/picks-ticker-duplication-2026-07-15.md.
The fix and the `single_char_ticker_rate()` guard landed 2026-07-17, but the stored rows
stayed broken, so any study joining picks to price bars matched them to the wrong stock.

The full company name survived in every row, so the ticker is recoverable:

1. Automatic: the same `Company` appears with a full ticker on other dates, and exactly one
   of those tickers starts with the stored letter.
2. Manual: `MANUAL_TICKERS` below, for companies never seen on another date. Each was
   checked against Yahoo's daily bar for that date (stored Price inside the day's range),
   except NSA and LXP, which Yahoo no longer serves (delisted / no bars); those rest on the
   exact company name.

Owner approved the repair 2026-12-08 (it edits ground-truth picks history). Rewrites
`ticker` and `Ticker` only, on the named dates only; every other column is untouched.

Run: python scripts/repair_truncated_tickers.py [--dry-run]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import picks_store  # noqa: E402

HISTORY_DIR = Path(__file__).resolve().parent.parent / "data" / "picks" / "history"

# The two dates written by the broken parser. Nothing else is touched.
TRUNCATED_DATES = ("2026-07-16", "2026-07-17")

# Companies on the truncated dates that never appear with a full ticker elsewhere.
MANUAL_TICKERS = {
    "NMI Holdings Inc": "NMIH",
    "First American Financial Corp": "FAF",
    "Essent Group Ltd": "ESNT",
    "STAG Industrial Inc": "STAG",
    "Terreno Realty Corp": "TRNO",
    "National Storage Affiliates Trust": "NSA",
    "LXP Industrial Trust": "LXP",
    "Eastgroup Properties Inc": "EGP",
    "First Industrial Realty Trust Inc": "FR",
}


def company_map(rows, skip_dates=TRUNCATED_DATES):
    """Company -> set of full tickers seen on dates outside `skip_dates`."""
    out: dict[str, set] = {}
    for r in rows:
        if r["date"] in skip_dates:
            continue
        out.setdefault(r["Company"], set()).add(r["Ticker"])
    return out


def resolve(letter, company, cmap, manual=MANUAL_TICKERS):
    """Full ticker for a truncated row, or None if it can't be resolved uniquely.

    A candidate must start with the stored letter, so a renamed company or a name shared by
    two listings can't silently map to the wrong one."""
    cands = sorted(t for t in cmap.get(company, ()) if t.startswith(letter))
    if len(cands) == 1:
        return cands[0]
    t = manual.get(company)
    if t and t.startswith(letter):
        return t
    return None


def repair_rows(rows, dates=TRUNCATED_DATES, manual=MANUAL_TICKERS):
    """Return (new_rows, changes, unresolved). Only one-letter tickers on `dates` change."""
    cmap = company_map(rows, dates)
    changes, unresolved, out = [], [], []
    for r in rows:
        if r["date"] in dates and len(r["Ticker"]) == 1:
            t = resolve(r["Ticker"], r["Company"], cmap, manual)
            if t is None:
                unresolved.append((r["date"], r["Ticker"], r["Company"]))
            else:
                changes.append((r["date"], r["Ticker"], t, r["Company"]))
                r = {**r, "ticker": t, "Ticker": t}
        out.append(r)
    keys = [(r["date"], r["list_category"], r["ticker"]) for r in out if r["date"] in dates]
    if len(keys) != len(set(keys)):
        raise ValueError("repair would create duplicate (date, list_category, ticker) keys")
    return out, changes, unresolved


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    rows = picks_store.read_history_rows(HISTORY_DIR)
    new, changes, unresolved = repair_rows(rows)
    for c in changes:
        print("  {} {} -> {}  ({})".format(*c))
    print(f"{len(changes)} rows repaired, {len(unresolved)} unresolved")
    if unresolved:
        for u in unresolved:
            print("  UNRESOLVED", u)
        return 1
    if args.dry_run or not changes:
        return 0
    month = TRUNCATED_DATES[0][:7]
    cols = picks_store.file_header(picks_store.month_path(HISTORY_DIR, month))
    picks_store.write_history(HISTORY_DIR, new, cols, months=[month])
    return 0


if __name__ == "__main__":
    sys.exit(main())
