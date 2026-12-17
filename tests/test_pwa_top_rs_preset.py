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
const b = src.indexOf('    window.ws5ToggleTopRs');
const run = new Function(src.slice(a, b) + '; return [TOP_RS_ENGINE_PRESET, posHasTopRsPreset];')();
const [preset, has] = run;
const cases = JSON.parse(process.argv[2]);
console.log(JSON.stringify({ preset, out: cases.map(has) }));
"""


def test_preset_value_and_posHasTopRsPreset():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    cases = [
        {"meta": {"config": {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}}},
        {"meta": {"config": {"TWO_CLOSE_EXIT": 999}}},
        {"meta": {}},
        {"meta": None},
        {},
    ]
    r = subprocess.run(["node", "-e", _HARNESS, str(ROOT / "docs/index.html"), json.dumps(cases)],
                       capture_output=True, text=True, check=True)
    got = json.loads(r.stdout)
    assert got["preset"] == {"TWO_CLOSE_EXIT": 999, "PRE_WIDEN_TRAIL": "none"}
    assert got["out"] == [True, False, False, False, False]


def test_payload_adds_preset_only_for_top_rs():
    m = re.search(r"const meta = \{ source: 'picks' \};(.*?)return \{\s*ok: true", SRC, re.S)
    assert m
    body = m.group(1)
    assert "listCat === 'top_rs'" in body
    assert "meta.list_category = 'top_rs'" in body
    assert "meta.config = { ...TOP_RS_ENGINE_PRESET }" in body


def test_ticket_checkbox_only_for_top_rs_and_default_checked():
    assert "Top RS exit rules: no 20SMA trail or two-close exit" in SRC
    assert "p.meta.list_category === 'top_rs'" in SRC
    assert "${p.meta.config ? 'checked' : ''}" in SRC
    assert "Top RS (no 20SMA trail / two-close exit)" in SRC
