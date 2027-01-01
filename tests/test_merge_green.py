"""MERGE-GREEN-CHECK: scripts/dev/merge_green.py refuses a PR that isn't fully green."""
import re
from pathlib import Path

import pytest

from scripts.dev import merge_green as mg

ROOT = Path(__file__).resolve().parent.parent


def pr(**kw):
    return {"state": "open", "draft": False, "mergeable": True, "labels": [{"name": "tier:auto"}],
            "base": {"ref": "main", "repo": {"default_branch": "main"}}, **kw}


def runs(**changed):
    out = [{"id": i, "name": n, "status": "completed", "conclusion": "success"} for i, n in enumerate(mg.REQUIRED)]
    for r in out:
        r.update(changed.get(r["name"].replace("-", "_"), {}))
    return out


def test_all_green_has_nothing_against_it():
    extra = [{"id": 90, "name": "playwright-shard", "status": "completed", "conclusion": "skipped"}]
    assert mg.read(pr(), runs() + extra, {"a.py"}, ["data/x.csv"], False) == ([], [])


@pytest.mark.parametrize("p, r, mine, theirs, word", [
    (pr(), runs(lint={"conclusion": "failure"}), set(), [], "check lint: failure"),
    (pr(), runs(test={"conclusion": "skipped"}), set(), [], "check test: skipped"),
    (pr(draft=True), runs(), set(), [], "draft"),
    (pr(state="closed"), runs(), set(), [], "not open"),
    (pr(mergeable=False), runs(), set(), [], "conflicts"),
    (pr(labels=[{"name": "tier:owner"}]), runs(), set(), [], "owner tier"),
    (pr(labels=[]), runs(), set(), [], "no tier label"),
    (pr(), runs(), {"docs/sw.js"}, ["docs/sw.js"], "docs/sw.js"),
    (pr(), runs(), {"a"}, [f"d{i}" for i in range(mg.COMPARE_FILE_CAP)], "too far behind"),
    (pr(base={"ref": "other", "repo": {"default_branch": "main"}}), runs(), set(), [], "targets other"),
])
def test_refuses(p, r, mine, theirs, word):
    no, _ = mg.read(p, r, mine, theirs, False)
    assert len(no) == 1 and word in no[0]


def test_shared_notes_need_no_sync():
    assert mg.read(pr(), runs(), {".session/SPRINT.md"}, [".session/SPRINT.md"], False) == ([], [])


def test_owner_yes_lets_an_owner_pr_through():
    assert mg.read(pr(labels=[{"name": "tier:owner"}]), runs(), set(), [], True)[0] == []


def test_running_and_missing_checks_are_waited_for():
    r = runs(test={"status": "in_progress", "conclusion": None})
    r = [x for x in r if x["name"] != "lint"]
    assert mg.read(pr(), r, set(), [], False) == ([], ["lint", "test"])


def test_a_rerun_replaces_the_failed_run():
    old = {"id": -1, "name": "test", "status": "completed", "conclusion": "failure"}
    assert mg.read(pr(), runs() + [old], set(), [], False) == ([], [])


def _wf(i, suite, event="pull_request", status="completed", conclusion="success", wid=1):
    return {"id": i, "workflow_id": wid, "name": "Smoke", "check_suite_id": suite, "event": event, "status": status, "conclusion": conclusion}


def _smoke(i, suite, conclusion):
    return {"id": i, "name": "smoke", "status": "completed", "conclusion": conclusion, "check_suite": {"id": suite}}


def test_a_run_started_by_hand_cannot_hide_a_failure():
    got = mg.pr_checks([_smoke(1, 10, "failure"), _smoke(2, 20, "success")],
                       [_wf(1, 10, conclusion="failure"), _wf(2, 20, event="workflow_dispatch")])
    assert mg.latest_checks(got)["smoke"]["conclusion"] == "failure"
    assert any("smoke" in r for r in mg.read(pr(), runs() + got, set(), [], False)[0])


def test_a_newer_run_of_the_same_workflow_replaces_the_old_one():
    got = mg.pr_checks([_smoke(1, 10, "failure"), _smoke(2, 20, "success")], [_wf(1, 10, conclusion="failure"), _wf(2, 20)])
    assert mg.read(pr(), runs() + got, set(), [], False) == ([], [])


def test_a_workflow_with_no_jobs_yet_is_waited_for():
    got = mg.pr_checks([], [_wf(1, 10, status="queued", conclusion=None)])
    assert mg.read(pr(), runs() + got, set(), [], False) == ([], ["workflow Smoke"])


def test_the_merge_call_pins_the_checked_commit(monkeypatch):
    p = {**pr(), "head": {"sha": "abc"}}
    calls = []
    monkeypatch.setattr(mg, "fetch", lambda n: (p, runs(), set(), []))
    monkeypatch.setattr(mg, "api", lambda *a: calls.append(a) or {"sha": "0123456789"})
    assert mg.main(["5"]) == 0 and calls == []
    assert mg.main(["5", "--merge"]) == 0
    assert calls[0][0] == "pulls/5/merge" and "sha=abc" in calls[0]


def test_required_list_matches_the_runbook():
    ops = (ROOT / "OPS.md").read_text(encoding="utf-8")
    para = ops[ops.index("**Before merging"):].split("GitHub does")[0]
    assert set(re.findall(r"`([a-z-]+)`", para)) == set(mg.REQUIRED) - {"merge-tier"}
