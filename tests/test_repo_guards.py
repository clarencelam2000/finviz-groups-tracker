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


def test_playwright_tests_are_ignored_in_ci():
    """branch-commit-discipline.md § New Playwright test files must be added to the CI ignore list.

    CI's `test` job has no browser binary, so such a file fails there with "Executable doesn't
    exist" (missed once in PR #232).
    """
    workflow = WORKFLOW.read_text()
    missing = [
        f"tests/{p.name}" for p in sorted((ROOT / "tests").glob("test_*.py"))
        if PLAYWRIGHT_RE.search(p.read_text()) and f"--ignore=tests/{p.name}" not in workflow
    ]
    assert not missing, f"add --ignore= lines to {WORKFLOW.name} for: {missing}"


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
