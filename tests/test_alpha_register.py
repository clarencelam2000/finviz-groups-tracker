"""knowledge/alpha-register.md (owner 2026-12-24: hidden alpha is no alpha): every row still points at a study, a script, and the
app code or open task it names, and no dated study is missing from it."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = (ROOT / "knowledge" / "alpha-register.md").read_text()
# Dated docs that aren't studies: indexes and checks the studies point to.
NOT_STUDIES = {"rotation-depth-recheck-2026-12-11.md", "dev-process-audit-2026-07-10.md", "trade-lifecycle-design-review-2026-08-11.md"}


def _rows(section):
    body = TEXT.split(f"## {section}\n")[1].split("\n## ")[0]
    return [[c.strip() for c in x.strip("|").split("|")] for x in body.splitlines() if x.startswith("| ") and not x.startswith("| Finding")]


def _code(cell):
    return re.findall(r"`([^`]+)`", cell)


def test_rows_point_at_real_studies_and_scripts():
    rows = _rows("In the app") + _rows("Not in the app the way it should be yet")
    assert len(rows) >= 20
    for r in rows:
        assert (ROOT / "knowledge" / _code(r[3])[0]).exists(), r[0]
        assert (ROOT / "scripts" / _code(r[4])[0]).exists(), r[0]


def test_surfaced_findings_are_still_in_the_app():
    app = (ROOT / "docs" / "index.html").read_text()
    for r in _rows("In the app"):
        assert len(r) == 6 and _code(r[5]), r[0]
        for name in _code(r[5]):
            assert name in app or (ROOT / "worker-positions" / "src" / name).exists(), f"{r[0]}: {name} is gone from the app"


def test_open_findings_have_a_task():
    sprint = (ROOT / ".session" / "SPRINT.md").read_text()
    for r in _rows("Not in the app the way it should be yet"):
        assert len(r) == 7 and f"**{r[6]}**" in sprint, f"{r[0]}: no sprint task {r[6]}"


def test_every_dated_study_is_listed():
    docs = {p.name for p in (ROOT / "knowledge").glob("*.md") if re.search(r"-20\d\d-\d\d(-\d\d)?\.md$", p.name)} - NOT_STUDIES
    missing = sorted(d for d in docs if d not in TEXT)
    assert not missing, f"add a row (or the 'nothing to act on' list) in knowledge/alpha-register.md: {missing}"
