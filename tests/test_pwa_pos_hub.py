"""POS-HUB (2026-12-18): Positions summary, broker to-do, stops text, track record, R curve,
token age. Pure PWA functions run in Node (no browser)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"
FUNCS = ["posDerive", "posSummaryModel", "posStopsText", "posClosedOutcome",
         "posRecordStats", "posEquityCurve", "posTokenAgeDays",
         "posOpenR", "posLadderModel", "posSetupLabel", "posRecordGroups", "posEtDate"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [names, call, args] = JSON.parse(process.argv[2]);
let code = '';
for (const n of names) {
  const i = src.indexOf('\n    function ' + n + '(');
  if (i < 0) throw new Error('missing ' + n);
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7) + '\n';
}
const fn = eval('const LADDER_LABEL_GAP_PCT = 9;' + code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


UP = {"trade_id": "a", "ticker": "AAA", "entry_price": 10, "initial_stop": 9, "current_stop": 9,
      "initial_qty": 100, "remaining_qty": 100, "last_close": 12}
FREE = {"trade_id": "b", "ticker": "BBB", "entry_price": 20, "initial_stop": 18, "current_stop": 21,
        "initial_qty": 50, "remaining_qty": 50, "last_close": 25, "stop_ack_value": None}
NOBAR = {"trade_id": "c", "ticker": "CCC", "entry_price": 5, "initial_stop": 4, "initial_qty": 10}


def test_summary_totals_and_pending_stops():
    m = _js("posSummaryModel", [UP, FREE, NOBAR])
    assert (m["n"], m["nPriced"], m["riskFree"]) == (3, 2, 1)
    assert m["unrealized"] == pytest.approx(200 + 250)
    # AAA open risk (12-9)*100 = 300 = 3R; BBB (25-21)*50 = 200 = 2R (planned 1R = 100)
    assert m["openRisk"] == pytest.approx(500)
    assert m["openR"] == pytest.approx(5.0)
    assert m["lockedIn"] == pytest.approx(50)
    assert [s["ticker"] for s in m["pendingStops"]] == ["BBB"]
    acked = {**FREE, "stop_ack_value": 21}
    assert _js("posSummaryModel", [acked])["pendingStops"] == []


def test_summary_empty():
    m = _js("posSummaryModel", [])
    assert m["n"] == 0 and m["pendingStops"] == []


def test_stops_text():
    assert _js("posStopsText", [UP, FREE]) == "AAA stop 9.00 · 100 sh\nBBB stop 21.00 · 50 sh"


def test_record_stats_and_curve():
    win = {"ticker": "W", "entry_price": 10, "initial_stop": 9, "initial_qty": 10, "remaining_qty": 10,
           "exit_price": 13, "entry_date": "2026-11-01", "closed_at": "2026-11-11T21:00:00Z"}
    loss = {"ticker": "L", "entry_price": 10, "initial_stop": 9, "initial_qty": 10, "remaining_qty": 10,
            "expected_exit_price": 9, "entry_date": "2026-11-05", "closed_at": "2026-11-07T21:00:00Z"}
    nor = {"ticker": "N", "entry_price": 10, "initial_stop": 9, "closed_at": "2026-11-08T21:00:00Z"}
    st = _js("posRecordStats", [win, loss, nor])
    assert (st["n"], st["nR"], st["wins"], st["losses"]) == (3, 2, 1, 1)
    assert st["winRate"] == pytest.approx(50)
    assert st["avgR"] == pytest.approx(1.0) and st["totalR"] == pytest.approx(2.0)
    assert st["usd"] == pytest.approx(20)
    assert st["best"]["ticker"] == "W" and st["worst"]["ticker"] == "L"
    assert st["avgHoldDays"] == pytest.approx(6)
    curve = _js("posEquityCurve", [win, loss, nor])
    assert [(c["ticker"], round(c["cum"], 6)) for c in curve] == [("L", -1.0), ("W", 2.0)]


def test_record_empty():
    st = _js("posRecordStats", [])
    assert st["n"] == 0 and st["winRate"] is None  # NaN serialises to null


def test_token_age_days():
    import base64
    payload = base64.urlsafe_b64encode(json.dumps({"uid": "owner", "iat": 1_000_000}).encode()).decode().rstrip("=")
    assert _js("posTokenAgeDays", payload + ".sig", (1_000_000 + 2 * 86400) * 1000) == pytest.approx(2)
    assert _js("posTokenAgeDays", "garbage", 0) is None


# POS-CLEAN / POS-LADDER / POS-RECORD-SPLIT (2026-12-19)
def test_open_r_and_ladder():
    d = {"entry": 10, "oneR": 1, "last": 12, "curStop": 9, "hasLast": True}
    assert _js("posOpenR", d) == pytest.approx(2.0)
    assert _js("posOpenR", {**d, "hasLast": False}) is None  # NaN → null
    m = _js("posLadderModel", d)
    by = {x["k"]: x for x in m["marks"]}
    assert by["stop"]["pct"] == pytest.approx(0) and by["2R"]["pct"] == pytest.approx(100)
    assert m["last"] == pytest.approx(100) and m["up"] is True
    # stop right under entry: the second label is hidden, both ticks stay
    tight = _js("posLadderModel", {**d, "curStop": 9.98, "last": 10.0})
    assert sum(1 for x in tight["marks"] if x["label"]) < 4
    assert _js("posLadderModel", {**d, "hasLast": False}) is None


def test_record_groups_by_setup_and_month():
    base = {"entry_price": 10, "initial_stop": 9, "initial_qty": 10, "remaining_qty": 10}
    xs = [{**base, "ticker": "A", "exit_price": 12, "closed_at": "2026-11-03T21:00:00Z", "meta": {"source": "picks", "list_category": "top_rs"}},
          {**base, "ticker": "B", "exit_price": 9, "closed_at": "2026-12-03T21:00:00Z", "meta": "{\"source\":\"manual\"}"},
          {**base, "ticker": "C", "exit_price": 11, "closed_at": "2026-12-05T21:00:00Z", "meta": {"source": "picks"}}]
    setup = {g["key"]: g for g in _js("posRecordGroups", xs, "setup")}
    assert set(setup) == {"Top RS", "Manual", "Picks"}
    assert setup["Top RS"]["totalR"] == pytest.approx(2.0)
    months = _js("posRecordGroups", xs, "month")
    assert [g["key"] for g in months] == ["2026-12", "2026-11"]
    assert months[0]["n"] == 2 and months[0]["totalR"] == pytest.approx(0.0)


def test_record_uses_the_et_date_of_closed_at():
    # Mon Nov 30 21:00 ET = Tue Dec 1 02:00 UTC: the trade closed in November, held 0 days.
    base = {"entry_price": 10, "initial_stop": 9, "initial_qty": 10, "remaining_qty": 10, "exit_price": 11}
    x = {**base, "ticker": "A", "entry_date": "2026-11-30", "closed_at": "2026-12-01T02:00:00Z"}
    assert [g["key"] for g in _js("posRecordGroups", [x], "month")] == ["2026-11"]
    assert _js("posRecordStats", [x])["avgHoldDays"] == pytest.approx(0.0)
    assert _js("posEtDate", "2026-12-01T02:00:00Z") == "2026-11-30"
    assert _js("posEtDate", "2026-12-01") == "2026-12-01"
    assert _js("posEtDate", None) == ""
