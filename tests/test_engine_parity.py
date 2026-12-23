"""REPO-GUARDS-2: the R-study's Python port of the trade engine must match advance.js.

`scripts/analyze_r_expectancy.py` `_manage_engine` (the "engine" exit rule) is a hand port of
`worker-positions/src/advance.js` `advance()`. Its agreement with the real engine was checked by
hand once (2026-12-06); a silent split would skew every R-multiple study that uses the "engine"
exit. Both engines are now checked against one shared fixture, `tests/fixtures/engine_parity.json`,
generated from advance.js by `worker-positions/test/parity/gen_engine_parity.mjs`. This file
checks the Python side; `worker-positions/test/engine_parity.test.js` checks the JS side.

If this fails after a deliberate advance.js change, port the change into `_manage_engine` (and
the ENGINE_* constants) until it passes. Do not edit the fixture by hand.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import analyze_r_expectancy as are  # noqa: E402

FIXTURE = json.loads((ROOT / "tests/fixtures/engine_parity.json").read_text())
ADVANCE_JS = (ROOT / "worker-positions/src/advance.js").read_text()

# Fixture bar field -> column name analyze_r_expectancy reads.
COLUMN_FOR = {"open": "open", "high": "high", "low": "low", "close": "close",
              "sma20": "sma20", "sma50": "sma50", "atr": "atr14"}


def _days(case):
    cols = [COLUMN_FOR[f] for f in FIXTURE["bar_fields"]]
    return pd.DataFrame(case["bars"], columns=cols, dtype=float)  # null -> NaN


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=lambda c: c["id"])
def test_python_engine_matches_advance_js(case):
    entry = {"fill": case["fill"], "stop": case["stop"], "ambiguous": False, "bar": None, "void": None,
             "engine_cfg": case.get("config")}
    got = are.manage(entry, _days(case), None, "engine")
    want = case["expected"]
    assert (got["reason"], got["hold"] - 1) == (want["reason"], want["exit_index"])
    assert got["r"] == pytest.approx(want["r"], abs=1e-7)


def _js_config(name):
    m = re.search(rf"^\s*{name}:\s*([^,]+),", ADVANCE_JS, re.M)
    assert m, f"{name} not found in ENGINE_CONFIG"
    return m.group(1).strip().strip('"')


def test_engine_constants_mirror_engine_config():
    """The fixture only exercises the defaults; this catches a default changed on one side only."""
    assert float(_js_config("BREAKEVEN_R")) == are.ENGINE_BREAKEVEN_R
    assert float(_js_config("TRIM_START_ATR")) == are.ENGINE_TRIM_START_ATR
    assert float(_js_config("TRIM_PCT")) == are.ENGINE_TRIM_PCT
    assert float(_js_config("TWO_CLOSE_EXIT")) == are.ENGINE_TWO_CLOSE_EXIT
    assert float(_js_config("SEVERE_BREAKDOWN_ATR")) == are.ENGINE_SEVERE_BREAKDOWN_ATR
    # Behaviors the port hardcodes rather than reading a constant for.
    assert _js_config("PRE_WIDEN_TRAIL") == are.ENGINE_PRE_WIDEN_TRAIL
    assert _js_config("EXIT_SWITCH_R") == "null" and are.ENGINE_EXIT_SWITCH_R is None
    assert _js_config("BREAKEVEN_TRIGGER") == "high"
    assert _js_config("HARD_EXIT_BASIS") == "50ma"
    assert _js_config("WIDEN_TRAIL_BASIS") == str(are.ENGINE_WIDEN_TRAIL_BASIS).lower()


def test_fixture_covers_every_exit_path():
    reasons = {c["expected"]["reason"] for c in FIXTURE["cases"]}
    assert {"stop_hit", "gap_down_below_stop", "close_below_50ma", "severe_breakdown",
            "two_close_below_20ma", "open"} <= reasons
    assert any(c["expected"]["trims"] > 0 for c in FIXTURE["cases"])


def test_fixture_has_knob_cases_and_top_rs_preset_matches():
    knob = [c for c in FIXTURE["cases"] if c.get("config")]
    assert any(c["config"].get("PRE_WIDEN_TRAIL") == "none" for c in knob)
    assert any(c["config"] == are.ENGINE_RULES_V1 for c in knob), "the pre-2026-12-23 rules lost their cases"
    assert any(c["config"].get("TWO_CLOSE_EXIT") == 999 for c in knob)
    both = [c for c in knob if c["config"] == are.TOP_RS_ENGINE_PRESET]
    assert both, "no fixture case runs the full Top RS preset"
    html = (ROOT / "docs/index.html").read_text()
    assert 'TOP_RS_ENGINE_PRESET = { TWO_CLOSE_EXIT: 999, PRE_WIDEN_TRAIL: "none" }' in html


def test_fixture_has_exit_switch_cases_and_preset_matches():
    sw = [c for c in FIXTURE["cases"] if c.get("config", {}).get("EXIT_SWITCH_R") is not None]
    assert any(c["config"] == are.TOP_RS_SWITCH_PRESET for c in sw), "no case runs the full switch preset"
    reasons = {c["expected"]["reason"] for c in sw}
    assert {"close_below_20ma", "close_below_50ma"} <= reasons
    html = (ROOT / "docs/index.html").read_text()
    assert "TOP_RS_SWITCH_PRESET = { TWO_CLOSE_EXIT: 999" in html
