"""ENGINE-20SMA-TAIL (2026-12-17): the PWA's Top RS exit-rule preset on "I took it" tickets.

Node-only (no browser): TOP_RS_ENGINE_PRESET / posHasTopRsPreset are pure; the payload and ticket
wiring is pinned by source checks (the browser flow needs a signed-in worker session).
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SRC = (ROOT / "docs" / "index.html").read_text()

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const a = src.indexOf('    const TOP_RS_ENGINE_PRESET');
const b = src.indexOf('    window.ws5SetTopRsRule');
const run = new Function(src.slice(a, b) + '; return [TOP_RS_ENGINE_PRESET, posHasTopRsPreset, posExitRuleKind, TOP_RS_SWITCH_PRESET];')();
const [preset, has, kind, sw] = run;
const cases = JSON.parse(process.argv[2]);
console.log(JSON.stringify({ preset, sw, out: cases.map(has), kinds: cases.map(c => kind(c.meta && c.meta.config)) }));
"""


def test_preset_value_and_posHasTopRsPreset():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    cases = [
        {"meta": {"config": {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}}},
        {"meta": {"config": {"TWO_CLOSE_EXIT": 999}}},
        {"meta": {"config": {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none", "WIDEN_TRAIL_BASIS": False,
                             "BREAKEVEN_R": 999, "TRIM_START_ATR": 999, "SEVERE_BREAKDOWN_ATR": 999,
                             "EXIT_SWITCH_R": 5}}},
        {"meta": {}},
        {"meta": None},
        {},
    ]
    r = subprocess.run(["node", "-e", _HARNESS, str(ROOT / "docs/index.html"), json.dumps(cases)],
                       capture_output=True, text=True, check=True)
    got = json.loads(r.stdout)
    assert got["preset"] == {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}
    assert got["out"] == [True, False, True, False, False, False]
    assert got["kinds"] == ["top_rs", None, "switch", None, None, None]
    assert got["sw"]["EXIT_SWITCH_R"] == 5


def test_payload_tags_top_rs_and_sends_no_rules():
    m = re.search(r"const meta = \{ source: 'picks' \};(.*?)return \{\s*ok: true", SRC, re.S)
    assert m
    body = m.group(1)
    assert "listCat === 'top_rs'" in body
    assert "meta.list_category = 'top_rs'" in body
    assert "meta.config =" not in body   # the standard rules are the Top RS ones since TWO-CLOSE-RULE


def test_ticket_choice_only_for_top_rs():
    assert "Standard: 50SMA close" in SRC
    assert "ruleOpt('top_rs'" not in SRC   # same rules as standard now
    assert "Top RS: 20SMA close until +5R, then 50SMA" in SRC
    assert "p.meta.list_category === 'top_rs'" in SRC
    assert "ws5SetTopRsRule" in SRC and "ws5ToggleTopRs" not in SRC
    assert "POS_EXIT_RULE_LABEL[exitKind]" in SRC
