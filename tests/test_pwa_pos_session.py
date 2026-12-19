"""POS-SESSION-DATE (2026-12-19): the session a trade logged now belongs to — today once a
trading day has opened, else the last trading day. Feeds the LoD / prior-day-low stop chips and
the Today "Took a trade today?" strip. Pure PWA function run in Node (no browser)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const h = src.indexOf('const NYSE_HOLIDAYS = new Set([');
const hol = src.slice(h, src.indexOf(']);', h) + 3);
const i = src.indexOf('\n    function posSessionDate(');
const j = src.indexOf('\n    }\n', i);
const fn = eval(hol + src.slice(i, j + 7) + ';posSessionDate');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(t => fn(new Date(t)))));
"""


def _run(times):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps(times)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_session_date_rules():
    got = _run([
        "2026-12-19T13:00:00Z",  # Sat 08:00 ET → Fri
        "2026-12-21T13:00:00Z",  # Mon 08:00 ET, pre-open → Fri
        "2026-12-21T15:00:00Z",  # Mon 10:00 ET → Mon
        "2026-12-25T16:00:00Z",  # Christmas (holiday) → Thu 12-24
        "2026-12-22T03:00:00Z",  # Mon 22:00 ET (UTC already Tue) → Mon
    ])
    assert got == ["2026-12-18", "2026-12-18", "2026-12-21", "2026-12-24", "2026-12-21"]
