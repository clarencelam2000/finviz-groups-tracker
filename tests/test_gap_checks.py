"""GAP-CHECKS (2026-12-30): the gap trade's three evening-before checks (scripts/gap_checks.py), the study behind them (scripts/analyze_gap_filters.py) and the numbers the app shows."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import analyze_gap_filters as gf  # noqa: E402
import analyze_live_labels as ll  # noqa: E402
import edge_board as eb  # noqa: E402
import gap_checks as gc  # noqa: E402

DAYS = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2026-01-05", periods=84)]


def _q(vals):
    return gc.qqq_read(pd.Series(vals, pd.bdate_range("2025-01-01", periods=len(vals)), dtype=float))


def test_the_rules_are_the_studys():
    assert (gc.ZONE_LOW, gc.ZONE_HIGH) == (-gf.ZONE[1], -gf.ZONE[0]) and (gc.NEAR_ATR, gc.ETF_MAX, gc.EXT_MAX, gc.ETFS) == (gf.NEAR, gf.ETF_MAX, ll.EXT_MAX, gf.ETFS)
    assert gc.NEAR_ATR == eb.GAP_NEAR_ATR
    Z = pd.DataFrame({"qqq_dd": [-4, -15, -3.9, -15.1, -10], "ext_app": [2, .1, 2.1, 1, 1], "etf_ext50": [7, 7.1, -3, 0, np.nan]})
    want = gf.checks(Z).astype(int).to_numpy().tolist()
    zone = [gc.ZONE_LOW <= -x <= gc.ZONE_HIGH for x in Z.qqq_dd]
    assert [gc.checks(z, e, None if np.isnan(x) else x) for z, e, x in zip(zone, Z.ext_app, Z.etf_ext50)] == want


def test_the_study_measures_distance_as_the_radar_does():
    """The nightly job reads the radar's plain 14-day ATR; the library's ext_s50 uses Wilder's, which moved 4% of trades across the limit."""
    src = (ROOT / "scripts" / "analyze_gap_filters.py").read_text()
    assert '"ext_app"' in src and "Z.ext_app <= near" in src and "rolling(14, min_periods=14).mean()" in (ROOT / "scripts" / "analyze_live_labels.py").read_text()


def test_qqq_read():
    up = [100.0] * 100
    assert _q(up + [97])["zone"] is False
    r = _q(up + [90, 91])
    assert (r["below"], r["zone"], r["out"], r["on_sessions"]) == (9.0, True, False, 2)
    r = _q(up + [80, 88])
    assert (r["worst"], r["zone"], r["out"], r["on_sessions"], r["last_on"]) == (20.0, True, True, 1, None)
    r = _q(up + [90, 91, 99])
    assert r["zone"] is False and r["on_sessions"] == 0 and r["last_on"]["start"] < r["last_on"]["end"]
    assert _q(up + [80] + [88] * 61)["out"] is False        # the drop is out of the 60 sessions


def test_closest_etf():
    rng = np.random.default_rng(1)
    a, b = rng.normal(0, .01, 83), rng.normal(0, .01, 83)
    px = lambda m: np.r_[100, 100 * np.cumprod(1 + m)]  # noqa: E731
    E = {"AAA": px(a), "BBB": px(b), "GAP": np.r_[px(a)[:-1], np.nan]}
    assert gc.closest_etf(px(b * 2), E)[0] == "BBB"
    assert gc.closest_etf(np.r_[np.nan, px(b)[1:]], E)[0] == "BBB"          # only the last 61 closes matter
    assert gc.closest_etf(np.r_[px(b)[:-1], np.nan], E) is None and gc.closest_etf(px(b)[:50], E) is None and gc.closest_etf(np.full(84, 5.0), E) is None


def _build(**kw):
    rng = np.random.default_rng(2)
    p = 100 * np.cumprod(1 + rng.normal(0, .01, 84))
    board = {"as_of": DAYS[-1], "dates": DAYS, "etfs": {"XLK": {"c": list(p)}}}
    stack = {"date": DAYS[-1], "names": {"NEAR": {"ext": 1.0}, "UP": {"ext": 3.0}, "FAR": {"ext": 4.1}, "UNDER": {"ext": -.1}, "NONE": {"ext": None}, "NEW": {"ext": 1.0}}}
    c = pd.Series(p * 2, pd.to_datetime(DAYS))
    q = pd.Series([100.0] * 83 + [90.0], pd.to_datetime(DAYS))
    return gc.build({**stack, **kw}, {t: c for t in ("NEAR", "UP", "FAR", "UNDER")}, board, q, "now")


def test_build_keeps_the_studys_range_and_refuses_mixed_dates():
    out = _build()
    assert set(out["names"]) == {"NEAR", "UP", "NEW"} and out["names"]["NEAR"]["etf"] == "XLK" and out["names"]["NEAR"]["k"][:2] == [1, 1] and out["names"]["UP"]["k"][1] == 0
    assert out["names"]["NEW"]["etf"] is None and out["names"]["NEW"]["k"][2] == 1
    assert all(v["n"] == sum(v["k"]) for v in out["names"].values()) and all(len(r) == len(gc.COLS) for r in gc.rows(out))
    with pytest.raises(ValueError):
        _build(date=DAYS[-2])


def test_the_log_is_append_only(tmp_path):
    p, rows = tmp_path / "g.csv", gc.rows(_build())
    assert gc.append(p, rows) == 3
    first = p.read_text()
    assert gc.append(p, rows) == 0 and p.read_text() == first
    assert gc.append(p, [["2027-01-04", *rows[0][1:]]]) == 1 and p.read_text().startswith(first)


def test_running_r_is_open_profit_then_the_result():
    c = np.array([9, 10, 11, 12, 13.0])
    assert gf.running_r(c, 10, 2, 1, 2, -1, 5)[:4].tolist() == [0, .5, -1, -1] and np.isnan(gf.running_r(c, 10, 2, 1, 2, -1, 5)[4])


def test_ladder_luck_tells_a_ladder_from_noise():
    d = pd.DataFrame({"date": pd.date_range("2018-01-01", periods=3000)})
    n = pd.Series(np.arange(3000) % 4)
    e = np.random.default_rng(0).normal(0, 1, 3000)
    assert gf.ladder_luck(d.assign(gap_r=n * .5 + e), n, 500)["quarter"] < .01 and gf.ladder_luck(d.assign(gap_r=e), n, 500)["quarter"] > .02


def test_the_app_shows_the_studys_numbers():
    src = (ROOT / "docs" / "index.html").read_text()
    r = json.loads((ROOT / "knowledge" / "gap_filters" / "results.json").read_text())
    q = [r[f"top30_{w}"] for w in ("pub", "early", "first")]
    block = re.sub(r"\s+", " ", src[src.index("const GAP_CHECKS_TESTED = {"):src.index("// Pure: gap_checks.json")])
    f = lambda v: f"{v:.2f}"  # noqa: E731
    row = lambda v: "[" + ", ".join(map(f, v)) + "]"  # noqa: E731
    for app, z in (("on", "in"), ("off", "out")):
        cells = [[x["cells"][z][i] for x in q] for i in range(3)]
        assert f"{app}: [" + ", ".join(f"{{ r: {f(a['R'])}, x20: {f(a['ex2020'])}, r0: {f(b['R'])}, r02: {f(c['R'])}, n: {a['n']}, win: {a['win'] * 100:.0f}, aw: {a['aw']:.1f} }}" for a, b, c in cells) + "]" in block
    assert f"x20: {row(q[0]['zone_ex2020'])}" in block
    for k, v in (("on", "yes"), ("off", "no")):
        assert f"{k}: {row(x['rules']['zone'][v]['R'] for x in q)}" in block
        assert all(row(x[t]["zone"][v == "no"]["R"] for x in q) in block for t in ("break", "undercut"))
    assert f"all: {row(x['all']['R'] for x in q)}" in block and all(row(x["depth"][d]["R"] for x in q) in block for d in q[0]["depth"])
    for k, name in (("out", "zone, climbing out (was 15%+ down within 60 sessions)"), ("fresh", "zone, not deeper than 15% in 60 sessions")):
        c = r["conditions"][name]
        assert f"{k}: {row([c[f'top30_{w}'][0] for w in ('pub', 'early', 'first')] + [c['top30_all'][0], c['top30_all_x2020'][0]])}" in block
    assert f"zone: [{gc.ZONE_LOW:.0f}, {gc.ZONE_HIGH:.0f}], near: {gc.NEAR_ATR:.0f}, etf: {gc.ETF_MAX:.0f}, max: {gc.EXT_MAX:.0f}" in block
    years = {**q[0]["years"], **q[1]["years"], **q[2]["years"]}
    assert f"years: [{sum(b[0] > a[0] for a, b in years.values())}, {len(years)}]" in block


def test_the_app_keeps_evenings_in_and_out_of_the_zone_apart():
    """2 of 3 made +0.56R in the zone and +0.01R outside it, so one number for both would mislead on every evening."""
    src = (ROOT / "docs" / "index.html").read_text()
    js = src[src.index("const GAP_CHECKS_TESTED = {"):src.index("// Pure: gap_checks.json")]
    out = subprocess.run(["node", "-e", js + "console.log(JSON.stringify([gapCell(3, true).r, gapCell(2, true).r, gapCell(1, true).r, gapCell(2, false).r, gapCell(0, false).r]))"], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [0.67, 0.56, -0.02, 0.01, -0.16]
    assert src.count("state.gapChecks = null;") == 1        # pull-to-refresh reloads the file
