"""MOM40 (STOCKBEE-MOMRANK) PWA helpers in Node, no browser: pickMom40Rank from the full radar
row or radar_waves.json m40_ranks, the "M40 #k" chip cutoff, mom40Available, the m40r range filter,
leaderEffectiveScreen dropping m40r on an older radar, and the Lab section rendering."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const grabConst = n => { const m = s.match(new RegExp('const ' + n + '\\s*=\\s*[^;]+;')); if (!m) throw new Error(n); return m[0]; };
const ranges = s.slice(s.indexOf('    const SCREEN_RANGES = {'), s.indexOf('    const SCREEN_LISTS = '));
const c = s.indexOf('    const LAB_WRAP_CHARS'), d = s.indexOf('    window.openLab = ');
const [fn, args, ctx] = JSON.parse(process.argv[2]);
function templateRadarData() { return ctx.radar || null; }
const state = { radarData: ctx.radar || null };
const api = eval(['MOM40_MIN_SCHEMA', 'MOM40_CHIP_MAX_RANK', 'RS_LINE_MIN_SCHEMA', 'SCREEN_LEVELS_MIN_SCHEMA'].map(grabConst).join('\n')
  + grabFn('radarName') + 'let _pickMom40 = { ref: null, map: null };' + grabFn('pickMom40Rank') + grabFn('mom40ChipHtml')
  + grabFn('mom40Available') + grabFn('rsLineAvailable') + grabFn('leaderEffectiveScreen')
  + grabFn('screenInRange') + grabFn('screenRangePass') + grabFn('escapeHtml') + ranges + s.slice(c, d)
  + ';({pickMom40Rank, mom40ChipHtml, mom40Available, leaderEffectiveScreen, screenRangePass, labSectionHtml, PICK_RANGE_KEYS, LEADERS_RANGE_KEYS,'
  + ' keys: () => ({pick: PICK_RANGE_KEYS, leaders: LEADERS_RANGE_KEYS})})');
const v = api[fn];
console.log(JSON.stringify(typeof v === 'function' ? v(...args) : v));
"""


def _js(fn, *args, **ctx):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args), ctx])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


FIELDS = ["rs", "dv", "h52", "c", "s50", "m40", "m40r"]
FULL = {"schema": 7, "name_fields": FIELDS,
        "names": {"ATEX": [99, 40, -3, 10, 9, 1.247, 20], "BRK-B": [80, 900, -1, 500, 480, 1.02, 7],
                  "FAR": [70, 20, -40, 5, 6, 0.9, None]}}
WAVES = {"schema": 7, "m40_ranks": {"PANW": 18, "IQMX": 1, "DEEP": 45}}


def test_rank_from_the_full_radar_row():
    assert _js("pickMom40Rank", "ATEX", radar=FULL) == 20
    assert _js("pickMom40Rank", "brk.b", radar=FULL) == 7      # BRK.B → BRK-B, case-insensitive
    assert _js("pickMom40Rank", "FAR", radar=FULL) is None     # outside the pre-filter
    assert _js("pickMom40Rank", "NOPE", radar=FULL) is None


def test_rank_from_the_waves_file_and_old_schema():
    assert _js("pickMom40Rank", "PANW", radar=WAVES) == 18
    assert _js("pickMom40Rank", "ATEX", radar=WAVES) is None
    assert _js("pickMom40Rank", "PANW", radar={**WAVES, "schema": 6}) is None


def test_chip_only_for_the_top_ranks():
    assert "M40 #18" in _js("mom40ChipHtml", "PANW", radar=WAVES)
    assert "M40 #1<" in _js("mom40ChipHtml", "IQMX", radar=WAVES)
    assert _js("mom40ChipHtml", "DEEP", radar=WAVES) == ""     # rank 45 > MOM40_CHIP_MAX_RANK
    assert _js("mom40ChipHtml", "PANW") == ""                   # no radar loaded


def test_m40r_range_filter_and_keys():
    keys = _js("keys")
    assert "m40r" in keys["pick"] and "m40r" in keys["leaders"]
    rr = {"m40r": {"min": None, "max": 20}}
    assert _js("screenRangePass", rr, {"m40r": 20}) is True
    assert _js("screenRangePass", rr, {"m40r": 21}) is False
    assert _js("screenRangePass", rr, {"m40r": None}) is False  # unranked fails an on filter
    assert _js("screenRangePass", {"m40r": {"min": None, "max": None}}, {"m40r": None}) is True


def test_available_and_leaders_screen_drops_m40r_on_an_older_radar():
    assert _js("mom40Available", FULL) is True
    assert _js("mom40Available", WAVES) is False                # waves file has ranks, not the field
    old = {"schema": 6, "name_fields": ["rs", "c", "s50"], "names": {}}
    scr = {"rr": {"m40r": {"min": None, "max": 20}, "r3": {"min": 1, "max": None}}}
    eff = _js("leaderEffectiveScreen", scr, old)
    assert "m40r" not in eff["rr"] and "r3" in eff["rr"]
    assert "m40r" in _js("leaderEffectiveScreen", scr, FULL)["rr"]


def test_lab_section_renders():
    lab = json.loads((ROOT / "data" / "research" / "lab.json").read_text())
    sec = next(x for x in lab["sections"] if x.get("id") == "stockbee")
    html = _js("labSectionHtml", sec, True)
    assert "lab-stockbee" in html and "+1.18R" in html and "AXTI" in html


def test_lab_stockbee_v2_section_renders():
    lab = json.loads((ROOT / "data" / "research" / "lab.json").read_text())
    sec = next(x for x in lab["sections"] if x.get("id") == "stockbee-v2")
    html = _js("labSectionHtml", sec, True)
    assert "lab-stockbee-v2" in html and "+6.76R" in html and "Buy-stop over the trigger day" in html
