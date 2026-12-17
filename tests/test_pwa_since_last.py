"""
SINCE-LAST (2026-12-16): "Since you last looked" card on Today.

Node: sinceLastAdvance (the stored visit record) and sinceLastModel (the facts between two
data dates). Playwright: a stored older date shows the card; ✕ keeps it closed after a reload.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const src = grab('    function pf(v)', '\n    }\n') + '\n    }\n'
  + grab('    // ── SINCE-LAST', '    function _sinceLastRead')
  + ';({sinceLastAdvance, sinceLastModel})';
const fns = eval(src);
const [fn, args] = JSON.parse(process.argv[2]);
const out = fns[fn](...args);
console.log(JSON.stringify(out === undefined ? null : out));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_advance_first_visit_new_date_and_same_date():
    assert _run("sinceLastAdvance", None, "2026-12-15") == {"seen": "2026-12-15", "prev": None, "hid": False}
    assert _run("sinceLastAdvance", {"seen": "2026-12-11", "prev": "2026-12-10", "hid": True}, "2026-12-15") == \
        {"seen": "2026-12-15", "prev": "2026-12-11", "hid": False}
    same = {"seen": "2026-12-15", "prev": "2026-12-11", "hid": True}
    assert _run("sinceLastAdvance", same, "2026-12-15") == same
    assert _run("sinceLastAdvance", same, None) == same


def _deltas():
    # 12 industries, ranks by month. On d2, "I11" and "I12" climb into the top 10; "I1"/"I2" fall out.
    rows = []
    d1 = {f"I{i}": i for i in range(1, 13)}
    d2 = dict(d1, I1=11, I2=12, I11=1, I12=2)
    for d, ranks in [("2026-12-09", d1), ("2026-12-10", d1), ("2026-12-11", d2)]:
        rows += [{"date": d, "name": n, "rank_month": str(v)} for n, v in ranks.items()]
    return rows


def test_model_top_in_out_climbers_spy_and_pairs():
    ctx = {
        "deltaAll": _deltas(),
        "spy": [{"date": "2026-12-10", "perf_day": "1.0"}, {"date": "2026-12-11", "perf_day": "-2.0"}],
        "tape": [{"end": "2026-12-09", "quad": "choppy", "net": -1}, {"end": "2026-12-11", "quad": "trending", "net": -3}],
        "part": {"dates": ["2026-12-09", "2026-12-11"], "p21": [55.0, 30.0]},
        "tt": {"dates": ["2026-12-08", "2026-12-11"], "tt": [300, 250]},
    }
    m = _run("sinceLastModel", "2026-12-09", "2026-12-11", ctx)
    assert m["from"] == "2026-12-09" and m["to"] == "2026-12-11" and m["sessions"] == 2
    assert m["entered"] == ["I11", "I12"] and m["left"] == ["I1", "I2"]
    assert [c["name"] for c in m["climbers"]] == ["I11", "I12"] and m["climbers"][0]["gain"] == 10
    assert abs(m["spy"] - (1.01 * 0.98 - 1) * 100) < 1e-9
    assert m["tape"]["from"]["quad"] == "choppy" and m["tape"]["to"]["quad"] == "trending"
    assert m["part21"] == {"from": 55.0, "to": 30.0}
    assert m["tt"] == {"from": 300, "to": 250}  # 12/09 reads the newest value on or before it


def test_model_prev_on_a_non_data_day_and_gaps():
    # A prev date with no data (weekend) uses the session before it; a missing SPY day -> no SPY.
    ctx = {"deltaAll": _deltas(), "spy": [{"date": "2026-12-11", "perf_day": "1"}]}
    m = _run("sinceLastModel", "2026-12-10T", "2026-12-11", ctx)
    assert m["from"] == "2026-12-10" and m["sessions"] == 1 and abs(m["spy"] - 1.0) < 1e-9
    m = _run("sinceLastModel", "2026-12-09", "2026-12-11", ctx)
    assert m["spy"] is None and m["part21"] is None and m["tt"] is None
    assert _run("sinceLastModel", "2026-12-01", "2026-12-11", ctx) is None   # older than the history
    assert _run("sinceLastModel", "2026-12-11", "2026-12-11", ctx) is None   # nothing new
    assert _run("sinceLastModel", "2026-12-09", "2026-12-20", ctx) is None   # latest not in data
    assert _run("sinceLastModel", "2026-12-09", "2026-12-11", {}) is None
    # A side file that ends before today's date would repeat an old value as "now": no pair.
    lag = {"deltaAll": _deltas(), "part": {"dates": ["2026-12-09", "2026-12-10"], "p21": [55.0, 40.0]}}
    assert _run("sinceLastModel", "2026-12-09", "2026-12-11", lag)["part21"] is None


# ── Playwright ──────────────────────────────────────────────────────────────

def _csv(rows, cols):
    return ",".join(cols) + "\n" + "".join(",".join(str(r.get(c, "")) for c in cols) + "\n" for r in rows)


def test_card_shows_for_an_older_visit_and_stays_closed():
    server = start_static_server(ROOT / "docs")
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    deltas = _csv(_deltas(), ["date", "name", "rank_month"])
    snaps = _csv([{"date": r["date"], "name": r["name"], "perf_week": "1"} for r in _deltas()], ["date", "name", "perf_week"])
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            page = b.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/raw.githubusercontent.com/**", lambda r: r.fulfill(status=404))
            page.route("**/cdn.tailwindcss.com/**", lambda r: r.fulfill(body="/* stub */", content_type="application/javascript"))
            page.route("**/cdnjs.cloudflare.com/**", lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
            page.route("**/workers.dev/**", lambda r: r.fulfill(status=404))
            page.route("**/snapshots.csv", lambda r: r.fulfill(body=snaps, content_type="text/plain"))
            page.route("**/deltas.csv", lambda r: r.fulfill(body=deltas, content_type="text/plain"))
            page.add_init_script("""try {
                localStorage.setItem('fvt_intro_seen_v3','true');
                if (!sessionStorage.getItem('seeded')) {
                  sessionStorage.setItem('seeded', '1');
                  localStorage.setItem('fvt_since_last_v1', JSON.stringify({seen: '2026-12-09', prev: null}));
                }
            } catch(e){}""")
            page.goto(f"http://localhost:{server.port}/", wait_until="domcontentloaded")
            wait_app_ready(page)
            page.wait_for_selector("#today-since-last .since-x")
            txt = page.inner_text("#today-since-last")
            assert "SINCE YOU LAST LOOKED" in txt.upper() and "12/9 → 12/11" in txt and "2 sessions" in txt
            assert "I11" in page.inner_text("#today-since-last .since-in")
            assert "I1" in page.inner_text("#today-since-last .since-out")
            page.click("#today-since-last .since-x")
            assert page.inner_text("#today-since-last") == ""
            page.reload(wait_until="domcontentloaded")
            wait_app_ready(page)
            assert page.inner_text("#today-since-last") == ""
            assert not errors, errors
            b.close()
    finally:
        server.terminate()
