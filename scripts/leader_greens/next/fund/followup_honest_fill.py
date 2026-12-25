"""Honest-fill recheck of the fundamentals rules (added 2026-12-24 when the study was brought into the repo; OURS).

Why: option 2's E1 ("first U&R of the prior-day low") is the HINDSIGHT daily fill (a close back above the prior low,
filled at the prior low; `scripts/leader_greens/opt2/fastsim.find_entries`). The leader-greens review (issue #710,
`knowledge/leader_greens/fills_RESULT.md`) found that fill flatters R. The fundamentals study's emergence and top-RS R
reads (`followup_strata.py`, `eval_opt2.py`) use E1, so their R LEVELS are flattered; rule-vs-complement gaps share the
fill. This script reruns the same within-strata comparison (RS tercile x per-date ATR% quintile, `followup_strata.within`)
with E3 instead: the prior-day-high break within 20 sessions, filled at max(open, prior high), owner stop 0.1 ATR under
that day's low, 50SMA close exit. The 15% breaks keep E5, so their rows equal strata.csv.
What "honest" covers (review, 2026-12-24): an honest fill PRICE (one a resting order gets); the stop is still placed from
the entry day's FULL low and the entry day can't stop out, so daily bars flatter these R reads by about a third (the
leader-greens hourly walk: ~15-30% for the U&R cell). Same for E5 at the breaks.

Rerun (after build_fund.py and build_top.py):
    python3 -I scripts/leader_greens/next/fund/followup_honest_fill.py
Output: $LG_ROOT/next/fund/strata_honest_e3.csv (same columns as strata.csv; R = E3 for opt2 / top).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import followup_strata as fs  # noqa: E402
import fundlib as fl  # noqa: E402

_orig_read = pd.read_parquet


def _read_e3(path, columns=None, **kw):
    """Swap the E1 R / bar columns for E3's when followup_strata.load reads an emergence or top-RS table."""
    if columns and "E1_R_st_01atr_daylow_x_s50" in columns:
        cols = [c for c in columns if c not in ("E1_R_st_01atr_daylow_x_s50", "E1_bar")]
        d = _orig_read(path, columns=cols + ["E3_R_st_01atr_daylow_x_s50", "E3_bar"], **kw)
        return d.rename(columns={"E3_R_st_01atr_daylow_x_s50": "E1_R_st_01atr_daylow_x_s50", "E3_bar": "E1_bar"})
    return _orig_read(path, columns=columns, **kw)


def main():
    fs.pd.read_parquet = _read_e3
    rows = []
    for name in ("opt1", "opt2", "top"):
        e, labs = fs.load(name)
        has = e.fd_has == 1
        for nm, fn in fs.RULES.items():
            if fn is None:
                q = e.sq if nm.startswith("surprise") else e.rq
                on, off = (q >= 4) & has, (q < 1) & has
            else:
                v = fn(e).fillna(False)
                on, off = v & has, ~v & has
            w, raw = fs.within(e, on, off, ["R"])
            r = dict(sample=name, entry="E5 (p fill)" if name == "opt1" else "E3 PDH break", rule=nm,
                     n_on_trades=int((on & e.trade_ok & e.R.notna()).sum()),
                     n_off_trades=int((off & e.trade_ok & e.R.notna()).sum()),
                     R_on=e.loc[on & e.trade_ok, "R"].mean(), R_off=e.loc[off & e.trade_ok, "R"].mean(),
                     raw_d_R=raw["R"], strat_d_R=w["R"])
            for h, msk in (("17-21", e.date.dt.year <= 2021), ("22-26", e.date.dt.year >= 2022)):
                w2, _ = fs.within(e[msk], on[msk], off[msk], ["R"])
                r[f"strat_d_R_{h}"] = w2["R"]
            rows.append(r)
            print(name, nm, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    pd.DataFrame(rows).to_csv(f"{fl.FUND}/strata_honest_e3.csv", index=False)


if __name__ == "__main__":
    main()
