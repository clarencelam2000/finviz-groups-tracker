"""EDGE-BOARD (2026-12-25): scripts/edge_board.py, the one list of tonight's tested edges, its append-only log and the
scoreboard. The trade engine is checked against the two engines the studies used (leader_health.ur_trade and
analyze_entries_exits.engine), the vectorised early list of the replay against leader_edges.emergence, and the log's
rules (one trade per name and edge at a time, nothing rewritten, a rerun adds nothing) on made-up bars."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import edge_board as eb  # noqa: E402
import edge_board_replay as er  # noqa: E402
import leader_edges as le  # noqa: E402
import leader_health as lh  # noqa: E402
import validate_data as vd  # noqa: E402

BACKTEST = json.loads((ROOT / "knowledge" / "edge_board" / "backtest.json").read_text())


def walk_bars(seed, n=420, drift=0.001, vol=0.03):
    """Random daily bars with gaps, as floats: DataFrame[open, high, low, close, volume] on business days ending 2026-12-24."""
    rng = np.random.default_rng(seed)
    c = 50 * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    o = np.r_[c[0], c[:-1]] * np.exp(rng.normal(0, vol / 3, n))
    h = np.maximum(o, c) * (1 + rng.uniform(0, vol, n))
    low = np.minimum(o, c) * (1 - rng.uniform(0, vol, n))
    return pd.DataFrame({"open": o, "high": h, "low": low, "close": c, "volume": 1e6}, index=pd.bdate_range(end="2026-12-24", periods=n))


def ser(b):
    return eb.series(b["open"], b["high"], b["low"], b["close"])


# ── the trade engine ───────────────────────────────────────────────────────
def test_leader_pullback_trade_is_the_live_cards_trade():
    """edge lhg = leader_health.ur_trade: same entry day, fill, stop, exit and R on every session of 12 random stocks."""
    B = {f"T{k}": walk_bars(k) for k in range(12)}
    fr = {x: pd.DataFrame({t: b[col] for t, b in B.items()}) for x, col in zip("CHLVO", ("close", "high", "low", "volume", "open"))}
    F = lh.frames(fr["C"], fr["H"], fr["L"], fr["V"], fr["O"])
    seen = 0
    for j, t in enumerate(B):
        S, end = ser(B[t]), len(B[t]) - 1
        for i in range(260, end, 7):
            a, b = lh.ur_trade(F, i, j, end), eb.trade(S, "lhg", i, end)
            assert {"watch": "wait", "none": "none", "open": "open", "stopped": "closed", "exit": "closed"}[a["st"]] == b["st"]
            if "k" in a:
                seen += 1
                assert (a["k"], a["x"]) == (b["k"], b["x"])
                assert a["r"] == pytest.approx(b["r"], abs=0.006)
    assert seen > 200


def test_top30_exits_are_the_study_engine():
    """walk() with exit "app" = analyze_entries_exits.engine under eng_no2c (the app's exits, no two-closes rule), the column
    the RS Top 30 studies read."""
    import analyze_entries_exits as aee
    cfg = aee.ENGINES["eng_no2c"]
    why, checked = set(), 0
    for seed in range(20, 40):
        b = walk_bars(seed, vol=0.02, drift=0.004)
        S, end = ser(b), len(b) - 1
        nan = np.full(len(b), np.nan)
        for t in range(200, end - eb.APP_HOLD, 5):
            f = eb.find_fill(S, eb.EDGES["st_b"], t, end)
            if f is None or f[4]:
                continue
            k, e, s, a, _ = f
            marks, x, w = eb.walk(S, eb.EDGES["st_b"], *f, end)
            v, x2, _ = aee.engine(k, e, s, S["o"], S["h"], S["l"], S["c"], nan, S["s50"], S["aw"], cfg, eb.APP_HOLD)
            cost = 2 * eb.SLIP_ATR * a
            assert (x, marks[-1]) == (x2, pytest.approx((v - e - cost) / (e - s + cost / 2)))
            why.add(w)
            checked += 1
    assert checked > 150 and why >= {"stop", "50-day"}, (checked, why)


def test_dead_break_counts_as_a_stop():
    """A break day that also traded at the prior low is a loss (RS Top 30 study): daily bars can't order the two."""
    b = walk_bars(1)
    b.iloc[-2, b.columns.get_indexer(["open", "high", "low", "close"])] = [50, 51, 49, 50]
    b.iloc[-1, b.columns.get_indexer(["open", "high", "low", "close"])] = [50, 53, 48, 52]
    r = eb.trade(ser(b), "st_b", len(b) - 2, len(b) - 1)
    assert (r["st"], r["why"], r["x"]) == ("closed", "stop", r["k"]) and r["r"] < -1


def test_marks_end_on_the_result_and_age_from_the_fill():
    S, n = ser(walk_bars(3)), 420
    r = eb.trade(S, "em", 300, n - 1)
    assert r["marks"][-1] == r["r"] and len(r["marks"]) == (r["x"] if r["x"] is not None else n - 1) - r["k"] + 1


def test_early_list_of_the_replay_is_the_apps():
    """er.early (vectorised over all sessions) = leader_edges.emergence on the last session, points included."""
    rng = np.random.default_rng(5)
    B = {f"S{k}": walk_bars(100 + k, n=520, drift=rng.uniform(-0.002, 0.004), vol=rng.uniform(0.015, 0.05)) for k in range(60)}
    P = {x: pd.DataFrame({t: b[c] for t, b in B.items()}) for x, c in zip("ohlcv", ("open", "high", "low", "close", "volume"))}
    ind = {t: f"G{i % 6}" for i, t in enumerate(B)}
    import theme_radar as tr
    rs = tr.rs_rating(P["c"].ffill(limit=5))
    spy = walk_bars(999, n=520, vol=0.008)["close"]
    got = {(P["c"].columns[j], int(tag)) for i, j, tag in er.early(P, rs, ind, spy) if i == len(P["c"]) - 1}
    want = {(t, v["p"]) for t, v in le.emergence(P["c"], P["v"], rs, spy, ind)["items"].items() if v["p"] >= eb.EM_POINTS}
    assert got == want


# ── tonight, the log and the scoreboard ────────────────────────────────────
def radar(last, em=(), **blocks):
    days = [d.strftime("%Y-%m-%d") for d in pd.bdate_range(end=last, periods=10)]
    return {"dates": days, "emergence": {"date": days[-1], "items": {t: {"p": 5} for t in em}}, **blocks}


def flat(n=300, end="2026-12-24", px=50.0):
    """Quiet bars: every high under the one before, so no break fills and every signal waits."""
    c = np.linspace(px + 10, px, n)
    return pd.DataFrame({"open": c, "high": c + 0.5, "low": c - 0.5, "close": c, "volume": 1e6}, index=pd.bdate_range(end=end, periods=n))


def cut(b, last):
    return b.loc[:last]


def test_one_trade_per_name_and_a_rerun_adds_nothing(monkeypatch):
    monkeypatch.setattr(eb, "LIVE_FROM", "2026-12-23")
    b = {"AAA": flat(), "SPY": flat()}
    b1, new, done = eb.build(radar("2026-12-23", ["AAA"]), {t: cut(x, "2026-12-23") for t, x in b.items()}, [], [], BACKTEST, "s", None)
    assert [(r["date"], r["edge"], r["ticker"]) for r in new] == [("2026-12-23", "em", "AAA")] and not done
    assert [(r["t"], r["st"], r["left"]) for r in b1["rows"]] == [("AAA", "wait", 20)]
    again = eb.build(radar("2026-12-23", ["AAA"]), {t: cut(x, "2026-12-23") for t, x in b.items()}, new, [], BACKTEST, "s", "2026-12-23")
    assert again[1] == [] and again[0]["score"] == b1["score"]
    nxt = eb.build(radar("2026-12-24", ["AAA"]), b, new, [], BACKTEST, "s", "2026-12-23")
    assert nxt[1] == [] and nxt[0]["rows"][0]["left"] == 19, "a waiting signal blocks the name"


def test_a_fill_shows_that_evening_then_leaves_the_list_and_settles_once():
    b = flat()
    i = b.index.get_loc("2026-12-22")
    b.iloc[i, b.columns.get_indexer(["open", "high", "low", "close"])] = [50.2, 53, 50.1, 52.8]          # breaks the prior high
    b.iloc[i + 1:, b.columns.get_indexer(["open", "high", "low", "close"])] = [40, 41, 39, 40]          # gaps under the stop
    bars = {"AAA": b, "SPY": flat()}
    sig = [{"date": "2026-12-21", "edge": "em", "ticker": "AAA", "tag": "5", "close": 50, "level": 51, "logged_at": ""}]
    on = eb.build(radar("2026-12-22"), bars, sig, [], BACKTEST, "s", "2026-12-21")[0]
    assert [(r["st"], r["x"]) for r in on["rows"]] == [("in", 0)] and on["score"]["em"]["open"] == 1
    brd, _, done = eb.build(radar("2026-12-23"), bars, sig, [], BACKTEST, "s", "2026-12-22")
    assert brd["rows"] == [] and [(d["status"], d["exit_date"], d["why"]) for d in done] == [("closed", "2026-12-23", "stop")]
    assert done[0]["r"] < -1 and brd["score"]["em"]["closed"] == 1
    later, new, more = eb.build(radar("2026-12-24", ["AAA"]), bars, sig, done, BACKTEST, "s", "2026-12-23")
    assert more == [] and [r["date"] for r in new] == ["2026-12-24"], "settled once; the name can signal again"
    assert later["trades"][0]["r"] == round(done[0]["r"], 2)


def _sig(t, d, e="em"):
    return {"date": d, "edge": e, "ticker": t, "tag": "5", "close": 50, "level": 51, "logged_at": ""}


def test_a_listed_name_shows_while_its_earlier_trade_is_open():
    b = flat()
    i = b.index.get_loc("2026-12-22")
    b.iloc[i, b.columns.get_indexer(["open", "high", "low", "close"])] = [50.2, 60, 50.1, 59]       # breaks out and holds
    b.iloc[i + 1:, b.columns.get_indexer(["open", "high", "low", "close"])] = [58, 58.5, 57.5, 58]
    brd, new, _ = eb.build(radar("2026-12-24", ["AAA"]), {"AAA": b, "SPY": flat()}, [_sig("AAA", "2026-12-21")], [], BACKTEST, "s", "2026-12-23")
    assert [(r["st"], r["on"], r["lv"], r["left"]) for r in brd["rows"]] == [("wait", "2026-12-22", 58.5, 20)]
    assert new == [], "listed, but one live trade at a time"


def test_a_stock_that_stops_trading_is_settled_at_its_last_close():
    b = flat()
    i = b.index.get_loc("2026-12-02")
    b.iloc[i, b.columns.get_indexer(["open", "high", "low", "close"])] = [51, 60, 50.9, 59]
    b.iloc[i + 1:, b.columns.get_indexer(["open", "high", "low", "close"])] = [59, 59.5, 58.5, 59]
    sig = [_sig("AAA", "2026-12-01"), _sig("BBB", "2026-12-01")]
    bars = {"AAA": b.loc[:"2026-12-04"], "BBB": flat().loc[:"2026-12-04"], "SPY": flat()}
    _, _, done = eb.build(radar("2026-12-24"), bars, sig, [], BACKTEST, "s", "2026-12-23")
    assert [(d["ticker"], d["status"], d["exit_date"], d["why"]) for d in done] == [("AAA", "closed", "2026-12-04", "stopped trading"), ("BBB", "none", "", "")]
    early = eb.build(radar("2026-12-11"), bars, sig, [], BACKTEST, "s", "2026-12-10")
    assert early[2] == [], "a halt of a few sessions waits"


def test_a_name_that_loses_its_bars_is_counted_not_dropped():
    brd = eb.build(radar("2026-12-24"), {"SPY": flat()}, [_sig("GONE", "2026-12-21")], [], BACKTEST, "s", "2026-12-23")[0]
    assert brd["score"]["em"]["lost"] == 1 and brd["rows"] == []


def test_a_late_signal_from_inside_a_passed_window_is_refused_as_in_the_replay():
    book = eb.Book({"AAA": flat(), "SPY": flat()}, "2026-12-24")
    d = book.stock("AAA")[0]
    old = _sig("AAA", d[-21], "fl")                  # window of 20 sessions ends tonight, no entry
    assert book.free_from("fl", "AAA", d[-21], {}) == d[-1]
    late = lambda day: eb.new_signals([("fl", "AAA", day, "ma200")], [old], {}, book, "s", "2026-11-01")  # noqa: E731
    assert late(d[-3]) == [] and len(late(d[-1])) == 1


def test_every_edge_block_becomes_a_signal():
    d = "2026-12-24"
    r = radar(d, ["EM5"], stack={"date": d, "names": {"BOX": {"p": "lead10", "l": "with", "ext": 1.0}, "FAR": {"p": "lead10", "l": "with", "ext": 4.1}, "NOT": {"p": "rest", "l": "with", "ext": 1.0}}},
              leader_health={"date": d, "items": {"GRN": {"n": 3, "bd": "2026-12-23", "sc": 1}, "OLD": {"n": 4, "bd": "2026-12-01", "sc": 3}, "RED": {"n": 2, "bd": d, "sc": -2}}},
              rested={"date": d, "items": {"TRG": {"st": "triggered", "quiet": True}, "FRM": {"st": "forming"}}},
              fallen={"date": d, "items": {"BCK": {"ma200": "2026-12-22"}, "R80": {"ma200": None}}},
              group_slope={"date": d, "takeoff": [{"g": "Ind", "d": "2026-12-22", "top": [["TOP", 90, 91]]}]},
              reclaims={"date": d, "items": {"OFF": {"ma": "e9"}}}, character={"date": d, "broke": {"BRK": {"d": "2026-12-22", "held": 4, "days": 2}}, "turn": {}, "w30": {"WK": {"d": "2026-12-24", "under": 5, "rs": 93, "both": 0}, "WB": {"d": "2026-12-24", "under": 2, "rs": 80, "both": 1}}})
    since = eb.log_since(r, "2026-12-23")
    got = {(e, t) for e, t, day, _ in eb.candidates(r)}
    assert got == {("em", "EM5"), ("st_u", "BOX"), ("st_b", "BOX"), ("lhg", "GRN"), ("lhg", "OLD"), ("lh3", "OLD"), ("rl", "TRG"), ("fl", "BCK"), ("gs", "TOP"), ("rc", "OFF"), ("cc", "BRK"), ("w30", "WK"), ("w30", "WB"), ("gp", "NOT"), ("gp", "BOX")}
    assert {t: tag for e, t, _, tag in eb.candidates(r) if e == "w30"} == {"WK": "90", "WB": "75|50"}
    assert {e for e, _ in got} == set(eb.EDGES) and since == eb.LIVE_FROM
    stale = {**r, "stack": {**r["stack"], "date": "2026-12-23"}}
    assert not any(e.startswith("st") for e, *_ in eb.candidates(stale)), "a block from an earlier night is left out"
    odd = {**r, "emergence": {"date": d, "items": {"X": {"p": None}}}, "leader_health": {"date": d, "items": {"Y": {"n": None}}}, "group_slope": {"date": d, "takeoff": [{"g": "I", "d": d, "top": None}]}}
    assert not {"X", "Y"} & {t for _, t, *_ in eb.candidates(odd)}


def test_the_log_reaches_back_to_the_last_board_and_never_before_the_start():
    r = radar("2027-01-29")
    assert eb.log_since(r, "2027-01-28") == r["dates"][-4] and eb.log_since(r, "2027-01-08") == "2027-01-08"
    assert eb.log_since(r, None) == eb.log_since(r, "2026-01-01") == eb.LIVE_FROM


def test_usual_range_is_read_from_past_records_of_the_same_length():
    w = BACKTEST["edges"]["em"]["window"]
    assert eb.usual(w, 21) == [round(x, 2) for x in w["21"][:3]]
    lo, hi = sorted((w["21"][2], w["34"][2]))
    assert lo <= eb.usual(w, 27)[2] <= hi + 0.01 and eb.usual(w, 9999) == eb.usual(w, 500)
    assert eb.usual(None, 5) is None and eb.usual(w, 0) is None
    rl = BACKTEST["edges"]["rl"]["window"]
    short = min(map(int, rl))
    assert eb.usual(rl, short - 1) is None and eb.usual(rl, short), "no range borrowed from a longer record"
    for e, b in BACKTEST["edges"].items():
        assert all(v[1] < v[0] < v[2] for v in b["window"].values()), e


def test_backtest_covers_every_edge_and_matches_the_studies():
    """The replay, on companies as they were, against the dated studies' own trades (YARDSTICK-DATED, 2026-12-31): one trade per stock and edge at a time."""
    E, L = (json.loads((ROOT / "knowledge" / d / "results.json").read_text()) for d in ("turn_edges", "rest_takeoff"))
    want = {**{e: E["edges"][e]["pub"]["R"] for e in ("st_u", "st_b", "lhg", "lh3", "fl", "cc", "w30", "rc")}, "rl": L["lists"]["rl"]["all"][0][0], "gs": L["lists"]["gs"]["all"][0][0], "gp": 0.09, "em": 0.598}      # em counts from 2020, its study from 2018 (+0.56R)
    assert BACKTEST["companies"] == "as they were"
    assert set(BACKTEST["edges"]) == set(eb.EDGES) and BACKTEST["windows"] == list(eb.WINDOWS)
    for e, r in want.items():
        assert BACKTEST["edges"][e]["one"]["r"] == pytest.approx(r, abs=0.01), e


def test_map_boxes_and_gate_follow_the_radar():
    import theme_radar as tr
    assert eb.EXT_MAX_ATR == tr.RL_EXT_MAX_ATR and eb.EM_POINTS == le.EM_FLAG_POINTS
    assert (eb.STOP_ATR, eb.SLIP_ATR, eb.MAX_HOLD, eb.EDGES["lhg"]["look"]) == (lh.LH_STOP_ATR, lh.LH_SLIP_ATR, lh.LH_MAX_HOLD, lh.LH_ENTRY_SESSIONS)


# ── files ──────────────────────────────────────────────────────────────────
def test_validator_reads_the_log(tmp_path):
    eb.append_csv(tmp_path / "edge_signals.csv", eb.SIGNAL_COLS, [{"date": "2026-12-24", "edge": "em", "ticker": "NA", "tag": "5", "close": 1.0, "level": None}])
    eb.append_csv(tmp_path / "edge_trades.csv", eb.TRADE_COLS, [{"date": "2026-12-24", "edge": "em", "ticker": "NA", "status": "none"}])
    assert vd.check_edge_board(tmp_path) == []
    assert eb.read_csv(tmp_path / "edge_signals.csv")[0]["ticker"] == "NA"
    eb.append_csv(tmp_path / "edge_trades.csv", eb.TRADE_COLS, [{"date": "2026-12-24", "edge": "em", "ticker": "ZZZ", "status": "none"}])
    assert any("no logged signal" in e for e in vd.check_edge_board(tmp_path))
    eb.append_csv(tmp_path / "edge_signals.csv", eb.SIGNAL_COLS, [{"date": "2026-12-24", "edge": "em", "ticker": "NA"}])
    assert any("edge_signals" in e for e in vd.check_edge_board(tmp_path))


def test_the_nightly_job_runs_it_after_the_radar():
    y = (ROOT / ".github" / "workflows" / "theme_breadth.yml").read_text()
    assert y.index("scripts/theme_radar.py --bars-cache") < y.index("scripts/edge_board.py --bars-cache") < y.index("git add data/themes/")


def test_a_strict_rule_counts_an_entry_day_that_also_touched_the_stop():
    o, h, l, c = ([10, 10, 10, 10.6], [10.5, 10.5, 10.5, 11], [9.5, 9.5, 9.5, 9.4], [10, 10, 10, 10.9])
    S = {**{k: np.array(v, float) for k, v in zip("ohlc", (o, h, l, c))}, "aw": np.ones(4), "am": np.ones(4), "s50": np.full(4, 9.0)}
    loose = {"entry": "over", "stop": "prior", "exit": "s50", "look": 1}
    assert eb.EDGES["cc"]["strict"] and eb.find_fill(S, loose, 2, 3)[-1] == False  # noqa: E712
    f = eb.find_fill(S, {**loose, "strict": True}, 2, 3)
    assert f[-1] and eb.walk(S, loose, *f, 3)[2] == "stop"


def test_a_gap_is_bought_at_the_open_and_listed_only_once_in(monkeypatch):
    """`gp`: only an open over the prior high fills it; a day that breaks the high later is no entry."""
    def S(o3, l3=10.4, c3=11.2):
        o, h, l, c = [10, 10, 10, o3], [10.5, 10.5, 10.5, 11.5], [9.5, 9.5, 9.5, l3], [10, 10, 10, c3]
        return {**{k: np.array(v, float) for k, v in zip("ohlc", (o, h, l, c))}, "aw": np.ones(4), "am": np.ones(4), "s50": np.full(4, 9.0)}
    rule = eb.EDGES["gp"]
    assert eb.find_fill(S(10.8), rule, 2, 3)[:3] == (3, 10.8, 9.5) and eb.find_fill(S(10.8), rule, 2, 3)[-1] == False  # noqa: E712
    assert eb.find_fill(S(10.5), rule, 2, 3) is None and eb.trade(S(10.5), "gp", 2, 3)["st"] == "none"
    assert eb.trade(S(10.8, l3=9.4), "gp", 2, 3)["why"] == "stop"      # bought at the open, so the low came after
    assert eb.trade(S(10.8), "gp", 2, 2)["st"] == "wait"


def test_gap_signals_are_every_top_30_name_not_too_far_over_its_50_day():
    radar = {"dates": ["2026-12-28", "2026-12-29"], "stack": {"date": "2026-12-29", "names": {
        "A": {"p": "rest", "l": "own", "ext": 1.0}, "B": {"p": "rest", "l": "own", "ext": 4.1}, "C": {"p": "rest", "l": "own", "ext": None}}}}
    assert eb.candidates(radar) == [("gp", "A", "2026-12-29", "near")]
    radar["stack"]["names"]["A"]["ext"] = 2.01
    assert eb.candidates(radar) == [("gp", "A", "2026-12-29", "far")]
    app = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert f"GAP_TESTED = {{ atr: {eb.GAP_NEAR_ATR:.0f}," in app


def test_replay_finds_gaps_from_the_open_alone():
    import edge_board_replay as er
    t = pd.read_csv(eb.ROOT / "knowledge/entries_exits/top30_trades.csv.gz", usecols=["date", "sym", "kind"])
    r = t[t.kind == "pdh"].iloc[0]
    d = pd.to_datetime([pd.Timestamp(r.date) - pd.Timedelta(days=1), r.date])
    P = lambda o: {k: pd.DataFrame({r.sym: v}, index=d) for k, v in (("o", [10, o]), ("h", [10.5, 12]), ("c", [10, 11]))}  # noqa: E731
    assert er.gap_over(P(10.6), None) == [(0, 0, "")] and er.gap_over(P(10.5), None) == []
