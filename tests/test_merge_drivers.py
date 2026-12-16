"""Tests for scripts/dev/merge_drivers.py (MERGE-DRIVERS, 2026-12-16).

The release cases mirror real hand merges found in the replay
(knowledge/investigations/merge-conflicts-2026-12-16.md): 59f42822 (fold made today goes on top),
ed215c3b (older fold stays in place, newest entry re-versioned).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))
import merge_drivers as md  # noqa: E402


def L(*lines):
    return [ln + "\n" for ln in lines]


# ------------------------------------------------------------------ resolve_hunk

def test_both_sides_only_added_keeps_both():
    assert md.resolve_hunk(L("ours row"), [], L("theirs row")) == L("theirs row", "ours row")


def test_one_side_edited_other_added():
    out = md.resolve_hunk(L("X edited", ), L("X"), L("X", "new row"))
    assert out == L("X edited", "new row")


def test_both_rewrote_the_same_line_stays_a_conflict():
    assert md.resolve_hunk(L("X ours"), L("X"), L("X theirs")) is None


def test_same_run_added_on_both_sides_kept_once():
    assert md.resolve_hunk(L("A", "B"), [], L("A", "B")) == L("A", "B")
    # Dedupe is per added run, so a partly shared run is kept whole (a visible duplicate,
    # never a lost line).
    assert md.resolve_hunk(L("A", "B"), [], L("A")) == L("A", "A", "B")


def test_repeated_table_header_in_a_new_section_is_kept():
    """The bug the replay caught: a second table's header looked like a duplicate line."""
    hdr = ("| Parameter | Default |", "|---|---|")
    theirs = L("### One", "", *hdr, "| `A` | 1 |")
    ours = L("### Two", "", *hdr, "| `B` | 2 |")
    out = md.resolve_hunk(ours, [], theirs)
    assert out == theirs + ours
    assert sum(1 for ln in out if ln.startswith("| Parameter")) == 2


# ------------------------------------------------------------------ merge_lines (git merge-file)

def test_merge_lines_resolves_adjacent_inserts():
    base = "# Board\n\n### Backlog\n- OLD\n"
    ours = "# Board\n\n### Backlog\n- OURS NEW\n- OLD\n"
    theirs = "# Board\n\n### Backlog\n- THEIRS NEW\n- OLD\n"
    text, n = md.merge_lines(ours, base, theirs)
    assert n == 0
    assert text == "# Board\n\n### Backlog\n- THEIRS NEW\n- OURS NEW\n- OLD\n"


def test_merge_lines_leaves_real_conflict_with_markers():
    text, n = md.merge_lines("a\nX ours\nb\n", "a\nX\nb\n", "a\nX theirs\nb\n", "f.md")
    assert n == 1
    assert "<<<<<<< ours (f.md)\nX ours\n=======\nX theirs\n>>>>>>> theirs (f.md)\n" in text


def test_merge_lines_no_trailing_newline():
    text, n = md.merge_lines("a\nours", "a", "a\ntheirs")
    assert n == 0
    assert text.splitlines() == ["a", "theirs", "ours"]


# ------------------------------------------------------------------ sw.js

SW = "// header\nconst CACHE = 'finviz-v{n}';\n\nself.addEventListener('x', e => {{}});\n"


def test_swcache_both_bumped_goes_past_both():
    text, n = md.merge_swcache(SW.format(n=171), SW.format(n=170), SW.format(n=171))
    assert n == 0 and text == SW.format(n=172)


def test_swcache_rebase_order_still_past_the_live_one():
    # In a rebase "ours" is the upstream (live v172) and "theirs" the branch commit (v171).
    text, _ = md.merge_swcache(SW.format(n=172), SW.format(n=170), SW.format(n=171))
    assert "finviz-v173" in text


def test_swcache_one_side_bumped_keeps_it_and_the_blank_line():
    text, _ = md.merge_swcache(SW.format(n=170), SW.format(n=170), SW.format(n=171))
    assert text == SW.format(n=171)


def test_swcache_rest_of_file_merged():
    base = SW.format(n=170)
    ours = base.replace("// header", "// header\n// ours note").replace("v170", "v171")
    theirs = base + "// theirs tail\n"
    theirs = theirs.replace("v170", "v171")
    text, n = md.merge_swcache(ours, base, theirs)
    assert n == 0
    assert "// ours note" in text and "// theirs tail" in text and "finviz-v172" in text


# ------------------------------------------------------------------ releases.json

def entry(version, title, notes, date=None):
    y, m, d = version.split(".")[:3]
    return {"version": version, "date": date or f"{y}-{m}-{d}", "title": title,
            "tag": "feature", "notes": list(notes)}


def doc(*entries):
    return json.dumps({"current": entries[0]["version"], "releases": list(entries)},
                      indent=2, ensure_ascii=False) + "\n"


OLD = entry("2026.12.14", "Old", ["Today: old"])


def merged(ours, base, theirs):
    text, warnings = md.merge_releases(doc(*ours), doc(*base), doc(*theirs))
    d = json.loads(text)
    assert d["current"] == d["releases"][0]["version"]
    return d["releases"], warnings


def test_releases_both_added_an_entry_ours_on_top_renumbered():
    base = [OLD]
    theirs = [entry("2026.12.16", "Theirs", ["Picks: t"]), OLD]
    ours = [entry("2026.12.16", "Ours", ["Lookup: o"]), OLD]
    rel, _ = merged(ours, base, theirs)
    assert [(e["title"], e["version"]) for e in rel] == [
        ("Ours", "2026.12.16.2"), ("Theirs", "2026.12.16"), ("Old", "2026.12.14")]


def test_releases_fold_made_today_goes_on_top():
    """Hand merge 59f42822: ours folded into the base newest; theirs added one above it."""
    rs = entry("2026.12.16", "RS line", ["Themes: a"])
    base = [rs, OLD]
    theirs = [entry("2026.12.16.1", "Picks levels", ["Picks: p"]), rs, OLD]
    ours = [entry("2026.12.16.1", "RS line, benchmarks", ["Themes: a", "Morning: b"]), OLD]
    rel, _ = merged(ours, base, theirs)
    assert [(e["title"], e["version"]) for e in rel] == [
        ("RS line, benchmarks", "2026.12.16.2"), ("Picks levels", "2026.12.16.1"),
        ("Old", "2026.12.14")]


def test_releases_older_fold_stays_in_place_and_newest_is_reversioned():
    """Hand merge ed215c3b: yesterday's fold into an entry theirs has since covered."""
    etf = entry("2026.12.15.11", "ETF board", ["Themes: e"])
    base = [etf, OLD]
    ours = [entry("2026.12.15.12", "ETF board", ["Themes: e", "Lookup: tags"]), OLD]
    theirs = [entry("2026.12.16.2", "RS line", ["Themes: r"]),
              entry("2026.12.16.1", "Picks", ["Picks: p"]), etf, OLD]
    rel, _ = merged(ours, base, theirs)
    assert [(e["title"], e["version"]) for e in rel] == [
        ("RS line", "2026.12.16.3"), ("Picks", "2026.12.16.1"),
        ("ETF board", "2026.12.15.11"), ("Old", "2026.12.14")]
    assert rel[2]["notes"] == ["Themes: e", "Lookup: tags"]


def test_releases_quiet_edit_stays_in_place_without_a_bump():
    base = [entry("2026.12.15", "Mid", ["Picks: typo"]), OLD]
    ours = [entry("2026.12.15", "Mid", ["Picks: fixed"]), OLD]
    theirs = [entry("2026.12.16", "New", ["Today: n"])] + base
    rel, warnings = merged(ours, base, theirs)
    assert [(e["title"], e["version"]) for e in rel] == [
        ("New", "2026.12.16"), ("Mid", "2026.12.15"), ("Old", "2026.12.14")]
    assert rel[1]["notes"] == ["Picks: fixed"] and warnings == []


def test_releases_both_folded_into_the_same_entry():
    top = entry("2026.12.16", "Top", ["Picks: a"])
    base = [top, OLD]
    theirs = [entry("2026.12.16.2", "Top", ["Picks: a", "Today: t"]), OLD]
    ours = [entry("2026.12.16.2", "Top", ["Picks: a", "Lookup: o"]), OLD]
    rel, warnings = merged(ours, base, theirs)
    assert rel[0]["notes"] == ["Picks: a", "Today: t", "Lookup: o"]
    assert rel[0]["version"] == "2026.12.16.3"
    assert len(rel) == 2
    assert any("both sides edited" in w for w in warnings)


def test_releases_warns_past_the_caps():
    base = [OLD]
    theirs = [entry("2026.12.16.2", "B", ["x"]), entry("2026.12.16", "A", ["y"]), OLD]
    ours = [entry("2026.12.16", "C", [f"Picks: {i}" for i in range(7)]), OLD]
    _, warnings = merged(ours, base, theirs)
    assert any("3 entries dated 2026-12-16" in w for w in warnings)
    assert any("7 bullets" in w for w in warnings)


def test_releases_caps_mirror_the_test_constants():
    src = (ROOT / "tests" / "test_guide_releases.py").read_text()
    assert f"= {md.RELEASE_MAX_NOTES}" in src and f"= {md.RELEASE_MAX_PER_DATE}" in src


def test_vnext():
    assert md._vnext("2026.12.16") == "2026.12.16.2"
    assert md._vnext("2026.12.16.5") == "2026.12.16.6"


def test_releases_output_matches_the_file_format():
    text = (ROOT / "docs" / "releases.json").read_text(encoding="utf-8")
    out, _ = md.merge_releases(text, text, text)
    assert out == text


# ------------------------------------------------------------------ wiring

def test_gitattributes_names_only_known_drivers():
    names = set()
    for ln in (ROOT / ".gitattributes").read_text().splitlines():
        if "merge=" in ln and not ln.lstrip().startswith("#"):
            names.add(ln.split("merge=")[1].split()[0])
    assert names - {"text"} == set(md.DRIVERS)


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q", "-b", "main")
    _git(r, "config", "user.email", "t@example.com")
    _git(r, "config", "user.name", "t")
    (r / "scripts" / "dev").mkdir(parents=True)
    (r / "scripts" / "dev" / "merge_drivers.py").write_text(
        (ROOT / "scripts" / "dev" / "merge_drivers.py").read_text())
    (r / ".gitattributes").write_text((ROOT / ".gitattributes").read_text())
    (r / "docs").mkdir()
    (r / "docs" / "sw.js").write_text(SW.format(n=170))
    (r / "docs" / "releases.json").write_text(doc(OLD))
    (r / "SPRINT.md").write_text("### Backlog\n- OLD\n")
    _git(r, "add", "-A")
    _git(r, "commit", "-qm", "base")
    return r


def _branch_change(r, name, title, row, n):
    _git(r, "checkout", "-q", "-b", name, "main")
    (r / "docs" / "sw.js").write_text(SW.format(n=n))
    (r / "docs" / "releases.json").write_text(
        doc(entry("2026.12.16", title, [f"Picks: {title}"]), OLD))
    (r / "SPRINT.md").write_text(f"### Backlog\n- {row}\n- OLD\n")
    _git(r, "commit", "-qam", name)


def test_end_to_end_merge_and_old_branch(repo):
    r = repo
    out = subprocess.run([sys.executable, "scripts/dev/merge_drivers.py", "install"], cwd=r,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    _branch_change(r, "a", "Alpha", "A-ROW", 171)
    _branch_change(r, "b", "Beta", "B-ROW", 172)
    _git(r, "checkout", "-q", "main")
    assert _git(r, "merge", "-q", "--no-edit", "a").returncode == 0
    _git(r, "checkout", "-q", "b")
    res = _git(r, "merge", "--no-edit", "main")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "finviz-v173" in (r / "docs" / "sw.js").read_text()
    rel = json.loads((r / "docs" / "releases.json").read_text())
    assert [e["title"] for e in rel["releases"]] == ["Beta", "Alpha", "Old"]
    assert rel["current"] == "2026.12.16.2"
    assert (r / "SPRINT.md").read_text() == "### Backlog\n- A-ROW\n- B-ROW\n- OLD\n"


def test_without_install_git_falls_back_to_a_normal_conflict(repo):
    r = repo
    _branch_change(r, "a", "Alpha", "A-ROW", 171)
    _branch_change(r, "b", "Beta", "B-ROW", 171)
    _git(r, "checkout", "-q", "main")
    _git(r, "merge", "-q", "--no-edit", "a")
    _git(r, "checkout", "-q", "b")
    res = _git(r, "merge", "--no-edit", "main")
    assert res.returncode != 0
    assert "<<<<<<<" in (r / "SPRINT.md").read_text()


def test_identical_bumps_merge_without_the_driver(repo):
    """Both sides v170 → v171 is the same edit, so git never calls a driver and the merge keeps
    v171, the number already live. check_pr_guards.check_cache_bump catches it."""
    r = repo
    subprocess.run([sys.executable, "scripts/dev/merge_drivers.py", "install"], cwd=r, check=True,
                   capture_output=True)
    _branch_change(r, "a", "Alpha", "A-ROW", 171)
    _branch_change(r, "b", "Beta", "B-ROW", 171)
    _git(r, "checkout", "-q", "main")
    _git(r, "merge", "-q", "--no-edit", "a")
    _git(r, "checkout", "-q", "b")
    assert _git(r, "merge", "--no-edit", "main").returncode == 0
    assert "finviz-v171" in (r / "docs" / "sw.js").read_text()


def test_bump_above_fixes_an_identical_bump():
    sw, rel, notes = md.bump_above(SW.format(n=171), doc(entry("2026.12.16.2", "B", ["x"]), OLD),
                                   SW.format(n=171), doc(entry("2026.12.16.2", "A", ["y"]), OLD))
    assert "finviz-v172" in sw
    d = json.loads(rel)
    assert d["current"] == d["releases"][0]["version"] == "2026.12.16.3"
    assert list(d)[0] == "current" and len(notes) == 2


def test_bump_above_leaves_numbers_already_above():
    head_sw, head_rel = SW.format(n=173), doc(entry("2026.12.17", "B", ["x"]), OLD)
    sw, rel, notes = md.bump_above(head_sw, head_rel, SW.format(n=172),
                                   doc(entry("2026.12.16.2", "A", ["y"]), OLD))
    assert (sw, rel, notes) == (head_sw, head_rel, [])
