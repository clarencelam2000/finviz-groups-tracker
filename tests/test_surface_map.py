"""SURFACE-AUDIT (owner ask, 2026-12-28): a nightly read can't ship without saying where in the app it can be seen."""
import re
from pathlib import Path

from scripts import theme_radar

ROOT = Path(__file__).resolve().parent.parent
MAP = (ROOT / "knowledge" / "surface-map.md").read_text()
ROWS = [line for line in MAP.splitlines() if line.startswith("| `")]
NOT_READS = {"names", "coverage", "generated_at"}   # payload keys that aren't a read


def _first_cells():
    return {f for line in ROWS for f in re.findall(r"`(\w+)`", line.split("|")[1].split("(")[0])}


def test_every_radar_list_and_field_has_a_row():
    # From the code, not the nightly file: the PR that adds a read is the one that fails.
    src = (ROOT / "scripts" / "theme_radar.py").read_text()
    # The three ways the radar adds a list; the assert below fails if one of them is rewritten.
    ways = (r'payload\["([a-z]\w*)"\] *=', r'\("(\w+)", lambda: ', r'\{"(\w+)": block\}')
    lists = {x for w in ways for x in re.findall(w, src)} - NOT_READS
    assert {"rested", "vars", "stack", "leader_health", "emergence", "fallen", "group_slope"} <= lists
    missing = (lists | set(theme_radar.NAME_FIELDS)) - _first_cells()
    assert missing == set(), "add a row to knowledge/surface-map.md (every screen it is on, or a task for the gap)"


def test_gap_tasks_are_on_the_sprint_board():
    board = (ROOT / ".session" / "SPRINT.md").read_text()
    for line in MAP.splitlines():
        if line.startswith("|") and "⬜" in line:
            tasks = re.findall(r"\b[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+\b", line.rsplit("|", 2)[1])
            assert tasks and all(t in board for t in tasks), line
