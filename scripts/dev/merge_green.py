"""Merge a PR only if every check passed (MERGE-GREEN-CHECK, 2027-01-01). Runbook: OPS.md § 2.

GitHub can't enforce this here: required checks on the default branch block the data jobs' pushes (OPS.md § 4), and 8 of 232 PRs
merged with a check red or unfinished.

    python3 scripts/dev/merge_green.py 792            # says whether it would merge, changes nothing
    python3 scripts/dev/merge_green.py 792 --merge    # waits for running checks, then merges
    python3 scripts/dev/merge_green.py 792 --merge --owner-yes   # owner-tier PR, only once the owner said yes

Refuses when a check failed or is missing, the PR has conflicts or is a draft, it is owner tier without --owner-yes, or default has
changed a file this PR also changes since the branch last synced (run scripts/dev/merge_drivers.py sync, push, try again).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

REPO = "clarencelam2000/finviz-groups-tracker"
# Checks that must exist and pass on every PR. Same list as OPS.md § 2 "Before merging" (tests/test_merge_green.py compares them).
REQUIRED = ("test", "lint", "pr-guards", "playwright-test", "worker-test", "worker-cron-test", "worker-positions-test", "merge-tier")
PASSED = ("success", "skipped", "neutral")
WAIT_MINUTES = 20   # how long --merge waits for running checks; a full browser run takes about 5
POLL_SECONDS = 30
# Both sides editing these can't break the app (GitHub still reports a real conflict), so they don't ask for a sync.
NOTES = (".session/", "planning/", "knowledge/")
COMPARE_FILE_CAP = 300   # GitHub lists at most this many files in a comparison


def pr_checks(runs: list[dict], workflows: list[dict]) -> list[dict]:
    """The PR's own check runs: the newest run of each workflow, not runs started by hand on the branch (those skip or test the live app,
    and share job names such as `smoke`). A workflow still going counts as running, even before its jobs show up."""
    own = {w["check_suite_id"]: w for w in workflows if w["event"] == "pull_request"}
    other = {w["check_suite_id"] for w in workflows} - set(own)
    newest: dict[int, dict] = {}
    for w in sorted(own.values(), key=lambda w: w["id"]):
        newest[w["workflow_id"]] = w
    suites = {w["check_suite_id"] for w in newest.values()}
    out = [r for r in runs
           if r["check_suite"]["id"] not in other and (r["check_suite"]["id"] not in own or r["check_suite"]["id"] in suites)]
    out += [{"id": w["id"], "name": f"workflow {w['name']}", "status": w["status"], "conclusion": w["conclusion"]} for w in newest.values()]
    return out


def latest_checks(runs: list[dict]) -> dict[str, dict]:
    """The newest run of each check name (a re-run replaces the one before)."""
    out: dict[str, dict] = {}
    for r in sorted(runs, key=lambda r: r["id"]):
        out[r["name"]] = r
    return out


def read(pr: dict, runs: list[dict], pr_files: set[str], base_files: list[str], owner_yes: bool) -> tuple[list[str], list[str]]:
    """(reasons to refuse, checks still running)."""
    no: list[str] = []
    if pr["state"] != "open":
        no.append("the PR is not open")
    if pr["draft"]:
        no.append("the PR is a draft")
    if pr["mergeable"] is False:
        no.append("it conflicts with the default branch: run scripts/dev/merge_drivers.py sync")
    if pr["base"]["ref"] != pr["base"]["repo"]["default_branch"]:
        no.append(f"it targets {pr['base']['ref']}, not the default branch")
    checks = latest_checks(runs)
    waiting = [n for n, c in checks.items() if c["status"] != "completed"]
    waiting += [n for n in REQUIRED if n not in checks]
    for n, c in checks.items():
        ok = ("success",) if n in REQUIRED else PASSED
        if c["status"] == "completed" and c["conclusion"] not in ok:
            no.append(f"check {n}: {c['conclusion']}")
    tiers = [lab["name"] for lab in pr["labels"] if lab["name"].startswith("tier:")]
    if "merge-tier" not in waiting and not tiers:
        no.append("no tier label")
    if "tier:owner" in tiers and not owner_yes:
        no.append("owner tier: needs the owner's yes, then --owner-yes")
    both = sorted(f for f in pr_files & set(base_files) if not f.startswith(NOTES))
    if both:
        no.append(f"default also changed {', '.join(both[:5])} since this branch synced: run scripts/dev/merge_drivers.py sync")
    elif len(base_files) >= COMPARE_FILE_CAP:
        no.append("too far behind default to compare: run scripts/dev/merge_drivers.py sync")
    return no, sorted(waiting)


def api(path: str, *args: str):
    r = subprocess.run(["gh", "api", f"repos/{REPO}/{path}", *args], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"GitHub call failed ({path}): {(r.stderr or r.stdout).strip()}")
    return json.loads(r.stdout)


def pages(path: str, key: str | None = None) -> list[dict]:
    out: list[dict] = []
    for n in range(1, 31):
        got = api(f"{path}?per_page=100&page={n}")
        rows = got[key] if key else got
        out += rows
        if len(rows) < 100:
            break
    return out


def fetch(number: int) -> tuple[dict, list[dict], set[str], list[str]]:
    pr = api(f"pulls/{number}")
    head = pr["head"]["sha"]
    files = pages(f"pulls/{number}/files")
    mine = {f["filename"] for f in files} | {f["previous_filename"] for f in files if f.get("previous_filename")}
    base = api(f"git/ref/heads/{pr['base']['ref']}")["object"]["sha"]
    changed = api(f"compare/{head}...{base}").get("files", [])
    theirs = [f["filename"] for f in changed] + [f["previous_filename"] for f in changed if f.get("previous_filename")]
    workflows = api(f"actions/runs?head_sha={head}&per_page=100")["workflow_runs"]
    return pr, pr_checks(pages(f"commits/{head}/check-runs", "check_runs"), workflows), mine, theirs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Merge a PR only if every check passed.")
    ap.add_argument("number", type=int)
    ap.add_argument("--merge", action="store_true", help="merge it (default: only say whether it would)")
    ap.add_argument("--owner-yes", action="store_true", help="the owner approved this owner-tier PR")
    a = ap.parse_args(argv)
    end = time.time() + WAIT_MINUTES * 60
    while True:
        pr, runs, mine, theirs = fetch(a.number)
        no, waiting = read(pr, runs, mine, theirs, a.owner_yes)
        if pr["state"] == "open" and pr["mergeable"] is None:
            waiting.append("GitHub's conflict check")
        if no:
            print(f"#{a.number} not merged:")
            print("\n".join(f"- {r}" for r in no))
            return 1
        if not waiting:
            break
        print(f"#{a.number} waiting for: {', '.join(waiting)}", flush=True)
        if not a.merge or time.time() > end:
            return 2
        time.sleep(POLL_SECONDS)
    if not a.merge:
        print(f"#{a.number} is ready to merge: every check passed")
        return 0
    # sha: GitHub refuses if someone pushed after the checks were read.
    got = api(f"pulls/{a.number}/merge", "-X", "PUT", "-f", "merge_method=merge", "-f", f"sha={pr['head']['sha']}")
    print(f"#{a.number} merged as {got['sha'][:8]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
