"""WATCH-TIERS (2026-12-20): Focus / Ready / Later watchlist sub-lists in docs/index.html.

Pure helpers run in Node (no browser): list grouping and order, "since added" change vs SPY,
median, the TradingView copy text and the list-health counts. The browser flows (rows grouped
by list, one-tap list change, flipper keys, watch all marked) are in test_pwa_watch_tiers_ui.py.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"
FUNCS = ["posEtDate", "watchMetaOf", "watchTierOf", "watchTierMeta", "watchNoteOf", "watchAddedDate",
         "watchGroupByTier", "watchSortEntries", "watchIdxOnOrBefore", "watchSinceAdded",
         "watchMedian", "watchCopyAllText", "watchHealth"]

_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const [names, call, args] = JSON.parse(process.argv[2]);
const grab = (start, end) => {
  const i = src.indexOf(start);
  if (i < 0) throw new Error('missing ' + start);
  return src.slice(i, src.indexOf(end, i) + end.length) + '\n';
};
let code = grab('const WATCH_TIERS = [', '];');
code += grab('const MORNING_STATUS_META = {', '\n    };');
code += 'const WATCHLIST_EXPIRING_AT = 1;\n';
for (const n of names) {
  const i = src.indexOf('\n    function ' + n + '(');
  if (i < 0) throw new Error('missing ' + n);
  const j = src.indexOf('\n    }\n', i);
  code += src.slice(i, j + 7) + '\n';
}
const fn = eval(code + ';' + call);
console.log(JSON.stringify(fn(...args)));
"""


def _js(call, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps([FUNCS, call, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _e(ticker, tier=None, **kw):
    meta = {"tier": tier} if tier is not None else {}
    meta.update(kw.pop("meta", {}))
    return {"ticker": ticker, "meta": meta, "status": "active", **kw}


def test_tiers_are_the_owners_three_horizons_in_order():
    tiers = _js("(() => WATCH_TIERS.map(t => [t.id, t.label, t.key]))")
    assert tiers == [["focus", "Focus", "1"], ["ready", "Ready", "2"], ["later", "Later", "3"]]


def test_tier_of_ignores_unknown_and_missing():
    assert _js("(e => watchTierOf(e))", _e("A", "ready")) == "ready"
    assert _js("(e => watchTierOf(e))", _e("A", "today")) is None
    assert _js("(e => watchTierOf(e))", {"ticker": "A", "meta": {}}) is None
    assert _js("(e => watchTierOf(e))", {"ticker": "A"}) is None
    # meta as a JSON string (the worker sends it parsed, but don't break on a string)
    assert _js("(e => watchTierOf(e))", {"ticker": "A", "meta": '{"tier":"later"}'}) == "later"
    assert _js("(e => watchNoteOf(e))", {"ticker": "A", "meta": "not json"}) == ""


def test_group_by_tier_keeps_order_and_puts_unsorted_in_none():
    entries = [_e("A", "later"), _e("B"), _e("C", "focus"), _e("D", "later")]
    g = _js("(es => { const g = watchGroupByTier(es); return Object.fromEntries(Object.entries(g).map(([k, v]) => [k, v.map(e => e.ticker)])); })", entries)
    assert g == {"focus": ["C"], "ready": [], "later": ["A", "D"], "none": ["B"]}


def test_sort_puts_triggered_first_then_no_read_last_then_a_to_z():
    entries = [_e("ZZ"), _e("BB"), _e("AA"), _e("CC")]
    status = {"BB": "setting_up", "CC": "triggered", "ZZ": "triggered"}
    out = _js("((es, st) => watchSortEntries(es, t => st[t] || '').map(e => e.ticker))", entries, status)
    assert out == ["CC", "ZZ", "BB", "AA"]


def test_added_date_prefers_meta_then_created_at_in_et():
    assert _js("(e => watchAddedDate(e))", _e("A", meta={"added_date": "2026-12-10"}, created_at="2026-12-01T15:00:00Z")) == "2026-12-10"
    # 02:00 UTC on Dec 11 is still Dec 10 in New York.
    assert _js("(e => watchAddedDate(e))", _e("A", created_at="2026-12-11T02:00:00Z")) == "2026-12-10"


BARS = {"d": ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"],
        "c": [100.0, 102.0, 104.0, 110.0, 114.4]}
SPY = {"d": ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"],
       "c": [600.0, 600.0, 600.0, 606.0, 612.0]}


def test_since_added_from_the_add_day_close_with_spy():
    s = _js("((b, d, spy) => watchSinceAdded(b, d, spy))", BARS, "2026-12-10", SPY)
    assert s["base"] == "2026-12-10" and s["last"] == "2026-12-14"
    assert s["sessions"] == 2
    assert s["pct"] == pytest.approx(10.0)
    assert s["spyPct"] == pytest.approx(2.0)


def test_since_added_on_a_weekend_uses_the_last_close_before_it():
    s = _js("((b, d) => watchSinceAdded(b, d, null))", BARS, "2026-12-13")
    assert s["base"] == "2026-12-11"
    assert s["pct"] == pytest.approx(4.0)
    assert s["spyPct"] is None


def test_since_added_is_null_when_added_today_or_before_the_bars():
    assert _js("((b, d) => watchSinceAdded(b, d, null))", BARS, "2026-12-14") is None
    assert _js("((b, d) => watchSinceAdded(b, d, null))", BARS, "2026-11-01") is None
    assert _js("((b, d) => watchSinceAdded(b, d, null))", None, "2026-12-10") is None
    assert _js("((b, d) => watchSinceAdded(b, d, null))", BARS, "") is None


def test_median():
    assert _js("(xs => watchMedian(xs))", [3, None, 1, 2]) == 2
    assert _js("(xs => watchMedian(xs))", [4, 1, 2, 3]) == 2.5
    assert _js("(xs => watchMedian(xs))", []) is None


def test_copy_all_text_is_tradingview_sections_and_skips_empty_lists():
    groups = {"focus": [_e("NVDA"), _e("AMD")], "ready": [], "later": [_e("TSLA")], "none": [_e("X")]}
    assert _js("(g => watchCopyAllText(g))", groups) == "###Focus,NVDA,AMD,###Later,TSLA,###Not sorted,X"


def test_health_counts_sorted_and_expiring():
    active = [_e("A", "focus", sessions_remaining=1), _e("B", sessions_remaining=7), _e("C", "later", sessions_remaining=20)]
    assert _js("(a => watchHealth(a))", active) == {"n": 3, "sorted": 2, "expiring": 1}


def test_ttl_and_note_mirrors_match_the_worker():
    src = (Path(__file__).resolve().parent.parent / "worker-positions" / "src" / "watchlist.js").read_text()
    html = HTML.read_text()
    assert "export const WATCH_TIER_TTL = { focus: WATCHLIST_TTL_SESSIONS, ready: WATCHLIST_TTL_SESSIONS, later: 21 };" in src
    assert "export const WATCHLIST_TTL_SESSIONS = 10;" in src
    assert "const WATCH_TIER_TTL = { focus: 10, ready: 10, later: 21 };" in html
    assert "export const WATCH_NOTE_MAX = 140;" in src
    assert "const WATCH_NOTE_MAX = 140;" in html
    assert 'export const WATCH_TIERS = ["focus", "ready", "later"];' in src
