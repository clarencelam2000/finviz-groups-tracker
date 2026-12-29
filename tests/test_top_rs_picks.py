"""The Picks list since selector v10 (PICKS-FROM-LISTS): select_lists, build_list_rows, the two runs that share the history,
evaluate_picks leaving stock-level lists out of the group scoreboard, and the pure pieces of scripts/analyze_picks_sources.py."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import picks_config as pc  # noqa: E402
from collect_picks import build_list_rows, build_ticker_list_url, select_lists  # noqa: E402
from evaluate_picks import load_selected_groups  # noqa: E402
import analyze_picks_sources as aps  # noqa: E402

# ── select_lists ───────────────────────────────────────────────────────────
D = "2026-12-28"


def radar(**blocks):
    return {"dates": ["2026-12-24", D], **{k: {"date": D, **v} for k, v in blocks.items()}}


class TestSelectLists:
    def test_every_list_and_its_cut(self):
        lh = {"won": 0.5, "rs": 70, "ses": 20, "sc": 1}
        got = select_lists(radar(
            stack={"names": {"B": {}, "A": {}}}, character={"w30": {"W": {}}, "broke": {"K": {}}},
            fallen={"items": {"F": {"ma200": 1}, "X": {"ma200": 0}}}, emergence={"items": {"E": {"p": 5}, "Y": {"p": 4}}},
            leader_health={"items": {"H": {**lh, "sc": 3, "won": None}, "V": lh, "V2": {**lh, "ses": 119},
                                     "N1": {**lh, "ses": 19}, "N2": {**lh, "ses": 120}, "N3": {**lh, "won": 0.49}, "N4": {**lh, "rs": 69}}},
            rested={"items": {"R": {"st": "forming"}, "Z": {"st": "running"}}}, reclaims={"items": {"C": {}}}))
        assert got == {"top_rs": ["B", "A"], "w30": ["W"], "back200": ["F"], "broke50": ["K"], "early": ["E"],
                       "won": ["V", "V2"], "health3": ["H"], "rested": ["R"], "reclaim": ["C"]}
        assert list(got) == list(pc.PICK_LISTS)

    def test_older_or_missing_block_is_left_out(self):
        r = radar(stack={"names": {"A": {}}}, character={"w30": {"W": {}}})
        r["character"]["date"] = "2026-12-24"
        assert select_lists(r) == {"top_rs": ["A"]}
        assert select_lists({}) == {}

    def test_real_radar_has_a_full_top_30(self):
        import json
        r = json.loads((BASE_DIR / "data/themes/radar_recent.json").read_text())
        got = select_lists(r)
        assert len(got["top_rs"]) == pc.TOP_RS_SLOTS
        assert len({t for v in got.values() for t in v}) <= pc.LIST_PAGE_CAP * pc.PAGE_SIZE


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


def test_build_list_rows_group_grp_fields_and_repeats():
    cfg = pc.load_config()
    cols = pc.finviz_cols(cfg)
    scraped = [{"Ticker": "MRNA", "Industry": "Biotechnology", "Price": "50"},
               {"Ticker": "ZZZ", "Industry": "Made Up Industry", "Price": "10"},
               {"Ticker": "EXTRA", "Industry": "Biotechnology"}]
    lists = {"top_rs": ["GONE", "MRNA", "ZZZ"], "won": ["MRNA"]}
    rows = build_list_rows("2026-12-29", "t", lists, scraped, cols, _deltas())
    assert [(r["list_category"], r["ticker"], r["grp_category_rank"]) for r in rows] == \
        [("top_rs", "MRNA", 2), ("top_rs", "ZZZ", 3), ("won", "MRNA", 1)]
    m, z = rows[0], rows[1]
    assert m["selector_version"] == pc.SELECTOR_VERSION and m["group"] == "Biotechnology"
    assert m["grp_rank_basis"] == "list" and m["grp_sum_mid_rank"] == 35 and m["grp_rank_month"] == 5
    assert z["group"] == "Made Up Industry" and z["grp_rank_month"] == ""
    assert set(pc.picks_columns(cfg)) >= set(m) - {"close_spark"}
    assert build_list_rows("d", "t", {}, [], [], None) == []


def test_ticker_list_url_held_block_has_no_filters():
    cfg = pc.load_config()
    url = build_ticker_list_url(cfg, ["XERS"], block="held")
    assert "&f=&" in url and "&t=XERS" in url
    assert [c["label"] for c in cfg["held"]["columns"]] == [c["label"] for c in cfg["wide"]["columns"]]


def test_the_two_runs_keep_each_others_rows(tmp_path):
    from collect_picks import is_list_row, write_picks
    cols = pc.picks_columns()
    old, new = tmp_path / "legacy.csv", tmp_path / "latest.csv"
    row = lambda c, t: {"date": "2026-12-29", "list_category": c, "ticker": t, "selector_version": "v10"}
    not_list = lambda r: not is_list_row(r)
    write_picks(tmp_path / "h", old, [row("rotation", "A")], "2026-12-29", cols, mine=not_list)
    write_picks(tmp_path / "h", new, [row("top_rs", "B")], "2026-12-29", cols, mine=is_list_row)
    write_picks(tmp_path / "h", old, [row("leaders", "C")], "2026-12-29", cols, mine=not_list)
    h = pd.read_csv(tmp_path / "h" / "picks_2026-12.csv")
    assert sorted(h["ticker"]) == ["B", "C"]
    assert list(pd.read_csv(new)["ticker"]) == ["B"] and list(pd.read_csv(old)["ticker"]) == ["C"]


def test_unhooked_rows_start_at_v10():
    assert pc.is_unhooked_row("rotation", "v10") and not pc.is_unhooked_row("rotation", "v9")
    assert not pc.is_unhooked_row("top_rs", "v10") and not pc.is_unhooked_row("rotation", "")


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


def test_pwa_filter_labels_match_the_row_labels():
    html = (BASE_DIR / "docs" / "index.html").read_text(encoding="utf-8")
    pick = lambda name: dict(re.findall(r"(\w+): '([^']+)'", re.search(rf"const {name} = \{{(.*?)\}};", html, re.S).group(1)))
    filt, rows = pick("PICK_FILTER_BUCKETS"), pick("CATEGORY_LABEL")
    assert list(filt) == list(pc.PICK_LISTS) + list(pc.LEGACY_BUCKETS)
    assert {k: rows[k] for k in filt} == filt


def test_a_stock_on_two_lists_keeps_its_first_and_focus_leads():
    from collect_morning import order_pick_levels
    rows = [{"ticker": "A", "list_category": "top_rs"}, {"ticker": "B", "list_category": "top_rs"}, {"ticker": "A", "list_category": "health3"}]
    got = order_pick_levels(["B", "GONE"], rows)
    assert [(r["ticker"], r["list_category"]) for r in got] == [("B", "top_rs"), ("A", "top_rs")]
    assert len(order_pick_levels([], rows, cap=1)) == 1
