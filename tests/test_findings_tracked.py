"""No finding without a home (owner, 2026-12-25, on the leader docs: "shall we have some recurring checks or jobs to make sure we catch what I
just manually caught here?" and "hidden alpha is no alpha").

knowledge/findings-index.md lists every finding; its last cell says where the finding is. That cell must resolve to one of:
app code that is in docs/index.html, a task that is still open on .session/SPRINT.md, or a plain verdict. A finding that waits on a
task must also sit in knowledge/alpha-register.md, and the register can't point at a finished task."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPRINT = (ROOT / ".session" / "SPRINT.md").read_text()
APP = (ROOT / "docs" / "index.html").read_text()
INDEX = (ROOT / "knowledge" / "findings-index.md").read_text()
REGISTER = (ROOT / "knowledge" / "alpha-register.md").read_text()
TASK = re.compile(r"\b[A-Z][A-Z0-9]+(?:-[A-Z0-9]+)+\b")
# Says nothing needs building: tried and closed, or a place that isn't a decision screen on purpose.
VERDICT = re.compile(r"\b(built|done|parked|superseded|corrected|nowhere|lab|facts?|not on the billboard)\b", re.I)
# Says the finding is still hidden, so only an open task will do.
HIDDEN = re.compile(r"\b(not shown|not surfaced|not built|nowhere yet|waits on|once pr|someday|doc only|study only|in progress|issue #\d+)\b", re.I)
# Listed as open before the register existed (2026-12-24); each has its sprint row. Don't add to this list.
OPEN_BEFORE_REGISTER = {"FACT-AUDIT", "THRUST-SIBLINGS", "SELL-WEAK-TAPE", "RSI3-RECHECK", "ENHANCED-VOL"}


def _open(task, sprint):
    """True when the board has `**TASK**` marked open (⬜ 🔵), or only unmarked mentions. A tick or strike-out beats a mention in passing."""
    before = [sprint[max(0, m.start() - 60):m.start()] for m in re.finditer(rf"\*\*{re.escape(task)}\*\*", sprint)]
    if any(re.search(r"[⬜🔵][^✅⬜🔵*;\n]*$", b) for b in before):
        return True
    return bool(before) and not any(re.search(r"(✅[^⬜🔵*;\n]*|~~)$", b) for b in before)


def _index_rows(text):
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| ") and len(cells) == 5 and cells[0] != "Study (doc)":
            yield cells


def _problem(cell, sprint, app, register):
    """PURE. Why a findings-index 'In the app' cell leaves its finding without a home, or None."""
    tasks = [t for t in TASK.findall(cell) if f"**{t}**" in sprint]
    waiting = [t for t in tasks if _open(t, sprint)]
    gone = [c for c in re.findall(r"`([A-Za-z_]\w+)`", cell) if c not in app]
    if gone:
        return f"{gone} is not in the app"
    unknown = [t for run in re.findall(rf"sprint ((?:{TASK.pattern}(?:, | and )?)+)", cell) for t in TASK.findall(run) if f"**{t}**" not in sprint]
    if unknown:
        return f"{unknown} is not on the sprint board"
    if HIDDEN.search(cell) and not waiting:
        return "hidden, and no open sprint task"
    lost = [t for t in waiting if t not in OPEN_BEFORE_REGISTER and t not in register]
    if HIDDEN.search(cell) and lost:
        return f"{lost} has no row in alpha-register.md"
    if waiting or VERDICT.search(cell) or re.search(r"`[A-Za-z_]\w+`", cell):
        return None
    return "no app code, open task or verdict"


def test_every_finding_has_a_home():
    rows = list(_index_rows(INDEX))
    assert len(rows) >= 100
    bad = [f"{r[0][:40]} | {r[1][:70]}: {p}" for r in rows if (p := _problem(r[4], SPRINT, APP, REGISTER))]
    assert not bad, "findings with no home (fix the last cell of knowledge/findings-index.md):\n" + "\n".join(bad)


def test_open_register_rows_point_at_open_tasks():
    body = REGISTER.split("## Not in the app the way it should be yet\n")[1].split("\n## ")[0]
    tasks = {line.strip().strip("|").split("|")[-1].strip() for line in body.splitlines() if line.startswith("| ") and not line.startswith("| Finding")}
    closed = sorted(t for t in tasks if not _open(t, SPRINT))
    assert not closed, ("finished or missing on .session/SPRINT.md, but still in knowledge/alpha-register.md under 'Not in the app the way it should be yet' "
                        f"(move the row to the app or tested section, or reopen the task): {closed}")


def test_the_check_catches_what_it_should():
    board, app, reg = "- ⬜ **AB-ONE** x\n- ✅ **BC-TWO** y\n- ✅ parked **CD-THREE**\n", "function fooHtml(", "| x | AB-ONE |"
    ok = lambda cell, r=reg: _problem(cell, board, app, r)  # noqa: E731
    assert ok("Not shown: sprint AB-ONE") is None and ok("Card (`fooHtml`)") is None and ok("Parked: failed") is None
    assert "no open sprint task" in ok("Not shown: doc only; issue #716")
    assert "no open sprint task" in ok("Not shown: sprint BC-TWO") and "no open sprint task" in ok("Not shown: sprint CD-THREE")
    assert "alpha-register" in ok("Not shown: sprint AB-ONE", "")
    assert _open("AB-ONE", board + "see **AB-ONE** too") and not _open("BC-TWO", board + "as in **BC-TWO**") and _open("BC-TWO", board + "- ⬜ **BC-TWO** again")
    assert "not on the sprint board" in ok("Card (`fooHtml`): sprint TYPO-X") and "not on the sprint board" in ok("Card (`fooHtml`): sprint AB-ONE, TYPO-X")
    for cell in ("Not built", "Someday in the Lab", "Nowhere yet, tell the owner", "Not surfaced anywhere, facts only", "Lab, once PR #1 is merged"):
        assert "no open sprint task" in ok(cell)
    assert "not in the app" in ok("Card (`barHtml`)") and "verdict" in ok("On the list")
