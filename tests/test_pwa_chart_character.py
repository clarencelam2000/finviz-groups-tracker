"""CHARACTER-CHANGE (2026-12-28): resistance → broke above → now support and its mirror, on the averages of a daily chart."""
import json

import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from tests.test_pwa_chart_zoom import _ev, _open, _tools
from tests.test_pwa_lookup_setup import _lookup_any, _run

# closes in ATRs from a flat line at 100: three visits from below that held
_RES = [98, 99.9, 98, 99.9, 98, 99.9, 98]
_UP = [101, 101.5]


def _read(page, closes):
    b = {"c": closes, "h": closes, "l": closes}
    n = len(closes)
    return _ev(page, f"charRead({json.dumps(b)}, Array({n}).fill(100), Array({n}).fill(1))")


@pytest.mark.functional
def test_stages_both_ways():
    def check(page, _):
        _open(page)
        r = _read(page, _RES)
        assert (r["stage"], r["side"], r["held"], r["first"]) == ("respected", -1, [1, 3, 5], True)
        r = _read(page, _RES + [101])
        assert r["stage"] == "respected" and r["side"] == -1                                   # one close over it isn't a cross
        r = _read(page, _RES + _UP)
        assert (r["stage"], r["dir"], r["days"], r["cross"]) == ("broke", 1, 2, 7)
        assert r["was"]["days"] == 7 and r["was"]["held"] == [1, 3, 5]
        r = _read(page, _RES + _UP + [100.1, 101])
        assert (r["stage"], r["dir"], r["change"], r["held"]) == ("changed", 1, 10, [9])
        assert [e["k"] for e in r["events"]] == ["broke", "changed"]
        r = _read(page, _RES + [101, 100.3, 100.2])
        assert r["stage"] == "broke"                                                           # never got away from it, so nothing has held
        r = _read(page, [200 - c for c in _RES + _UP + [100.1, 101]])                         # the mirror
        assert (r["stage"], r["dir"], r["side"]) == ("changed", -1, -1)
        assert _read(page, [98, 99.9, 98] + _UP)["stage"] is None                              # held once: not respected, a plain cross
    _run(check, _lookup_any)


@pytest.mark.functional
def test_failed_breaks():
    def check(page, _):
        _open(page)
        r = _read(page, _RES + _UP + [99, 98])
        assert (r["stage"], r["dir"], r["side"], r["held"]) == ("failed", -1, -1, [1, 3, 5])   # the old respect goes on
        r = _read(page, _RES + _UP + [99, 98] + _UP)
        assert r["stage"] == "broke" and r["was"]["days"] == 11                                # days and visits cover the same stretch
        assert r["was"]["first"] is True                                                       # that stretch goes back to the first bar
        gap = [99] + [98] * 12
        assert _read(page, _RES + _UP + gap + _UP)["stage"] == "broke"
        assert _read(page, _RES + _UP + gap + _UP + gap + _UP)["stage"] is None                # in a row, however long after
        again = [99.9, 98] * 3
        assert _read(page, _RES + _UP + gap + again + _UP + gap + _UP)["stage"] == "broke"     # respected afresh in between
        r = _read(page, _RES + _UP + [100.1, 101] + [99, 98])
        assert (r["stage"], r["dir"], r["held"]) == ("failed", -1, [1, 3, 5])                  # also after a first retest held
        r = _read(page, _RES + _UP + [99, 98] + _UP + [99, 98] + _UP)
        assert r["stage"] is None                                                              # two failed in a row: it isn't respected any more
        r = _read(page, _RES + _UP + [99, 98] + [98] * 12)
        assert r["stage"] == "respected"                                                       # named for 10 sessions
        r = _read(page, _RES + [101.5] * 25 + [99, 98])
        assert r["stage"] is None and [e["k"] for e in r["events"]] == ["broke"]               # weeks later is a new cross, not a failed one
    _run(check, _lookup_any)


@pytest.mark.functional
def test_words():
    def check(page, _):
        _open(page)
        say = lambda closes: _ev(page, f"(c => {{ const b = {{ c, h: c, l: c }}, r = charRead(b, c.map(() => 100), c.map(() => 1)); return [charShort(r), charLong('50MA', r, i => 'd' + i)]; }})({json.dumps(closes)})")
        assert say(_RES + _UP + [100.1, 101]) == ["now support · 4 days",
            "50MA: now support. 4 days above, since d7, after 7+ days as resistance (held 3×: d1, d3, d5). Held as support 1×: d9."]
        assert say(_RES + _UP)[0] == "broke above · 2 days"
        assert say(_RES + _UP + [99, 98]) == ["failed break above · 2 days back", "50MA: failed break above, back below since d9. Held as resistance 3×: d1, d3, d5."]
        assert say(_RES + _UP + [99] + [98] * 12) == ["resistance · 22+ days",
            "50MA: resistance for 22+ days, with a failed break before d9. Held as resistance 3×: d1, d3, d5."]
        assert say([98])[0] == "1+ days below"                                                  # as far back as the prices go
    _run(check, _lookup_any)


@pytest.mark.functional
def test_row_marks_and_switch_on_the_chart():
    def check(page, _):
        _open(page)
        loc, tap, _legend = _tools(page)
        # a flat 50MA-like path: 80 bars at 100 to warm the averages, three rallies into them that fail, a break and a retest
        c = [100 + (i % 2) * 0.5 for i in range(80)] + [97, 96, 99.2, 96.5, 98.8, 96, 98.4, 95.5, 99, 101, 102, 103, 104, 103, 100.4, 103, 105]
        b = {"d": [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(len(c))], "o": c, "h": [x + .3 for x in c], "l": [x - .3 for x in c], "c": c, "v": [1000] * len(c)}
        _ev(page, f"(() => {{ _priceCharts['pc-setup'] = {json.dumps(b)}; rerenderPriceCharts(); }})()")
        assert loc(".pc-cc-btn").count() == 3 and loc(".pc-cc-more").count() == 0
        assert "min-h-[36px]" in loc(".pc-cc-btn >> nth=0").get_attribute("class")
        reads = _ev(page, "charReads(_priceCharts['pc-setup']).map(q => [q.key, q.r.stage, q.r.dir, q.r.held.length + (q.r.was ? q.r.was.held.length : 0)])")
        key, stage, way, held = next(q for q in reads if q[0] != "ema9" and q[2])
        assert way == 1 and stage in ("broke", "changed") and loc(".pc-cc-mark").count() >= 1
        assert "▲" in loc(f".pc-cc-btn[data-k={key}]").inner_text()
        tap(f".pc-cc-btn[data-k={key}]")
        assert loc(".pc-cc-dot").count() == held and "as resistance" in loc(".pc-cc-more").inner_text()
        ev = _ev(page, f"(() => {{ const m = pcModel('pc-setup'), e = m.cc.find(q => q.key === '{key}').r.events.at(-1); return priceChartReadHtml(m, e.i - m.from); }})()")
        assert "pc-cc-read" in ev
        tap(f".pc-cc-btn[data-k={key}]")
        assert loc(".pc-cc-dot").count() == 0
        tap(".pc-cc-btn[data-k=ema9]")
        assert loc(".pc-ema9").count() == 1                                                    # its line is drawn while it's picked
        tap(".pc-cc-btn[data-k=ema9]")
        assert loc(".pc-ema9").count() == 0
        # zoomed into the past: what was known on the view's last day
        past = _ev(page, "(() => { const b = _priceCharts['pc-setup'], m = priceChartView(b, 30, 'AVGO', 88); return m.cc.map(q => [q.line.length, ...q.r.events.map(e => e.at)]); })()")
        assert past and all(max(x) <= 88 for x in past)
        # a bar still trading when it was fetched has no close yet
        assert _ev(page, "(() => { const b = { ..._priceCharts['pc-setup'] }; b.d = [...b.d.slice(0, -1), '2026-12-28']; return ['2026-12-28T20:00:00Z', '2026-12-28T22:00:00Z'].map(t => charReads(b, Date.parse(t))[0].line.length); })()") == [len(c) - 1, len(c)]
        tap(".pc-lines")
        tap(".pc-ov-cc")
        assert loc(".pc-cc").count() == 0 and loc(".pc-cc-mark").count() == 0
        assert _ev(page, "charReads({ ..._priceCharts['pc-setup'], tf: '5' })") == []             # not on 5-minute bars
    _run(check, _lookup_any)


@pytest.mark.functional
def test_weekly_reads_its_own_averages_in_weeks():
    def check(page, _):
        _open(page)
        # 60 flat weeks at 100, three rallies into the averages that fail, a break, a retest that holds; the last week isn't over
        c = [100 + (i % 2) * 0.5 for i in range(60)] + [97, 96, 99.2, 96.5, 98.8, 96, 98.4, 95.5, 99, 101, 102, 103, 104, 103, 100.4, 103, 105]
        got = _ev(page, f"""(c => {{ const d0 = Date.UTC(2025, 0, 10), b = {{ tf: 'w', c, o: c, h: c.map(x => x + .3), l: c.map(x => x - .3), v: c.map(() => 1), d: c.map((_, i) => new Date(d0 + i * 6048e5).toISOString().slice(0, 10)) }};
          const open = Date.parse(b.d.at(-1) + 'T15:00:00Z'), r = charReads(b, open), x = r.find(q => q.r.dir > 0);
          return {{ keys: r.map(q => q.key), n: x.line.length, stage: x.r.stage, dir: x.r.dir, short: charShort(x.r, 'week'), n2: charReads({{ ...b }}, open + 864e5)[0].line.length }}; }})({json.dumps(c)})""")
        assert got["keys"] == ["w10", "w21", "w30", "w40"] and got["n"] == len(c) - 1 and got["n2"] == len(c)
        assert got["dir"] == 1 and got["stage"] in ("broke", "changed") and "week" in got["short"] and "day" not in got["short"]
        # five weeks past the line and straight back is a failed weekly break (8), 30 daily sessions wouldn't be
        up = json.dumps(_RES + [101.5] * 7 + [98.5, 98])
        assert _ev(page, f"(c => {{ const b = {{ c, h: c, l: c }}, L = c.map(() => 100), A = c.map(() => 1); return [charRead(b, L, A, 8, 4).stage, charRead(b, L, A, 5, 4).stage]; }})({up})") == ["failed", None]
    _run(check, _lookup_any)
