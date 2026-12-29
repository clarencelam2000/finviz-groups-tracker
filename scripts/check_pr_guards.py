"""PR-time repo guards (REPO-GUARDS): turn two CLAUDE.md prose rules into CI checks.

Runs in the `pr-guards` job of .github/workflows/tests.yml on every pull request, diffing the
PR head against its base. Each check can be waived by a PR label, so a human decision is still
possible but has to be explicit:

1. Release surface (CLAUDE.md § Cutting a release): a change to `docs/index.html` must ship in
   the same PR as a `docs/releases.json` entry and a `docs/sw.js` cache bump.
   Waiver label: `no-release` (housekeeping with no user-facing change).
   Since MERGE-DRIVERS (2026-12-16) the bump must also sit ABOVE the base branch's tip: two PRs
   that both bump CACHE v170 → v171 merge cleanly (git sees the same edit on both sides), so the
   second ships with the number already live and phones keep the old cached app. Same for
   releases.json `current` (the What's New dot).
2. Ground-truth CSV schema (.claude/rules/data-pipeline.md): the header line of a ground-truth
   CSV must not change without the owner's approval. Waiver label: `schema-approved`.

Usage: python scripts/check_pr_guards.py --base <git ref> [--labels "a,b"]
Exit 0 = pass, 1 = a guard failed (messages printed as ::error:: annotations).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

# Label names that waive each guard. Changing them means relabeling open PRs too.
NO_RELEASE_LABEL = "no-release"
SCHEMA_APPROVED_LABEL = "schema-approved"

RELEASE_TRIGGER = "docs/index.html"
RELEASE_REQUIRED = ("docs/releases.json", "docs/sw.js")
SW_PATH, RELEASES_PATH = "docs/sw.js", "docs/releases.json"
# `const CACHE = 'finviz-v170';` — the number the service worker's cache name ends in.
CACHE_NUM_RE = re.compile(r"^const CACHE = '[A-Za-z-]*?(\d+)';", re.M)

# Ground-truth CSVs per .claude/rules/data-pipeline.md § Schema changes.
GROUND_TRUTH_PATTERNS = [
    re.compile(r"^data/[^/]+/snapshots\.csv$"),
    re.compile(r"^data/[^/]+/deltas\.csv$"),
    re.compile(r"^data/picks/history/picks_\d{4}-\d{2}\.csv$"),
    re.compile(r"^data/picks/picks_latest\.csv$"),
    re.compile(r"^data/picks/picks_legacy_latest\.csv$"),  # same columns, old buckets (PICKS-FROM-LISTS)
    re.compile(r"^data/picks/sessions/[^/]+\.csv$"),
    re.compile(r"^data/themes/breadth\.csv$"),  # THEME-BREADTH, owner-approved new file 2026-12-10
]
PICKS_HISTORY_RE = GROUND_TRUTH_PATTERNS[2]


def is_ground_truth(path: str) -> bool:
    return any(p.match(path) for p in GROUND_TRUTH_PATTERNS)


def check_release_surface(changed: set[str], labels: set[str]) -> list[str]:
    """Errors when index.html changed without releases.json + sw.js (unless waived)."""
    if RELEASE_TRIGGER not in changed or NO_RELEASE_LABEL in labels:
        return []
    missing = [p for p in RELEASE_REQUIRED if p not in changed]
    if not missing:
        return []
    return [
        f"{RELEASE_TRIGGER} changed but {', '.join(missing)} did not. Ship the release entry "
        f"and sw.js cache bump in the same PR, or add the '{NO_RELEASE_LABEL}' label if this "
        "change is not user-facing."
    ]


def _version_key(v: str) -> tuple[int, ...]:
    parts = [int(p) for p in v.split(".")]
    return tuple(parts + [0] * (4 - len(parts)))


def check_release_above_base(changed: set[str], labels: set[str], base_sw: str | None,
                             head_sw: str | None, base_rel: str | None,
                             head_rel: str | None) -> list[str]:
    """Errors when the PR's CACHE / releases `current` don't sort above the base branch tip's."""
    if RELEASE_TRIGGER not in changed or NO_RELEASE_LABEL in labels:
        return []
    errors = []
    mb = CACHE_NUM_RE.search(base_sw or "")
    mh = CACHE_NUM_RE.search(head_sw or "")
    if mb and mh and int(mh.group(1)) <= int(mb.group(1)):
        errors.append(
            f"{SW_PATH}: CACHE ends in {mh.group(1)} but the base branch is already at "
            f"{mb.group(1)} (another PR merged with that number). Set it to "
            f"{int(mb.group(1)) + 1}, or phones keep the old cached app.")
    try:
        cb = json.loads(base_rel)["current"] if base_rel else None
        ch = json.loads(head_rel)["current"] if head_rel else None
    except (ValueError, KeyError, TypeError):
        cb = ch = None  # malformed JSON fails test_guide_releases.py instead
    try:
        behind = bool(cb and ch and _version_key(ch) <= _version_key(cb))
    except ValueError:
        behind = False  # a malformed version fails test_guide_releases.py instead
    if behind:
        errors.append(
            f"{RELEASES_PATH}: current {ch} does not sort above the base branch's {cb}; give "
            "the newest entry a newer version so the What's New dot fires.")
    return errors


def check_schema(header_changes: dict[str, tuple[str | None, str]], labels: set[str]) -> list[str]:
    """header_changes: path -> (base header or None if new, head header)."""
    if SCHEMA_APPROVED_LABEL in labels:
        return []
    errors = []
    for path, (old, new) in sorted(header_changes.items()):
        if old is not None and old != new:
            errors.append(
                f"{path}: header changed. Ground-truth CSV schema changes need the owner's "
                f"approval first (.claude/rules/data-pipeline.md); add the "
                f"'{SCHEMA_APPROVED_LABEL}' label once approved."
            )
    return errors


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def _header_at(ref: str | None, path: str) -> str | None:
    """First line of path at ref (None = working tree); None if absent there."""
    try:
        if ref is None:
            with open(path, encoding="utf-8") as fh:
                return fh.readline().rstrip("\r\n")
        proc = subprocess.Popen(["git", "show", f"{ref}:{path}"], stdout=subprocess.PIPE, text=True,
                                stderr=subprocess.DEVNULL)
        line = proc.stdout.readline().rstrip("\r\n")
        proc.kill()
        proc.wait()
        return line or None
    except FileNotFoundError:
        return None


def _show(ref: str, path: str) -> str | None:
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return None


def collect_header_changes(base: str, changed: set[str]) -> dict[str, tuple[str | None, str]]:
    out: dict[str, tuple[str | None, str]] = {}
    base_files = set(_git("ls-tree", "-r", "--name-only", base, "data/").split())
    for path in changed:
        if not is_ground_truth(path):
            continue
        new = _header_at(None, path)
        if new is None:  # deleted
            continue
        old = _header_at(base, path) if path in base_files else None
        if old is None and PICKS_HISTORY_RE.match(path):
            # A new monthly picks file must keep the latest existing month's header.
            prior = sorted(p for p in base_files if PICKS_HISTORY_RE.match(p))
            if prior:
                old = _header_at(base, prior[-1])
        out[path] = (old, new)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True, help="git ref of the PR base, e.g. origin/main")
    ap.add_argument("--labels", default="", help="comma-separated PR label names")
    args = ap.parse_args(argv)

    labels = {l.strip() for l in args.labels.split(",") if l.strip()}
    merge_base = _git("merge-base", args.base, "HEAD").strip()
    changed = set(_git("diff", "--name-only", merge_base, "HEAD").split())

    errors = check_release_surface(changed, labels)
    errors += check_release_above_base(
        changed, labels, _show(args.base, SW_PATH), _read(SW_PATH),
        _show(args.base, RELEASES_PATH), _read(RELEASES_PATH))
    errors += check_schema(collect_header_changes(merge_base, changed), labels)
    for e in errors:
        print(f"::error::{e}")
    if not errors:
        print(f"pr guards: OK ({len(changed)} changed files)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
