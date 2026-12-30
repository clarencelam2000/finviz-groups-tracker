"""Tests for scripts/theme_breadth.py (THEME-BREADTH). No network."""
import json
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import theme_breadth as tb  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "finviz_screener_industry_sample.html"


# ── Finviz parsing ──────────────────────────────────────────────────────────
def test_parse_industry_options_skips_shells():
    opts = tb.parse_industry_options(FIXTURE.read_text())
    values = [v for v, _ in opts]
    assert "advertisingagencies" in values and "aerospacedefense" in values
    assert "" not in values and "stocksexshell" not in values and "shellcompanies" not in values
    assert dict(opts)["aerospacedefense"] == "Aerospace & Defense"


def test_parse_industry_options_missing():
    assert tb.parse_industry_options("<html>blocked</html>") == []


def test_parse_screener_rows():
    rows = tb.parse_screener_rows(FIXTURE.read_text())
    assert [r["ticker"] for r in rows] == ["NVDA", "TSM", "AVGO"]
    assert all(r["industry"] == "Semiconductors" for r in rows)
    assert rows[0]["market_cap_m"] > 1_000_000  # millions


def test_parse_screener_rows_empty_page():
    assert tb.parse_screener_rows("<html></html>") == []


def test_select_members_floor_topn_dedupe():
    rows = [{"ticker": "A", "market_cap_m": 5000}, {"ticker": "B", "market_cap_m": 999},
            {"ticker": "C", "market_cap_m": 20000}, {"ticker": "A", "market_cap_m": 5000},
            {"ticker": "D", "market_cap_m": None}, {"ticker": "E", "market_cap_m": 1000}]
    assert tb.select_members(rows) == ["C", "A", "E"]
    assert tb.select_members(rows, top_n=2) == ["C", "A"]


def test_members_stale():
    fresh = {"fetched": "2026-12-08", "industries": {"X": ["A"]}}
    assert not tb.members_stale(fresh, date(2026, 12, 10))
    assert tb.members_stale(fresh, date(2026, 12, 20))
    assert tb.members_stale(None, date(2026, 12, 10))
    assert tb.members_stale({"fetched": "bad", "industries": {"X": []}}, date(2026, 12, 10))
    assert tb.members_stale({"fetched": "2026-12-10", "industries": {}}, date(2026, 12, 10))


def test_fetch_members_paginates_and_records_failures():
    page = FIXTURE.read_text()
    calls = []

    def get(url):
        calls.append(url)
        if "industry_agriculturalinputs" in url:
            raise OSError("boom")
        return page

    out, failed = tb.fetch_members(get, sleep=lambda s: None)
    assert failed == ["Agricultural Inputs"]
    # 3-row page is short → one page per industry, no second offset requested
    assert not any("r=21" in u for u in calls)
    assert out["Advertising Agencies"] == ["NVDA", "TSM", "AVGO"]


# ── Prices ──────────────────────────────────────────────────────────────────
# 2026-12-08 / 09 / 10, 09:30 ET (14:30 UTC)
TS = [1796740200, 1796826600, 1796913000]


def test_closes_from_spark_et_dates_and_nulls():
    payload = {"AAA": {"timestamp": TS, "close": [1.0, None, 3.0]},
               "BAD": {"timestamp": TS},  # no close key (symbol error)
               "LEN": {"timestamp": TS, "close": [1.0]}}
    out = tb.closes_from_spark(payload)
    assert list(out) == ["AAA"]
    s = out["AAA"]
    assert [d.strftime("%Y-%m-%d") for d in s.index] == ["2026-12-08", "2026-12-10"]


def test_closes_from_chart():
    payload = {"chart": {"result": [{"timestamp": TS,
                                     "indicators": {"quote": [{"close": [1, 2, 3]}]}}]}}
    assert list(tb.closes_from_chart(payload)) == [1.0, 2.0, 3.0]
    assert tb.closes_from_chart({"chart": {"result": None}}) is None


def test_drop_unsettled():
    idx = pd.to_datetime(["2026-12-09", "2026-12-10"])
    C = pd.DataFrame({"A": [1.0, 2.0]}, index=idx)
    assert len(tb.drop_unsettled(C, datetime(2026, 12, 10, 12, 0))) == 1
    assert len(tb.drop_unsettled(C, datetime(2026, 12, 10, 16, 20))) == 2
    assert len(tb.drop_unsettled(C, datetime(2026, 12, 11, 9, 0))) == 2


def test_fetch_closes_batches(monkeypatch):
    seen = []

    def get_json(url):
        syms = url.split("symbols=")[1].split("&")[0].split(",")
        seen.append(len(syms))
        return {s: {"timestamp": TS, "close": [1, 2, 3]} for s in syms}

    out = tb.fetch_closes([f"S{i}" for i in range(45)], "6mo", get_json=get_json,
                          sleep=lambda s: None)
    assert seen == [20, 20, 5] and len(out) == 45


# ── Breadth ─────────────────────────────────────────────────────────────────
def _closes(n_days=80, n_names=10, up=True):
    idx = pd.bdate_range("2026-01-01", periods=n_days)
    base = np.arange(n_days, dtype=float) + 100
    data = {f"T{i}": (base if up else base[::-1]) + i for i in range(n_names)}
    return pd.DataFrame(data, index=idx)


def test_basket_breadth_all_up_and_warmup():
    b = tb.basket_breadth(_closes())
    assert pd.isna(b.b21.iloc[0]) and b.n.iloc[0] == 0
    assert b.b21.iloc[-1] == 100 and b.b10.iloc[-1] == 100 and b.n.iloc[-1] == 10
    d = tb.basket_breadth(_closes(up=False))
    assert d.b21.iloc[-1] == 0 and d.b10.iloc[-1] == 0


def test_basket_breadth_partial_coverage():
    C = _closes()
    C.loc[C.index[-1], "T0"] = np.nan  # one name missing today → not counted
    b = tb.basket_breadth(C)
    assert b.n.iloc[-1] == 9 and b.b21.iloc[-1] == 100


def test_basket_breadth_gap_skips_one_day_only():
    # THEME-BREADTH-SMA-GAP: a missing bar 5 sessions ago must not drop the name from the
    # 10SMA count for the following sessions (it did with a shared-index rolling window).
    C = _closes()
    C.loc[C.index[-5], "T0"] = np.nan
    b = tb.basket_breadth(C)
    assert b.b10.iloc[-1] == 100 and b.b21.iloc[-1] == 100
    sma = tb.basket_breadth(C.drop(columns=[c for c in C.columns if c != "T0"]))
    assert sma.b10.iloc[-4:].notna().all()  # T0 counted again right after its gap day


def test_breadth_rows_min_names_and_warmup():
    C = _closes(n_names=10)
    members = {"Big": [f"T{i}" for i in range(10)], "Small": ["T0", "T1"]}
    rows = tb.breadth_rows(members, C)
    assert {r["basket"] for r in rows} == {"Big"}
    assert len(rows) == len(C) - tb.EMA_WARMUP_BARS
    rows5 = tb.breadth_rows(members, C, C.index[-5:])
    assert len(rows5) == 5 and rows5[-1]["pct_above_21ema"] == 100.0
    assert tb.breadth_rows(members, pd.DataFrame()) == []


def test_upsert_last_write_wins_and_empty(tmp_path):
    p = tmp_path / "breadth.csv"
    p.write_text(",".join(tb.BREADTH_COLUMNS) + "\n")  # header-only file
    r = lambda d, b, v: {"date": d, "basket_type": "industry", "basket": b,
                         "pct_above_10sma": v, "pct_above_21ema": v, "n": 10}
    tb.upsert_breadth(p, [r("2026-12-09", "A", 10.0), r("2026-12-09", "B", 20.0)])
    df = tb.upsert_breadth(p, [r("2026-12-09", "A", 55.0), r("2026-12-10", "A", 60.0)])
    assert len(df) == 3
    assert df[(df.date == "2026-12-09") & (df.basket == "A")].pct_above_21ema.item() == 55.0
    assert p.read_text().splitlines()[0] == ",".join(tb.BREADTH_COLUMNS)
    assert len(tb.upsert_breadth(p, [])) == 3


def test_recent_payload_wide_layout():
    df = pd.DataFrame([
        {"date": "2026-12-08", "basket_type": "industry", "basket": "A", "pct_above_10sma": 10.0, "pct_above_21ema": 20.0, "n": 9},
        {"date": "2026-12-09", "basket_type": "industry", "basket": "A", "pct_above_10sma": 30.0, "pct_above_21ema": 40.0, "n": 10},
        {"date": "2026-12-09", "basket_type": "industry", "basket": "B", "pct_above_10sma": 50.0, "pct_above_21ema": 60.0, "n": 12},
        {"date": "2026-12-09", "basket_type": "theme", "basket": "Z", "pct_above_10sma": 1.0, "pct_above_21ema": 1.0, "n": 12},
    ])
    p = tb.recent_payload(df, sessions=2, generated_at="t")
    assert p["dates"] == ["2026-12-08", "2026-12-09"]
    assert p["baskets"]["A"] == {"n": 10, "nn": [9, 10], "b10": [10.0, 30.0], "b21": [20.0, 40.0]}
    assert p["baskets"]["B"]["b21"] == [None, 60.0]
    assert "Z" not in p["baskets"]
    assert tb.recent_payload(df, sessions=1)["dates"] == ["2026-12-09"]
    json.dumps(p)  # serializable


def test_recent_payload_empty():
    p = tb.recent_payload(pd.DataFrame(columns=tb.BREADTH_COLUMNS))
    assert p["dates"] == [] and p["baskets"] == {}


# ── Themes (THEME-BREADTH-THEMES) ───────────────────────────────────────────
THEME_FIXTURE = Path(__file__).parent / "fixtures" / "finviz_screener_theme_sample.html"


def test_parse_theme_options():
    opts = dict(tb.parse_theme_options(THEME_FIXTURE.read_text()))
    assert "artificialintelligence" in opts and "" not in opts
    assert opts["artificialintelligence"] == "Artificial Intelligence"
    assert tb.parse_theme_options("<html></html>") == []


def test_dedupe_themes_drops_widely_shared_names():
    themes = {"A": ["MEGA", "a1", "SHARED3"], "B": ["MEGA", "b1", "SHARED3"],
              "C": ["MEGA", "c1", "SHARED3"], "D": ["MEGA", "d1"]}
    out = tb.dedupe_themes(themes, max_shared=3)
    assert out == {"A": ["a1", "SHARED3"], "B": ["b1", "SHARED3"], "C": ["c1", "SHARED3"], "D": ["d1"]}
    assert tb.dedupe_themes(themes, max_shared=2)["A"] == ["a1"]
    # a ticker listed twice in one theme counts once
    assert tb.dedupe_themes({"A": ["X", "X"], "B": ["X"]}, max_shared=2) == {"A": ["X", "X"], "B": ["X"]}
    assert tb.dedupe_themes({}) == {}


def test_fetch_theme_lists_paginates_until_short_page():
    page = THEME_FIXTURE.read_text()  # 3 rows per page → one page per theme
    calls = []

    def get(url):
        calls.append(url)
        if "theme_autonomoussystems" in url:
            raise OSError("boom")
        return page

    out, failed = tb.fetch_theme_lists(get, sleep=lambda s: None)
    assert failed == ["Autonomous Systems"]
    assert out["Artificial Intelligence"] == ["GOOGL", "MSFT", "AMZN"]
    assert not any("r=21" in u for u in calls)


def test_fetch_theme_lists_stops_when_page_repeats():
    page = THEME_FIXTURE.read_text()
    calls = []

    def get(url):
        calls.append(url)
        return page

    # Pretend the page size is 3 so a full page continues, then stops when no new names come back.
    orig = tb.SCREENER_PAGE_SIZE
    tb.SCREENER_PAGE_SIZE = 3
    try:
        out, _ = tb.fetch_theme_lists(get, sleep=lambda s: None)
    finally:
        tb.SCREENER_PAGE_SIZE = orig
    assert out["Artificial Intelligence"] == ["GOOGL", "MSFT", "AMZN"]
    assert sum("theme_artificialintelligence" in u for u in calls) == 2


def test_breadth_rows_and_recent_payload_by_basket_type():
    C = _closes(n_names=10)
    rows = tb.breadth_rows({"T": [f"T{i}" for i in range(10)]}, C, C.index[-2:], basket_type="theme")
    assert {r["basket_type"] for r in rows} == {"theme"}
    df = pd.DataFrame(rows, columns=tb.BREADTH_COLUMNS)
    assert list(tb.recent_payload(df, basket_type="theme")["baskets"]) == ["T"]
    assert tb.recent_payload(df)["baskets"] == {}  # default industry view ignores theme rows


# --- THEME-BREADTH-REFRESH-BACKOFF (2026-12-11): pin the 429 retry/backoff in PageFetcher.get ---

class _Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body.encode()


def _http429(url):
    import urllib.error
    return urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)


def test_page_fetcher_retries_429_with_backoff_then_succeeds(monkeypatch):
    calls, waits = [], []
    def fake_urlopen(req, timeout=None):
        calls.append(req.full_url)
        if len(calls) < 3:
            raise _http429(req.full_url)
        return _Resp('{"key":"industry","options":[]}')
    monkeypatch.setattr(tb.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(tb.time, "sleep", waits.append)
    f = tb.PageFetcher()
    assert '"key":"industry"' in f.get("https://finviz.com/screener")
    assert waits == list(tb.FINVIZ_429_BACKOFF_S)
    assert f.mode == "http"


def test_page_fetcher_persistent_429_blocks_run_without_browser(monkeypatch):
    def fake_urlopen(req, timeout=None):
        raise _http429(req.full_url)
    monkeypatch.setattr(tb.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(tb.time, "sleep", lambda s: None)
    monkeypatch.setattr(tb.PageFetcher, "_browser_get",
                        lambda self, url: pytest.fail("a rate limit must not fall back to Chromium"))
    f = tb.PageFetcher()
    with pytest.raises(RuntimeError, match="rate limit"):
        f.get("https://finviz.com/screener")
    assert f.mode == "blocked"
    with pytest.raises(RuntimeError, match="unreachable"):
        f.get("https://finviz.com/screener")


def test_spark_null_last_close_filled_from_fullday_price():
    d = {"timestamp": [1797345000, 1797431400], "close": [10.0, None], "fulldayPrice": 11.5}
    assert tb.spark_closes_filled(d) == [10.0, 11.5]
    out = tb.closes_from_spark({"AAA": d})
    assert out["AAA"].iloc[-1] == 11.5 and len(out["AAA"]) == 2
    # a null in the middle stays null (dropped by _series); no fullday price -> unchanged
    assert tb.spark_closes_filled({"close": [None, 2.0], "fulldayPrice": 3}) == [None, 2.0]
    assert tb.spark_closes_filled({"close": [1.0, None]}) == [1.0, None]
    assert tb.spark_closes_filled({"close": [1.0, None], "fulldayPrice": 0}) == [1.0, None]


def test_keep_fuller_rows_blocks_partial_rewrite():
    old = pd.DataFrame([
        {"date": "2026-12-17", "basket_type": "industry", "basket": "A", "pct_above_10sma": 50,
         "pct_above_21ema": 60, "n": 40},
        {"date": "2026-12-17", "basket_type": "industry", "basket": "B", "pct_above_10sma": 50,
         "pct_above_21ema": 60, "n": 20},
    ])
    new = [
        {"date": "2026-12-17", "basket_type": "industry", "basket": "A", "pct_above_10sma": 1,
         "pct_above_21ema": 1, "n": 29},          # 29 < 0.9 * 40 -> keep stored
        {"date": "2026-12-17", "basket_type": "industry", "basket": "B", "pct_above_10sma": 1,
         "pct_above_21ema": 1, "n": 19},          # 19 >= 18 -> rewrite
        {"date": "2026-12-18", "basket_type": "industry", "basket": "A", "pct_above_10sma": 1,
         "pct_above_21ema": 1, "n": 10},          # new session -> always written
    ]
    kept, dropped = tb.keep_fuller_rows(old, new)
    assert dropped == 1
    assert [(r["date"], r["basket"]) for r in kept] == [("2026-12-17", "B"), ("2026-12-18", "A")]
    assert tb.keep_fuller_rows(old, new, share=0)[1] == 0
    assert tb.keep_fuller_rows(pd.DataFrame(columns=tb.BREADTH_COLUMNS), new)[1] == 0


def test_theme_baskets_keeps_widely_shared_names_in_their_home_themes():
    # X sits in 4 themes (> THEME_MAX_SHARED 3); its sub-themes point at Cyber (2 votes) and Cloud (1).
    themes = {"Cyber": ["X", "c1", "c2"], "Cloud": ["X", "d1"], "AI": ["X", "a1"], "Big": ["X", "b1", "b2", "b3"]}
    subs = {"Cyber - Endpoint": ["X", "c1"], "Cyber - Network": ["X", "c2"], "Cloud - Infra": ["X", "d1"],
            "AI - Chips": ["a1"]}
    out = tb.theme_baskets(themes, subs, max_shared=3, home_n=2)
    assert out["Cyber"] == ["X", "c1", "c2"] and out["Cloud"] == ["X", "d1"]
    assert out["AI"] == ["a1"] and out["Big"] == ["b1", "b2", "b3"]
    # A name in <= max_shared themes is never touched.
    assert tb.theme_baskets({"A": ["y"], "B": ["y"]}, subs, max_shared=3, home_n=1) == {"A": ["y"], "B": ["y"]}


def test_theme_baskets_falls_back_to_drop_rule():
    themes = {k: ["X", k.lower()] for k in "ABCD"}
    # No sub-theme file → old rule; no sub-theme vote for X → dropped too.
    assert tb.theme_baskets(themes, None, max_shared=3) == tb.dedupe_themes(themes, 3)
    assert tb.theme_baskets(themes, {"A - x": ["a"]}, max_shared=3)["A"] == ["a"]


def test_theme_baskets_tie_goes_to_smaller_theme():
    themes = {"Small": ["X", "s"], "Large": ["X", "l1", "l2", "l3"], "C": ["X"], "D": ["X"]}
    subs = {"S1": ["X", "s"], "L1": ["X", "l1"]}
    assert tb.theme_baskets(themes, subs, max_shared=3, home_n=1)["Small"] == ["X", "s"]
    assert "X" not in tb.theme_baskets(themes, subs, max_shared=3, home_n=1)["Large"]


def test_recent_payload_adds_per_session_n_and_members():
    df = pd.DataFrame([
        {"date": "2026-12-16", "basket_type": "theme", "basket": "T", "pct_above_10sma": 50.0, "pct_above_21ema": 40.0, "n": 20},
        {"date": "2026-12-17", "basket_type": "theme", "basket": "T", "pct_above_10sma": 60.0, "pct_above_21ema": 45.0, "n": 12},
    ])
    out = tb.recent_payload(df, basket_type="theme", members={"T": ["a", "b"]})
    b = out["baskets"]["T"]
    assert b["n"] == 12 and b["nn"] == [20, 12] and b["m"] == ["a", "b"]
    assert "m" not in tb.recent_payload(df, basket_type="theme")["baskets"]["T"]


def test_keep_fuller_rows_lets_a_member_refresh_shrink_a_basket():
    old = pd.DataFrame([{"date": "2026-12-17", "basket_type": "industry", "basket": "A",
                         "pct_above_10sma": 50.0, "pct_above_21ema": 50.0, "n": 12}])
    new = [{"date": "2026-12-17", "basket_type": "industry", "basket": "A",
            "pct_above_10sma": 40.0, "pct_above_21ema": 40.0, "n": 9}]
    assert tb.keep_fuller_rows(old, new)[1] == 1
    kept, dropped = tb.keep_fuller_rows(old, new, skip_types={"industry"})
    assert dropped == 0 and kept == new


def test_written_today_only_for_a_fresh_member_file():
    from datetime import date as _d
    today = _d(2026, 12, 18)
    assert tb.written_today({"fetched": "2026-12-18"}, today)
    assert not tb.written_today({"fetched": "2026-12-11"}, today)  # blocked → old file
    assert not tb.written_today(None, today)


# ── Sub-theme refresh (THEME-HOME-REFRESH) ──────────────────────────────────
def _subtheme_page():
    opts = [{"value": "", "label": "Any"}, {"value": "aichips", "label": "AI - Chips &amp; hardware"},
            {"value": "cloudsec", "label": "Cybersecurity - Cloud"}, {"value": "modal", "label": "Custom"}]
    return '<html><script>var f = {"key":"subtheme","options":' + json.dumps(opts) + '};</script></html>'


def test_parse_subtheme_options():
    assert tb.parse_filter_options(_subtheme_page(), "subtheme") == [
        ("aichips", "AI - Chips & hardware"), ("cloudsec", "Cybersecurity - Cloud")]


def test_subthemes_due_new_first_then_oldest_and_skips_fresh():
    opts = [("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")]
    cur = {"fetched": "2026-12-01", "subthemes": {"A": [], "B": [], "C": []},
           "dates": {"A": "2026-12-19", "B": "2026-12-05"}}       # C has no date → file's fetched
    due = tb.subthemes_due(opts, cur, date(2026, 12, 20), max_age_days=7)
    assert due == [("d", "D"), ("c", "C"), ("b", "B")]          # D never fetched; A is fresh
    assert tb.subthemes_due(opts, None, date(2026, 12, 20)) == [("a", "A"), ("b", "B"), ("c", "C"), ("d", "D")]


def test_merge_subthemes_dates_drops_retired_and_keeps_unfetched():
    cur = {"fetched": "2026-12-10", "subthemes": {"A": ["X"], "B": ["Y"], "OLD": ["Z"]}}
    new = tb.merge_subthemes(cur, {"A": ["X", "W"]}, [("a", "A"), ("b", "B")], date(2026, 12, 20), "src")
    assert new["subthemes"] == {"A": ["X", "W"], "B": ["Y"]}
    assert new["dates"] == {"A": "2026-12-20", "B": "2026-12-10"}
    assert new["fetched"] == "2026-12-10"
    # No options (a bad page) never drops lists.
    keep = tb.merge_subthemes(cur, {}, [], date(2026, 12, 20), "src")
    assert set(keep["subthemes"]) == {"A", "B", "OLD"}


def test_fetch_subtheme_lists_respects_budget_and_failures():
    page = THEME_FIXTURE.read_text()  # 3 rows → one page per list
    calls = []

    def get(url):
        calls.append(url)
        if "subtheme_bad" in url:
            raise OSError("boom")
        return page

    todo = [("one", "One"), ("bad", "Bad"), ("two", "Two"), ("three", "Three")]
    out, failed = tb.fetch_subtheme_lists(get, todo, budget=3, sleep=lambda s: None)
    assert failed == ["Bad"]
    assert list(out) == ["One", "Two"] and out["One"] == ["GOOGL", "MSFT", "AMZN"]
    assert len(calls) == 3 and all("f=subtheme_" in u for u in calls)


def test_refreshed_file_feeds_theme_baskets():
    # A stock in 4 themes with a fresh sub-theme vote counts in its home themes.
    themes = {"AI": ["MEGA", "a"], "Chips": ["MEGA", "c"], "Cloud": ["MEGA", "d"], "Sec": ["MEGA", "e"]}
    merged = tb.merge_subthemes(None, {"AI - chips": ["MEGA", "a"], "Chips - fabs": ["MEGA", "c"]},
                                [("x", "AI - chips"), ("y", "Chips - fabs")], date(2026, 12, 20), "src")
    out = tb.theme_baskets(themes, merged["subthemes"], max_shared=3, home_n=2)
    assert "MEGA" in out["AI"] and "MEGA" in out["Chips"]
    assert "MEGA" not in out["Cloud"] and "MEGA" not in out["Sec"]


def test_refresh_subthemes_writes_a_slice(tmp_path, monkeypatch):
    rows = THEME_FIXTURE.read_text()
    calls = []

    class FakeFetcher:
        mode = "http"
        caps: dict = {}

        def get(self, url):
            calls.append(url)
            return _subtheme_page() if url == tb.SCREENER_FILTERS_URL else rows

        def close(self):
            pass

    monkeypatch.setattr(tb, "PageFetcher", FakeFetcher)
    monkeypatch.setattr(tb.time, "sleep", lambda s: None)
    path = tmp_path / "theme_subthemes.json"
    path.write_text(json.dumps({"fetched": "2026-12-10", "subthemes": {"Cybersecurity - Cloud": ["OLD"]}}))
    out = tb.refresh_subthemes(path, date(2026, 12, 20), budget=2)   # 1 options page + 1 list
    saved = json.loads(path.read_text())
    assert saved == out
    # The never-fetched list goes first; the budget leaves the old one for the next run.
    assert saved["subthemes"]["AI - Chips & hardware"] == ["GOOGL", "MSFT", "AMZN"]
    assert saved["subthemes"]["Cybersecurity - Cloud"] == ["OLD"]
    assert saved["dates"] == {"AI - Chips & hardware": "2026-12-20", "Cybersecurity - Cloud": "2026-12-10"}
    assert len(calls) == 2


def test_fetch_subtheme_lists_challenge_page_fails_and_budget_cut_is_not_saved():
    rows = THEME_FIXTURE.read_text()
    challenge = "<html>Just a moment...</html>"
    out, failed = tb.fetch_subtheme_lists(lambda u: challenge, [("a", "A")], budget=5, sleep=lambda s: None)
    assert out == {} and failed == ["A"]
    # A full page (size 3 here) stopped by the budget is left out so it stays due.
    orig = tb.SCREENER_PAGE_SIZE
    tb.SCREENER_PAGE_SIZE = 3
    try:
        out, failed = tb.fetch_subtheme_lists(lambda u: rows, [("a", "A")], budget=1, sleep=lambda s: None)
    finally:
        tb.SCREENER_PAGE_SIZE = orig
    assert out == {} and failed == []


def test_merge_subthemes_keeps_a_list_when_the_answer_is_empty():
    cur = {"fetched": "2026-12-10", "subthemes": {"A": ["X"]}}
    new = tb.merge_subthemes(cur, {"A": []}, [("a", "A")], date(2026, 12, 20), "src")
    assert new["subthemes"]["A"] == ["X"] and new["dates"]["A"] == "2026-12-10"


def test_fetch_theme_lists_challenge_page_is_a_failure():
    page = THEME_FIXTURE.read_text()

    def get(url):
        return "<html>Just a moment...</html>" if "theme_autonomoussystems" in url else page

    out, failed = tb.fetch_theme_lists(get, sleep=lambda s: None)
    assert "Autonomous Systems" in failed and "Autonomous Systems" not in out


# ── Market caps (SCREEN-MCAP) ───────────────────────────────────────────────
def test_fetcher_collects_caps_from_every_page(monkeypatch):
    page = '"rows":[{"text":{"ticker":"BRK.B","type":"stock","industry":"Insurance - Diversified"},"numbers":{"marketCap":1060000.4}},{"text":{"ticker":"X","type":"stock"},"numbers":{}}]'
    f = tb.PageFetcher()
    monkeypatch.setattr(f, "_get", lambda url: page)
    assert f.get("u") == page and f.caps == {"BRK-B": 1060000.4} and f.industries == {"BRK-B": "Insurance - Diversified"}
    monkeypatch.setattr(tb, "parse_screener_rows", lambda p: 1 / 0)
    assert f.get("u") == page   # a page still comes back when its caps can't be read


def test_cap_session_is_the_last_settled_day():
    assert tb.cap_session(tb.datetime(2026, 12, 28, 22, 0)) == "2026-12-28"
    assert tb.cap_session(tb.datetime(2026, 12, 29, 0, 4)) == "2026-12-28"
    assert tb.cap_session(tb.datetime(2026, 12, 29, 9, 29)) == "2026-12-28"
    assert tb.cap_session(tb.datetime(2026, 12, 29, 9, 30)) is None and tb.cap_session(tb.datetime(2026, 12, 29, 15, 59)) is None   # mid-session: fits no close
    assert tb.cap_session(tb.datetime(2026, 12, 26, 13, 0)) == "2026-12-25"   # a Saturday


def test_save_caps_keeps_stocks_it_did_not_see(tmp_path):
    p = tmp_path / "caps.json"
    assert tb.save_caps({}, tb.datetime(2026, 12, 1, 22), p) == 0 and not p.exists()
    assert tb.save_caps({"A": 160}, tb.datetime(2026, 12, 1, 13), p) == 0 and not p.exists()
    tb.save_caps({"A": 100.4, "B": 50}, tb.datetime(2026, 12, 1, 22), p)
    tb.save_caps({"A": 120}, tb.datetime(2026, 12, 8, 22), p)
    assert json.loads(p.read_text())["caps"] == {"A": [120, "2026-12-08"], "B": [50, "2026-12-01"]}
    p.write_text("broken")
    assert tb.save_caps({"A": 1}, tb.datetime(2026, 12, 8, 22), p) == 0 and p.read_text() == "broken"


def test_save_caps_keeps_each_stocks_industry(tmp_path):
    """NARROW-NET-ZONE: the screener pages' industry per stock, merged like the caps, read back by theme_radar.load_industries."""
    from scripts import theme_radar as tr
    p = tmp_path / "caps.json"
    tb.save_caps({"A": 100, "B": 50}, tb.datetime(2026, 12, 1, 22), p, industries={"A": "Semiconductors", "B": "Banks - Regional"})
    tb.save_caps({"A": 120}, tb.datetime(2026, 12, 8, 22), p, industries={"A": "Semiconductor Equipment & Materials"})
    d = json.loads(p.read_text())
    assert d["industry"] == {"A": "Semiconductor Equipment & Materials", "B": "Banks - Regional"} and d["caps"]["B"] == [50, "2026-12-01"]
    assert tr.load_industries(p) == d["industry"] and tr.load_industries(tmp_path / "none.json") == {}
    tb.save_caps({"C": 10}, tb.datetime(2026, 12, 8, 22), tmp_path / "plain.json")
    assert "industry" not in json.loads((tmp_path / "plain.json").read_text())   # no industries seen: the file stays as it was
