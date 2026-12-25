"""tables.py — merge the per-set outputs of sim_sizing.py and print the report tables (leader-greens next/sizing).

Rerun: python3 -I tables.py > tables.md
Repo copy (2026-12-24): from the repo root run `python3 -I scripts/leader_greens/next/sizing/tables.py ...`; data is
read from and written to $LG_ROOT/next/sizing/ (LG_ROOT defaults to /mnt/project-files/leader-greens; big scratch
files under $LG_SCRATCH, default /home/claude). Short `python3 -I X.py` lines above name the same script. Full order
and inputs: knowledge/leader-next-2026-12.md § Rerun.
"""
import os as _os
from pathlib import Path as _Path
# Paths (repo copy, 2026-12-24): data lives under LG_ROOT (default: the session folder); code is imported from the
# repo (scripts/leader_greens = the session's code/; this folder = the study's own scripts). Scratch = big local files.
LG = _Path(_os.environ.get("LG_ROOT", "/mnt/project-files/leader-greens"))
SCRATCH = _Path(_os.environ.get("LG_SCRATCH", "/home/claude"))
_HERE = _Path(__file__).resolve().parent
CODE = _HERE.parents[1]  # repo scripts/leader_greens
REPO = CODE.parents[1]
import glob
import json
from pathlib import Path

import numpy as np  # noqa: F401 (repo lint; kept as run)
import pandas as pd

HERE = Path(f"{LG}/next/sizing")


def cat(stem):
    fs = sorted(glob.glob(str(HERE / f"{stem}_*.csv")))
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


def pct(x, d=1):
    return "" if pd.isna(x) else f"{x*100:.{d}f}%"


def num(x, d=2):
    return "" if pd.isna(x) else f"{x:.{d}f}"


def main():
    A, Ch = cat("results_all"), cat("chosen")
    Ch["set"] = Ch["set"].ffill()
    A.to_csv(HERE / "results_all.csv", index=False)
    Ch.to_csv(HERE / "chosen.csv", index=False)
    cat("years").to_csv(HERE / "years.csv", index=False)
    cat("shuffle").to_csv(HERE / "shuffle.csv", index=False)
    summ = {}
    for f in glob.glob(str(HERE / "summary_*.json")):
        summ.update(json.load(open(f)))
    json.dump(summ, open(HERE / "summary.json", "w"), indent=1)
    for s in ("brk_all", "brk_g3", "lab30"):
        c = Ch[Ch.set == s].copy()
        if c.empty:
            continue
        f05 = c[c.tag == "flat_0.50"].iloc[0]
        print(f"\n### {s}\n")
        print("| Rule (pick on 2018-21) | CAGR | max DD | MAR | Sharpe | Sortino | 2022-26 MAR (flat 0.5%: {:.2f}) | vs matched flat MAR full / 22-26 | shuffle pctile MAR | avg risk asked / taken | risk on 10R+ signals vs avg | R count / risk-weighted | drop top 3 MAR | P(DD>=30%) trade-MC / month-MC | worst 12m | longest underwater (d) |".format(f05.h2_MAR))
        print("|" + "---|" * 16)
        c["ord"] = c.MAR
        for _, r in c.sort_values("ord", ascending=False).iterrows():
            print(f"| {r.tag} | {pct(r.CAGR)} | {pct(r.maxDD,0)} | {num(r.MAR)} | {num(r.sharpe)} | {num(r.sortino)} | {num(r.h2_MAR)} | "
                  f"{num(r.get('vs_matched_MAR'))} / {num(r.get('vs_matched_h2_MAR'))} | {num(r.get('shuffle_MAR_pctile'))} | "
                  f"{pct(r.avg_risk_asked,2)} / {pct(r.avg_risk_taken,2)} | {num(r.get('asked_on_10R_signals_vs_all'))} | "
                  f"{num(r.R_count_weighted)} / {num(r.R_risk_weighted)} | {num(r.get('dropTop3_MAR'))} | "
                  f"{pct(r.get('mc_trade_p_dd30'),0)} / {pct(r.get('mc_month_p_dd30'),0)} | {pct(r.worst_12m,0)} | {int(r.longest_underwater_days)} |")
    # family coverage: best full MAR and best 2022-26 MAR per family per set, vs flat 0.5
    print("\n### Coverage by family (all settings, not only picks)\n")
    print("| Set | Family | settings run | best MAR (flat 0.5%) | settings beating flat 0.5% MAR | settings beating matched flat MAR | settings beating matched flat on 2022-26 MAR |")
    print("|---|---|---|---|---|---|---|")
    for s in ("brk_all", "brk_g3", "lab30"):
        a = A[A.set == s]
        if a.empty:
            continue
        f05 = a[(a.family == "flat") & (a.setting == "0.50%")].iloc[0]
        for fam in ("signal", "market", "stream", "journal", "etype", "learned", "combo"):
            x = a[a.family == fam]
            if x.empty:
                continue
            print(f"| {s} | {fam} | {len(x)} | {num(x.MAR.max())} ({num(f05.MAR)}) | {(x.MAR > f05.MAR).mean()*100:.0f}% | "
                  f"{(x.MAR > x.flat_matched_MAR).mean()*100:.0f}% | {(x.h2_MAR > x.flat_matched_h2_MAR).mean()*100:.0f}% |")
    Y = pd.read_csv(HERE / "years.csv")
    print("\n### Years (calendar returns) for flats and picks\n")
    print(Y.round(3).to_string())


if __name__ == "__main__":
    main()
