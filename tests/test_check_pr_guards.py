"""Tests for scripts/check_pr_guards.py (REPO-GUARDS) — pure functions plus one git round-trip."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import check_pr_guards as g  # noqa: E402


def test_release_surface_passes_when_index_untouched():
    assert g.check_release_surface({"scripts/x.py"}, set()) == []


def test_release_surface_fails_without_release_files():
    errs = g.check_release_surface({"docs/index.html", "docs/sw.js"}, set())
    assert len(errs) == 1 and "docs/releases.json" in errs[0]


def test_release_surface_passes_with_all_three():
    assert g.check_release_surface(
        {"docs/index.html", "docs/sw.js", "docs/releases.json"}, set()) == []


def test_release_surface_waived_by_label():
    assert g.check_release_surface({"docs/index.html"}, {g.NO_RELEASE_LABEL}) == []


def test_ground_truth_patterns():
    for p in ["data/sectors/snapshots.csv", "data/industries/deltas.csv",
              "data/benchmark/snapshots.csv", "data/picks/history/picks_2026-12.csv",
              "data/picks/picks_latest.csv", "data/picks/sessions/morning.csv",
              "data/themes/breadth.csv"]:
        assert g.is_ground_truth(p), p
    for p in ["data/picks/eval/group_scores.csv", "data/etf_overrides.csv",
              "data/finviz_sector_industry_map.csv", "data/themes/breadth_recent.json"]:
        assert not g.is_ground_truth(p), p


def test_schema_header_change_fails_unless_approved():
    changes = {"data/sectors/snapshots.csv": ("a,b", "a,b,c")}
    assert len(g.check_schema(changes, set())) == 1
    assert g.check_schema(changes, {g.SCHEMA_APPROVED_LABEL}) == []


def test_schema_same_header_or_new_file_passes():
    assert g.check_schema({"data/a/snapshots.csv": ("a,b", "a,b"),
                           "data/b/snapshots.csv": (None, "x")}, set()) == []


def _git(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def test_new_monthly_picks_file_compared_to_prior_month(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "t@t")
    _git(tmp_path, "config", "user.name", "t")
    hist = tmp_path / "data/picks/history"
    hist.mkdir(parents=True)
    (hist / "picks_2026-11.csv").write_text("date,ticker\n1,A\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "base")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=tmp_path, capture_output=True,
                          text=True).stdout.strip()
    (hist / "picks_2026-12.csv").write_text("date,ticker,extra\n2,B,x\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "head")
    monkeypatch.chdir(tmp_path)
    assert g.main(["--base", base]) == 1
    assert g.main(["--base", base, "--labels", g.SCHEMA_APPROVED_LABEL]) == 0


SW = "const CACHE = 'finviz-v{}';\n"
REL = '{{"current": "{}", "releases": []}}'
IDX = {"docs/index.html", "docs/releases.json", "docs/sw.js"}


def test_cache_must_sit_above_the_base_tip():
    """MERGE-DRIVERS: two PRs both bumping v170 → v171 merge cleanly; the second must fail."""
    errs = g.check_release_above_base(IDX, set(), SW.format(171), SW.format(171),
                                      REL.format("2026.12.16"), REL.format("2026.12.16.2"))
    assert len(errs) == 1 and "Set it to 172" in errs[0]
    assert g.check_release_above_base(IDX, set(), SW.format(171), SW.format(172),
                                      REL.format("2026.12.16"), REL.format("2026.12.16.2")) == []


def test_releases_current_must_sort_above_the_base_tip():
    errs = g.check_release_above_base(IDX, set(), SW.format(1), SW.format(2),
                                      REL.format("2026.12.16.2"), REL.format("2026.12.16"))
    assert len(errs) == 1 and "current 2026.12.16" in errs[0]
    # 2026.12.16.10 sorts above 2026.12.16.9 (numeric, not text)
    assert g.check_release_above_base(IDX, set(), SW.format(1), SW.format(2),
                                      REL.format("2026.12.16.9"), REL.format("2026.12.16.10")) == []


def test_release_above_base_skipped_without_index_change_or_with_waiver():
    args = (SW.format(5), SW.format(5), REL.format("2026.12.16"), REL.format("2026.12.16"))
    assert g.check_release_above_base({"README.md"}, set(), *args) == []
    assert g.check_release_above_base(IDX, {g.NO_RELEASE_LABEL}, *args) == []


def test_malformed_version_does_not_crash_the_guard():
    assert g.check_release_above_base(IDX, set(), SW.format(1), SW.format(2),
                                      REL.format("2026.12.16"), REL.format("2026.12.16-hotfix")) == []
