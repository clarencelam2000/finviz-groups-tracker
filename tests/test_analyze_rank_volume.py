"""RANK-VOLUME: trade sets and the industry place (scripts/analyze_rank_volume.py)."""
import numpy as np
import pandas as pd

from scripts.analyze_rank_volume import industry_place, line, trade_sets


def test_industry_place_ranks_inside_the_group_and_needs_five():
    sc = pd.DataFrame([[1.0, 3, 2, .5, .1, 9]], columns=list("ABCDEF"))
    p = industry_place(sc, {"X": list("ABCDE"), "Y": ["F", "A"]}).iloc[0]
    assert p[list("ABCDE")].tolist() == [3, 1, 2, 4, 5] and np.isnan(p["F"])


def _t(setup, sym="A", now=True, days=2, stop=.5, up=True):
    return {"setup": setup, "sym": sym, "date": pd.Timestamp("2024-01-02"), "now": now, "recent": True, "days": days, "stop_atr": stop, "e21_up": up}


def test_sets_hold_one_row_per_stock_day():
    T = pd.DataFrame([_t("uar_e21"), _t("uar_pdl"), _t("uar_pdl", "B"), _t("uar_e9", "B"), _t("uar_e21", "C", stop=1.5), _t("uar_e21", "D", now=False),
                      _t("rec_e9_lod", "E", now=False), _t("rec_e21_lod", "E", now=False), _t("rec_e9_lod", "F", now=False, days=11), _t("pdh")])
    S = trade_sets(T)
    assert {k: d.sym.tolist() for k, d in S.items()} == {"u21": ["A"], "uar": ["B"], "pdh": ["A"], "off21": ["D"], "rec": ["E"]}
    assert S["rec"].setup.tolist() == ["rec_e21_lod"]


def test_line_reads_the_rule_against_the_same_day():
    d = pd.DataFrame({"r_eng_no2c": [12.0, -1, 2, -1], "r_s50a": [1.0, 1, 1, 1], "j": [1, 1, 2, 2], "year": [2021, 2021, 2023, 2023]})
    got = [c.strip() for c in line(d, np.array([True, False, True, False])).split("|")]
    assert got[:7] == ["2", "+7.00", "+1.00", "100%", "50.0%", "+6.00", "+12.00 / +2.00"] and got[7].startswith("+8.00")


def test_app_list_keeps_names_far_over_their_average():
    from scripts.analyze_rank_volume import app_list
    ix = pd.bdate_range("2024-01-01", periods=300)
    c = pd.DataFrame({f"S{i}": 100 * (1 + .001 * i) ** np.arange(300) for i in range(1, 7)}, index=ix)
    c.loc[ix[-3]:, "S6"] *= 2                              # way over its 50-day
    F = {"close": c, "high": c * 1.01, "low": c * .99, "volume": pd.DataFrame(5e6, index=ix, columns=c.columns)}
    on = app_list(F, 3).iloc[-1]
    assert on.sum() == 3 and on["S6"]
