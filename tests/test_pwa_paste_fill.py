"""POS-PASTE-FILL (2026-12-19): parseBrokerFill on text copied from the owner's Fidelity
screenshots (Activity detail, Activity list line, order preview). Pure, run in Node."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

HTML = Path(__file__).resolve().parent.parent / "docs" / "index.html"
_HARNESS = r"""
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const c = src.indexOf('const PASTE_MONTHS');
const i = src.indexOf('\n    function parseBrokerFill(');
const j = src.indexOf('\n    }\n', i);
const fn = eval(src.slice(c, src.indexOf('\n', c)) + src.slice(i, j + 7) + ';parseBrokerFill');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(fn)));
"""


def _run(texts):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(HTML), json.dumps(texts)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


DETAIL_BUY = """YOU BOUGHT LIFESTANCE HEALTH GROUP INC COM (LFST) (Cash) -$1,564.16
Date Dec-18-2026
Symbol LFST
Symbol Description LIFESTANCE HEALTH GROUP INC COM
Type Cash
Shares 104
Price $15.04
Amount -$1,564.16
Settlement Date Dec-21-2026"""

DETAIL_SELL = """YOU SOLD TESLA INC COM (TSLA) (Cash) +$1,380.47
Date
Dec-11-2026
Symbol
TSLA
Shares
-4
Price
$345.12
Fees
$0.03"""

LIST_LINE = "YOU BOUGHT API GROUP CORP COM STK (APG) (Cash) -$2,694.83"
PREVIEW = "Buy 59 shares of APG\nAPG $45.67 x 100.0 (FINY)\nApi Group +0.70 (+1.56%)"


def test_fidelity_samples():
    a, b, c, d, e = _run([DETAIL_BUY, DETAIL_SELL, LIST_LINE, PREVIEW, "hello world"])
    assert a == {"side": "buy", "ticker": "LFST", "qty": 104, "price": 15.04, "date": "2026-12-18"}
    assert b == {"side": "sell", "ticker": "TSLA", "qty": 4, "price": 345.12, "date": "2026-12-11"}
    assert c["ticker"] == "APG" and c["side"] == "buy" and c["qty"] is None
    # A preview's quote is not a fill: no price.
    assert d == {"side": "buy", "ticker": "APG", "qty": 59, "price": None, "date": None}
    assert e is None
