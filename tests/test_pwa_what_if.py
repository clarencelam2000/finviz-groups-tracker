"""TRADE-WHATIF (2026-12-23): in a trade replay, try another stop or skip a recorded sale and compare the R.

Node: pcWhatIf / pcWhatText. Playwright: the tap-only panel under the replay chart."""
from playwright.sync_api import sync_playwright

from tests import test_pwa_trade_replay as replay
from tests.test_pwa_lookup_setup import _bars
from tests.test_pwa_positions import _closed_row, server, wait_html  # noqa: F401

replay._HARNESS = replay._HARNESS.replace("'pcTradeAtText'", "'pcTradeAtText', 'pcWhatIf', 'pcWhatDay', 'pcWhatText'")
_js, D, BARS = replay._js, replay.D, {**replay.BARS, "o": [99, 100, 102, 105, 109, 94]}
NONE = {"stops": [], "skip": []}
# 10 bought at 100, first stop 95: 1R = 5. 4 sold at 110 on 12/4, the rest at 107.50 on 12/7.
ST = {"entry": 100, "d0": D[1], "r": 5, "real": True, "qty": 10, "stops": [[D[1], 95]], "trims": [[D[3], 110, None, 4]], "exit": {"d": D[4], "p": 107.5}}


def r(day, st=ST, **w):
    return round(_js("pcWhatIf", BARS, st, day, {**NONE, **w})["r"], 3)


def test_no_change_is_the_trade_as_it_was():
    assert r(D[4]) == r(D[5]) == 1.7 == round(_js("pcTradeWhole", ST, ST["exit"]), 3)
    assert r(D[2]) == 1.0 and r(D[3]) == round((4 * 10 + 6 * 12) / 50, 3)           # marked at the close, only what was known
    assert _js("pcWhatText", BARS, ST, D[5], NONE) == ""


def test_a_skipped_sale_leaves_at_the_real_exit():
    assert r(D[4], skip=[D[3]]) == 1.5
    text = _js("pcWhatText", BARS, ST, D[4], {**NONE, "skip": [D[3]]})
    assert text == "What if no sale 12/4: out 12/7 at 107.50, +1.5R · as it was: out 12/7 at 107.50, +1.7R · difference -0.2R (whole trade)"
    assert _js("pcWhatText", BARS, ST, D[2], {**NONE, "skip": [D[3]]}) == ""          # the sale isn't known yet


def test_a_stop_replaces_the_exit():
    # Hit the session after it is set, never the same day; the sale made before it still counts.
    w = {"stops": [{"d": D[3], "s": 107}]}
    x = _js("pcWhatIf", BARS, ST, D[4], {**NONE, **w})
    assert x["out"] == {"d": D[4], "p": 107} and round(x["r"], 3) == round((4 * 10 + 6 * 7) / 50, 3)
    assert _js("pcWhatIf", BARS, ST, D[3], {**NONE, **w})["out"] is None
    # Held past the real sale, then a gap under the stop fills at the open.
    w = {"stops": [{"d": D[2], "s": 98}]}
    assert _js("pcWhatIf", BARS, ST, D[4], {**NONE, **w})["out"] is None
    assert _js("pcWhatIf", BARS, ST, D[5], {**NONE, **w})["out"] == {"d": D[5], "p": 94}
    # Out before the sale: it never happened. A stop set later isn't known on an earlier day.
    dip = {**BARS, "l": [98, 99, 99, 108, 106, 89]}
    x = _js("pcWhatIf", dip, ST, D[5], {**NONE, "stops": [{"d": D[1], "s": 100.5}]})
    assert x["out"] == {"d": D[2], "p": 100.5} and x["trims"] == [] and round(x["r"], 3) == 0.1
    assert _js("pcWhatIf", BARS, ST, D[1], {**NONE, "stops": [{"d": D[2], "s": 103}]})["stop"] is None
    assert _js("pcWhatDay", BARS, ST, D[5], NONE) == D[4] and _js("pcWhatDay", BARS, ST, D[2], NONE) == D[2]
    # Holding on past the real exit: the stop moves from the day shown.
    assert _js("pcWhatDay", BARS, ST, D[5], {**NONE, "stops": [{"d": D[4], "s": 80}]}) == D[5]
    # Sold on a day with no session: the one before it.
    assert _js("pcWhatDay", BARS, {**ST, "exit": {"d": "2026-12-06", "p": 107.5}}, D[5], NONE) == D[3]


def test_missing_prices_and_two_sales_on_a_day():
    holes = {**BARS, "l": [98, 99, None, 108, 106, 89], "o": [99, 100, 102, 105, 109, None]}
    x = _js("pcWhatIf", holes, ST, D[5], {**NONE, "stops": [{"d": D[1], "s": 98}]})
    assert x["out"] == {"d": D[5], "p": 98}
    two = {**ST, "trims": [[D[3], 110, None, 2], [D[3], 111, None, 2]]}
    text = _js("pcWhatText", BARS, two, D[4], {**NONE, "skip": [D[3]]})
    assert text.startswith("What if no sale 12/4: out")
    assert "as it was: modeled exit 12/7" in _js("pcWhatText", BARS, {**ST, "exit": {**ST["exit"], "how": "modeled"}}, D[4], {**NONE, "skip": [D[3]]})


def test_without_recorded_sales_it_is_per_share():
    st = {**ST, "real": False, "trims": [[D[3], 110, 7]]}
    x = _js("pcWhatIf", BARS, st, D[4], NONE)
    assert x["r"] == 1.5 and x["trims"] == []


def test_the_panel(server):  # noqa: F811
    b = _bars()
    i = len(b["d"]) - 30
    row = _closed_row(**replay._trade(b, i, i + 12), initial_qty=10, remaining_qty=6)
    row["sales"] = {"trims": [[b["d"][i + 8], b["c"][i + 8], 4]], "exit_date": b["d"][i + 12], "rev": 1}
    with sync_playwright() as p:
        browser, page, errs = replay._open(p, [row])
        wait_html(page, "#positions-content", "Replay trade")
        page.locator(".pos-replay").dispatch_event("click")
        full = lambda sel: page.locator("#chart-full " + sel)
        tap = lambda sel: full(sel).first.dispatch_event("click")
        full(".pc-what-btn").wait_for(state="attached")
        assert full(".pc-what").count() == 0
        tap(".pc-what-btn")
        assert full(".pc-what-skip").count() == 0 and full(".pc-what-text").count() == 0
        full(".pc-what-in").fill("99999")
        tap(".pc-what-set")
        assert "Enter a stop under" in full(".pc-what-err").inner_text() and full(".pc-what-in").input_value() == "99999"
        page.evaluate("__pcReplayStep(1)")
        full(".pc-what-in").fill("99999")
        tap(".pc-what-set")
        page.evaluate("__pcReplayBuy()")
        assert full(".pc-what-err").count() == 0                                       # it named a later day's close
        full(".pc-replay-next").focus()
        for _ in range(3):
            page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.classList.contains('pc-replay-next')")
        page.evaluate("__pcReplayBuy()")
        page.evaluate("__pcReplayStep(5);__pcReplayStep(5)")
        assert full(".pc-what-err").count() == 0
        tap(".pc-what-skip")
        assert "no sale" in full(".pc-what-text").inner_text() and full(".pc-what-skip").get_attribute("aria-pressed") == "true"
        page.evaluate("__pcReplayStep(5)")
        assert "as it was: out" in full(".pc-what-text").inner_text()
        tap(".pc-what-at")                                                              # the first stop, held past the sale
        text = full(".pc-what-text").inner_text()
        assert "stop " in text and "still held" in text and "What-if stop" in full(".pc-svg-wrap, .pc-plot").first.inner_text()
        page.evaluate("__pcReplayBuy()")
        assert full(".pc-what-text").count() == 0                                      # nothing from later days
        page.evaluate("__pcReplayStep(-1)")
        assert "starts on your buy day" in full(".pc-what").inner_text()
        page.evaluate("__pcReplayStep(5);__pcReplayStep(5);__pcReplayStep(5)")
        assert "no sale" in full(".pc-what-text").inner_text()                         # and back again
        tap(".pc-what-clear")
        assert full(".pc-what-text").count() == 0
        tap(".pc-what-btn")
        assert full(".pc-what").count() == 0 and errs == []
        browser.close()
