"""
AI-tab Phase History strip (loadPhaseHistory in docs/index.html), extracted verbatim and run
under Node with a stubbed fetch/DOM (no browser). Skipped without `node`.

Regression for two bugs the live smoke check found 2026-12-11:
- it walked dates oldest-first and stopped at 14 pills, so with 15+ AI files in the window
  it dropped the newest days, today included;
- it guessed 30 calendar days and 404'd on every weekend/holiday/skipped day instead of
  using ai/index.json.
"""
import json
import re
import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('async function fetchAIForDate');
const j = s.indexOf('async function', s.indexOf('async function loadPhaseHistory') + 10);
const [files, indexOk] = [JSON.parse(process.argv[2]), process.argv[3] === '1'];
const requested = [];
const BASE = 'B';
const sessionStorage = { getItem: () => null, setItem: () => {} };
const container = { innerHTML: '' };
const document = { getElementById: () => container };
const fetch = async (url) => {
  requested.push(url);
  const m = url.match(/ai\/(.+)\.json/);
  if (m[1] === 'index') {
    if (!indexOk) return { ok: false };
    return { ok: true, json: async () => ({ entries: Object.keys(files).map(d => ({ date: d, status: 'complete' })) }) };
  }
  if (!(m[1] in files)) return { ok: false };
  return { ok: true, json: async () => ({ sectors: { rotation_phase: { label: files[m[1]] } } }) };
};
const run = eval(s.slice(i, j) + ';loadPhaseHistory');
run(process.argv[4]).then(() => {
  const titles = [...container.innerHTML.matchAll(/title="(\d{4}-\d{2}-\d{2})/g)].map(x => x[1]);
  console.log(JSON.stringify({ titles, requested }));
});
"""


def _run(files, latest, index_ok=True):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(files),
                          "1" if index_ok else "0", latest],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _weekdays(end, n):
    out, d = [], date.fromisoformat(end)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= timedelta(days=1)
    return out


def test_keeps_the_newest_14_ending_today():
    days = _weekdays("2026-12-11", 20)               # 20 files inside the 30-day window
    out = _run({d: "Mid Cycle" for d in days}, "2026-12-11")
    assert out["titles"] == sorted(days)[-14:]       # oldest -> newest, last one is today
    assert out["titles"][-1] == "2026-12-11"


def test_fetches_only_dates_listed_in_the_index():
    days = _weekdays("2026-12-11", 20)
    out = _run({d: "Mid Cycle" for d in days}, "2026-12-11")
    fetched = {re.search(r"ai/(.+)\.json", u)[1] for u in out["requested"]} - {"index"}
    assert fetched <= set(days)                      # no weekend guesses, no 404s


def test_ignores_index_dates_after_latest():
    days = _weekdays("2026-12-11", 5)
    out = _run({d: "Mid Cycle" for d in days}, "2026-12-09")
    assert out["titles"][-1] == "2026-12-09"


def test_falls_back_to_calendar_days_without_index():
    days = _weekdays("2026-12-11", 20)
    out = _run({d: "Late Cycle" for d in days}, "2026-12-11", index_ok=False)
    assert out["titles"][-1] == "2026-12-11"
    assert len(out["titles"]) == 14
