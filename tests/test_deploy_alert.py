"""DEPLOY-FAIL-ALERT: runs the alert step of deploy-workers.yml with a stand-in `gh`."""
import os
import subprocess
from pathlib import Path

import yaml

WF = yaml.safe_load((Path(__file__).resolve().parent.parent / ".github/workflows/deploy-workers.yml").read_text(encoding="utf-8"))
ALERT = WF["jobs"]["alert"]


def _run(tmp_path, results, open_issues=""):
    gh, log = tmp_path / "gh", tmp_path / "log"
    gh.write_text(f'#!/bin/bash\nif [ "$2" = list ]; then printf "%s" "$OPEN_ISSUES"; else printf "%s|" "$@" >> "{log}"; echo >> "{log}"; fi\n')
    gh.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "OPEN_ISSUES": open_issues, "RESULTS": results,
           "GITHUB_REPOSITORY": "o/r", "RUN_URL": "http://run", "SHA": "abcdef1234"}
    subprocess.run(["bash", "-c", ALERT["steps"][0]["run"]], env=env, check=True)
    return log.read_text() if log.exists() else ""


def _today():
    return subprocess.run(["date", "+%Y-%m-%d"], env={**os.environ, "TZ": "America/New_York"}, capture_output=True, text=True).stdout.strip()


def test_every_deploy_job_is_watched():
    jobs = {j for j in WF["jobs"] if j.startswith("deploy-")}
    assert set(ALERT["needs"]) == jobs
    assert all(f"needs.{j}.result" in ALERT["steps"][0]["env"]["RESULTS"] for j in jobs)


def test_a_failed_deploy_opens_one_issue_naming_the_worker(tmp_path):
    out = _run(tmp_path, "finviz-cron-dispatcher success\nfinviz-positions failure\n")
    assert out.startswith("issue|create|") and "- finviz-positions: failure" in out and "cron-dispatcher" not in out


def test_a_second_failure_the_same_day_comments(tmp_path):
    out = _run(tmp_path, "finviz-positions failure\n", f"12 Worker deploy failed {_today()}\n")
    assert out.startswith("issue|comment|12|")


def test_all_good_closes_open_alerts_and_is_quiet_otherwise(tmp_path):
    assert _run(tmp_path, "finviz-positions success\n") == ""
    out = _run(tmp_path, "finviz-positions success\n", "12 Worker deploy failed 2026-12-31\n15 Worker deploy failed 2027-01-02\n")
    assert out.count("issue|close|") == 2
