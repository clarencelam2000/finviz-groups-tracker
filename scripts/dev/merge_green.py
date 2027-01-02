"""Merge a PR only if every check passed, and check the runs on the merge commit (MERGE-GREEN-CHECK, MERGE-AFTER-RUNS,
2027-01-01). Runbook: OPS.md § 2 and § 3.

GitHub can't enforce this here: required checks on the default branch block the data jobs' pushes (OPS.md § 4), and 8 of 232 PRs
merged with a check red or unfinished.

    python3 scripts/dev/merge_green.py 792            # says whether it would merge, changes nothing
    python3 scripts/dev/merge_green.py 792 --merge    # waits for running checks, then merges
    python3 scripts/dev/merge_green.py 792 --watch    # merged PR: waits for the runs on the merge commit (in the background)
    python3 scripts/dev/merge_green.py 792 --merge --owner-yes   # owner-tier PR, only once the owner said yes

Refuses when a check failed or is missing, the PR has conflicts or is a draft, it is owner tier without --owner-yes, or default has
changed a file this PR also changes since the branch last synced (run scripts/dev/merge_drivers.py sync, push, try again).

--watch waits for Tests (and any other run the merge started: Live Smoke Check, worker deploy) on the merge commit,
plus the live check after a deploy, because a green PR can still go red there (18 of 199 default-branch test runs, Dec 15 2026 to Jan 1 2027). Typically 5 to 7
minutes: it never delays the merge or the report of it, so run it in the background and speak up only if it isn't 0. Exit 0 all green, 3 MERGED but a run failed, 2 merged but not all checked. Without --watch
a merged PR gets the runs as they stand now.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime

REPO = "clarencelam2000/finviz-groups-tracker"
# Checks that must exist and pass on every PR. Same list as OPS.md § 2 "Before merging" (tests/test_merge_green.py compares them).
REQUIRED = ("test", "lint", "pr-guards", "playwright-test", "worker-test", "worker-cron-test", "worker-positions-test", "merge-tier")
PASSED = ("success", "skipped", "neutral")
WAIT_MINUTES = 20   # how long --merge waits for running checks; a full browser run takes about 5
POLL_SECONDS = 30
AFTER_REQUIRED = "Tests"   # the workflow every merge starts; the others depend on the paths changed (.github/workflows/)
DEPLOY, LIVE_CHECK = "Deploy Cloudflare Workers", "Live Smoke Check"   # workflow names; a deploy starts a second live check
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


def after_verdict(runs: list[dict]) -> int | None:
    """None = still waiting. Else the exit code: 0 all green, 3 something failed, 2 something was not checked (cancelled)."""
    if not any(r["name"] == AFTER_REQUIRED for r in runs) or any(r["status"] != "completed" for r in runs):
        return None
    ended = {r["conclusion"] for r in runs}
    if ended - set(PASSED) - {"cancelled"}:
        return 3
    return 2 if "cancelled" in ended else 0


def after_runs(sha: str) -> list[dict]:
    """The runs the merge started. A worker deploy also starts a live check of its own (workflow_run), which cancels the push's one;
    it is found by time, not by commit, because it is filed under whatever the default branch's tip is by then."""
    runs = api(f"actions/runs?head_sha={sha}&event=push&per_page=100")["workflow_runs"]
    deploy = next((r for r in runs if r["name"] == DEPLOY), None)
    if not deploy or deploy["status"] != "completed":
        return runs
    later = api(f"actions/workflows/smoke_live.yml/runs?event=workflow_run&created=%3E%3D{deploy['created_at']}&per_page=100")
    follow = sorted(later["workflow_runs"], key=lambda r: r["created_at"])[:1]
    runs = [r for r in runs if not (r["name"] == LIVE_CHECK and r["conclusion"] == "cancelled")]
    return runs + (follow or [{"name": LIVE_CHECK, "status": "queued", "conclusion": None, "html_url": "(after the deploy)"}])


def minutes(run: dict) -> float:
    at = [datetime.fromisoformat(run[k].replace("Z", "+00:00")) for k in ("run_started_at", "updated_at")]
    return (at[1] - at[0]).total_seconds() / 60


def watch_after(number: int, sha: str, wait: bool) -> int:
    start = time.time()
    if wait:
        print(f"#{number} merged; waiting up to {WAIT_MINUTES} min for the runs on {sha[:8]}", flush=True)
    while True:
        try:
            runs = after_runs(sha)
        except SystemExit as e:   # api() exits on an error, and exit 1 would read as "not merged"
            print(e, flush=True)
            runs = []
        code = after_verdict(runs)
        if code is not None or not wait or time.time() > start + WAIT_MINUTES * 60:
            break
        time.sleep(POLL_SECONDS)
    for r in runs:
        done = r["status"] == "completed"
        print(f"- {r['name']}: {r['conclusion'] if done else r['status']}{f' ({minutes(r):.1f} min)' if done else ''} {r['html_url']}")
    said = {0: "every run after the merge passed", 3: "MERGED, BUT A RUN FAILED on the default branch: read its log (OPS.md § 5)",
            2: "a run was cancelled (a later merge replaced it): check the newer merge's runs",
            None: f"not all runs have finished: run scripts/dev/merge_green.py {number} again"}[code]
    print(f"#{number}: {said} (waited {(time.time() - start) / 60:.1f} min)")
    return 2 if code is None else code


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
    ap = argparse.ArgumentParser(description="Merge a PR only if every check passed, and check the runs after it.")
    ap.add_argument("number", type=int)
    ap.add_argument("--merge", action="store_true", help="merge it (default: only say whether it would)")
    ap.add_argument("--watch", action="store_true", help="after the merge, wait for the runs on the merge commit")
    ap.add_argument("--owner-yes", action="store_true", help="the owner approved this owner-tier PR")
    a = ap.parse_args(argv)
    end = time.time() + WAIT_MINUTES * 60
    while True:
        pr, runs, mine, theirs = fetch(a.number)
        if pr.get("merged"):
            return watch_after(a.number, pr["merge_commit_sha"], a.watch)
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
    print(f"#{a.number} merged as {got['sha'][:8]}", flush=True)
    if a.watch:
        return watch_after(a.number, got["sha"], True)
    print(f"now, in the background: python3 scripts/dev/merge_green.py {a.number} --watch")
    return 0


if __name__ == "__main__":
    sys.exit(main())
