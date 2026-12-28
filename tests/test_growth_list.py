"""GROWTH-LIST (2026-12-25): the nightly SEC reader and the sales growers list with its live record. No network."""
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import edge_board as eb  # noqa: E402
import growth_list as gl  # noqa: E402
import sec_growth as sg  # noqa: E402
import validate_data as vd  # noqa: E402

TODAY = "2026-12-24"
GOOD = ["2026-09-30", "2026-11-05", 40.0, 31.0, 2.0, 0, None]


# ── the filings ────────────────────────────────────────────────────────────
def _fact(start, end, val, filed, form="10-Q"):
    return {"start": start, "end": end, "val": val, "filed": filed, "form": form, "accn": f"{filed}-{form}"}


def _company(sales, shares=(), basic=()):
    return {"facts": {"us-gaap": {"Revenues": {"units": {"USD": sales}}, "WeightedAverageNumberOfDilutedSharesOutstanding": {"units": {"shares": list(shares)}},
                                 "WeightedAverageNumberOfSharesOutstandingBasic": {"units": {"shares": list(basic)}}}}}


def test_growth_is_read_against_the_year_ago_quarter_of_the_same_filing():
    s = [_fact("2026-07-01", "2026-09-30", 150e6, "2026-11-05"), _fact("2025-07-01", "2025-09-30", 100e6, "2026-11-05"), _fact("2025-07-01", "2025-09-30", 90e6, "2025-11-05"),
         _fact("2026-04-01", "2026-06-30", 130e6, "2026-08-05"), _fact("2025-04-01", "2025-06-30", 100e6, "2026-08-05")]
    n = [_fact("2026-07-01", "2026-09-30", 10.5e6, "2026-11-05"), _fact("2025-07-01", "2025-09-30", 10e6, "2026-11-05")]
    end, filed, g0, g1, sh, first, bs = sg.read_company(_company(s, n), False)
    assert (end, filed) == ("2026-09-30", "2026-11-05")
    assert (g0, g1, sh, first, bs) == (pytest.approx(50), pytest.approx(30), pytest.approx(5), 0, None)
    b = [_fact("2026-07-01", "2026-09-30", 10.2e6, "2026-11-05"), _fact("2025-07-01", "2025-09-30", 10e6, "2026-11-05")]
    assert sg.read_company(_company(s, n, b), False)[6] == pytest.approx(2), "the basic count, beside the diluted one"
    assert [x["bs"] for x in sg.history(_company(s, n, b))] == [None, None, pytest.approx(2)], "one row per filing, each with what it said"


def test_out_of_time_stops_asking(monkeypatch):
    monkeypatch.setattr(sg.requests, "get", lambda *a, **k: pytest.fail("asked after the deadline"))
    with pytest.raises(RuntimeError, match="out of time"):
        sg.get_json("https://x/y.json", stop_at=0)


def test_this_quarter_is_on_the_list_of_lists():
    assert sg.quarter_ends(date(2026, 12, 25)) == ["CY2026Q4I", "CY2026Q3I", "CY2026Q2I", "CY2026Q1I"]

def test_only_companies_with_a_newer_quarter_are_read_again():
    lists = [[{"cik": 1, "end": "2026-09-30"}, {"cik": 2, "end": "2026-09-30"}, {"cik": 9, "end": "2026-09-30"}], [{"cik": 3, "end": "2026-06-30"}]]
    have = {"AAA": GOOD, "BBB": ["2026-06-30", "2026-08-01", 1, 1, 1, 0], "CCC": ["2026-06-30", "2026-08-01", 1, 1, 1, 0]}
    assert sorted(sg.who_changed(lists, {"AAA": 1, "BBB": 2, "CCC": 3}, have)) == ["BBB"]


def test_the_contact_email_is_never_in_the_code():
    for f in ("sec_growth.py", "growth_list.py"):
        assert "@" not in (ROOT / "scripts" / f).read_text().replace("@staticmethod", "").replace("@property", ""), f


# ── the rule ───────────────────────────────────────────────────────────────
@pytest.mark.parametrize("change, ok", [({}, True), ({2: 25.0, 3: 25.0}, True), ({2: 24.9}, False), ({3: 24.9}, False), ({4: 10.0}, False), ({4: 9.9}, True), ({4: None}, False),
                                        ({2: None}, False), ({1: "2026-05-01"}, False), ({1: "2026-12-28"}, True)])
def test_fast_growth_without_new_shares(change, ok):
    f = [change.get(i, v) for i, v in enumerate(GOOD)]
    assert gl.is_grower(f, TODAY) is ok


def test_new_shares_flag_is_the_other_side_of_the_same_growth():
    days = pd.bdate_range(end=TODAY, periods=60)
    f = {"DIL": [*GOOD[:4], 10.0, 0, None], "FEW": GOOD, "SLOW": [GOOD[0], GOOD[1], 20.0, 40.0, 30.0, 0, 30.0], "NOSH": [*GOOD[:4], None, 0, None], "OLD": ["2026-03-31", "2026-05-01", 40.0, 31.0, 30.0, 0, 30.0], "OUT": [*GOOD[:4], 50.0, 0, 50.0],
         "TURN": [*GOOD[:4], 24.0, 1, 6.6]}
    C = pd.DataFrame(50.0, index=days, columns=[t for t in f if t != "OUT"])
    RS = pd.DataFrame(95.0, index=days, columns=C.columns)
    got = gl.issuers(C, C * 0 + 1e6, RS, f, TODAY)
    assert got == {"DIL": {"g0": 40.0, "g1": 31.0, "sh": 10.0, "end": "2026-09-30", "filed": "2026-11-05", "rs": 95, "liq": 1}}
    assert gl.issuers(C, C * 0 + 1e3, RS * np.nan, f, TODAY)["DIL"] | {"g0": 0} == got["DIL"] | {"g0": 0, "rs": None, "liq": 0}
    assert not gl.is_grower(f["DIL"], TODAY) and gl.is_grower(f["TURN"], TODAY), "options coming back into the diluted count are not new shares"


def _frames(monkeypatch, points):
    days = pd.bdate_range(end=TODAY, periods=300)
    names = list(points)
    C = pd.DataFrame(50.0, index=days, columns=names)
    monkeypatch.setattr(gl.le, "em_eligible", lambda c, v, r: r[-1] < 90)
    it = iter([points[t] for t in names if points[t] is not None])
    monkeypatch.setattr(gl.le, "em_signal", lambda *a: {"points": next(it)})
    return C


def test_leaders_first_then_the_quiet_ones(monkeypatch):
    pts = {"SLO": 1, "STR": 3, "TOP": 2, "EAR": 4, "LED": None, "NOT": None}
    C = _frames(monkeypatch, pts)
    RS = pd.DataFrame(60.0, index=C.index, columns=C.columns)
    RS["LED"] = 95.0
    facts = {t: GOOD for t in pts if t != "NOT"} | {"NOT": [*GOOD[:2], 5.0, 40.0, 0.0, 0, None], "GONE": GOOD}
    ind = {"SLO": "Weak", "STR": "Strong", "TOP": "Hot"}
    items, n = gl.tonight(C, C * 1e6, C + 1, RS, np.ones(300), ind, {"Strong": [1.0, 0.8, 0], "Weak": [0.1, 0.3, 0], "Hot": [2.0, 0.95, 0]}, facts, {}, TODAY)
    assert [(r["t"], r["k"], r["rk"]) for r in items] == [("SLO", "quiet", 0.3), ("STR", "quiet", 0.8), ("TOP", "quiet", 0.95), ("LED", "else", None)]
    assert items[0]["h"] == 51.0 and n == {"growers": 5, "early": 1}


def test_leaders_need_the_volume_and_a_company_counts_once(monkeypatch):
    C = _frames(monkeypatch, {"AA": None, "AB": None, "THIN": None})
    RS = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    for rank, kind in ((0.69, "else"), (0.7, "lead"), (0.89, "lead"), (0.9, "else")):
        assert gl.tonight(C, C * 1e6, C, RS, np.ones(300), {"AA": "I"}, {"I": [1, rank, 0]}, {"AA": GOOD}, {}, TODAY)[0][0]["k"] == kind, rank
    V = pd.DataFrame({"AA": 1e6, "AB": 2e6, "THIN": 1e5}, index=C.index)
    items, n = gl.tonight(C, V, C, RS, np.ones(300), {}, {}, {t: GOOD for t in C}, {"AA": 7, "AB": 7, "THIN": 8}, TODAY)
    assert [r["t"] for r in items] == ["AB"] and n["growers"] == 2


# ── the live record ────────────────────────────────────────────────────────
CAL = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(end=TODAY, periods=300)]


def _item(t, k="lead"):
    return {"t": t, "k": k, "c": 50.0, "h": 50.5, "rs": 60, "p": 2, "ind": "Strong", "rk": 0.8, "g0": 40.0, "g1": 31.0, "sh": 2.0, "end": "2026-09-30", "filed": "2026-11-05", "first": 0}


def test_a_name_is_logged_once_a_year():
    logged = [{"ticker": "OLD", "date": CAL[-253]}, {"ticker": "EDG", "date": CAL[-252]}, {"ticker": "NEW", "date": CAL[-100]}]
    got = gl.new_names([_item("OLD"), _item("EDG"), _item("NEW"), _item("FRE")], logged, CAL, "s")
    assert [r["ticker"] for r in got] == ["OLD", "FRE"] and set(got[0]) == set(gl.NAME_COLS)


def test_each_name_is_set_against_the_middle_stock_and_settled_after_a_year():
    days = pd.bdate_range(end=TODAY, periods=300)
    C = pd.DataFrame({t: np.linspace(100, e, 300) for t, e in (("UP", 260), ("MID", 120), ("LOW", 90))}, index=days)
    ok = pd.DataFrame(True, index=days, columns=C.columns)
    logged = [{"date": CAL[0], "ticker": "UP"}, {"date": CAL[-2], "ticker": "LOW"}, {"date": CAL[-1], "ticker": "MID"}, {"date": CAL[0], "ticker": "GONE"}]
    live, year = gl.follow(logged, {}, C, C, np.linspace(100, 110, 300), ok)
    assert (live["n"], live["gone"], live["doubled"]) == (2, 1, 1), "tonight's name has no change yet; a name without bars is counted, not hidden"
    assert [(r["ticker"], r["date"]) for r in year] == [("UP", CAL[0])] and year[0]["ret"] == pytest.approx(C.UP.iloc[252] / 100 - 1, abs=1e-4)
    assert year[0]["middle"] == pytest.approx(C.MID.iloc[252] / 100 - 1, abs=1e-4)
    done = {(CAL[0], "UP"): {**year[0], "ret": "0.5"}}
    live, again = gl.follow(logged, done, C, C, np.ones(300), ok)
    assert again == [] and live["n"] == 2 and live["avg"] == pytest.approx((50 + (C.LOW.iloc[-1] / C.LOW.iloc[-2] - 1) * 100) / 2, abs=0.1), "a filed year result stands"
    assert gl.follow([], {}, C, C, np.ones(300), ok)[0] == {"n": 0, "gone": 0}


def test_a_loser_that_left_the_radar_stays_in_the_record_and_nothing_is_nan():
    days = pd.bdate_range(end=TODAY, periods=30)
    C = pd.DataFrame({"UP": np.linspace(100, 130, 30), "OUT": np.linspace(100, 40, 30)}, index=days)
    radar_only = pd.DataFrame(True, index=days, columns=["UP"])
    cal = [d.strftime("%Y-%m-%d") for d in days]
    logged = [{"date": cal[0], "ticker": t} for t in C]
    live, _ = gl.follow(logged, {}, C, C, np.linspace(100, 101, 30), radar_only)
    assert live["n"] == 2 and live["avg"] == -15.0 and live["mid"] == 30.0, "the middle stock is read on the radar's names only"
    live, _ = gl.follow(logged, {}, C, C, np.full(30, np.nan), radar_only & False)
    assert live["mid"] is None and live["spy"] is None
    json.dumps(live, allow_nan=False)


def test_logged_names_outside_the_radar_are_fetched_too(monkeypatch, tmp_path):
    import theme_radar as tr
    for k in ("NAMES_CSV", "YEAR_CSV", "SIGNALS_CSV", "TRADES_CSV", "LIST_JSON"):
        monkeypatch.setattr(gl, k, tmp_path / getattr(gl, k).name)
    eb.append_csv(gl.NAMES_CSV, gl.NAME_COLS, [{"date": CAL[-5], "ticker": "OUT"}, {"date": CAL[0], "ticker": "DONE"}])
    eb.append_csv(gl.YEAR_CSV, gl.YEAR_COLS, [{"date": CAL[0], "ticker": "DONE", "ret": 0.1}])
    eb.append_csv(gl.SIGNALS_CSV, eb.SIGNAL_COLS, [{"date": CAL[-3], "edge": "gr", "ticker": "SIG"}])
    asked = []
    monkeypatch.setattr(tr, "load_baskets", lambda: {tr.BASKET_TYPE_INDUSTRY: {"Ind": ["AAA"]}})
    monkeypatch.setattr(tr, "fetch_bars", lambda syms, cache_dir=None: asked.extend(syms) or {})
    assert gl.main([]) == 1 and set(asked) == {"AAA", "OUT", "SIG", "SPY"}


def _bars(last_high=50.5):
    d = pd.bdate_range(end=TODAY, periods=300)
    b = pd.DataFrame({"open": 50.0, "high": 50.5, "low": 49.5, "close": 50.0, "volume": 1e6}, index=d)
    b.iloc[-1, 1] = last_high
    return b


def test_the_trade_log_uses_the_edge_boards_engine_and_leaves_its_list_alone():
    before = dict(eb.EDGES)
    bars = {"STR": _bars(), "SLO": _bars(), "SPY": _bars()}
    score, trades, sig, closed = gl.trade_log({"lead": ["STR"], "else": [], "issuer": ["SLO"]}, [], [], bars, TODAY, "s")
    assert [(r["ticker"], r["edge"], r["tag"], r["level"]) for r in sig] == [("SLO", "gi", "issuer", 50.5), ("STR", "gr", "lead", 50.5)]
    assert [score[k]["wait"] for k in ("lead", "else", "issuer")] == [1, 0, 1] and (trades, closed) == ([], [])
    assert eb.EDGES == before
    old = [{"date": CAL[-2], "edge": "gr", "ticker": "STR", "tag": "lead", "close": 50, "level": 50.5, "logged_at": ""}]
    score, trades, sig, _ = gl.trade_log({"lead": ["STR"], "else": [], "issuer": []}, old, [], {**bars, "STR": _bars(last_high=52)}, TODAY, "s")
    assert sig == [] and score["lead"]["open"] == 1 and trades[0]["t"] == "STR", "in over the prior day's high; one live trade at a time"


def test_validator_reads_the_logs(tmp_path):
    eb.append_csv(tmp_path / "growth_names.csv", gl.NAME_COLS, [{"date": TODAY, "ticker": "NA"}])
    eb.append_csv(tmp_path / "growth_year.csv", gl.YEAR_COLS, [{"date": TODAY, "ticker": "NA", "ret": 1}])
    assert vd.check_growth_list(tmp_path) == []
    eb.append_csv(tmp_path / "growth_year.csv", gl.YEAR_COLS, [{"date": TODAY, "ticker": "ZZZ", "ret": 1}])
    assert any("growth_year" in e for e in vd.check_growth_list(tmp_path))
    eb.append_csv(tmp_path / "growth_names.csv", gl.NAME_COLS, [{"date": TODAY, "ticker": "NA"}])
    assert any("growth_names" in e for e in vd.check_growth_list(tmp_path))


# ── the committed files and the nightly job ────────────────────────────────
def test_seed_files_have_the_shape_the_scripts_read():
    f, c = (json.loads((ROOT / "data" / "themes" / n).read_text()) for n in ("growth_facts.json", "sec_companies.json"))
    assert set(f["names"]) <= set(c) and len(c) > 2000
    for t, v in f["names"].items():
        assert len(v) == 7 and date.fromisoformat(v[0]) <= date.fromisoformat(v[1]), t


def test_the_nightly_job_reads_sales_then_makes_the_list_after_the_radar():
    y = (ROOT / ".github" / "workflows" / "theme_breadth.yml").read_text()
    order = ["scripts/theme_radar.py --bars-cache", "scripts/edge_board.py --bars-cache", "scripts/sec_growth.py", "scripts/growth_list.py --bars-cache", "git add data/themes/"]
    assert [y.index(o) for o in order] == sorted(y.index(o) for o in order)
    assert "SEC_CONTACT_EMAIL" not in y and "refresh-companies" not in y.split("run: python scripts/sec_growth.py")[1]
