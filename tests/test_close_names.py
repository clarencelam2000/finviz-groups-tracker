"""CLOSE-NAMES (2026-12-31): the study's pure helpers, and the app's odds against the study's own output."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_close_names as cn  # noqa: E402

SRC = (ROOT / "docs/index.html").read_text()


def test_first_on_counts_only_later_evenings():
    on = np.zeros((6, 2), bool)
    on[3, 0] = True
    t, j = np.array([1, 3, 4, 0]), np.array([0, 0, 0, 1])
    assert cn.first_on(on, t, j, 5).tolist() == [2, np.inf, np.inf, np.inf]      # on tonight itself isn't "turning on"


def test_starts_needs_a_quiet_stretch():
    on = np.zeros((20, 1), bool)
    on[9, 0] = True
    t = np.array([2, 3, 12, 19])
    assert cn.starts(t, np.zeros(4, int), on, gap=5).tolist() == [True, False, False, True]


def test_box_miss_names_the_one_condition():
    assert cn.box_miss(2, False, .6, False, 3) == ("place", 1)
    assert cn.box_miss(1, False, .6, False, 4.5) == ("ext", .5)
    k, d = cn.box_miss(1, True, .15, False, 3)
    assert k == "corr" and round(d, 3) == .05
    assert cn.box_miss(2, False, .1, False, 3) is None and cn.box_miss(1, True, .3, False, 3) is None      # two missed; none missed


def test_turn_leaves_out_evenings_without_the_full_window():
    d = pd.DataFrame({"t": [0, 1, 98], "to": [2, np.inf, 1]})
    r = cn.turn(d, 100)
    assert r["n"] == 3 and r["5"] == .5 and r["1"] == round(1 / 3, 4)


def test_plain_trade_stops_on_a_day_that_touches_both():
    n = 6
    S = {"o": np.full(n, 10.), "h": np.array([10.5, 11, 10.6, 10.6, 10.6, 10.6]), "l": np.array([9.5, 9.0, 9.5, 9.5, 9.5, 9.5]), "c": np.full(n, 10.2)}
    S |= {k: np.full(n, 9.) for k in ("s50", "e9", "e21")} | {"am": np.ones(n), "aw": np.ones(n)}
    k, _, r = cn.plain_trade(S, 0, n - 1)
    assert k == 1 and r < -.9


def test_the_apps_odds_are_the_studys():
    odds = json.loads((ROOT / "knowledge/close_names/results.json").read_text())["odds"]
    table = re.search(r"const SIG_TURNED = \{(.*?)\n    \};", SRC, re.S)[1]
    rows = re.findall(r"(\w+): \{ k: '([^']+)',( days: 10,)? at: (\[\[.*?\]\]) \}", table)
    assert len(rows) == 11
    for name, kind, ten, at in rows:
        for top, shown in json.loads(at):
            bins = odds[kind]
            got = next(v for b, v in bins.items() if float(b.rsplit("-", 1)[-1]) == top)
            assert abs(got["10" if ten else "5"] * 100 - shown) <= .51, (name, top, shown, got)


def test_every_close_reading_with_odds_names_a_known_kind():
    known = set(re.findall(r"(\w+): \{ k: '", re.search(r"const SIG_TURNED = \{(.*?)\n    \};", SRC, re.S)[1]))
    used = set(re.findall(r"\['(boxPlace|boxCorr|boxExt|early|health|drop|ma200|s50|week0|week1|ema)', ", SRC))
    assert used == known


def test_still_on_compares_inside_the_same_edge():
    own = pd.DataFrame({"group": ["a"] * 20 + ["b"] * 20 + ["c"] * 11, "before": (["again"] * 10 + ["close"] * 10) * 2 + ["again"] * 10 + ["close"],
                        "r": [2.] * 10 + [1.] * 10 + [0.] * 10 + [3.] * 10 + [5.] * 11})
    assert cn.still_on(own) == {"ahead": [1, 2], "gap": -1.0}       # c has one fresh trade: left out
