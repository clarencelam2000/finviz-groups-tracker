"""DELISTED-CHECK: when a Form 25 means the company left, and why."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def left(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setenv("OUT", str(tmp_path_factory.mktemp("out")))
    spec = importlib.util.spec_from_file_location("delisted_coverage", ROOT / "scripts/delisted/coverage.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    mp.undo()
    return m.left


def _co(**kw):
    return dict(dict(last_per="2022-08-01", f15=[], bk=[], mg=[], mf=[], n301=[], f25=["2022-10-28"]), **kw)


def test_reasons(left):
    assert left(_co(mg=["2022-10-28"]))[1] == "bought"
    assert left(_co(bk=["2022-09-01"], mg=["2022-10-28"]))[1] == "bankrupt"
    assert left(_co())[1] == "other"
    assert left(_co())[0] == pd.Timestamp("2022-10-28")


def test_a_company_that_kept_reporting_has_not_left(left):
    assert left(_co(last_per="2026-11-05")) is None        # a bond or preferred share came off
    assert left(_co(last_per="2024-05-01")) is None


def test_an_old_form_15_does_not_end_a_trading_company(left):
    d = _co(last_per="2026-11-05", f15=["2014-05-01"], f25=["2026-10-30"])
    assert left(d) is None                                  # GameStop
    assert left(dict(d, f15=["2026-11-10"])) is not None


def test_same_symbol_trading_on_is_a_new_company_number(left):
    bars = [(pd.Timestamp("2010-01-04"), pd.Timestamp("2026-12-18"))]
    assert left(_co(mg=["2022-10-28"]), bars) is None       # Exxon Mobil Holdings


def test_an_old_bankruptcy_is_not_the_reason(left):
    assert left(_co(bk=["2020-04-01"], mg=["2022-10-28"]))[1] == "bought"  # Whiting


def test_doc_figures_are_the_saved_table():
    t = pd.read_csv(ROOT / "knowledge/delisted/coverage.csv").set_index(["floor", "year"])["no_bars%"].round()
    assert [[t[f, y] for y in (2018, 2021, 2023)] for f in (1, 5, 10)] == [[21, 11, 4], [12, 6, 2], [11, 4, 2]]
    doc = (ROOT / "knowledge/investigations/delisted-coverage-2026-12-28.md").read_text()
    for f in (1, 5, 10):
        assert " | ".join(f"{t[f, y]:.0f}%" for y in (2018, 2021, 2023)) in doc
