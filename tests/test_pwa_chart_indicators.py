"""CHART-IND (2026-12-21): pure helpers behind the price chart's RSI / MACD panels and the
ATR-from-50MA read and yellow dots (rsiSeries / macdSeries / ext50Series in docs/index.html),
run in node."""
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
const cst = s.match(/const RSI_PERIOD = [^;]+;/)[0].replace('const ', 'var ');
eval(cst + ['_setupEmaSeries', '_setupSma', '_wilderAtrSeries', 'rsiSeries', 'macdSeries', 'ext50Series'].map(grab).join('\n'));
const [fn, args] = JSON.parse(process.argv[2]);
const out = ({ rsiSeries, macdSeries, ext50Series })[fn](...args);
process.stdout.write(JSON.stringify({ out, dot: EXT50_DOT_ATR }));
"""


def _run(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)])],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_rsi_null_until_period_then_bounds():
    up = [float(i) for i in range(30)]
    out = _run("rsiSeries", up)["out"]
    assert out[:14] == [None] * 14 and out[14] == 100
    flat = _run("rsiSeries", [5.0] * 20)["out"]
    assert flat[14] == 50
    down = _run("rsiSeries", [float(30 - i) for i in range(30)])["out"]
    assert down[-1] == 0


def test_rsi_matches_wilder_reference():
    # Wilder's textbook closes; RSI(14) on the 15th close ≈ 70.53 (StockCharts example).
    c = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08, 45.89, 46.03,
         45.61, 46.28, 46.28, 46.00]
    out = _run("rsiSeries", c)["out"]
    assert abs(out[14] - 70.53) < 0.1 and abs(out[15] - 66.32) < 0.1


def test_macd_warmup_and_hist():
    c = [100 + i * 0.5 for i in range(60)]
    o = _run("macdSeries", c)["out"]
    assert o["macd"][24] is None and o["macd"][25] is not None
    assert o["signal"][32] is None and o["signal"][33] is not None
    assert abs(o["hist"][59] - (o["macd"][59] - o["signal"][59])) < 1e-9
    assert o["macd"][59] > 0   # rising closes → fast EMA above slow


def test_ext50_null_without_sma_and_flags_big_extension():
    n = 70
    c = [100.0] * 60 + [100.0 + 10 * (i + 1) for i in range(10)]
    h = [x + 1 for x in c]
    l = [x - 1 for x in c]
    r = _run("ext50Series", h, l, c)
    out = r["out"]
    assert out[48] is None and out[49] is not None
    assert abs(out[49]) < 1e-9          # flat price sits on its 50SMA
    assert out[-1] >= r["dot"]          # a fast leg reads many ATR above the 50SMA
    assert len(out) == n
