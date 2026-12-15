"""BASKET-ETF: scripts/basket_etfs.py (pure fit + payload) and the PWA's basketEtfFit() (Node)."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import basket_etfs as be  # noqa: E402


def _bars(closes, dates, vol=1e6):
    return pd.DataFrame({"close": closes, "volume": [vol] * len(closes)}, index=pd.to_datetime(dates))


def _setup(n=70, seed=1):
    rng = np.random.default_rng(seed)
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-08-03", periods=n)]
    basket_r = rng.normal(0, 0.01, n)
    idx = list(100 * np.cumprod(1 + basket_r))
    twin = 50 * np.cumprod(1 + 1.5 * basket_r)                     # moves 1.5x the basket
    noise = 50 * np.cumprod(1 + rng.normal(0, 0.01, n))            # unrelated
    spy = 50 * np.cumprod(1 + 0.5 * basket_r + rng.normal(0, 0.01, n))
    radar = {"dates": dates, "baskets": {"industry": {"Semis": {"idx": idx}, "Short": {"idx": idx[:5]}}}}
    bars = {"TWIN": _bars(twin, dates), "NOISE": _bars(noise, dates), "SPY": _bars(spy, dates),
            "THIN": _bars(twin, dates, vol=1)}                          # $50/day: dropped
    return radar, bars


def test_fit_recovers_r_and_beta():
    radar, bars = _setup()
    p = be.build_payload(radar, bars, "t", sessions=60, top_n=2)
    semis = p["baskets"]["industry"]["Semis"]
    assert semis["etfs"][0][0] == "TWIN"
    assert semis["etfs"][0][1] == pytest.approx(1.0, abs=1e-6)
    assert semis["etfs"][0][2] == pytest.approx(1.5, abs=1e-2)
    assert [e[0] for e in semis["etfs"]] == ["TWIN", "NOISE"]      # SPY kept out of the list
    assert 0 < semis["spy_r"] < 1
    assert "THIN" not in p["etfs"]                                   # liquidity floor
    assert "Short" not in p["baskets"]["industry"]                   # idx length ≠ dates
    assert p["sessions"] == 60 and p["as_of"] == radar["dates"][-1]


def test_fit_needs_overlap_and_movement():
    s = pd.Series([0.01, -0.01] * 30)
    assert be.fit(s, s.iloc[:10]) is None
    assert be.fit(s, pd.Series([0.0] * 60)) is None
    r, beta = be.fit(s, s * 2)
    assert r == pytest.approx(1.0) and beta == pytest.approx(2.0)


def test_empty_radar():
    p = be.build_payload({"dates": [], "baskets": {}}, {}, "t")
    assert p["baskets"] == {} and p["as_of"] is None


_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('    function basketEtfFit('); const j = s.indexOf('    // One block: the basket', i);
const fit = eval('const BASKET_ETF_MIN_R = 0.8;' + s.slice(i, j) + ';basketEtfFit');
const [data, kind, name] = JSON.parse(process.argv[2]);
console.log(JSON.stringify(fit(data, kind, name)));
"""


def _js(data, kind, name):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(ROOT / "docs" / "index.html"),
                        json.dumps([data, kind, name])], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_pwa_fit_filters_by_floor_and_spy():
    data = {"sessions": 60, "as_of": "2026-12-14", "etfs": {"SMH": {"r1m": 3.2}},
            "baskets": {"industry": {
                "Semis": {"spy_r": 0.84, "etfs": [["SMH", 0.99, 1.1], ["XLK", 0.83, 0.7], ["QQQ", 0.9, 0.5]]},
                "Banks": {"spy_r": 0.9, "etfs": [["KRE", 0.85, 1.0]]}}}}
    f = _js(data, "industry", "Semis")
    assert [e["t"] for e in f["etfs"]] == ["SMH", "QQQ"]   # XLK under SPY's r; order kept
    assert f["etfs"][0]["r1m"] == 3.2 and f["spyR"] == 0.84
    assert _js(data, "industry", "Banks") is None           # below SPY → nothing listed
    assert _js(data, "theme", "Semis") is None
    assert _js(None, "industry", "Semis") is None
