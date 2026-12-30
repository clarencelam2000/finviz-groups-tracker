"""
merge_tier.py — classify a PR into a merge tier from what it changes (CI-GATES).

Tiers (see OPS.md § Merge tiers for the owner-facing version):

  auto     — can merge itself once every required check is green.
             Notes, plans, research docs, analysis-only scripts, the local dashboard, new tests.
  watched  — can merge itself, then the post-merge live smoke check (smoke_live.yml) watches
             it and the owner is told if it fails. Display fixes in the PWA, the ticker-lookup
             worker.
  owner    — the owner decides. Anything that changes what he trades on (selection, Focus
             ranking, status reads, thresholds), new things on screen, ground-truth data or its
             schema, the trade-position store, the scheduler, scrapers, spending, and the rules
             and checks the AI itself works under.

Design rules (from the 2026-12-07 advisor review, task "Make app PRs safe to merge without you"):
  - Deny by default: a path no rule names is `owner`.
  - A PR's tier is the highest tier of anything it touches.
  - Tests may only make a PR `auto` if they don't delete tests, delete asserts, or add skips;
    otherwise the guard itself is being weakened and it is `owner`.
  - In docs/index.html, a change inside a Focus/selection/status function or to any
    top-level UPPER_CASE constant is `owner`; so is a release-notes entry tagged anything but
    `fix` (a new feature/improvement puts something new on the owner's screen).

Phase 1 only labels and comments. Nothing auto-merges until the owner turns auto-merge on in
the repo settings and the merge-tier workflow is switched to enable it (OPS.md § Turning on
auto-merge).

Usage:
  python scripts/merge_tier.py --base origin/<default> [--head HEAD] [--json out.json] [--md out.md]
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

# The repo is the git checkout in the current directory, not this file's folder: CI runs the
# base branch's copy of this script from a temp file so a PR can't relabel itself.
ROOT = Path.cwd()

TIERS = ["auto", "watched", "owner"]
RANK = {t: i for i, t in enumerate(TIERS)}

# Ordered (pattern, tier, reason). First match wins, so specific owner rules come before the
# broad auto rules. Patterns are fnmatch globs on the repo-relative path.
PATH_RULES: list[tuple[str, str, str]] = [
    # --- the rules and checks the AI works under ---
    ("CLAUDE.md", "owner", "AI working rules"),
    (".claude/*", "owner", "AI working rules"),
    (".github/*", "owner", "CI, schedules or PR template"),
    # Subdirectory CLAUDE.md files mostly document constants (the 3-places rule), so they are
    # auto unless the diff removes rule wording (see classify_rules_doc).
    ("*/CLAUDE.md", "auto", "directory notes"),
    ("AGENTS.md", "owner", "AI working rules"),
    ("OPS.md", "owner", "ops runbook"),
    ("ruff.toml", "owner", "lint config"),
    ("pytest.ini", "owner", "test config"),
    ("requirements*.txt", "owner", "dependencies"),
    ("tests/conftest.py", "owner", "test harness"),
    ("tests/fixtures/data_contract/*", "owner", "ground-truth data contract"),
    # Fixtures hold expected values (e.g. replay_picks_v*_fixture.csv): changing one can make a
    # test pass without the code being right.
    ("tests/fixtures/*", "owner", "test expected values"),
    ("scripts/validate_data.py", "owner", "a merge check itself"),
    ("scripts/check_static.py", "owner", "a merge check itself"),
    ("scripts/merge_tier.py", "owner", "a merge check itself"),
    ("scripts/smoke_live.py", "owner", "a merge check itself"),
    ("scripts/check_pr_guards.py", "owner", "a merge check itself"),
    # MERGE-DRIVERS: decide how git combines files on every merge (wrong = silent bad merges).
    (".gitattributes", "owner", "how git merges files"),
    ("scripts/dev/merge_drivers.py", "owner", "how git merges files"),
    ("knowledge/alpha-study-working-agreement.md", "owner", "your recorded analysis rules"),
    ("knowledge/swing-style-rulings.md", "owner", "your recorded trading rulings"),
    # --- ground-truth data (backfills, config JSON the pipeline reads) ---
    ("data/*", "owner", "committed data or pipeline config"),
    # --- live pipeline code: what gets picked, ranked, read, scheduled or spent ---
    ("scripts/collect*.py", "owner", "scraper or live pipeline"),
    ("scripts/probe_picks.py", "owner", "scraper"),
    ("scripts/picks_*.py", "owner", "picks selection/storage"),
    ("scripts/pick_status.py", "owner", "10:05/3:30 status rules"),
    ("scripts/compute_deltas.py", "owner", "group ranks and momentum"),
    ("scripts/delta_config.py", "owner", "group ranks and momentum"),
    ("scripts/session_config.py", "owner", "session schedule"),
    ("scripts/price_history.py", "owner", "price reads used in status and Focus"),
    ("scripts/replay_picks.py", "owner", "Focus ranking"),
    ("scripts/evaluate_picks.py", "owner", "picks scoreboard"),
    ("scripts/archive_bars.py", "owner", "bar archive writer"),
    ("scripts/backstop_gate.py", "owner", "scheduler backstop"),
    ("scripts/build_signals.py", "owner", "public agent feed contract"),
    ("scripts/generate_ai.py", "owner", "spends Gemini money"),
    ("scripts/ai_cost.py", "owner", "spend controls"),
    ("worker-positions/*", "owner", "trade-position store (D1)"),
    ("worker-cron/*", "owner", "job scheduler"),
    # --- watched: ships to production, but a post-merge check can see it break ---
    ("docs/*", "watched", "app screen"),
    ("worker/*", "watched", "ticker-lookup worker"),
    # --- auto ---
    (".session/*", "auto", "session notes / sprint board"),
    ("planning/*", "auto", "plans and mocks"),
    ("knowledge/*", "auto", "research notes"),
    ("README.md", "auto", "readme"),
    ("INITIAL_SPEC.md", "auto", "spec"),
    ("tools/*", "auto", "local tools"),
    ("dashboard/*", "auto", "local dashboard"),
    ("scripts/analyze_*.py", "auto", "offline analysis"),
    ("scripts/signal_noise.py", "auto", "offline analysis"),
    ("scripts/evidence_pack.py", "auto", "offline analysis"),
    ("scripts/eval_ai.py", "auto", "offline analysis"),
    ("scripts/export_db.py", "auto", "local export"),
    ("scripts/backfill.py", "auto", "coverage report"),
    ("scripts/seed_taxonomy.py", "auto", "one-off seed"),
    ("tests/*", "auto", "tests"),
]

# docs/index.html functions whose output is what the owner trades on. Editing inside one of
# these (in base or head) makes the PR `owner`.
SENSITIVE_JS_FUNCS = frozenset({
    "deriveRiskMetrics", "ws4FocusScore",
    "burstPenaltyFrac", "computeFocusScores", "focusDollarVol", "focusGroupPercentiles",
    "focusScoreMapForPool", "isFocusEligible", "passesVolatilityFloor", "renderPicks",
    "liveBuild", "liveState",
})
# Of those, the ones that compute a score or a yes/no. Every function they call (directly or
# through other calls) counts as sensitive too, found from the source each run, so a new
# penalty helper can't slip through. Render functions aren't expanded: they call dozens of
# display helpers.
SCORING_SEEDS = frozenset({
    "deriveRiskMetrics", "ws4FocusScore",
    "burstPenaltyFrac", "computeFocusScores", "focusDollarVol", "focusGroupPercentiles",
    "focusScoreMapForPool", "isFocusEligible", "passesVolatilityFloor",
})
JS_FUNC_RE = re.compile(r"^\s*(?:async\s+)?function\s+([A-Za-z0-9_$]+)\s*\(")
# Constants the owner set as display/scoring thresholds: the ones listed in the PWA thresholds
# table in docs/CLAUDE.md (first column). Changing one is `owner`; other UPPER_CASE constants
# (chart heights, URLs, labels) stay `watched`. Read from the base commit so a PR can't drop a
# constant from the table and change it in the same diff.
THRESHOLD_TABLE_DOC = "docs/CLAUDE.md"
TABLE_CONST_RE = re.compile(r"`([A-Z][A-Z0-9_]{2,})`")


def threshold_constants(doc_text: str) -> set[str]:
    names = set()
    for line in doc_text.splitlines():
        if line.startswith("| `"):
            first_cell = line.split("|")[1]
            names.update(TABLE_CONST_RE.findall(first_cell))
    return names


JS_CONST_RE = re.compile(r"^\s*(?:const|let|var)\s+([A-Z][A-Z0-9_]+)\s*=")

TEST_SKIP_RE = re.compile(r"pytest\.mark\.(skip|xfail)|pytest\.skip\(|\.skip\(|importorskip\(|\bxit\(|\.only\(")
# A skip conditioned on a tool being installed (node, a browser) is not a weakening: CI has the
# tool, so the test still runs there.
TOOL_SKIP_OK_RE = re.compile(
    r"which\(|(importorskip|find_spec)\(\s*[\"'](streamlit|playwright)[\"']\s*\)")
# Words that mark a rule. Removing a line containing one from a directory CLAUDE.md is `owner`.
RULE_WORD_RE = re.compile(r"\b(never|must|always|do not|don't|required?|only)\b", re.I)
# Adding a line with one of these to a directory CLAUDE.md writes a new rule for the AI.
NEW_RULE_WORD_RE = re.compile(r"\b(never|must|always|do not|don't)\b", re.I)


@dataclass
class Finding:
    path: str
    tier: str
    reason: str


@dataclass
class Result:
    tier: str = "auto"
    findings: list[Finding] = field(default_factory=list)

    def add(self, path: str, tier: str, reason: str) -> None:
        self.findings.append(Finding(path, tier, reason))
        if RANK[tier] > RANK[self.tier]:
            self.tier = tier


def path_tier(path: str) -> tuple[str, str]:
    for pattern, tier, reason in PATH_RULES:
        if fnmatch.fnmatchcase(path, pattern):
            return tier, reason
    return "owner", "not covered by any rule (deny by default)"


# --- diff helpers (pure; take strings so tests don't need git) ---------------------------

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def changed_lines(diff: str) -> tuple[list[int], list[int], list[str], list[str]]:
    """From a unified diff of one file, return (old line numbers removed, new line numbers
    added, removed texts, added texts)."""
    old_nums, new_nums, removed, added = [], [], [], []
    old = new = 0
    for line in diff.splitlines():
        m = HUNK_RE.match(line)
        if m:
            old, new = int(m.group(1)), int(m.group(3))
            continue
        if line.startswith(("---", "+++")):
            continue
        if line.startswith("-"):
            old_nums.append(old)
            removed.append(line[1:])
            old += 1
        elif line.startswith("+"):
            new_nums.append(new)
            added.append(line[1:])
            new += 1
        elif line.startswith(" "):
            old += 1
            new += 1
    return old_nums, new_nums, removed, added


def function_spans(source: str) -> dict[str, list[tuple[int, int]]]:
    """Line spans of every `function X(` declaration, nested ones included. A body ends at the
    first later line that is a `}` at the declaration's own indent (the PWA's formatting)."""
    lines = source.splitlines()
    spans: dict[str, list[tuple[int, int]]] = {}
    for i, text in enumerate(lines):
        m = JS_FUNC_RE.match(text)
        if not m:
            continue
        indent = text[: len(text) - len(text.lstrip())]
        end = i
        if not text.rstrip().endswith("}"):  # not a one-liner
            for k in range(i + 1, len(lines)):
                t = lines[k]
                if t.startswith(indent + "}") and not t[len(indent)].isspace():
                    end = k
                    break
            else:
                end = len(lines) - 1
        spans.setdefault(m.group(1), []).append((i + 1, end + 1))
    return spans


def enclosing_functions(source: str, line_numbers: list[int]) -> set[str]:
    """Names of every function whose body contains one of the lines (outer and inner)."""
    names = set()
    for name, ranges in function_spans(source).items():
        if any(a <= n <= b for a, b in ranges for n in line_numbers):
            names.add(name)
    return names


CALL_RE = re.compile(r"\b([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")


def sensitive_functions(source: str) -> set[str]:
    """SENSITIVE_JS_FUNCS plus every function the scoring seeds call, transitively."""
    spans = function_spans(source)
    lines = source.splitlines()
    body = {name: "\n".join("\n".join(lines[a - 1:b]) for a, b in ranges)
            for name, ranges in spans.items()}
    out = set(SENSITIVE_JS_FUNCS)
    todo = [f for f in SCORING_SEEDS if f in body]
    seen = set(todo)
    while todo:
        f = todo.pop()
        for callee in CALL_RE.findall(body[f]):
            if callee in body and callee not in seen:
                seen.add(callee)
                todo.append(callee)
    return out | seen


def const_spans(source: str, names: set[str]) -> dict[str, tuple[int, int]]:
    """Line spans of `const NAME = ...` declarations, following a multi-line object/array to
    its closing bracket at the declaration's indent."""
    lines = source.splitlines()
    out = {}
    for i, text in enumerate(lines):
        m = JS_CONST_RE.match(text)
        if not m or m.group(1) not in names:
            continue
        end = i
        stripped = text.rstrip()
        if stripped.endswith(("{", "[", "(")):
            indent = text[: len(text) - len(text.lstrip())]
            for k in range(i + 1, len(lines)):
                if lines[k].startswith(indent) and lines[k][len(indent):].startswith(("}", "]", ")")):
                    end = k
                    break
        out[m.group(1)] = (i + 1, end + 1)
    return out


def classify_index_html(diff: str, base_src: str, head_src: str,
                        thresholds: set[str] | None = None) -> list[tuple[str, str]]:
    """Return (tier, reason) findings for a docs/index.html diff beyond the path default."""
    old_nums, new_nums, removed, added = changed_lines(diff)
    out = []
    touched = (enclosing_functions(base_src, old_nums) | enclosing_functions(head_src, new_nums))
    hot = sorted(touched & (sensitive_functions(base_src) | sensitive_functions(head_src)))
    if hot:
        out.append(("owner", f"changes trading-output logic in {', '.join(hot[:6])}"))
    consts = {m.group(1) for t in removed + added if (m := JS_CONST_RE.match(t))}
    if thresholds is not None:
        for src, nums in ((base_src, old_nums), (head_src, new_nums)):
            for name, (a, b) in const_spans(src, thresholds).items():
                if any(a <= n <= b for n in nums):
                    consts.add(name)
    owner_consts = sorted(c for c in consts if thresholds is None or c in thresholds)
    if owner_consts:
        out.append(("owner", f"changes your thresholds {', '.join(owner_consts[:6])}"))
    return out


def classify_releases(base_json: str | None, head_json: str) -> list[tuple[str, str]]:
    """A new release entry tagged anything but `fix` puts something new on the owner's screen."""
    try:
        head = json.loads(head_json)
        base = json.loads(base_json) if base_json else {"releases": []}
    except json.JSONDecodeError:
        return [("owner", "releases.json does not parse")]
    seen = {r.get("version") for r in base.get("releases", [])}
    new = [r for r in head.get("releases", []) if r.get("version") not in seen]
    tags = sorted({r.get("tag", "?") for r in new if r.get("tag") != "fix"})
    if tags:
        return [("owner", f"new {'/'.join(tags)} release on the app screen")]
    return []


def classify_test_diff(path: str, diff: str, status: str) -> list[tuple[str, str]]:
    """Weakening a test is `owner`: deleted file, deleted test, net-removed asserts, new skips."""
    if status == "D":
        return [("owner", "deletes a test file")]
    _, _, removed, added = changed_lines(diff)
    out = []
    removed_tests = sum(1 for t in removed if re.match(r"\s*(def test_|it\(|test\()", t))
    added_tests = sum(1 for t in added if re.match(r"\s*(def test_|it\(|test\()", t))
    if removed_tests > added_tests:
        out.append(("owner", "removes tests"))
    if sum("assert" in t or "expect(" in t for t in removed) > sum("assert" in t or "expect(" in t for t in added):
        out.append(("owner", "removes assertions"))
    if any(TEST_SKIP_RE.search(t) and not TOOL_SKIP_OK_RE.search(t) for t in added):
        out.append(("owner", "adds a test skip"))
    return out


def classify_rules_doc(diff: str) -> list[tuple[str, str]]:
    """Removing or rewording a rule line, or adding a new rule, in a directory CLAUDE.md is
    `owner`."""
    _, _, removed, added = changed_lines(diff)
    if any(RULE_WORD_RE.search(t) for t in removed):
        return [("owner", "removes or rewords a rule line")]
    if any(NEW_RULE_WORD_RE.search(t) for t in added):
        return [("owner", "adds a rule for the AI")]
    return []


# --- git plumbing --------------------------------------------------------------------------

def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          check=True, errors="replace").stdout


def _git_show(ref: str, path: str) -> str | None:
    try:
        return _git("show", f"{ref}:{path}")
    except subprocess.CalledProcessError:
        return None


def classify(base: str, head: str = "HEAD") -> Result:
    merge_base = _git("merge-base", base, head).strip()
    res = Result()
    for line in _git("diff", "--name-status", "--no-renames", merge_base, head).splitlines():
        status, path = line.split("\t", 1)
        status = status[0]
        tier, reason = path_tier(path)
        res.add(path, tier, reason)
        if status == "D" and not path.startswith((".session/", "planning/", "tests/")):
            res.add(path, "owner", "deletes a file")
        if path == "docs/index.html" and status != "D":
            diff = _git("diff", "-U0", "--text", merge_base, head, "--", path)
            thresholds = threshold_constants(_git_show(merge_base, THRESHOLD_TABLE_DOC) or "")
            for t, r in classify_index_html(diff, _git_show(merge_base, path) or "",
                                            _git_show(head, path) or "", thresholds or None):
                res.add(path, t, r)
        elif path == "docs/releases.json" and status != "D":
            for t, r in classify_releases(_git_show(merge_base, path), _git_show(head, path) or ""):
                res.add(path, t, r)
        elif fnmatch.fnmatchcase(path, "*/CLAUDE.md") and status != "D":
            diff = _git("diff", "-U0", merge_base, head, "--", path)
            for t, r in classify_rules_doc(diff):
                res.add(path, t, r)
        elif path.startswith("tests/") or re.search(r"(^|/)test/", path):
            diff = _git("diff", "-U0", merge_base, head, "--", path)
            for t, r in classify_test_diff(path, diff, status):
                res.add(path, t, r)
    return res


# --- output ----------------------------------------------------------------------------------

HEADLINE = {
    "auto": "Auto: can merge itself once every check is green.",
    "watched": "Watched: can merge itself; the live site is checked after merge and you're told if it breaks.",
    "owner": "Owner: needs your call.",
}
MARKER = "<!-- merge-tier -->"


def to_markdown(res: Result) -> str:
    lines = [MARKER, f"**Merge tier: {res.tier}.** {HEADLINE[res.tier]}", ""]
    deciding = [f for f in res.findings if f.tier == res.tier]
    if res.tier != "auto":
        lines.append("Why:")
        unique = list(dict.fromkeys((f.path, f.reason) for f in deciding))
        for path, reason in unique[:12]:
            lines.append(f"- `{path}`: {reason}")
        if len(unique) > 12:
            lines.append(f"- … and {len(unique) - 12} more")
        lines.append("")
    lines.append("_Phase 1: this label is informational. Nothing merges by itself until auto-merge "
                 "is turned on (OPS.md § Turning on auto-merge)._")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Classify a PR into a merge tier.")
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--json")
    ap.add_argument("--md")
    args = ap.parse_args(argv)
    res = classify(args.base, args.head)
    md = to_markdown(res)
    print(md)
    if args.json:
        Path(args.json).write_text(json.dumps(
            {"tier": res.tier, "findings": [f.__dict__ for f in res.findings]}, indent=1))
    if args.md:
        Path(args.md).write_text(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
