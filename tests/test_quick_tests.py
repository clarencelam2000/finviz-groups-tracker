"""QUICK-TESTS: the trade rule and triggers, by hand-made bars through the app's own code; and the nightly file's helpers."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import quick_tests as qt  # noqa: E402

_JS = (ROOT / "scripts" / "quick_tests.js").read_text()


def _core(expr):
    """Evaluate `expr` with the lifted app code in scope (Q)."""
    head = _JS.split("const out = {")[0].replace("process.argv[2]", "'1'").replace("process.argv[3]", "null").replace("__dirname", json.dumps(str(ROOT / "scripts")))
    head = head.replace("#!/usr/bin/env node\n", "").replace("qtTrades, qtSum", "qtTrades, qtSum, qtTrade")
    r = subprocess.run(["node", "-e", f"{head}\nconsole.log(JSON.stringify({expr}));"], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _x(o, h, l, c, s50, atr=1.0):
    n = len(c)
    return json.dumps({"d": [str(i) for i in range(n)], "o": o, "h": h, "l": l, "c": c, "s50": s50, "atr": [atr] * n})


def _near(a, b):
    return abs(a - b) < 1e-9


def test_stop_ma_exit_and_costs():
    # bought at 10 + 0.02, stop 9 - 0.02: risk 1.04
    x = _x([10, 10, 10, 13], [10, 12, 14, 13], [9, 9.5, 10, 11], [10, 12, 14, 11], [9, 10, 11, 12])
    t = _core(f"Q.qtTrade({x}, 0, 'day')")
    assert (t["k"], t["how"]) == (3, "ma") and _near(t["r"], (11 - 0.02 - 10.02) / 1.04)
    gap = _x([10, 8], [10, 8], [9, 7], [10, 7.5], [9, 9])
    t = _core(f"Q.qtTrade({gap}, 0, 'day')")
    assert t["how"] == "stop" and _near(t["r"], (8 - 0.02 - 10.02) / 1.04)          # a gap under the stop fills at the open


def test_ma_exit_waits_for_a_close_above_it():
    # under the 50MA at the buy: closes under it don't sell until one close was above
    x = _x([10] * 5, [13] * 5, [9, 9.5, 9.5, 9.5, 9.5], [10, 10.5, 12, 10.6, 12], [11] * 5)
    t = _core(f"Q.qtTrade({x}, 0, 'day')")
    assert (t["k"], t["how"]) == (3, "ma")


def test_prior_days_low_is_the_lower_of_the_two():
    b = lambda lows: _x([10, 10, 10], [11] * 3, lows, [10, 10, 10], [5] * 3)  # noqa: E731
    r = lambda lows, s: _core(f"Q.qtTrade({b(lows)}, 1, '{s}')")  # noqa: E731
    assert r([8, 9, 8.5], "day")["how"] == "stop" and r([8, 9, 8.5], "pdl")["how"] == "now"
    assert r([9.5, 9, 8.5], "pdl") == r([9.5, 9, 8.5], "day")                       # the day undercut the prior low: its own low
    assert r([8, 10, 9], "day") is None                                            # closed on its low: no room for a stop
    assert _core(f"Q.qtTrade({b([8, 9, 8.5])}, 2, 'day')") is None                  # no session since


def test_triggers_fire_once_on_their_day():
    c = [100.0] * 80 + [90] * 5 + [101] + [102] * 3
    b = json.dumps({"d": [f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(len(c))], "o": c, "h": c, "l": [v - 1 for v in c], "c": c, "v": [1] * len(c)})
    sig = _core(f"Q.qtRead({b}, null).sig")
    assert sig["c50"] == sig["r9"] == [85] and sig["rs21"] == []
    c2 = [100.0 + i for i in range(80)]
    low = [v - 1 for v in c2]
    low[70] = 100
    b2 = json.dumps({"d": [str(i) for i in range(80)], "o": c2, "h": c2, "l": low, "c": c2, "v": [1] * 80})
    s2 = _core(f"Q.qtRead({b2}, null).sig")
    assert s2["u21"] == s2["u50"] == [70]


def test_each_trigger_says_from_when_it_can_fire():
    c = [100.0 + i % 7 for i in range(120)]
    b = json.dumps({"d": [str(i) for i in range(120)], "o": c, "h": c, "l": c, "c": c, "v": [1] * 120})
    r = _core(f"Q.qtRead({b}, null).ready")
    assert r["s50_200"] == r["rs21"] == -1 and r["c50"] == 50 and r["e21_50"] == 63      # 200MA and SPY missing; 50 closes; 63 for an EMA


def test_a_short_cache_keeps_the_five_year_block(tmp_path, monkeypatch, capsys):
    idx = pd.bdate_range("2025-01-01", periods=500).date
    df = pd.DataFrame({k: [1.0] * 500 for k in ("open", "high", "low", "close", "volume")}, index=idx)
    monkeypatch.setattr(qt.tr, "bars_from_chart", lambda p: df)
    monkeypatch.setattr(qt.tr, "drop_unsettled", lambda d, now: d)
    (tmp_path / "SPY.json").write_text("{}")
    monkeypatch.setattr(sys, "argv", ["x", "--bars-cache", str(tmp_path), "--years", "5", "--out", str(tmp_path / "o.json")])
    assert qt.main() == 1 and not (tmp_path / "o.json").exists() and "file kept" in capsys.readouterr().out


def test_sums():
    assert _core("Q.qtSum([{r: 2, how: 'ma'}, {r: -1, how: 'stop'}, null, {r: 0.5, how: 'now'}])") == [3, 2, 1.5, 1, 2.5]


def test_file_helpers_and_shape():
    assert qt.merged({"schema": 1, "years": {"5": 1, "1": 2}}, {"years": {"1": 3}}) == {"schema": 1, "years": {"5": 1, "1": 3}}
    df = pd.DataFrame({"open": [1.0], "high": [2.0], "low": [float("nan")], "close": [1.5], "volume": [10.0]}, index=["2026-12-28"])
    assert json.loads(qt.line_of("A", df, 5)) == {"t": "A", "d": ["2026-12-28"], "o": [1.0], "h": [2.0], "l": [None], "c": [1.5], "v": [10.0]}
    assert not qt.liquid(df)
    d = json.loads(qt.OUT.read_text())
    ids = set(re.findall(r"\['(\w+)', '", (ROOT / "docs/index.html").read_text().split("const QT_TRIGGERS = [")[1].split("\n    ];")[0])) | {"any"}
    for y in ("1", "5"):
        assert d["years"][y]["stocks"] >= qt.MIN_STOCKS and all(set(d["years"][y][s]) == ids for s in ("day", "pdl"))
