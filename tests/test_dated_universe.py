"""DATED-UNIVERSE-RERUN (2026-12-25): the app shows the rerun's figures, and the pure pieces of the rerun do what they say."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "dated_universe"))
import aliases  # noqa: E402
import collect  # noqa: E402
import patch  # noqa: E402
import rested_numbers as rn  # noqa: E402
import to_app  # noqa: E402

HTML = (ROOT / "docs" / "index.html").read_text()
SAVED = json.loads((ROOT / "knowledge" / "dated_universe" / "top_rs.json").read_text())


def test_app_constants_are_the_rerun():
    want = to_app.shown()
    assert set(want) == {*collect.NAMES, "EARLY_YEARS"}
    assert collect.constants(HTML, list(want)) == want


def test_control_lands_on_the_published_figures():
    """Same scripts, same price file, today's names: every headline figure within 0.15R of what the app used to show."""
    p, c = SAVED["published"], SAVED["today"]
    got = lambda d: [d["QQQ_PB_TESTED"]["pdh"]["r"], d["QQQ_PB_TESTED"]["uar"]["r"], d["QQQ_OB_TESTED"]["pdh"]["r"], d["LINKED_TESTED"]["pdh"]["r"], d["LINKED_TESTED"]["uar"]["r"],  # noqa: E731
                     d["STACK_GRID"]["undercuts"]["lead10"]["with"][0], d["STACK_GRID"]["breaks"]["lead10"]["with"][0], d["IND_FIRST_HISTORY"]["r"],
                     d["OWN_MOVES_HISTORY"]["brk"], d["OWN_MOVES_HISTORY"]["und"], d["RECLAIM_HISTORY"]["r"], d["STACK_ALL"]["breaks"], d["STACK_ALL"]["undercuts"]]
    assert max(abs(a - b) for a, b in zip(got(p), got(c))) <= .15


def test_no_card_says_the_figures_are_on_todays_names():
    for s in ("Read every tested R here as too high", "Backtest on today's member lists", "Today's stocks are used for past years", "Stocks that later sank are missing"):
        assert s not in HTML


def test_one_company_one_column():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, .02, 200), rng.normal(0, .02, 200)
    R = np.column_stack([a, b, a, np.where(np.arange(200) < 100, np.nan, b), a + rng.normal(0, .001, 200)])     # 2 = 0 again, 3 = 1's second half, 4 = a share class
    pairs = [p for p in aliases.candidates(R) if aliases.same(R[:, p[0]], R[:, p[1]])]
    assert sorted(aliases.groups(pairs)) == [[0, 2], [1, 3]]


def test_a_renamed_company_keeps_its_whole_history():
    X = {"C": np.array([[1., np.nan], [2., 2.], [np.nan, 3.]]), "V": np.array([[5., np.nan], [6., 6.], [np.nan, 7.]])}
    patch.one_column_each(X, ["OLD", "NEW"], {"OLD": "NEW"})
    assert X["C"][:, 1].tolist() == [1, 2, 3] and X["V"][:, 1].tolist() == [5, 6, 7] and np.isnan(X["C"][:, 0]).all()


def test_industry_by_majority_of_yahoo_peers():
    got = patch.yahoo_to_finviz({"A": "chips", "B": "chips", "C": "chips", "D": "chips", "Z": "odd"}, {"A": "Semis", "B": "Semis", "C": "Equipment"})
    assert got == {"A": "Semis", "B": "Semis", "C": "Equipment", "D": "Semis"}


def test_buy_stop_over_the_trigger_high():
    # bought at 100, stop 95, sold at 120 after costs of 0: 4R. Over a 102 high the same exit is 18 / 7; a next day that never trades over 102 has no fill.
    r = rn.stop_over_high(np.array([100., 100.]), np.array([95., 95.]), np.array([0., 0.]), np.array([4., 4.]), np.array([102., 102.]), np.array([101., 101.]), np.array([103., 101.5]))
    assert round(r[0], 4) == round(18 / 7, 4) and np.isnan(r[1])


def test_rested_history_shape():
    n = 40
    L = pd.DataFrame({"r": [-1.] * 36 + [2., 12., 2., 12.], "hold": 10, "quiet": [True] * 40, "up": [True] * 40, "year": [2019] * 20 + [2020] * 20, "sym": [f"S{i}" for i in range(n)]})
    h = rn.history(L.assign(r=.1), L)["quiet"]
    assert (h["n"], h["win"], h["won"], h["bigN"], h["longestLosingRun"], h["losingYears"]) == (40, 10, "1 in 10", 1, 36, "2019") and h["otherYearsN"] == 20


def test_side_by_side_is_built_from_the_saved_reruns_and_the_lab_shows_it():
    import side_by_side as sb
    assert [sb.verdict(*x) for x in (((1.0, .5), (.6, .3)), ((1.0, 0.), (.4, 0.)), ((1.0, .5), (.3, .4)), ((-.5, .1), (-.6, 0.)), ((.1, 0.), (.04, 0.)))] == ["keeps", "smaller", "gone", "keeps", "gone"]
    assert sb.same_way((1.0, .5), (.2, .1)) == "yes" and sb.same_way((1.0, .5), (.12, .1)) == "no"
    rows = json.loads((ROOT / "knowledge" / "dated_universe" / "side_by_side.json").read_text())
    lab = json.loads((ROOT / "data" / "research" / "lab.json").read_text())
    table = next(s for s in lab["sections"] if s["id"] == "dated-rerun")["table"]["rows"]
    f = lambda x: f"{'−' if x[0] < 0 else '+'}{abs(x[0]):.2f} / {'−' if x[1] < 0 else '+'}{abs(x[1]):.2f}"  # noqa: E731
    assert [t[:4] for t in table] == [[r["edge"], f(r["old"]), f(r["new"]), r["verdict"].capitalize()] for r in rows]
    doc = (ROOT / "knowledge" / "dated-universe-rerun-2026-12.md").read_text()
    n = [sum(r["verdict"] == v for r in rows) for v in ("keeps", "smaller", "gone")]
    assert f"Of {len(rows)} tested edges in the app, {n[0]} keep their gap over what they're compared with, {n[1]} keep a smaller one and {n[2]} lose it" in doc


def test_bought_at_the_close():
    from at_the_close import bought_at_close
    # prior low 100, stop 98, exit at 108 (4R before costs, 0 ATR of slippage): bought at a 101 close it is 7 / 3; a close under 100 buys nothing.
    r = bought_at_close(np.array([4., 4.]), np.array([100., 100.]), np.array([98., 98.]), np.array([0., 0.]), np.array([101., 99.]))
    assert round(float(r[0]), 4) == round(7 / 3, 4) and np.isnan(r[1])


def test_size_bands():
    from size_split import bands
    d = pd.DataFrame({"mc": [.5, .5, 1.5, 1.5, 1.5, 1.5], "r_s50": [1., 3., 9., 8., 7., -1.]})
    assert bands(d) == {"(0.3, 1.0]": [2.0, 2, None], "(1.0, 2.0]": [5.75, 4, -1.0]}
