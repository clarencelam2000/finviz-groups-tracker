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


def test_doc_figures_are_the_saved_table():
    t = pd.read_csv(ROOT / "knowledge/delisted/coverage.csv").set_index(["floor", "year"])["missing_from_file%"].round()
    assert [[t[f, y] for y in (2018, 2021, 2023)] for f in (1, 5, 10)] == [[30, 21, 14], [19, 12, 8], [16, 9, 6]]
