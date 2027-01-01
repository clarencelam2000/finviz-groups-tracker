"""Repo guards (REPO-GUARDS): CLAUDE.md prose rules enforced as tests, so they can't be forgotten.

Each test names the rule it replaces. Diff-based rules (release surface, CSV schema) live in
scripts/check_pr_guards.py instead, since they need the PR base.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github/workflows/tests.yml"

# A test file needs a real Chromium if it imports the Playwright sync API or launches a browser.
PLAYWRIGHT_RE = re.compile(r"^\s*(from playwright\.sync_api import|import playwright)|chromium\.launch\(",
                           re.M)


# tests.yml finds browser tests with this grep (PW-CI): the `test` job skips them and the
# `playwright-test` job runs them. Kept in sync with the workflow by the test below.
CI_BROWSER_GREP = 'grep -l "^\\s*from playwright" tests/test_*.py'
CI_BROWSER_RE = re.compile(r"^\s*from playwright", re.M)


def test_playwright_tests_are_found_by_the_ci_grep():
    """branch-commit-discipline.md § Playwright tests run in their own CI job.

    CI's `test` job has no browser binary, so a browser test it doesn't skip fails there with
    "Executable doesn't exist" (missed once in PR #232). The skip list is a grep, so the rule
    is: the grep must be in both jobs, and every file that needs a browser must match it
    (e.g. `import playwright` alone would slip past it).
    """
    workflow = WORKFLOW.read_text()
    assert workflow.count(CI_BROWSER_GREP) >= 2, (
        f"{WORKFLOW.name}: expected `{CI_BROWSER_GREP}` in both the test and playwright-test jobs")
    # The `playwright-shard` job selects files with a Python regex in a heredoc, not the grep;
    # that regex is what actually decides which files run (#510), so it must match too.
    shard_selectors = re.findall(r're\.search\(r"([^"]*from playwright[^"]*)"', workflow)
    assert shard_selectors, f"{WORKFLOW.name}: no `re.search(r\"...from playwright...\")` shard selector found"
    assert all(sel == CI_BROWSER_RE.pattern for sel in shard_selectors), (
        f"{WORKFLOW.name}: shard selector {shard_selectors} != {CI_BROWSER_RE.pattern!r}")
    missed = [
        f"tests/{p.name}" for p in sorted((ROOT / "tests").glob("test_*.py"))
        if PLAYWRIGHT_RE.search(p.read_text()) and not CI_BROWSER_RE.search(p.read_text())
    ]
    assert not missed, f"use `from playwright.sync_api import ...` so CI's grep finds: {missed}"


# Bare TODOs are banned: each must cite a SPRINT.md task ID or GitHub issue, e.g. TODO(LB-FF1).
TODO_SCAN_DIRS = ["scripts", "dashboard", "tests", "docs", "worker/src", "worker-cron/src",
                  "worker-positions/src"]
TODO_SCAN_EXT = {".py", ".js", ".html"}
BARE_TODO_RE = re.compile(r"\bTODO\b(?!\()")


def test_todos_reference_a_tracked_item():
    """CLAUDE.md § TODOs — always reference a SPRINT.md task ID or a GitHub issue."""
    bad = []
    for d in TODO_SCAN_DIRS:
        for p in (ROOT / d).rglob("*"):
            if p.suffix not in TODO_SCAN_EXT or "node_modules" in p.parts or p.name == Path(__file__).name:
                continue
            for n, line in enumerate(p.read_text(errors="ignore").splitlines(), 1):
                if BARE_TODO_RE.search(line):
                    bad.append(f"{p.relative_to(ROOT)}:{n}")
    assert not bad, f"bare TODO (write TODO(<SPRINT-ID or #issue>)): {bad}"


# delta_config.py names that are column schemas or values derived from other constants, not
# tunables, so they don't need a README § Configurable parameters row.
CONFIG_README_EXEMPT = {
    "SNAPSHOT_COLS", "BENCH_CSV_COLUMNS", "BENCH_PERF_COLS", "RANK_COLS", "MOMENTUM_COLS",
    "PERF_RANK_METRICS", "RS_TIMEFRAMES", "RS_SCORE_TIMEFRAMES", "RS_COLS",
}


def test_delta_config_constants_documented_in_readme():
    """CLAUDE.md § Configurable items — document everywhere they can be changed."""
    src = (ROOT / "scripts/delta_config.py").read_text()
    readme = (ROOT / "README.md").read_text()
    names = re.findall(r"^([A-Z][A-Z0-9_]+)\s*=", src, re.M)
    assert names, "no constants found; did delta_config.py move?"
    missing = [n for n in names if n not in CONFIG_README_EXEMPT and f"`{n}`" not in readme]
    assert not missing, f"add README § Configurable parameters rows for: {missing}"


def test_workflow_run_checkouts_use_branch_tip():
    """AI-STALE-SHA (2026-12-10): a workflow triggered by `workflow_run` must not check out
    `github.event.workflow_run.head_sha`.

    That sha is the commit the triggering run STARTED from, before it pushed its data, so a
    downstream job pinned to it reads the previous snapshot. generate_ai.yml did this and
    analysed the 15:50 pre-close data on every 17:00 EOD run. Check out the branch tip
    (`workflow_run.head_branch`) instead.
    """
    bad = [
        p.name for p in sorted((ROOT / ".github/workflows").glob("*.yml"))
        if "workflow_run:" in p.read_text()
        and re.search(r"ref:\s*\$\{\{\s*github\.event\.workflow_run\.head_sha", p.read_text())
    ]
    assert not bad, f"check out workflow_run.head_branch, not head_sha, in: {bad}"


NOTES_DIR = ROOT / ".session/notes"
NOTES_POINTER = ROOT / ".session/session-notes.md"
NOTE_NAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-[a-z0-9][a-z0-9-]*\.md$")
# The pointer file is ~20 lines; a cap catches entries pasted in without a dated heading.
NOTES_POINTER_MAX_LINES = 30


def test_session_notes_are_one_file_per_pr():
    """NOTES-PER-PR (2026-12-15): notes live in .session/notes/, one file per session.

    The old shared session-notes.md was the most-conflicted file between parallel sessions
    (14 of 15 conflicted default merges Dec 1-15). It is now a pointer; an entry there fails.
    """
    pointer = NOTES_POINTER.read_text()
    hint = ("Add your session entry as a new file in .session/notes/ "
            "(see .session/session-notes.md), not to session-notes.md itself.")
    assert not re.search(r"(?m)^## 20\d\d-\d\d-\d\d", pointer), hint
    assert len(pointer.splitlines()) <= NOTES_POINTER_MAX_LINES, hint
    entries = [p for p in NOTES_DIR.iterdir() if not p.name.startswith(".")]
    assert entries, ".session/notes/ is empty"
    for f in entries:
        m = NOTE_NAME_RE.match(f.name)
        assert f.is_file() and m, (
            f"{f.name}: only notes files, named YYYY-MM-DD-<topic>-<branch tail>.md using only "
            "a-z, 0-9 and hyphens (lowercase the branch tail and turn _ . / into -)"
        )
        lines = f.read_text().lstrip().splitlines()
        assert lines and lines[0].startswith(f"## {m.group(1)}"), (
            f"{f.name}: first line should be '## {m.group(1)} — <workstream>'"
        )


# Study docs written before the "Where each finding goes" table was required (2026-12-23). Don't add to this list.
STUDIES_BEFORE_FINDINGS_TABLE = {
    "atrp-regime-study-2026-12.md", "atrp-run20-2026-12.md", "atrp-sensitivity-2026-12.md",
    "bars-entry-study-2026-12.md", "gap-zones-study-2026-12.md", "leaders-bottom-up-2026-12.md",
    "picks-sources-study-2026-12.md", "r-expectancy-2026-12.md", "rank-chart-radar-waves-2026-12.md",
    "rested-leg-entries-2026-12.md", "rested-leg-features-2026-12.md", "rested-leg-price-vs-r-2026-12.md",
    "rested-leg-robustness-2026-12.md", "rmvp-study-2026-12.md", "rmvp-tune-study-2026-12.md",
    "rotation-depth-recheck-2026-12-11.md", "rs-entry-conditions-2026-12.md", "rs-lab-round3-2026-12.md",
    "rs-lab-round4-2026-12.md", "rs-lab-round5-3r-2026-12.md", "rs-winners-losers-features-2026-12.md",
    "stockbee-momentum-rank-2026-12.md", "stockbee-v2-harness-2026-12.md", "theme-breadth-overheat-2026-12.md",
    "theme-radar-study-2026-12.md", "theme-ranks-2026-12.md",
}
FINDINGS_HEADING = "## Where each finding goes"


def _is_study(text: str) -> bool:
    """A study reports results in R or pp, or has a rerun block (working agreement rule 13)."""
    return bool(re.search(r"^#+ .*\bRerun\b", text, re.M) or re.search(r"[+−-]\d+(\.\d+)?\s?(R|pp)\b", text))


def test_studies_say_where_each_finding_goes():
    """alpha-study-working-agreement.md rule 15: one table row per finding, so none is left untold.

    The breadth-thrust result sat in a study and the Lab tab without the owner hearing of it (2026-12-23)."""
    missing = []
    for p in sorted((ROOT / "knowledge").glob("*-20[0-9][0-9]-[0-9][0-9]*.md")):
        text = p.read_text()
        if p.name in STUDIES_BEFORE_FINDINGS_TABLE or not ("study" in p.name or _is_study(text)):
            continue
        section = text.split(FINDINGS_HEADING, 1)[1].split("\n## ", 1)[0] if FINDINGS_HEADING in text else ""
        rows = [ln for ln in section.splitlines() if ln.startswith("|")]
        cells = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in rows[2:]]
        if not cells or "Told the owner" not in rows[0] or any(len(c) != 5 or not all(c) for c in cells):
            missing.append(p.name)
    assert not missing, f"add a '{FINDINGS_HEADING}' table (working agreement rule 15) to: {missing}"


SURFACE_FROM = "2026-12-31"      # studies whose heading carries this date or a later one need the table
SURFACE_ROWS = ("Evident", "Pitched", "Better or earlier", "Where the stock is", "Lives on", "Delight")


def _surface_gaps(text: str) -> list[str]:
    """PURE. The surface-check questions a study leaves without an answer."""
    body = text.split("## Surface check", 1)[1].split("\n## ", 1)[0] if "## Surface check" in text else ""
    rows = [[c.strip(" *") for c in ln.strip().strip("|").split("|")] for ln in body.splitlines() if ln.startswith("|")]
    return [q for q in SURFACE_ROWS if not any(r[0].startswith(q) and len(r) > 1 and r[1] for r in rows)]


def test_studies_answer_the_surface_check():
    """Working agreement rule 22. Owner, 2026-12-30: is it surfaced, pitched in the app, and evident?"""
    bad = {}
    for p in sorted((ROOT / "knowledge").glob("*-20[0-9][0-9]-[0-9][0-9]*.md")):
        text = p.read_text()
        dates = re.findall(r"20\d\d-\d\d-\d\d", text.lstrip().splitlines()[0])
        due = max(dates) >= SURFACE_FROM if dates else p.name.split("-20")[-1] >= "27"   # no full date in the heading: 2027 file names count
        if _is_study(text) and (due or p.stem == "gap-filters-2026-12") and _surface_gaps(text):
            bad[p.name] = _surface_gaps(text)
    assert not bad, f"add a '## Surface check' table (rule 22; example: gap-filters-2026-12.md): {bad}"
    assert _surface_gaps("## Surface check\n| Evident? | |") == list(SURFACE_ROWS)


FINDINGS_INDEX = ROOT / "knowledge" / "findings-index.md"
# Docs in knowledge/ that report figures but aren't studies (rules, ledgers, inventories, metric definitions).
NOT_STUDIES = {"alpha-study-working-agreement", "app-feature-inventory", "eval-metrics-harness", "feature-library",
               "findings-index", "moaty-metrics", "owner-question-patterns", "setup-ledger", "swing-style-rulings"}


def test_studies_are_in_the_findings_index():
    """alpha-study-working-agreement.md rule 18 (FINDINGS-AUDIT, 2026-12-24): every study is named in
    knowledge/findings-index.md, so no finding lives only in its own doc or a chat folder.

    The owner (2026-12-24): "We must ensure that any and all alpha is never lost"."""
    index = FINDINGS_INDEX.read_text()
    docs = sorted((ROOT / "knowledge").glob("*.md")) + sorted((ROOT / "knowledge" / "investigations").glob("*.md"))
    missing = [str(p.relative_to(ROOT / "knowledge")) for p in docs
               if p.stem not in NOT_STUDIES
               and ("study" in p.name or "alpha" in p.name or _is_study(p.read_text()))
               and p.stem not in index]
    assert not missing, f"add a row for each finding of these studies to knowledge/findings-index.md: {missing}"


def test_every_ci_job_is_in_the_ops_runbook():
    """OPS.md § 6: a job added to tests.yml is described in OPS.md § 2 (pr-guards was missing until 2027-01-01)."""
    jobs = re.findall(r"^  ([a-z][\w-]*):$", WORKFLOW.read_text().split("\njobs:\n", 1)[1], re.M)
    assert "test" in jobs and "lint" in jobs
    ops = (ROOT / "OPS.md").read_text()
    section = ops[ops.index("## 2. Checks every PR runs"):ops.index("## 3. After a merge")]
    missing = [j for j in jobs if f"`{j}`" not in section]
    assert not missing, f"add these tests.yml jobs to OPS.md § 2: {missing}"
