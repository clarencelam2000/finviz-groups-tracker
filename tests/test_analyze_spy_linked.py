"""SPY-LINKED: one row per undercut (scripts/analyze_spy_linked.py)."""
import pandas as pd

from scripts.analyze_spy_linked import undercuts


def test_a_21ema_undercut_is_not_counted_again():
    day = pd.Timestamp("2024-01-02")
    rows = [("A", "uar_pdl", .5, True), ("A", "uar_e21", .5, True), ("B", "uar_e9", .5, True), ("B", "uar_s50", .5, True), ("C", "uar_e21", 1.2, True), ("D", "uar_e21", .5, False), ("E", "pdh", .5, True)]
    d = undercuts(pd.DataFrame([{"sym": s, "date": day, "setup": k, "stop_atr": w, "e21_up": u} for s, k, w, u in rows]))
    assert list(zip(d.sym, d.kind)) == [("A", "u21"), ("B", "uar")]
