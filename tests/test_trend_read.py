"""trend_read (TREND-PICKS): EMA9/21 rising, prior-low U&R and stop-in-ATR facts per pick."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import price_history as ph  # noqa: E402


def _bars(n=80, start=100.0, step=0.5):
    out = []
    for i in range(n):
        c = start + i * step
        out.append((f"d{i:03d}", c + 1, c - 1, c))
    return out


def test_happy_path_rising_uar():
    bars = _bars()
    last = bars[-1][3]
    prev_low = bars[-2][2]
    bars[-1] = (bars[-1][0], last + 1, prev_low - 0.5, last)  # undercut prior low, close above it
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_pdl"] is True and t["e9_up"] is True and t["e21_up"] is True
    assert t["prior_low"] == round(prev_low, 4)
    assert t["stop_atr"] == round((last - (prev_low - 0.5)) / t["atr"], 2)
    assert t["e9"] > t["e21"]


def test_not_uar_when_low_holds_prior_low():
    bars = _bars()
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_pdl"] is False


def test_not_uar_when_close_under_prior_low():
    bars = _bars()
    prev_low = bars[-2][2]
    bars[-1] = (bars[-1][0], prev_low + 1, prev_low - 2, prev_low - 1)
    assert ph.trend_read(bars, bars[-1][0])["uar_pdl"] is False


def test_falling_emas():
    bars = [(f"d{i:03d}", 200 - i * 0.5 + 1, 200 - i * 0.5 - 1, 200 - i * 0.5) for i in range(80)]
    t = ph.trend_read(bars, bars[-1][0])
    assert t["e9_up"] is False and t["e21_up"] is False


def test_short_history_none():
    bars = _bars(40)
    assert ph.trend_read(bars, bars[-1][0]) is None


def test_stale_date_none():
    bars = _bars()
    assert ph.trend_read(bars, "d999") is None
    assert ph.trend_read([], "d000") is None


def test_write_json_omits_none(tmp_path):
    p = tmp_path / "t.json"
    n = ph.write_trend_json(p, "d079", {"A": ph.trend_read(_bars(), "d079"), "B": None})
    doc = json.loads(p.read_text())
    assert n == 1 and list(doc["tickers"]) == ["A"] and doc["date"] == "d079"


# --- TOP-RS-SCORE checklist facts -------------------------------------------------------------

def test_checklist_keys_present_and_rounded():
    bars = _bars()
    t = ph.trend_read(bars, bars[-1][0])
    for k in ("adr20_pct", "ext21_atr", "ext9_atr", "stop_pct", "uar_e9", "uar_e10", "uar_e21",
              "uar_s50", "uar_any", "peak21_atr20", "first21"):
        assert k in t
    last = bars[-1]
    assert t["adr20_pct"] == round(sum((b[1] - b[2]) / b[3] * 100 for b in bars[-20:]) / 20, 2)
    assert t["stop_pct"] == round((last[3] - last[2]) / last[3] * 100, 2)
    assert t["ext21_atr"] > 0 and t["ext9_atr"] > 0
    assert t["uar_any"] is False and t["first21"] is False


def test_uar_of_each_line_and_any():
    bars = _bars()
    closes = [b[3] for b in bars]
    e9, e10, e21 = (ph.ema_series(closes, s) for s in (9, 10, 21))
    s50_prev = sum(closes[-51:-1]) / 50
    # a low under the 50SMA (lowest line) with a close above every line: all four U&Rs fire
    bars[-1] = (bars[-1][0], closes[-1] + 1, s50_prev - 1, closes[-1])
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_e9"] and t["uar_e10"] and t["uar_e21"] and t["uar_s50"] and t["uar_any"]
    # a low only under the 9EMA (still above EMA10/21/50): only e9 (+ any) fires
    bars = _bars()
    low = (e9[-2] + e10[-2]) / 2 if e9[-2] > e10[-2] else e9[-2] - 0.01
    bars[-1] = (bars[-1][0], closes[-1] + 1, e9[-2] - 0.01 if e9[-2] <= e10[-2] else low, closes[-1])
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_e9"] is True and t["uar_e21"] is False and t["uar_s50"] is False and t["uar_any"] is True


def test_uar_requires_close_back_above_line():
    bars = _bars()
    closes = [b[3] for b in bars]
    e21 = ph.ema_series(closes, 21)
    bars[-1] = (bars[-1][0], e21[-2], e21[-2] - 3, e21[-2] - 1)  # closes UNDER the prior EMA21
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_e21"] is False


def _spike_then_pullback(first=True):
    """Flat ~100, a spike well above the EMA21 (peak), then a pullback whose last bar U&Rs the EMA21."""
    px = [100.0 + (i % 3) * 0.1 for i in range(50)]
    px += [100, 104, 108, 112, 113, 113.5, 113, 112.5, 112, 111.5, 111, 110.5, 110, 109.5, 109, 108.5, 108]
    bars = [(f"d{i:03d}", c + 0.5, c - 0.5, c) for i, c in enumerate(px)]
    closes = [b[3] for b in bars]
    e21 = ph.ema_series(closes, 21)
    # last bar undercuts the prior EMA21 and closes back above it
    bars[-1] = (bars[-1][0], e21[-2] + 3, e21[-2] - 0.5, e21[-2] + 1.0)
    if not first:
        # an earlier bar after the peak dipped to the EMA21 -> not a *first* pullback
        i = 60
        e = ph.ema_series([b[3] for b in bars], 21)[i]
        bars[i] = (bars[i][0], bars[i][1], e - 0.2, bars[i][3])
    return bars


def test_first21_true_on_first_pullback():
    bars = _spike_then_pullback(True)
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_e21"] is True
    assert t["peak21_atr20"] is not None and t["peak21_atr20"] >= 2.0
    assert t["first21"] is True


def test_first21_false_when_an_earlier_pullback_touched():
    bars = _spike_then_pullback(False)
    t = ph.trend_read(bars, bars[-1][0])
    assert t["first21"] is False


def test_first21_false_without_a_big_stretch():
    bars = _bars(step=0.1)  # gentle drift: never 2 ATR above the EMA21
    closes = [b[3] for b in bars]
    e21 = ph.ema_series(closes, 21)
    bars[-1] = (bars[-1][0], closes[-1] + 1, e21[-2] - 0.2, closes[-1])
    t = ph.trend_read(bars, bars[-1][0])
    assert t["uar_e21"] is True and t["first21"] is False


def _gap_bars():
    """80 flat-ish bars, an up gap at bar 70 (low 105 > prior close 100), then drift above it."""
    bars = [(f"d{i:03d}", 101.0, 99.0, 100.0) for i in range(70)]
    bars.append(("d070", 108.0, 105.0, 107.0))   # up gap: zone 100..105
    for i in range(71, 79):
        bars.append((f"d{i:03d}", 109.0, 106.0, 108.0))
    return bars


def test_gap_reclaim_fact():
    bars = _gap_bars() + [("d079", 108.5, 103.0, 107.5)]   # into the zone, closes back over 105
    t = ph.trend_read(bars, "d079")
    assert t["gap_ctx"] == "test" and t["gap_zone"] == [100.0, 105.0]
    assert t["gap_tests"] == 0 and t["gap_n_up"] == 1 and t["gap_stack"] == 1
    assert t["gap_res_atr"] is None


def test_gap_near_and_none_and_overhead():
    inside = _gap_bars() + [("d079", 108.0, 104.0, 104.5)]  # into the zone, closes inside it
    assert ph.trend_read(inside, "d079")["gap_ctx"] == "inside"
    near = _gap_bars() + [("d079", 108.0, 105.2, 107.0)]    # low just above the 105 top
    assert ph.trend_read(near, "d079")["gap_ctx"] == "near"
    plain = _gap_bars() + [("d079", 109.0, 107.0, 108.0)]
    t = ph.trend_read(plain, "d079")
    assert t["gap_ctx"] is None and t["gap_zone"] is None
    # a down gap above: bars 60..69 sit at 120 then gap down to the 100s
    down = [(f"d{i:03d}", 121.0, 119.0, 120.0) for i in range(60)] + _gap_bars()[60:] + [("d079", 109.0, 107.0, 108.0)]
    down[60] = ("d060", 111.0, 99.0, 100.0)  # high 111 < prior close 120: down zone 111..120
    t = ph.trend_read(down, "d079")
    assert t["gap_res_atr"] is not None and t["gap_res_atr"] > 0
