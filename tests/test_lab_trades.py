"""LAB-LIVE: the pure helpers of scripts/lab_trades.py, the committed files, and the constants the PWA repeats."""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import lab_trades as lt  # noqa: E402

HTML = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")


def _row(**kw):
    base = {c: 0 for c in lt.COLS}
    base.update(sym="AAA", j=0, r=1.0, hold=1, why=1)
    base.update(kw)
    return base


def _T(rows):
    T = pd.DataFrame([_row(**r) for r in rows])
    if "ind" not in T:
        T["ind"] = "Semis"
    return T


def test_streak_counts_sessions_in_a_row():
    x = pd.DataFrame({"a": [True, True, False, True], "b": [False, False, True, True]})
    s = lt.streak(x)
    assert list(s["a"]) == [1, 2, 0, 1] and list(s["b"]) == [0, 0, 1, 2]


def test_rsi_wilder_bounds():
    up = pd.Series(np.arange(1.0, 60))
    assert lt.rsi_wilder(up).iloc[-1] == pytest.approx(100)
    assert lt.rsi_wilder(up[::-1].reset_index(drop=True)).iloc[-1] == pytest.approx(0)


def test_match_blanks_meet_nothing_except_not_above():
    T = pd.DataFrame({"x": [1.0, 5.0, np.nan], "su": [1, 8, 9]})
    assert list(lt.match(T, [["x", ">=", 1]])) == [True, True, False]
    assert list(lt.match(T, [["x", "<", 5]])) == [True, False, False]
    assert list(lt.match(T, [["x", "!>=", 5]])) == [True, False, True]
    assert list(lt.match(T, [["su", "&", 8]])) == [False, True, True]


def test_positions_one_open_trade_per_stock():
    T = _T([dict(j=0, hold=5), dict(j=3, hold=2), dict(j=6, hold=1), dict(j=3, sym="BBB")])
    keep = lt.positions(T)
    assert sorted(zip(keep["sym"], keep["j"])) == [("AAA", 0), ("AAA", 6), ("BBB", 3)]


def test_checklist_counts():
    f = {"rs": 99, "dv": 300, "adr": 5, "e21": 1.0, "pk": 3, "tch": 1, "clus": 1, "days": 3, "tts": 10, "brt": 2}
    assert tuple(lt.checklist(f, 4.0, False)) == (6, 4)
    assert tuple(lt.checklist({**f, "rs": 90, "tts": 80}, 0.5, False)) == (4, 1)


def test_trim_and_fold_keep_every_trade_on_its_date():
    dates = [f"2025-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)]
    T = _T([dict(sym="AAA", j=j, r=float(j)) for j in range(0, 200, 10)])
    cut = 50
    hist = lt.payload(T[T["j"] < cut], dates[:cut + lt.MAX_HOLD + 1], cut=dates[cut])
    live = lt.trim(lt.payload(T[T["j"] >= cut], dates, cut=dates[cut]), dates[cut])
    assert live["dates"][0] == dates[cut] and live["cols"]["j"][0] == 0
    both = lt.fold(hist, T, dates, 100)
    assert both["cut"] == dates[100]
    H = lt.unpack(both)
    assert len(H) == 10
    assert [both["dates"][int(j)] for j in H["j"]] == [dates[int(r)] for r in H["r"]]


def _doors(sec, T, B):
    """Every rule a section opens, as (name, said, table, where, R column, one)."""
    return [(name, said, {"ur": T, "pdh": B}[tab], where, "r" + ex, one) for name, tab, where, one, ex, said in lt.doors(sec)]


def test_compare_prints_both_entries_and_three_exits():
    cols = {k: 1.0 for k in ("r21", "rq", "mv")}
    row = dict(sym="AAA", date="2023-01-03", why21=1, whyq=1, up=1, grk=1, tape=1, twin=1, **cols)
    T = _T([row, {**row, "r": -1.0}])
    out = lt.compare(T, T)
    assert len(out) == 2 + len(lt.COMPARE) * 6
    first = [x.strip() for x in out[2].split("|")]
    assert first[1:6] == ["Whole list, any market", "U&R", "50SMA", "2", "+0.00"] and first[6] == "50"


def test_string_sale_only_counts_before_the_stock_is_sold():
    c = np.array([10.0, 11, 12, 13, 9])
    for sold, want in (([2], 2), ([0, 4], None), ([], None)):
        row = {"r": 1.0, "hold": 3}
        lt.sell_at_string(row, 0, 10.0, 9.0, 0.0, c, np.array(sold, int))
        assert (None if np.isnan(row["rdv"]) else row["holddv"]) == want


def test_exits_a_break_can_be_stopped_the_day_it_is_bought():
    o, l, c = np.array([10.0, 10, 11]), np.array([9.5, 9.0, 10.5]), np.array([10.0, 10.5, 11])
    nb = np.full(4, 3)
    for intraday, why in ((True, 0), (False, 3)):
        row = {}
        lt.exits(row, 1, 10.0, 9.5, 1.0, (o, l, c), {"": nb}, intraday)
        assert row["why"] == why


def test_committed_files_agree_and_every_finding_has_trades():
    P = json.loads(lt.TRADES_JSON.read_text())
    Q = json.loads(lt.LIVE_JSON.read_text())
    assert P["cut"] == Q["cut"] == Q["dates"][0] and P["cut"] in P["dates"]
    T = lt.unpack(P)
    assert (T["why"] != 3).all()                       # the history holds ended trades only
    assert T["j"].max() < P["dates"].index(P["cut"])
    lab = json.loads(lt.LAB_JSON.read_text())
    specs = [s for s in lab["sections"] if s.get("trades")]
    assert len(specs) >= 10
    PB, QB = json.loads(lt.PDH_JSON.read_text()), json.loads(lt.PDH_LIVE_JSON.read_text())
    assert PB["cut"] == QB["cut"] == P["cut"]
    B = lt.unpack(PB)
    assert (B["why"] != 3).all()
    n = 0
    for s in specs:
        for name, _said, D, where, r, _one in _doors(s, T, B):
            for col, _, _ in where:
                assert col in D, (name, col)
            assert D.loc[lt.match(D, where), r].notna().sum() > 20, name    # every line you can tap has trades
            n += 1
    assert n > 60


def _js_obj(name):
    body = re.search(rf"const {name} = \{{(.*?)\}};", HTML).group(1)
    return {k.strip(): float(v) for k, v in (x.split(":") for x in body.split(","))}


def test_pwa_repeats_the_checklist_constants():
    assert _js_obj("LAB_CK") == {k: float(v) for k, v in lt.CK.items()}
    assert _js_obj("LAB_TB") == {k: float(v) for k, v in lt.TB.items()}
    assert float(re.search(r"const LAB_SLIP_ATR = ([\d.]+)", HTML).group(1)) == lt.SLIPPAGE_ATR


def test_payload_keeps_tonights_entries_and_drops_dead_trades():
    dates = ["2026-01-05", "2026-01-06", "2026-01-07"]
    T = _T([dict(sym="AAA", j=0), dict(sym="DEAD", j=1, r=np.nan), dict(sym="NEW", j=2, r=np.nan, why=3, hold=0)])
    P = lt.payload(T, dates, cut=dates[0])
    assert P["syms"] == ["AAA", "NEW"]
    assert P["cols"]["r"] == [1.0, None]


def test_market_label_mentions_the_rebound_case():
    # market_states() counts a rebound as passing with both indexes under their 50-day (true on 2026-12-22).
    seg = re.search(r"const LAB_SEG = \[(.*?)\];", HTML).group(1)
    assert "rebounding" in seg.split("', '")[0]
