"""GAP-PREOPEN: the day reader, the pre-market reads and the 9:35 cost."""
import json
from datetime import datetime, timedelta
from pathlib import Path

import scripts.analyze_premarket_open as po

ROOT = Path(__file__).resolve().parents[1]


def _payload(days, splits=None):
    """days: [(open, high, low, close, pre-market price or None)]; flat 5-minute bars from 9:30."""
    ts, q = [], {k: [] for k in ("open", "high", "low", "close")}
    d0 = datetime(2026, 11, 2, tzinfo=po.ET)
    for i, (o, h, lo, c, pre) in enumerate(days):
        d = d0 + timedelta(days=i)
        bars = [(9, 10, pre, pre, pre, pre)] if pre else []
        bars += [(9 + (30 + 5 * k) // 60, (30 + 5 * k) % 60, o, h if k == 1 else o, lo if k == 1 else o, c if k == 39 else o) for k in range(40)]
        for hh, mm, *v in bars:
            ts.append(int(d.replace(hour=hh, minute=mm).timestamp()))
            for key, x in zip(q, v):
                q[key].append(x)
    return {"chart": {"result": [{"timestamp": ts, "indicators": {"quote": [q]}, "events": {"splits": splits} if splits else {}}]}}


def test_rows_and_reads():
    days = [(100, 102, 98, 100, None)] * 16 + [(103, 104, 101, 103, 102.6), (103, 105, 102, 103, 104.5)]   # gap over 102 seen at 9:20; then a pre-market poke that failed
    rows = po.rows_of("A", _payload(days))
    assert [r["o"] > r["hi"] for r in rows[-2:]] == [True, False]
    r = po.reads(rows)
    assert r["9:20"]["over"] == 2 and r["9:20"]["opened_over"] == 0.5 and r["9:20"]["caught"] == 1.0
    assert r["9:00"]["over"] == 0                      # the 9:10 bar isn't known at 9:00
    assert po.later(rows)["n"] == 1 and po.later(rows)["mean_r"] == 0
    assert po.rows_of("A", _payload(days, splits={"1": {}})) == [] and po.later([]) == {"n": 0}


def test_the_guide_and_card_quote_the_saved_results():
    d = json.loads((ROOT / "knowledge/gap_preopen/results.json").read_text())
    app = (ROOT / "docs/index.html").read_text()
    a = d["reads"]["calm"]["9:20"]                     # the bell sends calm names, so their numbers are quoted
    assert f"{a['opened_over']:.0%} of the time, {a['opened_over_far']:.0%} when 0.5% or more over" in app
    assert f"calm names paid {d['at_935']['calm']['mean_r']:.2f}R more on average" in app


def test_the_push_minutes_are_ticks_of_the_cron_and_the_branch_is_the_apps():
    src, toml = (ROOT / "worker-positions/src/gapPush.js").read_text(), (ROOT / "worker-positions/wrangler.toml").read_text()
    assert '"*/5 13-21 * * MON-FRI"' in toml and "GAP_PRE_MIN = 9 * 60 + 20" in src and "GAP_OPEN_MIN = 9 * 60 + 35" in src
    app = (ROOT / "docs/index.html").read_text()
    branch = app.split("const BRANCH = '")[1].split("'")[0]
    assert f"/{branch}/data/themes/radar_waves.json" in src and all(k in app for k in ("gapcalm: { g: 'g'", "gapbig: { g: 'g'"))
