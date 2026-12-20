"""RS-STRIP (2026-12-20): pure helpers behind the RS strip's 21EMA shading, cross marks and
streak (rsEmaCrosses / rsEmaStreak / rsEmaBands in docs/index.html), run in node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = n => { const i = s.indexOf('function ' + n + '('); let d = 0;
  for (let k = s.indexOf('{', i); ; k++) { if (s[k] === '{') d++; if (s[k] === '}' && !--d) return s.slice(i, k + 1); } };
eval('const RS_CROSS_HOLD = 3;' + ['rsEmaCrosses', 'rsEmaCrossesHeld', 'rsEmaStreak', 'rsEmaBands'].map(grab).join('\n'));
const [fn, args] = JSON.parse(process.argv[2]);
const out = fn === 'rsEmaBands' ? rsEmaBands(args[0], args[1], i => i * 10, v => v.toFixed(1))
  : ({ rsEmaCrosses, rsEmaCrossesHeld, rsEmaStreak })[fn](...args);
process.stdout.write(JSON.stringify(out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


RS = [1, 2, 3, 2, 1, None, 1, 3]
EMA = [2, 2, 2, 2, 2, None, 2, 2]


def test_crosses_up_and_down_skipping_gaps():
    assert _run("rsEmaCrosses", RS, EMA) == [
        {"i": 2, "up": True}, {"i": 3, "up": False}, {"i": 7, "up": True}]


def test_crosses_empty_without_ema():
    assert _run("rsEmaCrosses", [1, 2, 3], [None, None, None]) == []


def test_streak_counts_sessions_on_same_side():
    assert _run("rsEmaStreak", RS, EMA, 7) == {"above": True, "n": 1}
    assert _run("rsEmaStreak", RS, EMA, 4) == {"above": False, "n": 2}
    assert _run("rsEmaStreak", RS, EMA, 5) is None


def test_bands_split_at_cross_and_gap():
    bands = _run("rsEmaBands", RS, EMA)
    assert [b["up"] for b in bands] == [False, True, False, False, True]
    # the up band starts and ends exactly on the crossing points (line meets EMA)
    assert bands[1]["pts"].startswith("10.00,2.0") and bands[4]["pts"].startswith("65.00,2.0")


def test_held_crosses_drop_whipsaws_keep_newest():
    # up at 2, down at 3 (reversed after 1 session) → the up cross is dropped
    assert _run("rsEmaCrossesHeld", RS, EMA, 3) == [{"i": 3, "up": False}, {"i": 7, "up": True}]
