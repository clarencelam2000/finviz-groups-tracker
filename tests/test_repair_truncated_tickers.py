"""Tests for the one-off 2026-07-16/17 truncated-ticker repair."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import repair_truncated_tickers as rt  # noqa: E402


def row(date, t, company, cat="leaders"):
    return {"date": date, "list_category": cat, "ticker": t, "Ticker": t, "Company": company}


def test_maps_by_company_and_letter():
    rows = [row("2026-07-15", "HSBC", "HSBC Holdings"), row("2026-07-16", "H", "HSBC Holdings")]
    new, changes, unresolved = rt.repair_rows(rows)
    assert new[1]["ticker"] == new[1]["Ticker"] == "HSBC"
    assert changes == [("2026-07-16", "H", "HSBC", "HSBC Holdings")]
    assert unresolved == []
    assert new[0] is rows[0]  # rows outside the dates untouched


def test_letter_must_match_and_ambiguous_is_unresolved():
    rows = [row("2026-07-15", "ABC", "Two Class Co"), row("2026-07-15", "ABD", "Two Class Co"),
            row("2026-07-16", "A", "Two Class Co"), row("2026-07-16", "Z", "Other Co")]
    _, changes, unresolved = rt.repair_rows(rows, manual={"Other Co": "QQQ"})
    assert changes == []
    assert len(unresolved) == 2  # ambiguous, and manual ticker with the wrong letter


def test_manual_fallback_and_other_dates_ignored():
    rows = [row("2026-07-17", "N", "NMI Holdings Inc"), row("2026-07-20", "C", "Citigroup")]
    new, changes, unresolved = rt.repair_rows(rows)
    assert new[0]["Ticker"] == "NMIH" and new[1]["Ticker"] == "C"
    assert len(changes) == 1 and unresolved == []


def test_duplicate_key_refused():
    rows = [row("2026-07-15", "AB", "X Co"), row("2026-07-16", "A", "X Co"),
            row("2026-07-16", "AB", "Y Co")]
    with pytest.raises(ValueError):
        rt.repair_rows(rows, manual={})
