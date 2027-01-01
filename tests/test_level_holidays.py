"""LIVE-CROSS-PUSH: the worker's NYSE holiday list equals scripts/market_calendar.py from December 2026 on."""
import re
from pathlib import Path

from scripts.market_calendar import NYSE_HOLIDAYS

ROOT = Path(__file__).resolve().parent.parent


def test_worker_holidays_match_the_calendar():
    src = (ROOT / "worker-positions/src/levels.js").read_text()
    js = re.findall(r'"(\d{4}-\d\d-\d\d)"', src.split("NYSE_HOLIDAYS = new Set([")[1].split("]);")[0])
    assert js == sorted(str(d) for d in NYSE_HOLIDAYS if str(d) >= "2026-12-01")
