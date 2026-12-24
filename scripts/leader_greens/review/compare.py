#!/usr/bin/env python3
"""compare.py — the Lab's check figures (lab_trades.checks) under each fill mode of lab_fills.py.
Full 10 years for close / conf_lvl / p / p_b; the 2024-02..2026-12 hourly-covered window for every mode.
Run: python3 -I compare.py"""
import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path("/home/claude/finviz-groups-tracker")
sys.path.insert(0, str(REPO / "scripts"))
import lab_trades as lt  # noqa: E402

OUT = Path("/mnt/project-files/leader-greens/review/fills")
LAB = json.loads((REPO / "data/research/lab.json").read_text())
MODES = ("close", "conf_lvl", "p", "p_b", "h_p", "h_p_b", "h_conf", "h_conf_b", "hc_p", "hc_p_b", "hc_conf", "hc_conf_b")
T = {m: pd.read_parquet(OUT / f"trades_{m}.parquet") for m in MODES}


def tab(sub):
    rows = {}
    for m, d in sub.items():
        for name, n, r, pub in lt.checks(d, LAB):
            rows.setdefault(name, {"published": pub})[m] = f"{n:,} / {r:+.2f}"
    return pd.DataFrame(rows).T


full = tab({m: T[m] for m in ("close", "conf_lvl", "p", "p_b")})
win = tab({m: d[(d.date >= "2024-02-01") & d.hcov] for m, d in T.items()})
pd.set_option("display.width", 400)
pd.set_option("display.max_columns", 30)
print("== full 10 years: n / R per trade ==")
print(full.to_string())
print("\n== 2024-02..2026-12, hourly-covered names and days ==")
print(win.to_string())
full.to_csv(OUT / "checks_full.csv")
win.to_csv(OUT / "checks_hourly_window.csv")
# fill facts on the Lab's own days in the window
c = T["close"]
c = c[(c.date >= "2024-02-01") & c.hcov]
for m in ("h_conf", "hc_conf", "h_p", "hc_p"):
    d = T[m]
    d = d[(d.date >= "2024-02-01") & d.hcov & d.r.notna()]
    print(m, "rows", len(d), "same-day stop %.0f%%" % (100 * d.sd.mean()), "median stop ATR %.2f" % d.sta.median(),
          "mean R %+.2f" % d.r.mean())
pp = T["p"]
pp = pp[(pp.date >= "2024-02-01") & pp.hcov & pp.r.notna()]
hp = T["h_p"]
hp = hp[(hp.date >= "2024-02-01") & hp.hcov]
print("p days in window", len(pp), "of which hourly-filled", len(hp), "close>level share %.0f%%" % (100 * pp.conf.mean()))
print("close-mode rows in window", len(c), "median stop ATR %.2f" % c.sta.median())
