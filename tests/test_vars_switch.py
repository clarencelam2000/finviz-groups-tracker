"""VARS-SWITCH (2026-12-29): the nightly big-company switch (scripts/vars_switch.py), its history file and the app's numbers against the study."""
import csv
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import vars_switch as vs  # noqa: E402
KV = ROOT / "knowledge" / "vars_rs"


def test_thirds_keep_the_gates_and_split_by_days():
    cnt = pd.Series({"A": 90, "B": 80, "C": 70, "D": 60, "E": 50, "F": 40, "SMALL": 99, "LOWRS": 99})
    rs = pd.Series({k: 95 for k in cnt.index} | {"LOWRS": 80})
    px, dv = pd.Series({k: 50.0 for k in cnt.index}), pd.Series({k: 1e8 for k in cnt.index})
    cap = pd.Series({k: 9000.0 for k in cnt.index} | {"SMALL": 4000.0})
    th = vs.thirds(cnt, rs, px, dv, cap)
    assert "SMALL" not in th and "LOWRS" not in th
    assert th.to_dict() == {"A": 3, "B": 3, "C": 2, "D": 2, "E": 1, "F": 1}


def test_state_and_percentile():
    assert vs.state_of(0.5, 1.0) == "on" and vs.state_of(0.2, 1.0) == "fading" and vs.state_of(0.5, -1) == "fading"
    assert vs.state_of(0.2, -0.1) == "off" and vs.state_of(None, 1.0) is None
    assert vs.state_of(1 / 3, 0.0001) == "on" and vs.state_of(0.9, 0.0) == "fading"   # the lines: low third under 1/3, fast above 0
    assert vs.pct_of_past(5, pd.Series([1, 2, 3, 10])) == 0.75 and vs.pct_of_past(None, pd.Series([1])) is None


def _market(n=520, k=60, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2024-01-02", periods=n)
    r = rng.normal(0.0005, 0.02, (n, k))
    C = pd.DataFrame(100 * np.exp(np.cumsum(r, 0)), index=idx, columns=[f"S{i}" for i in range(k)])
    H, L = C * 1.01, C * 0.99
    V = pd.DataFrame(1e6, index=idx, columns=C.columns)
    return C, H, L, V


def test_mega_is_cap_weighted_minus_equal_weighted():
    C, H, L, V = _market()
    d = C.index[-1]
    grow = C.iloc[-1] / C.iloc[-127]
    mc = {t: 2000 * grow[t] for t in C.columns}                       # equal caps when the window began (tonight's cap ÷ its growth)
    m, n = vs.mega(C, V, mc, d)
    assert n == 60 and abs(m) < 1e-9                                   # equal caps: no gap
    big = C.columns[grow.argmax()]
    mc[big] *= 1000                                              # the best stock is huge
    m2, _ = vs.mega(C, V, mc, d)
    assert m2 > 1


def test_fast_record_on_a_made_up_market():
    C, H, L, V = _market()
    rs = pd.DataFrame(95.0, index=C.index, columns=C.columns)
    bench = pd.DataFrame({"close": C.mean(axis=1), "high": C.mean(axis=1) * 1.01, "low": C.mean(axis=1) * 0.99})
    mc = {t: 9000 for t in C.columns}
    f = vs.fast(C, H, L, V, rs, mc, bench, C.index[-1])
    assert f is not None and f[1] == len(vs.VS_FAST_OFFSETS) and np.isfinite(f[0])
    b = vs.block(C, H, L, V, rs, mc, bench, C.index[-1], pd.DataFrame({"date": pd.to_datetime(["2020-01-03"] * 3), "mega": [-1, 0, 1], "fast": [-1, 0, 1]}))
    assert b["state"] in ("on", "fading", "off") and b["n_big"] == 60 and set(b["big"].values()) == {1, 2, 3}
    assert vs.block(C, H, L, V, rs, {}, bench, C.index[-1], None) is None


def test_log_is_append_only(tmp_path):
    p = tmp_path / "s.csv"
    b = {"date": "2026-12-29", "state": "fading", "mega": 3.0, "p_mega": 0.8, "fast": -0.2, "p_fast": 0.3, "lists": 13, "n_big": 3,
         "big": {"AAA": 3, "BBB": 1, "CCC": 3}}
    assert vs.append_log(b, p) == 1 and vs.append_log(b, p) == 0
    rows = list(csv.DictReader(p.open()))
    assert rows[0]["top"] == "AAA CCC" and list(rows[0]) == vs.VS_COLS


def test_history_is_the_study_weekly_table():
    h = pd.read_csv(vs.VS_HISTORY)
    w = pd.read_csv(KV / "regime_weekly.csv", index_col=0).dropna(subset=["mega"])
    assert len(h) == len(w) and np.allclose(h.mega, w.mega.round(3), atol=1e-3)
    assert np.allclose(h.fast.dropna(), w.trail63.dropna().round(3), atol=1e-3)
    assert h.date.is_monotonic_increasing and h.date.iloc[0] < "2005" and h.date.iloc[-1] >= "2026-12"


def test_app_numbers_are_the_studys():
    html = (ROOT / "docs" / "index.html").read_text()
    m = re.search(r"const VARS_SWITCH_HISTORY = (\{.*?\}) \};", html, re.S)
    js = re.sub(r"(\w+):", r'"\1":', m.group(1) + " }").replace("null", "null")
    H = json.loads(js)
    E = pd.read_csv(KV / "switch_entries.csv")
    for st in ("on", "fading", "off"):
        a = E[(E.state == st) & (E.era == "all")].iloc[0]
        old = E[(E.state == st) & (E.era == "2003-23")].iloc[0]
        assert H[st]["gap"] == round(a.weekly_gap_126, 1) and H[st]["gapOld"] == round(old.weekly_gap_126, 1)
        assert H[st]["share"] == round(a.share_of_sessions)
    for st in ("on", "fading"):
        new = E[(E.state == st) & (E.era == "2024-26")].iloc[0]
        assert H[st]["gapNew"] == round(new.weekly_gap_126, 1)
        assert H[st]["top"] == round(new.break_top, 2) and H[st]["bottom"] == round(new.break_bottom, 2)
    off = E[(E.state == "off") & (E.era == "2003-23")].iloc[0]
    assert H["off"]["top"] == round(off.break_top, 2) and H["off"]["bottom"] == round(off.break_bottom, 2)
    S = pd.read_csv(KV / "switch_sleeve.csv").set_index("rule")
    s, q = S.loc["always"], S.loc["QQQ"]
    assert H["sleeve"] == {"all": round(s.cagr, 1), "old": round(s.c03_23, 1), "recent": round(s.c24_26, 1), "qqq": round(q.cagr, 1),
                           "qqqOld": round(q.c03_23, 1), "qqqRecent": round(q.c24_26, 1), "dd": round(s.dd, 1), "qqqDd": round(q.dd, 1)}
    lab = {x["id"]: x for x in json.loads((ROOT / "data" / "research" / "lab.json").read_text())["sections"]}["vars-switch"]
    assert lab["chart"]["values"] == [H["on"]["gap"], H["fading"]["gap"], H["off"]["gap"]]


def test_switch_line_has_a_slot_on_picks_watchlist_and_positions():
    html = (ROOT / "docs" / "index.html").read_text()
    for slot, tab in (("picks-vars-switch", "picks"), ("morning-vars-switch", "morning"), ("positions-vars-switch", "positions")):
        assert f'<div id="{slot}"></div>' in html and f"renderVarsSwitchSlot('{slot}', '{tab}')" in html
