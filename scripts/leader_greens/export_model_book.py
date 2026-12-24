"""export_model_book.py — the model-book list for the app's Lab tab (MODEL-BOOK-LAB, 2026-12-24). Ours.

Owner's vision (2026-12-24, his words): a model-book style list of liquid leaders that "should be able to be added into my
app maybe lab or its own tab later on". Reads knowledge/leader_greens/model_book.csv (built by build_model_book.py; the
study's "Model-book list" section of knowledge/leader-greens-2026-12.md has the definitions) and writes the compact copy
the PWA loads when the Lab's model-book section is opened: data/research/model_book.json
  {schema, updated, source, n, core, inds: [industry names], cols: [...], rows: [[...]]}
one row per run, columns in COLS order, industry as an index into `inds`, dates YYYY-MM-DD, no row for nothing.
Facts about past runs only: what each stock did, nothing about what to do.
Rerun: python3 -I export_model_book.py
"""
import json
import math
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "knowledge" / "leader_greens" / "model_book.csv"
OUT = REPO / "data" / "research" / "model_book.json"
# (json column, csv column, kind)
COLS = [("t", "ticker", "s"), ("ind", "industry", "ind"), ("src", "source", "src"), ("s", "start_date", "s"),
        ("sp", "start_price", "p"), ("pk", "peak_date", "s"), ("pp", "peak_price", "p"), ("g", "gain_pct", "i"),
        ("d", "days", "i"), ("b", "bases_15pct", "i"), ("dd", "deepest_pullback_pct", "f1"),
        ("dv", "dollar_vol_50d_at_peak_m", "i"), ("e", "end_date", "s"), ("on", "ongoing", "b"),
        ("h52", "first_52w_high_date", "s"), ("g52", "gain_from_first_52w_high_pct", "i"), ("rs", "peak_rs", "i"),
        ("r90", "first_rs90_date", "s"), ("g90", "gain_from_first_rs90_pct", "i"), ("jump", "data_jump", "b"),
        ("tier", "tier", "tier"), ("core", "core", "b")]


def _cell(v, kind, inds):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    if kind == "ind":
        return inds.index(v)
    if kind == "src":
        return "c" if str(v).startswith("classic") else "p"
    if kind == "tier":
        return 100 if str(v).endswith("100m") else 20
    if kind == "b":
        return int(bool(v) and str(v) != "False")
    if kind == "i":
        return int(round(float(v)))
    if kind == "f1":
        return round(float(v), 1)
    if kind == "p":
        x = float(v)
        return float(f"{x:.4g}") if x < 10 else round(x, 2)
    return str(v)


def build(df: pd.DataFrame, updated: str) -> dict:
    """PURE. model_book.csv rows → the app's file."""
    inds = sorted({x for x in df["industry"].dropna().unique()})
    rows = [[_cell(r[c], k, inds) for _, c, k in COLS] for _, r in df.iterrows()]
    rows.sort(key=lambda r: (-(r[7] or 0), r[0]))
    return {"schema": 1, "updated": updated, "source": "knowledge/leader_greens/model_book.csv (scripts/leader_greens/build_model_book.py)",
            "n": len(rows), "core": int(df["core"].astype(bool).sum()), "inds": inds, "cols": [c for c, _, _ in COLS], "rows": rows}


def main():
    df = pd.read_csv(SRC)
    out = build(df, "2026-12-24")
    OUT.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False) + "\n")
    print(f"{OUT.relative_to(REPO)}: {out['n']} runs, {out['core']} core, {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
