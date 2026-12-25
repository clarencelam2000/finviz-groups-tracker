"""The checklist's tested line on companies as they were (CHECKS-DATED, 2026-12-25): app constants = the study's file, the method lands on the old figures with today's names."""
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dated_universe"))
import checklist as ck  # noqa: E402

J = json.loads((ROOT / "knowledge" / "dated_universe" / "checklist.json").read_text())
HTML = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")


def test_app_shows_the_dated_run():
    for name, key in (("TOP_RS_CHECKS_HISTORY", "app"), ("TOP_RS_CHECKS_ACCOUNT", "app_account")):
        assert json.loads(re.search(rf"const {name} = (\{{.*?\}});\n", HTML)[1]) == J["dated_pub"][key]
    assert ck.to_app(J, HTML) == HTML and re.search(r"const TOP_RS_CHECKS_EARLY = \{\"hi\":", HTML)


def test_the_earlier_window_stops_before_the_years_the_cuts_were_picked_on():
    assert max(y for y, *_ in J["dated_early"]["by_year"]) == 2017 and min(y for y, *_ in J["dated_pub"]["by_year"]) == 2018


def test_a_company_that_stopped_trading_stays_at_its_last_close():
    nan = float("nan")
    F = {k: pd.DataFrame({"A": [nan, v, nan], "B": [1., 2., 3.]}) for k, v in dict(open=9., high=12., low=8., close=10., volume=100.).items()}
    G = ck.held_flat(F)
    assert G["low"].A.tolist()[1:] == [8, 10] and G["open"].A.tolist()[2] == 10 and G["volume"].A.tolist()[2] == 0 and pd.isna(G["close"].A[0]) and G["close"].B.tolist() == [1, 2, 3]


def test_docs_and_lab_quote_the_file():
    r = lambda v: f"{'−' if v < 0 else '+'}{abs(v):.2f}R"  # noqa: E731
    hi, lo = J["dated_pub"]["app"]["hi"]["r"], J["dated_pub"]["app"]["lo"]["r"]
    for p in ("knowledge/dated-universe-rerun-2026-12.md", "data/research/lab.json"):
        assert f"5 or 6 of 6 checks made {r(hi)} a trade against {r(lo)}" in (ROOT / p).read_text()


def test_same_method_on_todays_names_lands_near_the_old_figures():
    """The control: +1.44R vs −0.06R and 20.8 / 16.9% a year were published on today's radar names."""
    c = J["today_pub"]
    assert abs(c["app"]["hi"]["r"] - 1.44) < .35 and abs(c["app"]["lo"]["r"] + .06) < .1
    assert abs(c["app_account"]["cagr"][0] - 20.8) < 5 and abs(c["app_account"]["cagr"][1] - 16.9) < 5


def test_ladder_reads_the_trades():
    T = pd.DataFrame({"pts": [6, 5, 5, 5, 4, 1, 3], "r": [10, -1, -1, 2, -1, -1, 5], "year": [2020, 2020, 2021, 2023, 2020, 2021, 2023]})
    a = ck.ladder(T)["app"]
    assert (a["hi"]["n"], a["hi"]["r"], a["hi"]["win"], a["hi"]["avgLoss"]) == (4, 2.5, 50, 1.0)
    assert a["hi"]["no2020"] == .5 and a["lo"]["no2020"] == 2 and a["hi"]["r22"] == 2
    assert (a["yearsBetter"], a["years"], a["losingYears"]) == (1, 3, "2021")


def test_the_line_says_the_account_and_qqq():
    h = HTML[HTML.index("function topRsChecksTestedText"):]
    h = h[:h.index("\n    }\n")]
    assert "companies as they were" in h and "Without 2020" in h and "Holding QQQ made" in h and "in 2008–17" in h and "delisted before 2025 are missing" in h
    assert "1.44" not in h and "20.8" not in h
