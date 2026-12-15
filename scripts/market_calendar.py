"""NYSE trading calendar: the full-day holiday table, with no third-party imports.

Moved out of collect.py (FRESHNESS review, 2026-12-15) because collect.py imports playwright
at module level. Scripts that only need the calendar (check_freshness.py, validate_data.py)
used to fall back to "no holidays" when playwright was missing, which made every holiday read
as a missed session. collect.py re-exports both names, so `from collect import NYSE_HOLIDAYS`
still works. The PWA keeps its own copy (docs/index.html `NYSE_HOLIDAYS`), held equal to this
one by tests/test_pwa_freshness.py.
"""

# NYSE full-day market holidays (observed dates). Half-days (e.g. the day after
# Thanksgiving) still trade and are deliberately excluded. Extend this table as
# new years are scheduled — a year that is absent simply gets weekend-only
# handling for that year (holidays would then be stamped under their own date).
NYSE_HOLIDAYS = frozenset({
    # 2025
    "2025-01-01", "2025-01-20", "2025-02-17", "2025-04-18", "2025-05-26",
    "2025-06-19", "2025-07-04", "2025-09-01", "2025-11-27", "2025-12-25",
    # 2026
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25",
    "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
    # 2027
    "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
    "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24",
    # 2028 (New Year's Day 2028 is a Saturday; NYSE does not close Fri 2027-12-31 for it,
    # same as 2021-12-31, so there is no observed date in either year)
    "2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", 
    "2028-07-04", "2028-09-04", "2028-11-23", "2028-12-25",
    # 2029
    "2029-01-01", "2029-01-15", "2029-02-19", "2029-03-30", "2029-05-28", 
    "2029-06-19", "2029-07-04", "2029-09-03", "2029-11-22", "2029-12-25",
})

NYSE_HOLIDAY_YEARS = frozenset(int(d[:4]) for d in NYSE_HOLIDAYS)
