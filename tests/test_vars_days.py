"""VARS-DAYS (scripts/vars_days.py): the count, tonight's ranks, the log, and the app's tested numbers against the study's saved tables."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import vars_days as vd  # noqa: E402

DAYS = pd.bdate_range("2025-01-01", periods=300)
FIELDS = ("close", "high", "low")


def _bars(steps, rng):
    c = 100 + np.cumsum(steps)
    return pd.DataFrame({"close": c, "high": c + rng / 2, "low": c - rng / 2}, index=DAYS)


def _night(n=25):
    """SPY gains 0.1 ATR every day. Stock k gains 1 on (k + 1) of the last 126 sessions and 0 otherwise."""
    spy = _bars(np.full(300, .1), 1.0)
    stocks = {}
    for k in range(n):
        s = np.zeros(300)
        s[300 - 126:300 - 126 + 3 * k + 1] = 1
        stocks[f"S{k:02d}"] = _bars(s, 4.0)
    C, H, L = (pd.DataFrame({t: b[f] for t, b in stocks.items()}) for f in FIELDS)
    V = C * 0 + 1e6
    return C, H, L, V, C * 0 + 95.0, spy


def test_owner_example_is_not_a_vars_day():
    stock, spy = _bars(np.r_[np.zeros(299), 10], 20.0), _bars(np.r_[np.zeros(299), 2], 1.0)
    u = vd.atr_units(*(pd.DataFrame({"X": stock[f], "SPY": spy[f]}) for f in FIELDS)).iloc[-1]
    assert u.X > 0 and u.SPY > u.X


def test_count_rank_and_fifth():
    b = vd.vars_days(*_night(), DAYS[-1])
    assert b["n"] == 25 and b["sessions"] == 126
    assert b["items"]["S24"] == [73, 1, 5] and b["items"]["S00"] == [1, 25, 1]
    assert [sum(v[2] == f for v in b["items"].values()) for f in range(1, 6)] == [4, 5, 5, 5, 6]


def test_gates_and_no_future_bars():
    C, H, L, V, rs, spy = _night(26)
    rs["S01"], V["S02"] = 89.0, 1e4
    C.loc[DAYS[-60:], "S03"] = np.nan                     # a long hole: not counted
    items = vd.vars_days(C, H, L, V, rs, spy, DAYS[-1])["items"]
    assert not {"S01", "S02", "S03"} & set(items) and len(items) == 23
    C2, H2, L2, V2, rs2, spy2 = _night()
    early = vd.vars_days(C2, H2, L2, V2, rs2, spy2, DAYS[-20])
    assert early == vd.vars_days(*(x.loc[:DAYS[-20]] for x in (C2, H2, L2, V2, rs2, spy2)), DAYS[-20])


def test_day_counts_cover_stocks_the_ranks_leave_out():
    C, H, L, V, rs, spy = _night(26)
    rs["S01"] = 40.0
    C.loc[DAYS[-60:], "S03"] = np.nan
    n, b = vd.day_counts(C, H, L, spy, DAYS[-1]), vd.vars_days(C, H, L, V, rs, spy, DAYS[-1])
    assert n["S01"] == 4 and "S01" not in b["items"] and "S03" not in n
    assert all(n[t] == v[0] for t, v in b["items"].items())


def test_missing_spy_or_few_names_gives_nothing():
    n = _night()
    assert vd.vars_days(*n[:5], None, DAYS[-1]) is None
    assert vd.vars_days(*n[:5], n[5][["close"]], DAYS[-1]) is None
    assert vd.vars_days(*_night(10), DAYS[-1]) is None


def test_log_is_append_only_and_once_a_session(tmp_path):
    p, b = tmp_path / "v.csv", vd.vars_days(*_night(), DAYS[-1])
    assert vd.append_log(b, {"S24": 95}, p) == 25 and vd.append_log(b, {}, p) == 0
    assert vd.append_log({**b, "date": "2020-01-01"}, {}, p) == 0
    assert vd.append_log({**b, "date": "2030-01-01"}, {}, p) == 25
    d = pd.read_csv(p)
    assert list(d) == vd.VD_COLS and len(d) == 50 and d.days[0] == 73


def test_app_numbers_are_the_study_tables():
    js = re.search(r"const VARS_DAYS_HISTORY = (.*?);\n", (ROOT / "docs/index.html").read_text(), re.S)[1]
    nums = lambda k: [float(x) for x in re.search(rf"\b{k}: \[(.*?)\]", js)[1].split(",")]
    f = pd.read_csv(ROOT / "knowledge/vars_rs/leaders_fifths.csv").query("sort == 'days126'")
    assert nums("x") == [round(v, 1) for v in f.x126] and nums("dn") == [round(v) for v in f.dn30]
    r = pd.read_csv(ROOT / "knowledge/vars_rs/checks_redflag.csv")
    a, b = r.iloc[0], r.iloc[1]
    one = lambda k: float(re.search(rf"\b{k}: (-?[\d.]+)", js)[1])
    assert (one("dn"), one("restDn")) == (round(a.dn30), round(b.dn30)) and one("restX") == round(b.x126, 1)
    assert round(vd.VD_FEW / vd.VD_SESSIONS, 2) == .47


def test_radar_waves_carry_the_block():
    import theme_radar as tr
    block = {"date": "2026-12-24", "items": {"P": [78, 1, 5]}}
    p = {"schema": tr.SCHEMA, "generated_at": "g", "coverage": None, "dates": ["2026-12-24"], "baskets": {}, "names": {}, "name_fields": tr.NAME_FIELDS}
    assert tr.waves_payload({**p, "vars": block})["vars"] == block and "vars" not in tr.waves_payload(p)


def test_validator_checks_the_block():
    import validate_data as v
    p = {"dates": ["2026-12-24"], "vars": {"items": {"P": [78, 1, 5]}}}
    assert v.check_radar_shape("r", p) == []
    p["vars"]["items"]["Q"] = [78, 1]
    assert "vars items" in v.check_radar_shape("r", json.loads(json.dumps(p)))[0]


def test_radar_run_builds_the_block_and_warns_when_spy_is_behind(monkeypatch, capsys):
    import theme_radar as tr
    C, H, L, V, _, spy = _night(30)
    monkeypatch.setattr(vd, "VD_MIN_RS", 1)
    bars = {t: pd.DataFrame({"open": C[t], "high": H[t], "low": L[t], "close": C[t], "volume": V[t]}) for t in C}
    spy = spy.assign(open=spy.close, volume=1e8)
    run = lambda b: tr.build_payload({"industry": {"G": list(C)}}, bars, sessions=5, generated_at="x", bench=b)  # noqa: E731
    p = run(spy)
    assert p["vars"]["date"] == p["dates"][-1] and p["vars"]["items"]["S29"][:2] == [88, 1]
    monkeypatch.setattr(tr, "reclaims", lambda *a, **k: 1 / 0)       # another card failing must not take this one out
    assert run(spy)["vars"] == p["vars"]
    capsys.readouterr()
    assert "vars" not in run(spy.iloc[:-1]) and "no VARS days" in capsys.readouterr().out
