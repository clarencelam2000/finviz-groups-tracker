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


def test_tracks_reverse_list_and_kind():
    radar, bars = _setup()
    radar["baskets"]["industry"]["Copy"] = {"idx": radar["baskets"]["industry"]["Semis"]["idx"]}
    p = be.build_payload(radar, bars, "t", sessions=60)
    tw = p["etfs"]["TWIN"]["tracks"]
    assert [t[1] for t in tw] == ["Copy", "Semis"]                  # r ties → by name
    assert tw[0][0] == "industry" and tw[0][2] == pytest.approx(1.0)
    assert "tracks" not in p["etfs"]["SPY"]                          # the market isn't listed
    noise = [t[1] for t in p["etfs"]["NOISE"].get("tracks", [])]
    assert "Semis" not in noise                                      # fits worse than SPY → left out
    assert p["etfs"]["TWIN"]["kind"] is None                          # not in ETF_GROUPS
    assert p["schema"] == 2


def test_equal_fit_goes_to_the_more_traded_etf():
    radar, bars = _setup()
    bars["BIG"] = _bars(bars["TWIN"]["close"].tolist(), bars["TWIN"].index, vol=1e8)
    p = be.build_payload(radar, bars, "t", sessions=60, top_n=2)
    assert [e[0] for e in p["baskets"]["industry"]["Semis"]["etfs"]] == ["BIG", "TWIN"]


def test_etf_kinds_cover_the_universe_once():
    assert len(be.ETF_UNIVERSE) == len(set(be.ETF_UNIVERSE)) > 200
    assert set(be.ETF_KIND.values()) == set(be.ETF_GROUPS)
    assert be.ETF_KIND["SPY"] == "market" and be.ETF_KIND["XLK"] == "sector"
    assert be.ETF_KIND["SMH"] == "industry" and be.ETF_KIND["GLD"] == "commodity"


def test_trend_facts():
    up = pd.Series(np.linspace(50, 100, 260))
    f = be.trend_facts(up)
    assert f == {"a21": 1, "a50": 1, "a200": 1, "h52": 0.0}
    down = pd.Series(np.r_[np.linspace(50, 100, 240), np.linspace(100, 95, 20)])
    f = be.trend_facts(down)
    assert f["a21"] == 0 and f["a50"] == 0 and f["a200"] == 1 and f["h52"] == pytest.approx(5.0)
    short = be.trend_facts(pd.Series([10.0, 11.0, np.nan, 12.0]))
    assert short == {"a21": None, "a50": None, "a200": None, "h52": 0.0}


def test_build_board():
    radar, bars = _setup(n=100)
    b = be.build_board(bars, "t", names={"TWIN": "Twin Fund"}, sessions=84)
    assert b["dates"] == [d.strftime("%Y-%m-%d") for d in bars["SPY"].index[-84:]]
    assert b["as_of"] == b["dates"][-1] and b["market"] == "SPY"
    assert set(b["etfs"]) == {"TWIN", "NOISE", "SPY"}                # THIN under the floor
    tw = b["etfs"]["TWIN"]
    assert tw["name"] == "Twin Fund" and len(tw["c"]) == 84
    assert tw["c"][-1] == pytest.approx(bars["TWIN"]["close"].iloc[-1], rel=1e-4)
    assert {"a21", "a50", "a200", "h52", "dv", "kind", "rsl", "rse"} <= set(tw)
    assert tw["rsl"] is None                                           # 100 bars < BOARD_RS_MIN_BARS
    assert "rsl" not in b["etfs"]["SPY"]
    # A missing session stays aligned as None.
    gap = bars["NOISE"].drop(bars["NOISE"].index[-3])
    b2 = be.build_board({"SPY": bars["SPY"], "NOISE": gap}, "t", sessions=5)
    assert b2["etfs"]["NOISE"]["c"][2] is None and b2["etfs"]["NOISE"]["c"][-1] is not None
    assert be.build_board({}, "t")["etfs"] == {}


def test_fund_name():
    p = {"chart": {"result": [{"meta": {"longName": " VanEck Semiconductor ETF ", "shortName": "x"}}]}}
    assert be.fund_name(p) == "VanEck Semiconductor ETF"
    assert be.fund_name({"chart": {"result": [{"meta": {"shortName": "Short"}}]}}) == "Short"
    assert be.fund_name({}) is None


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


def test_rs_facts_line_high_and_ema():
    idx = pd.date_range("2025-01-01", periods=260, freq="B")
    spy = pd.Series(100.0, index=idx)
    up = pd.Series(np.linspace(50, 80, 260), index=idx)              # beats a flat SPY every day
    assert be.rs_facts(up, spy) == {"rsl": 0.0, "rse": 1}
    dip = up.copy(); dip.iloc[-5:] = 70.0                              # line falls back under its high
    f = be.rs_facts(dip, spy)
    assert f["rsl"] == pytest.approx((1 - 70 / up.iloc[-6]) * 100, abs=0.1) and f["rse"] == 0
    # just under the high never rounds to 0 (0 means at a high)
    near = up.copy(); near.iloc[-1] = up.iloc[-2] * 0.9999
    assert be.rs_facts(near, spy)["rsl"] == 0.1
    # too short, no benchmark, benchmark missing days → skipped, not NaN
    assert be.rs_facts(up.tail(150), spy) == {"rsl": None, "rse": None}
    assert be.rs_facts(up, None) == {"rsl": None, "rse": None}
    holes = spy.copy(); holes.iloc[::10] = np.nan
    assert be.rs_facts(up, holes)["rsl"] == 0.0


def test_build_board_rs_facts_vs_spy():
    radar, bars = _setup(n=260)
    b = be.build_board(bars, "t", sessions=84)
    tw = b["etfs"]["TWIN"]
    assert tw["rsl"] is not None and tw["rse"] in (0, 1)
    assert "rsl" not in b["etfs"]["SPY"] and b["schema"] == 2
