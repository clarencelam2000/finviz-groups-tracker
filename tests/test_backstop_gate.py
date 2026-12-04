"""GH-CRON-DRIFT: collect.yml's GitHub schedule backstop only fills unsettled days."""

import sys
from datetime import datetime
from pathlib import Path

import pytz
import yaml

BASE_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(BASE_DIR / "scripts"))

from backstop_gate import BACKSTOP_SETTLED_ET, decide, is_settled  # noqa: E402

ET = pytz.timezone("America/New_York")


def _et(d, h, mi):
    return ET.localize(datetime(2026, 12, d, h, mi))


def _rows(date, collected_at):
    return [{"date": date, "collected_at": collected_at}]


# 2026-12-02 is a Wednesday. 22:05 UTC = 17:05 ET (EST); 20:50 UTC = 15:50 ET.
EOD = "2026-12-02T22:05:00Z"
PRECLOSE = "2026-12-02T20:50:00Z"


def test_is_settled_boundaries():
    assert is_settled(EOD, "2026-12-02") is True
    assert is_settled(PRECLOSE, "2026-12-02") is False
    assert is_settled("2026-12-02T21:30:00Z", "2026-12-02") is True   # exactly 16:30 ET
    assert is_settled("2026-12-03T12:00:00Z", "2026-12-02") is True   # next-morning rollback run
    assert is_settled("", "2026-12-02") is False


def test_mid_session_fire_with_no_eod_yet_skips():
    # The Dec 2 shape: a late backstop at 13:21 ET must not write intraday data.
    skip, why = decide(_et(2, 13, 21), [_rows("2026-12-01", "2026-12-01T22:05:00Z")] * 2)
    assert skip and "not settled" in why


def test_fire_after_cloudflare_eod_skips():
    skip, why = decide(_et(2, 18, 0), [_rows("2026-12-02", EOD)] * 2)
    assert skip and "already" in why


def test_fire_after_close_with_only_preclose_rows_runs():
    # Cloudflare EOD missed: only the 15:50 intraday snapshot exists -> fill it.
    skip, _ = decide(_et(2, 18, 0), [_rows("2026-12-02", PRECLOSE)] * 2)
    assert skip is False


def test_next_morning_fire_fills_missed_day():
    # 07:00 ET Dec 3 resolves to Dec 2 (pre-09:00 rollback); Dec 2 has no rows.
    skip, _ = decide(_et(3, 7, 0), [_rows("2026-12-01", "2026-12-01T22:05:00Z")] * 2)
    assert skip is False


def test_next_morning_fire_skips_when_day_settled():
    skip, _ = decide(_et(3, 7, 0), [_rows("2026-12-02", EOD)] * 2)
    assert skip is True


def test_partial_write_counts_as_unsettled():
    # Sectors settled, industries not -> run to fill industries.
    skip, _ = decide(_et(2, 18, 0), [_rows("2026-12-02", EOD), _rows("2026-12-02", PRECLOSE)])
    assert skip is False


def test_settle_time_before_cloudflare_eod():
    # Raising it past 17:00 would make every Cloudflare EOD snapshot look unsettled.
    assert (16, 0) <= BACKSTOP_SETTLED_ET <= (17, 0)


def test_workflow_gates_every_writing_step():
    wf = yaml.safe_load((BASE_DIR / ".github/workflows/collect.yml").read_text())
    steps = wf["jobs"]["snapshot"]["steps"]
    gate_i = next(i for i, s in enumerate(steps) if s.get("id") == "gate")
    assert steps[gate_i]["if"] == "github.event_name == 'schedule'"
    sync_i = next(i for i, s in enumerate(steps) if "Sync" in s.get("name", ""))
    assert sync_i < gate_i
    for s in steps[gate_i + 1:]:
        if "run" in s:
            assert "steps.gate.outputs.skip != 'true'" in s.get("if", ""), s.get("name")
