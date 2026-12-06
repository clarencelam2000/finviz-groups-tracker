"""PICKS-SESSION-GUARD (2026-12-04 RCA of the missing 2026-12-02 pre-close status).

Pure tests, no Finviz / Playwright / network:
  - collect_picks.session_not_settled: an auto-dated run must not write today's
    picks before PICKS_EARLIEST_ET (the 2026-12-02 13:21 ET backstop fire).
  - collect_picks.picks_already_written: the schedule backstop dedupe.
  - collect_morning.select_reference_picks: a session run falls back to the latest
    date before today in picks.csv when picks_latest.csv is already dated today.
  - collect_picks.yml wiring: the schedule backstop syncs to the latest commit
    and passes --backstop; manual/Cloudflare dispatches don't.
"""

import csv
import sys
from datetime import datetime
from pathlib import Path

import pytest
import pytz
import yaml

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

import collect_morning as cm  # noqa: E402
from collect_picks import (  # noqa: E402
    PICKS_EARLIEST_ET,
    picks_already_written,
    session_not_settled,
)

ET = pytz.timezone("America/New_York")


def _et(y, mo, d, h, mi):
    return ET.localize(datetime(y, mo, d, h, mi))


# --- session_not_settled ----------------------------------------------------

def test_2026_12_02_backstop_fire_is_blocked():
    # The actual incident: run #197 started 18:21 UTC = 13:21 ET on a trading day.
    assert session_not_settled(_et(2026, 12, 2, 13, 21), "2026-12-02") is True


@pytest.mark.parametrize("h,mi", [(9, 31), (12, 0), (15, 59), (16, 29)])
def test_mid_session_and_just_after_close_blocked(h, mi):
    assert session_not_settled(_et(2026, 12, 2, h, mi), "2026-12-02") is True


@pytest.mark.parametrize("h,mi", [(16, 30), (17, 5), (22, 0)])
def test_after_settle_time_allowed(h, mi):
    assert session_not_settled(_et(2026, 12, 2, h, mi), "2026-12-02") is False


def test_pre_open_run_resolving_to_prior_day_allowed():
    # A normal late-night backstop (e.g. 01:58 ET) resolves to the PRIOR trading
    # date via trading_date()'s pre-09:00 rollback — settled data, not blocked.
    assert session_not_settled(_et(2026, 12, 2, 1, 58), "2026-12-01") is False


def test_earliest_constant_is_after_the_close():
    assert PICKS_EARLIEST_ET >= (16, 0)


# --- picks_already_written --------------------------------------------------

def _write(path, rows, fields=("date", "ticker")):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fields))
        w.writeheader()
        for r in rows:
            w.writerow(r)


def test_picks_already_written(tmp_path):
    p = tmp_path / "picks_latest.csv"
    _write(p, [{"date": "2026-12-03", "ticker": "AAA"}])
    assert picks_already_written(p, "2026-12-03") is True
    assert picks_already_written(p, "2026-12-04") is False


def test_picks_already_written_missing_file(tmp_path):
    assert picks_already_written(tmp_path / "nope.csv", "2026-12-03") is False


# --- select_reference_picks -------------------------------------------------

def test_reference_is_picks_latest_when_dated_before_today():
    latest = [{"date": "2026-12-01", "ticker": "AAA"}, {"date": "2026-12-01", "ticker": "BBB"}]
    rows, d, src = cm.select_reference_picks(latest, [], "2026-12-02")
    assert (d, src) == ("2026-12-01", "picks_latest")
    assert [r["ticker"] for r in rows] == ["AAA", "BBB"]


def test_reference_falls_back_when_picks_latest_dated_today():
    # The 2026-12-02 shape: picks_latest rewritten mid-session with today's date.
    latest = [{"date": "2026-12-02", "ticker": "MID"}]
    history = [
        {"date": "2026-11-30", "ticker": "OLD"},
        {"date": "2026-12-01", "ticker": "AAA"},
        {"date": "2026-12-01", "ticker": "BBB"},
        {"date": "2026-12-02", "ticker": "MID"},
    ]
    rows, d, src = cm.select_reference_picks(latest, history, "2026-12-02")
    assert (d, src) == ("2026-12-01", "picks_history")
    assert [r["ticker"] for r in rows] == ["AAA", "BBB"]


def test_reference_fallback_reads_history_file(tmp_path):
    hist = tmp_path / "picks.csv"
    _write(hist, [{"date": "2026-12-01", "ticker": "AAA"}, {"date": "2026-12-02", "ticker": "MID"}])
    rows, d, src = cm.select_reference_picks([{"date": "2026-12-02", "ticker": "MID"}],
                                             hist, "2026-12-02")
    assert (d, src, [r["ticker"] for r in rows]) == ("2026-12-01", "picks_history", ["AAA"])


def test_reference_empty_when_nothing_before_today():
    rows, d, _ = cm.select_reference_picks([{"date": "2026-12-02", "ticker": "X"}],
                                           [{"date": "2026-12-02", "ticker": "X"}], "2026-12-02")
    assert rows == [] and d is None


def test_reference_rows_feed_load_pick_levels():
    history = [{"date": "2026-12-01", "ticker": "AAA", "group": "G", "list_category": "leader",
                "High": "10", "Low": "9", "ATR": "0.5"}]
    rows, _, _ = cm.select_reference_picks([{"date": "2026-12-02", "ticker": "MID"}],
                                           history, "2026-12-02")
    levels = cm.load_pick_levels(rows)
    assert levels[0]["ticker"] == "AAA" and levels[0]["trigger"] == 10.0


# --- collect_picks.yml wiring -----------------------------------------------

def _picks_steps():
    wf = yaml.safe_load((BASE_DIR / ".github" / "workflows" / "collect_picks.yml").read_text())
    return wf["jobs"]["picks"]["steps"]


def test_backstop_flag_only_on_schedule_events():
    run = next(s for s in _picks_steps() if "collect_picks.py" in s.get("run", ""))["run"]
    assert "--backstop" in run
    assert "github.event_name == 'schedule'" in run


def test_schedule_backstop_syncs_to_latest_commit_before_running():
    steps = _picks_steps()
    names = [s.get("name", "") for s in steps]
    sync = next(i for i, s in enumerate(steps) if "Sync" in s.get("name", ""))
    collect = next(i for i, s in enumerate(steps) if "collect_picks.py" in s.get("run", ""))
    assert sync < collect, names
    assert steps[sync].get("if") == "github.event_name == 'schedule'"


@pytest.mark.parametrize("wf_name,job", [
    ("collect_preclose_status.yml", "preclose_status"),
    ("collect_morning.yml", "morning"),
])
def test_session_workflows_raise_an_issue_on_failure(wf_name, job):
    wf = yaml.safe_load((BASE_DIR / ".github" / "workflows" / wf_name).read_text())
    assert wf["permissions"].get("issues") == "write"
    steps = wf["jobs"][job]["steps"]
    alert = [s for s in steps if "gh issue" in s.get("run", "")]
    assert len(alert) == 1 and alert[0].get("if") == "failure()"
