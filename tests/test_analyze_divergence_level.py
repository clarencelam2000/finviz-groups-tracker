"""Matching used by scripts/analyze_divergence_level.py."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_divergence_level as lv  # noqa: E402


def test_matching_on_a_confounder_removes_a_false_gap():
    g = np.random.default_rng(0)
    n = 20000
    level = g.random(n)
    X = pd.DataFrame({"px_move": g.random(n), "rs": 95, "atrp": g.random(n), "year": 2020, "level": level,
                      "div": g.random(n) < level, "y": level})
    raw, _ = lv.matched(X, "y")
    fixed, m = lv.matched(X, "y", ("level",))
    assert raw > 0.25 and abs(fixed) < 0.05 and m > 5000
