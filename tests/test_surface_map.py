"""SURFACE-AUDIT (owner ask, 2026-12-28): a nightly read can't ship without saying where in the app it can be seen."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAP = (ROOT / "knowledge" / "surface-map.md").read_text()
RADAR = json.loads((ROOT / "data" / "themes" / "radar_recent.json").read_text())
NOT_READS = {"schema", "generated_at", "coverage", "dates", "rules", "baskets", "name_fields", "names", "market", "tt_now"}


def test_every_radar_list_and_field_has_a_row():
    rows = "\n".join(line for line in MAP.splitlines() if line.startswith("| `"))
    named = set(re.findall(r"`(\w+)`", rows))
    need = (set(RADAR) - NOT_READS) | set(RADAR["name_fields"])
    assert need - named == set(), "add a row to knowledge/surface-map.md (every screen it is on, or a task for the gap)"


def test_gap_tasks_are_on_the_sprint_board():
    board = (ROOT / ".session" / "SPRINT.md").read_text()
    for line in MAP.splitlines():
        if line.startswith("|") and "⬜" in line:
            tasks = re.findall(r"\b[A-Z]+(?:-[A-Z0-9]+)+\b", line.rsplit("|", 2)[1])
            assert tasks and all(t in board for t in tasks), line
