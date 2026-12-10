"""
Lookup picks header copy (docs/index.html renderLookupStage2).

The header and the ⓘ "How these differ" drawer describe two filters in plain words:
  - the list/Charts filter (market cap + three trend conditions, in renderLookupStage2)
  - the strict screener (screener_config.json button.base_filters)
If either changes, the copy must be revisited, so this test pins the facts the copy states.
No browser: plain text checks on the shipped HTML.
"""
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
HTML = (ROOT / "docs/index.html").read_text()


def test_header_and_button_names_replaced():
    assert "Today's picks in this group" in HTML
    assert "Strict screener ↗" in HTML
    assert "Stage-2 names in this group" not in HTML
    assert "Stage-2 screener ↗" not in HTML


def test_drawer_wired_with_accessible_toggle():
    assert 'id="stage2-info"' in HTML
    assert 'id="stage2-info-btn"' in HTML
    assert 'aria-controls="stage2-info"' in HTML
    assert "window.__toggleStage2Info" in HTML
    # closed by default so the first screen shows only the header
    assert 'id="stage2-info" class="hidden' in HTML


def test_drawer_describes_the_screener_filters_actually_sent():
    # The copy says: mid-cap and larger, price above 50-day, 20-day above 50-day.
    cfg = json.loads((ROOT / "data/picks/screener_config.json").read_text())["button"]
    assert sorted(cfg["base_filters"]) == sorted(["cap_midover", "ta_sma20_sa50", "ta_sma50_pa"])
    assert "every mid-cap and larger name" in HTML
    assert "price above the 50-day" in HTML
    assert "20-day above the 50-day" in HTML


def test_drawer_describes_the_list_filter_actually_applied():
    # The copy says: above 50-day OR above 200-day OR 20-day above 50-day.
    assert "const passes = (!isNaN(sma50) && sma50 > 0)" in HTML
    assert "(!isNaN(sma200) && sma200 > 0)" in HTML
    assert "(!isNaN(sma50) && !isNaN(sma20) && sma50 > sma20)" in HTML
    assert "price above 50d or 200d MA, or 20d above 50d" in HTML


def test_market_cap_in_copy_comes_from_the_constant():
    assert "$${MIN_MARKET_CAP_B}B" in HTML
