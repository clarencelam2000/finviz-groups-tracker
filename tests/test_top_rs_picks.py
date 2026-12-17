"""Tests for the stock-level top_rs Picks bucket (selector v7, PICKS-SOURCES) and its study.

Covers: select_top_rs (pre-filter, ranking, lag guard, bad input), sessions_between,
build_ticker_list_url, build_top_rs_rows (group + grp_* from the stock's industry),
evaluate_picks leaving stock-level buckets out of the group scoreboard, and the pure
pieces of scripts/analyze_picks_sources.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import picks_config as pc  # noqa: E402
from collect_picks import (build_ticker_list_url, build_top_rs_rows, select_top_rs,  # noqa: E402
                           sessions_between)
from evaluate_picks import load_selected_groups  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402

FIELDS = ["r3", "r10", "dv", "vr", "x21", "list", "burst", "bonde", "surge", "rs", "tt", "h52",
          "nh", "ttm", "tts", "rsl"]
ABOVE50 = pc.TOP_RS_SMA50_BIT


def name(rs, dv=100.0, h52=-5.0, ttm=255):
    v = dict.fromkeys(FIELDS, 0)
    v.update(rs=rs, dv=dv, h52=h52, ttm=ttm)
    return [v[f] for f in FIELDS]


def radar(names, last="2026-12-14"):
    return {"name_fields": FIELDS, "dates": ["2026-12-11", last], "names": names}


# ── select_top_rs ──────────────────────────────────────────────────────────
class TestSelectTopRs:
    def test_ranks_by_rs_then_dollar_volume(self):
        r = radar({"A": name(97), "B": name(99, dv=20), "C": name(99, dv=500), "D": name(50)})
        picked, note = select_top_rs(r, "2026-12-15", slots=3)
        assert [p["ticker"] for p in picked] == ["C", "B", "A"]
        assert [p["rank"] for p in picked] == [1, 2, 3]
        assert picked[0]["rs"] == 99
        assert "3 of 4" in note

    def test_prefilter_drops_illiquid_far_from_high_and_under_50sma(self):
        r = radar({
            "OK": name(90),
            "THIN": name(99, dv=pc.TOP_RS_MIN_DOLLAR_VOL_M - 1),
            "DEEP": name(99, h52=-pc.TOP_RS_NEAR_HIGH_PCT - 0.1),
            "UNDER": name(99, ttm=255 & ~ABOVE50),
            "EDGE": name(80, dv=pc.TOP_RS_MIN_DOLLAR_VOL_M, h52=-pc.TOP_RS_NEAR_HIGH_PCT, ttm=ABOVE50),
        })
        picked, _ = select_top_rs(r, "2026-12-15")
        assert [p["ticker"] for p in picked] == ["OK", "EDGE"]

    def test_missing_values_skipped(self):
        r = radar({"A": name(None), "B": name(95, dv=None), "C": name(94, ttm=None), "D": name(60)})
        picked, _ = select_top_rs(r, "2026-12-15")
        assert [p["ticker"] for p in picked] == ["D"]

    def test_slot_cap(self):
        r = radar({f"T{i}": name(99 - i % 50) for i in range(60)})
        picked, _ = select_top_rs(r, "2026-12-15")
        assert len(picked) == pc.TOP_RS_SLOTS

    def test_stale_radar_skipped(self):
        # 12-09 → 12-15 is 4 sessions (10, 11, 14, 15) > TOP_RS_MAX_LAG_SESSIONS
        picked, note = select_top_rs(radar({"A": name(99)}, last="2026-12-09"), "2026-12-15")
        assert picked == [] and "sessions before" in note

    def test_lag_of_two_allowed(self):
        picked, _ = select_top_rs(radar({"A": name(99)}, last="2026-12-11"), "2026-12-15")
        assert [p["ticker"] for p in picked] == ["A"]

    def test_radar_ahead_of_picks_date_skipped(self):
        picked, note = select_top_rs(radar({"A": name(99)}, last="2026-12-16"), "2026-12-15")
        assert picked == [] and "after" in note

    def test_bad_file_and_disabled(self):
        assert select_top_rs({}, "2026-12-15")[0] == []
        assert select_top_rs({"name_fields": ["rs"], "dates": ["2026-12-14"], "names": {}}, "2026-12-15")[0] == []
        picked, note = select_top_rs(radar({"A": name(99)}), "2026-12-15", slots=0)
        assert picked == [] and "disabled" in note


def test_sessions_between_skips_weekends_and_holidays():
    assert sessions_between("2026-12-14", "2026-12-15") == 1
    assert sessions_between("2026-12-11", "2026-12-14") == 1        # Fri → Mon
    assert sessions_between("2026-12-24", "2026-12-28") == 1        # Christmas holiday
    assert sessions_between("2026-12-15", "2026-12-15") == 0
    assert sessions_between("2026-12-16", "2026-12-15") == -1


# ── URL + rows ─────────────────────────────────────────────────────────────
def test_ticker_list_url_uses_wide_block():
    cfg = pc.load_config()
    url = build_ticker_list_url(cfg, ["NVDA", "MRNA"], offset=21)
    assert "&t=NVDA,MRNA" in url
    assert "&f=" + ",".join(cfg["wide"]["base_filters"]) in url
    assert "&c=" + ",".join(str(c["id"]) for c in cfg["wide"]["columns"]) in url
    assert url.endswith("&r=21")


def _deltas():
    return pd.DataFrame([{"name": "Biotechnology", "rank_month": 5, "rank_quarter": 10, "rank_half": 20,
                          "momentum_score": 0.9, "regime_short_long": 0.2, "rs_score": 1.0}])


def test_build_top_rs_rows_group_and_grp_fields():
    cfg = pc.load_config()
    cols = pc.finviz_cols(cfg)
    picked = [{"ticker": "MRNA", "rs": 99, "rank": 1}, {"ticker": "ZZZ", "rs": 98, "rank": 2}]
    scraped = [{"Ticker": "MRNA", "Industry": "Biotechnology", "Price": "50"},
               {"Ticker": "ZZZ", "Industry": "Made Up Industry", "Price": "10"},
               {"Ticker": "EXTRA", "Industry": "Biotechnology"}]
    rows = build_top_rs_rows("2026-12-15", "t", picked, scraped, cols, _deltas())
    assert [r["ticker"] for r in rows] == ["MRNA", "ZZZ"]      # unrequested ticker dropped
    m, z = rows
    assert m["list_category"] == "top_rs" and m["selector_version"] == pc.SELECTOR_VERSION
    assert m["group"] == "Biotechnology"
    assert m["grp_rank_basis"] == "rs_rating" and m["grp_category_rank"] == 1
    assert m["grp_sum_mid_rank"] == 35 and m["grp_rank_month"] == 5
    assert m["grp_momentum_score_pctile"] == ""
    assert z["group"] == "Made Up Industry" and z["grp_rank_month"] == "" and z["grp_category_rank"] == 2
    assert set(pc.picks_columns(cfg)) >= set(m) - {"close_spark"}


def test_build_top_rs_rows_keeps_best_ranked_slots_that_came_back():
    # v8 TOP-RS-FILL: ask for more than the slots; ranks 1 and 3 are under the screener's $2B
    # floor and don't come back, so the kept 2 are ranks 2 and 4 (not 5), in rank order.
    cfg = pc.load_config()
    cols = pc.finviz_cols(cfg)
    picked = [{"ticker": t, "rs": 99, "rank": i + 1} for i, t in enumerate("ABCDE")]
    scraped = [{"Ticker": t, "Industry": "Biotechnology"} for t in ("E", "D", "B", "B")]
    rows = build_top_rs_rows("2026-12-15", "t", picked, scraped, cols, _deltas(), slots=2)
    assert sorted(r["ticker"] for r in rows) == ["B", "D"]
    assert sorted(r["grp_category_rank"] for r in rows) == [2, 4]


def test_top_rs_request_fits_page_budget():
    assert pc.TOP_RS_SLOTS <= pc.TOP_RS_REQUEST <= pc.TOP_RS_PAGE_CAP * 20


def test_build_top_rs_rows_empty():
    assert build_top_rs_rows("2026-12-15", "t", [], [], [], None) == []


# ── evaluate_picks keeps the GROUP scoreboard group-only ────────────────────
def test_load_selected_groups_leaves_out_stock_level_buckets(tmp_path):
    p = tmp_path / "picks.csv"
    p.write_text(
        "date,collected_at,list_category,selector_version,group,ticker\n"
        "2026-12-17,t,rotation,v7,Gold,AAA\n"
        "2026-12-17,t,top_rs,v7,Gold,BBB\n"
        "2026-12-17,t,top_rs,v7,Biotechnology,MRNA\n"
    )
    out = load_selected_groups(p)
    assert list(out["group"]) == ["Gold"]
    assert out.iloc[0]["buckets"] == "rotation"


def test_load_selected_groups_only_stock_level(tmp_path):
    p = tmp_path / "picks.csv"
    p.write_text("date,collected_at,list_category,selector_version,group,ticker\n"
                 "2026-12-17,t,top_rs,v7,Biotechnology,MRNA\n")
    assert len(load_selected_groups(p)) == 0


# ── study pure pieces ──────────────────────────────────────────────────────
def test_top_n_per_row_respects_mask():
    score = pd.DataFrame([[1, 5, 3, 4]], columns=list("abcd"), dtype=float)
    mask = pd.DataFrame([[True, False, True, True]], columns=list("abcd"))
    out = aps.top_n_per_row(score, mask, 2)
    assert out.iloc[0].tolist() == [False, False, True, True]


def test_proxy_selection_picks_turning_group():
    n = 300
    idx = pd.bdate_range("2025-01-01", periods=n)
    up = np.linspace(1, 3, n)                                  # steady leader
    turn = np.r_[np.linspace(3, 1, n - 20), np.linspace(1, 1.6, 20)]   # long fall, sharp turn
    flat = np.ones(n)
    cols = {}
    for g, path in (("Up", up), ("Turn", turn), ("Flat", flat)):
        for k in range(3):
            cols[f"{g}{k}"] = path * (1 + 0.001 * k)
    C = pd.DataFrame(cols, index=idx)
    mem = {g: [f"{g}{k}" for k in range(3)] for g in ("Up", "Turn", "Flat")}
    R = aps.basket_returns(C, mem)
    assert abs(R["m"]["Up"].iloc[-1] - (up[-1] / up[-22] - 1) * 100) < 1e-6
    rot_only = aps.proxy_selection(R, rotation_n=1, leaders_n=0, all_green_n=0).iloc[-1]
    assert rot_only.tolist() == [False, True, False]        # Up, Turn, Flat: the turn wins rotation
    both = aps.proxy_selection(R, rotation_n=1, leaders_n=2, all_green_n=0).iloc[-1]
    assert bool(both["Up"]) and bool(both["Turn"]) and not bool(both["Flat"])


def test_pwa_stock_level_buckets_mirror_config():
    import re
    html = (BASE_DIR / "docs" / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const PICK_STOCK_LEVEL_BUCKETS = new Set\(\[([^\]]*)\]\)", html)
    assert m
    assert tuple(re.findall(r"'([^']+)'", m.group(1))) == pc.STOCK_LEVEL_BUCKETS


# RADAR-NO-REWIND (2026-12-16): skipped or stale top_rs shows as a GitHub annotation.
def test_top_rs_alert():
    from collect_picks import top_rs_alert
    radar = {"dates": ["2026-12-14", "2026-12-15"]}
    picked = [{"ticker": "X", "rs": 99, "rank": 1}]
    assert top_rs_alert(radar, "2026-12-16", picked, "ok") is None          # lag 1 = normal
    assert top_rs_alert(radar, "2026-12-15", picked, "ok") is None          # lag 0
    a = top_rs_alert({"dates": ["2026-12-14"]}, "2026-12-16", picked, "ok")  # lag 2
    assert a.startswith("::warning::") and "2 sessions back" in a
    s = top_rs_alert(None, "2026-12-16", [], "radar file missing")
    assert s == "::warning::top_rs bucket skipped: radar file missing"
    assert top_rs_alert({}, "2026-12-16", picked, "ok") is None
