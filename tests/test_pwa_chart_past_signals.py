"""PAST-SIGNALS (2026-12-23): reading an undercut day says what it did next, by the Lab studies' exit rule."""
import json

import numpy as np
import pytest
from playwright.sync_api import sync_playwright  # noqa: F401  (CI finds browser tests by this line)

from scripts.analyze_radar_stages import MAX_HOLD, exit_trade, next_below
from tests.test_pwa_chart_zoom import _ev, _open
from tests.test_pwa_lookup_setup import _lookup_any, _run


def _walk(seed, n=250):
    g = np.random.default_rng(seed)
    c = 50 * np.exp(np.cumsum(g.normal(0.001, 0.02, n)))
    o = np.r_[c[0], c[:-1]] * (1 + g.normal(0, 0.006, n))
    return o, np.maximum(o, c) * 1.008, np.minimum(o, c) * (1 - abs(g.normal(0, 0.012, n))), c


@pytest.mark.functional
def test_same_exits_as_the_studies_and_nothing_known_early():
    def check(page, _):
        _open(page)
        assert _ev(page, "PC_NEXT_MAX") == MAX_HOLD
        seen = set()
        for seed in range(6):
            o, h, l, c = _walk(seed)  # noqa: E741
            bars = {"d": [f"d{i}" for i in range(len(c))], **{k: v.tolist() for k, v in zip("ohlc", (o, h, l, c))}, "v": [1] * len(c)}
            got = _ev(page, "(b => maTagEvents(b).filter(t => t.under || t.kind === 'ur').map(t => ({ i: t.i, s: t.stop ?? t.pierceLow, x: undercutNext(b, [t]) })))(%s)" % json.dumps(bars))
            sma = np.array([np.nan if i < 49 else c[i - 49:i + 1].mean() for i in range(len(c))])
            nb = next_below(c, sma)
            for g in got:
                px, k = exit_trade(g["i"], c[g["i"]], g["s"], o, l, c, nb)
                if g["i"] == len(c) - 1:
                    assert g["x"] is None
                    continue
                assert g["x"]["d"] == f"d{k}" and g["x"]["r"] == pytest.approx((px - c[g["i"]]) / (c[g["i"]] - g["s"]))
                seen.add(g["x"]["how"])
        assert {"stop", "ma"} <= seen
        html = _ev(page, "undercutNextHtml({ r: 2.44, how: 'ma', d: '2026-11-04' })")
        assert "→ +2.4R, sold 11/4, under the 50MA" in html
        assert "ATR wide" not in html and "(stop 3.2 ATR wide)" in _ev(page, "undercutNextHtml({ r: 0.02, how: 'now', d: null, w: 3.21 })")
        # a touch from above is no undercut; today's unfinished bar has no outcome
        assert _ev(page, "undercutNext({ d: ['a','b'], o: [1,1], l: [1,1], c: [2,2] }, [{ i: 0, under: false }])") is None
        # an unfinished bar under the 50MA hasn't closed there; a U&R's shown stop beats a same-day tag's low
        b = "(() => { const c = Array(60).fill(10).concat([11, 9.9]); return { d: c.map((_, i) => 'd' + i), o: c, h: c, l: c.map((x, i) => i === 60 ? 9 : x), c }; })()"
        tag = "{ i: 60, kind: 'tag', under: true, pierceLow: 9, stop: null }"
        assert _ev(page, f"[undercutNext({b}, [{tag}]).how, undercutNext({b}, [{tag}], true).how]") == ["ma", "now"]
        r = _ev(page, f"undercutNext({b}, [{tag}, {{ i: 60, kind: 'ur', under: false, pierceLow: 9, stop: 9.5 }}], true).r")
        assert r == pytest.approx(-1.1 / 1.5)
        # the stop's width is in that day's ATR
        w = _ev(page, f"(b => [undercutNext(b, [{tag}]).w, 2 / _wilderAtrSeries(b.h, b.l, b.c)[60]])({b})")
        assert w[0] == pytest.approx(w[1]) and w[0] > 0
        # the chart's own model carries it, and Replay's cut bars hide what came later
        o, h, l, c = _walk(1)  # noqa: E741
        d = [f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(len(c))]
        bars = json.dumps({"d": d, **{k: v.tolist() for k, v in zip("ohlc", (o, h, l, c))}, "v": [1] * len(c)})
        r = _ev(page, """(b => { const next = m => Object.entries(m.nextAt).filter(x => x[1]).map(([k, x]) => [m.d[k], x.d, x.how]);
          const day = b.d[200]; return [next(priceChartView(b, 126)), next(priceChartView(pcCut(b, day), 126)), day]; })(%s)""" % bars)
        assert len(r[0]) > 3 and any(x[1] > r[2] for x in r[0]) and all(x[1] <= r[2] for x in r[1])
    _run(check, _lookup_any)
