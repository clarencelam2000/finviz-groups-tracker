"""MERGE-GREEN-CHECK: scripts/dev/merge_green.py refuses a PR that isn't fully green."""
import re
import sys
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
    monkeypatch.setattr(mg, "after_runs", lambda sha: [_run("Tests")])
    assert mg.main(["5"]) == 0 and calls == []
    monkeypatch.setattr(mg, "after_runs", lambda sha: pytest.fail("a merge must not wait"))
    assert mg.main(["5", "--merge"]) == 0
    assert calls[0][0] == "pulls/5/merge" and "sha=abc" in calls[0]


def test_required_list_matches_the_runbook():
    ops = (ROOT / "OPS.md").read_text(encoding="utf-8")
    para = ops[ops.index("**Before merging"):].split("GitHub does")[0]
    assert set(re.findall(r"`([a-z-]+)`", para)) == set(mg.REQUIRED) - {"merge-tier"}


def _run(name, status="completed", conclusion="success", i=1):
    return {"id": i, "name": name, "status": status, "conclusion": conclusion, "html_url": f"u/{i}",
            "run_started_at": "2027-01-01T00:00:00Z", "updated_at": "2027-01-01T00:05:00Z"}


@pytest.mark.parametrize("got, code", [
    ([_run("Tests"), _run("Live Smoke Check", i=2)], 0),
    ([_run("Tests")], 0),                                                        # notes-only merge: no live check runs
    ([_run("Tests", conclusion="failure")], 3),
    ([_run("Tests"), _run("Deploy Cloudflare Workers", conclusion="failure", i=2)], 3),
    ([_run("Tests", conclusion="failure"), _run("Live Smoke Check", "in_progress", None, 2)], None),
    ([], None),                                                                  # not started yet
    ([_run("Live Smoke Check")], None),                                          # Tests must show up
    ([_run("Tests"), _run("Live Smoke Check", conclusion="cancelled", i=2)], 2),  # a later merge replaced it: not checked
])
def test_after_merge_verdict(got, code):
    assert mg.after_verdict(got) == code


def test_watching_waits_for_the_runs_on_the_merge_commit(monkeypatch, capsys):
    p = {**pr(), "head": {"sha": "abc"}}
    polls = [[], [_run("Tests", "in_progress", None)], [_run("Tests", conclusion="failure")]]
    monkeypatch.setattr(mg, "fetch", lambda n: (p, runs(), set(), []))
    monkeypatch.setattr(mg, "api", lambda *a: {"sha": "0123456789"})
    monkeypatch.setattr(mg, "after_runs", lambda sha: polls.pop(0))
    monkeypatch.setattr(mg.time, "sleep", lambda s: None)
    assert mg.main(["5", "--merge", "--watch"]) == 3
    out = capsys.readouterr().out
    assert "Tests: failure" in out and "u/1" in out and "5.0 min" in out


def test_a_merged_pr_can_be_checked_again(monkeypatch):
    p = {**pr(state="closed"), "merged": True, "merge_commit_sha": "m1"}
    seen = []
    monkeypatch.setattr(mg, "fetch", lambda n: (p, [], set(), []))
    monkeypatch.setattr(mg, "after_runs", lambda sha: seen.append(sha) or [_run("Tests")])
    assert mg.main(["5"]) == 0 and seen == ["m1"]


def test_a_worker_merge_waits_for_the_live_check_that_follows_the_deploy(monkeypatch):
    # The deploy starts a second live check (workflow_run) that cancels the one the push started.
    deploy = {**_run(mg.DEPLOY, i=2), "created_at": "2027-01-01T00:00:00Z"}
    push = [_run("Tests"), deploy, _run(mg.LIVE_CHECK, conclusion="cancelled", i=3)]
    follow = []
    monkeypatch.setattr(mg, "api", lambda path: {"workflow_runs": follow if "smoke_live.yml" in path else list(push)})
    assert mg.after_verdict(mg.after_runs("m1")) is None                      # not registered yet: keep waiting
    follow.append({**_run(mg.LIVE_CHECK, conclusion="failure", i=4), "created_at": "2027-01-01T00:05:10Z"})
    assert mg.after_verdict(mg.after_runs("m1")) == 3


def test_a_github_error_after_the_merge_is_not_reported_as_not_merged(monkeypatch, capsys):
    p = {**pr(), "head": {"sha": "abc"}}
    polls = iter([None, [_run("Tests")]])

    def after(sha):
        got = next(polls, None)
        if got is None:
            sys.exit("GitHub call failed: 502")
        return got

    monkeypatch.setattr(mg, "fetch", lambda n: (p, runs(), set(), []))
    monkeypatch.setattr(mg, "api", lambda *a: {"sha": "0123456789"})
    monkeypatch.setattr(mg, "after_runs", after)
    monkeypatch.setattr(mg.time, "sleep", lambda s: None)
    assert mg.main(["5", "--merge", "--watch"]) == 0                          # one blip: try again
    monkeypatch.setattr(mg, "WAIT_MINUTES", -1)
    assert mg.main(["5", "--merge", "--watch"]) == 2                          # never answers: merged, not checked
    assert "merged" in capsys.readouterr().out
