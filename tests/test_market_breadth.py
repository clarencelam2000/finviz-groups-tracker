"""Tests for scripts/market_breadth.py and scripts/market_breadth_live.py (MARKET-BREADTH, 2026-12-21)."""
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import market_breadth as mb  # noqa: E402
import market_breadth_live as live  # noqa: E402


def _frames(closes: dict[str, list[float]]):
    idx = [f"2026-01-{i + 1:02d}" for i in range(len(next(iter(closes.values()))))]
    C = pd.DataFrame(closes, index=idx)
    return C, C * 1.01, C * 0.99, C * 0 + 1000


def test_pct_above_counts_only_full_windows_and_keeps_young_names_in_denominator(monkeypatch):
    monkeypatch.setattr(mb, "MA_LENGTHS", (3,))
    C, H, L, V = _frames({"A": [1, 2, 3, 4], "B": [4, 3, 2, 1], "C": [np.nan, np.nan, 5, 6]})
    P = mb.breadth_panel(C, H, L, V)
    # day 4: A above its 3-day SMA, B below, C has only 2 closes -> not above, but counted
    assert P["n"].iloc[-1] == 3
    assert abs(P["pct_above_3"].iloc[-1] - 100 / 3) < 1e-9


def test_adv_dec_net_and_upvol():
    C, H, L, V = _frames({"A": [1, 2], "B": [2, 1], "C": [3, 3.5]})
    P = mb.breadth_panel(C, H, L, V)
    assert (P["adv"].iloc[-1], P["dec"].iloc[-1], P["net"].iloc[-1]) == (2, 1, 1)
    assert abs(P["adv_pct"].iloc[-1] - 200 / 3) < 1e-9
    assert abs(P["upvol_pct"].iloc[-1] - 200 / 3) < 1e-9


def test_member_mask_limits_counts():
    C, H, L, V = _frames({"A": [1, 2], "B": [2, 1]})
    mem = pd.DataFrame({"A": [True, True], "B": [False, False]}, index=C.index)
    P = mb.breadth_panel(C, H, L, V, mem)
    assert P["n"].iloc[-1] == 1 and P["adv"].iloc[-1] == 1 and P["dec"].iloc[-1] == 0


def test_membership_mask_end_is_exclusive():
    iv = pd.DataFrame({"ticker": ["A", "B"], "start_date": ["2026-01-02", "2026-01-01"],
                       "end_date": ["", "2026-01-03"]})
    m = mb.membership_mask(iv, pd.Index(["2026-01-01", "2026-01-02", "2026-01-03"]), ["A", "B"])
    assert m["A"].tolist() == [False, True, True]
    assert m["B"].tolist() == [True, True, False]


def test_first_cross_below_rearms_only_after_reset():
    x = pd.Series([30, 15, 12, 25, 18, 35, 19])
    out = mb.first_cross_below(x, 20, 30)
    assert out.tolist() == [False, True, False, False, False, False, True]


def test_recovery_cross_and_zweig():
    x = pd.Series([30, 10, 18, 26, 40])
    assert mb.recovery_cross(x, 20, 25).tolist() == [False, False, False, True, False]
    z = pd.Series([0.5, 0.38, 0.5, 0.62, 0.7, 0.3] + [0.5] * 11 + [0.62])
    t = mb.zweig_thrust(z)
    assert t.iloc[3] and t.sum() == 1  # the last cross came > 10 sessions after the low


def test_episode_thrust_overheat_facts():
    p = pd.Series([50, 18, 12, 19, 30, 65, 82, 85],
                  index=[f"2026-02-{i + 1:02d}" for i in range(8)], dtype=float)
    w = live.episode_facts(p)
    assert w["last_date"] == "2026-02-04" and w["sessions_since"] == 4
    assert w["low"] == 12.0 and w["low_date"] == "2026-02-03" and w["start_date"] == "2026-02-02"
    t = live.thrust_facts(p)
    assert t["last_date"] == "2026-02-06" and t["sessions_since"] == 2
    assert live.overheat_facts(p)["streak"] == 2
    none = live.episode_facts(pd.Series([50.0, 60.0], index=["a", "b"]))
    assert none["last_date"] is None and none["sessions_since"] is None


def test_parse_and_replay_n100_year():
    text = """---
year: 2026
tickers_on_Jan_1:
  - AAA
  - BBB
changes:
  # a comment
  "2026-03-01":
    difference:
      - AAA
    union:
      - CCC
  "2026-04-01":
    union:
      - DDD
"""
    doc = live.parse_n100_year(text)
    assert doc["tickers_on_Jan_1"] == ["AAA", "BBB"]
    assert doc["changes"]["2026-03-01"] == {"difference": ["AAA"], "union": ["CCC"]}
    assert live.replay_ndx_year(doc) == ["BBB", "CCC", "DDD"]


def test_drop_unsettled_removes_today_before_close():
    b = {"X": pd.DataFrame({"close": [1.0, 2.0]}, index=["2026-12-18", "2026-12-21"])}
    early = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)   # 10:00 ET
    late = datetime(2026, 12, 21, 22, 0, tzinfo=timezone.utc)    # 17:00 ET
    assert list(live.drop_unsettled(b, early)["X"].index) == ["2026-12-18"]
    assert len(live.drop_unsettled(b, late)["X"]) == 2


def test_index_payload_shape():
    n = 400  # 200-session warm-up is dropped
    idx = pd.bdate_range("2025-01-01", periods=n).strftime("%Y-%m-%d")
    bars = {}
    for k, s in enumerate(["A", "B", "C"]):
        c = pd.Series(np.linspace(10, 20 + k, n), index=idx)
        bars[s] = pd.DataFrame({"close": c, "high": c * 1.01, "low": c * 0.99, "volume": 1e6})
    out = live.index_payload("Test", ["A", "B", "C", "D"], bars, sessions=100)
    assert out["priced"] == 3 and out["missing"] == ["D"]
    assert len(out["dates"]) == 100 and len(out["p50"]) == 100
    assert out["latest"]["p50"] == 100.0 and out["latest"]["adv"] == 3
    # no fake washout from the warm-up sessions, when every name reads 'not above'
    assert out["overheat"]["streak"] > 0 and out["washout"]["last_date"] is None


def test_deanfi_check_reads_fields_and_never_raises():
    import json
    doc = {"metadata": {"generated_at": "2026-12-18T22:06:27+00:00"},
           "data": {"date": "2026-12-18", "advances_declines": {"advances": 405, "declines": 97},
                    "moving_averages": {"above_20_day_ma": {"percentage": 42.9},
                                        "above_50_day_ma": {"percentage": 43.1},
                                        "above_200_day_ma": {"percentage": 52.9}}}}
    got = live.deanfi_check(get=lambda url: json.dumps(doc).encode())
    assert got["p50"] == 43.1 and got["adv"] == 405

    def boom(url):
        raise OSError("down")
    assert live.deanfi_check(get=boom) is None


def test_committed_member_lists_have_current_members():
    assert 95 <= len(live.current_members(live.NDX_MEMBERS)) <= 110
    assert 495 <= len(live.current_members(live.SPX_MEMBERS)) <= 510


def test_ndx_changes_skip_future_dates_and_stamp_their_own_date():
    doc = {"tickers_on_Jan_1": ["AAA", "BBB"],
           "changes": {"2026-03-01": {"difference": ["AAA"], "union": ["CCC"]},
                       "2026-12-22": {"difference": ["BBB"], "union": ["EEE"]}}}
    assert live.replay_ndx_year(doc, "2026-12-21") == ["BBB", "CCC"]
    d = pd.DataFrame({"ticker": ["AAA", "BBB"], "start_date": ["2003-01-02", "2010-05-01"], "end_date": ["", ""]})
    out = live.apply_ndx_changes(d, live.ndx_changes(doc, "2026-12-21"))
    assert out.loc[out.ticker == "AAA", "end_date"].tolist() == ["2026-03-01"]
    assert out.loc[out.ticker == "CCC", ["start_date", "end_date"]].values.tolist() == [["2026-03-01", ""]]
    assert "EEE" not in set(out.ticker) and out.loc[out.ticker == "BBB", "end_date"].tolist() == [""]
    # idempotent: a second run changes nothing
    again = live.apply_ndx_changes(out, live.ndx_changes(doc, "2026-12-21"))
    assert again.equals(out)
    # a name added and removed earlier in the year is not re-added by a later replay
    doc2 = {"tickers_on_Jan_1": [], "changes": {"2026-01-05": {"union": ["VSN"]},
                                                 "2026-01-09": {"difference": ["VSN"]}}}
    d2 = pd.DataFrame({"ticker": ["VSN"], "start_date": ["2026-01-05"], "end_date": ["2026-01-09"]})
    assert live.apply_ndx_changes(d2, live.ndx_changes(doc2, "2026-12-21")).equals(d2)


def test_refresh_members_writes_only_sane_lists(tmp_path, monkeypatch):
    ndx = tmp_path / "ndx.csv"
    rows = [f"T{i},2003-01-02," for i in range(100)]
    ndx.write_text("ticker,start_date,end_date\n" + "\n".join(rows) + "\n")
    spx = tmp_path / "spx.csv"
    spx.write_text("ticker,start_date,end_date\nA,2000-01-01,\n")
    monkeypatch.setattr(live, "NDX_MEMBERS", ndx)
    monkeypatch.setattr(live, "SPX_MEMBERS", spx)
    year = ("tickers_on_Jan_1:\n" + "".join(f"  - T{i}\n" for i in range(100))
            + 'changes:\n  "2026-06-01":\n    difference:\n      - T0\n    union:\n      - NEW\n')

    def get(url):
        if "n100" in url:
            return year.encode()
        return b"ticker,start_date,end_date\nA,2000-01-01,\n"   # too few S&P rows: must be ignored
    from datetime import date
    live.refresh_members(get=get, today=date(2026, 12, 21))
    d = pd.read_csv(ndx, dtype=str).fillna("")
    assert d.loc[d.ticker == "T0", "end_date"].tolist() == ["2026-06-01"]
    assert d.loc[d.ticker == "NEW", "start_date"].tolist() == ["2026-06-01"]
    assert spx.read_text().count("\n") == 2   # untouched


def _dt_bars(n=400, syms=("A", "B", "C")):
    """Bars the way theme_radar.fetch_bars returns them: a DatetimeIndex, not strings."""
    idx = pd.DatetimeIndex(pd.bdate_range("2025-01-01", periods=n))
    out = {}
    for k, s in enumerate(syms):
        c = pd.Series(np.linspace(10, 20 + k, n), index=idx)
        out[s] = pd.DataFrame({"close": c, "high": c * 1.01, "low": c * 0.99, "volume": 1e6})
    return out


def test_build_with_datetime_index_serialises(tmp_path):
    """BREADTH-CRASH (issue #690): fetch_bars gives a DatetimeIndex; json.dumps of build() crashed on
    Timestamps in every evening run. The whole document must serialise with ISO date strings."""
    import json
    bars = _dt_bars()
    doc = live.build(bars, {"ndx": ["A", "B", "C"], "spx": ["A", "B"]}, None,
                     now_utc=datetime(2026, 12, 23, 23, 0, tzinfo=timezone.utc))
    text = json.dumps(doc)                       # raised TypeError before the fix
    back = json.loads(text)
    nd = back["indices"]["ndx"]
    assert all(isinstance(d, str) and len(d) == 10 for d in nd["dates"])
    assert nd["latest"]["date"] == bars["A"].index[-1].strftime("%Y-%m-%d") == back["date"]


def test_session_strings_is_idempotent_and_drop_unsettled_works_after():
    b = live.session_strings(_dt_bars(n=3, syms=("X",)))
    assert list(b["X"].index) == ["2025-01-01", "2025-01-02", "2025-01-03"]
    assert list(live.session_strings(b)["X"].index) == list(b["X"].index)
    early = datetime(2025, 1, 3, 15, 0, tzinfo=timezone.utc)   # 10:00 ET on the last bar's day
    assert list(live.drop_unsettled(b, early)["X"].index) == ["2025-01-01", "2025-01-02"]
