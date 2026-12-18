"""THEME-HOME study script: basket rules and the correlation read (pure, no data files)."""
import numpy as np
import pandas as pd

from scripts import analyze_theme_baskets as atb


def test_rule_sets_has_every_rule_and_raw_is_a_copy():
    themes = {"A": ["X", "Y"], "B": ["X", "Z"]}
    out = atb.rule_sets(themes, {})
    assert set(out) == set(atb.RULES)
    assert out["raw"] == themes and out["raw"]["A"] is not themes["A"]
    # a stock in only 2 themes is kept everywhere by the drop rule and the hybrid
    assert out["dedup"]["A"] == ["X", "Y"] and out["hybrid"]["B"] == ["X", "Z"]


def test_pair_corr_counts_high_pairs_and_skips_small_baskets():
    rng = np.random.default_rng(0)
    base = rng.normal(size=300)
    df = pd.DataFrame({f"S{i}": base + rng.normal(scale=0.01, size=300) for i in range(10)})
    df["U"] = rng.normal(size=300)
    same = {"A": [f"S{i}" for i in range(5)], "B": [f"S{i}" for i in range(5, 10)]}
    avg, mx, high, used = atb.pair_corr(df, same)
    assert used == 2 and high == 1 and avg > 0.99
    assert atb.pair_corr(df, {"A": same["A"], "tiny": ["U"]}) is None   # tiny dropped -> < 2 baskets
