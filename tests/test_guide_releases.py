"""
Static integrity tests for the Guide + What's New feature (no browser needed).

Covers plan §7.4 (anti-drift) and §7.5 (release/cache coupling):
- Every metric id referenced by a "why this matters" link exists in the GUIDE
  constant, and every GUIDE metric has non-empty copy.
- docs/releases.json parses and `current` equals the newest entry's version.
- Every GUIDE metric one-liner is present verbatim somewhere in
  knowledge/moaty-metrics.md (the canonical source of the wording).

The Playwright UI assertions (hub opens, dot clears, deep-link scroll) live in
tests/test_functional_playwright.py and run only when Playwright is installed.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
RELEASES = ROOT / "docs" / "releases.json"
METRICS_MD = ROOT / "knowledge" / "moaty-metrics.md"

VALID_TAGS = {"feature", "fix", "data", "improvement"}

# Mirrors the data-tab values in the PWA tab bar (#tab-bar in index.html).
VALID_GUIDE_TABS = {"today", "themes", "movers", "momentum", "strength", "vsmarket", "ai", "lookup", "picks", "morning"}


def _index_html():
    return INDEX.read_text(encoding="utf-8")


def _guide_metric_ids():
    """Parse the `id` fields of the GUIDE.metrics array from index.html."""
    html = _index_html()
    start = html.index("const GUIDE = {")
    metrics_block = html[start:html.index("howto:", start)]
    return re.findall(r"\{\s*id:\s*'([^']+)'", metrics_block)


def _guide_one_liners():
    html = _index_html()
    start = html.index("const GUIDE = {")
    block = html[start:html.index("howto:", start)]
    # oneLiner may use ' or " quoting (some contain apostrophes)
    return re.findall(r"oneLiner:\s*(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\")", block)


def _guide_metric_tabs():
    """Parse each GUIDE metric's id + tabs[] (both on the entry's first line)."""
    html = _index_html()
    start = html.index("const GUIDE = {")
    block = html[start:html.index("howto:", start)]
    pairs = re.findall(r"\{\s*id:\s*'([^']+)',[^\n]*?tabs:\s*\[([^\]]*)\]", block)
    return {mid: re.findall(r"'([^']+)'", tabs) for mid, tabs in pairs}


def test_every_guide_metric_has_valid_tabs():
    """Each metric must carry a non-empty tabs[] of known tab ids, so it can
    never vanish under all chip filters (Guide tab-filter drift guard)."""
    ids = set(_guide_metric_ids())
    tabs_by_id = _guide_metric_tabs()
    missing = ids - set(tabs_by_id)
    assert not missing, f"GUIDE metrics missing a tabs[] array: {missing}"
    for mid, tabs in tabs_by_id.items():
        assert tabs, f"GUIDE metric {mid} has an empty tabs[]"
        bad = set(tabs) - VALID_GUIDE_TABS
        assert not bad, f"GUIDE metric {mid} has unknown tab(s): {bad}"


def test_why_links_target_existing_guide_ids():
    html = _index_html()
    linked = set(re.findall(r"__openHub\('guide','([^']+)'\)", html))
    # LOOKUP-LABELS: guideInfoBtn('<id>') ⓘ buttons on the Lookup card open the same entries.
    linked |= set(re.findall(r"guideInfoBtn\('([^']+)'\)", html))
    assert linked, "expected at least one contextual 'why this matters' link"
    guide_ids = set(_guide_metric_ids())
    missing = linked - guide_ids
    assert not missing, f"why-link metric ids absent from GUIDE: {missing}"


def test_every_guide_metric_has_copy():
    html = _index_html()
    start = html.index("const GUIDE = {")
    block = html[start:html.index("howto:", start)]
    entries = re.findall(
        r"\{\s*id:\s*'([^']+)',\s*label:\s*'([^']+)',[\s\S]*?oneLiner:",
        block,
    )
    ids = _guide_metric_ids()
    assert len(entries) == len(ids), "every GUIDE metric needs id + label + oneLiner"
    for mid, label in entries:
        assert label.strip(), f"GUIDE metric {mid} has empty label"
    for grp, (mid, _) in zip(_guide_one_liners(), entries):
        text = next((g for g in grp if g), "")
        assert text.strip(), f"GUIDE metric {mid} has empty oneLiner"


def test_releases_json_valid_and_current_matches_newest():
    data = json.loads(RELEASES.read_text(encoding="utf-8"))
    assert "current" in data and "releases" in data
    assert isinstance(data["releases"], list) and data["releases"]
    assert data["current"] == data["releases"][0]["version"], (
        "releases.current must equal releases[0].version (newest-first)"
    )
    seen_versions = set()
    for r in data["releases"]:
        for field in ("version", "date", "title", "tag", "notes"):
            assert field in r, f"release {r.get('version')} missing {field}"
        assert re.fullmatch(r"\d{4}\.\d{2}\.\d{2}(\.\d+)?", r["version"]), (
            f"version {r['version']} must be YYYY.MM.DD or YYYY.MM.DD.N"
        )
        assert r["tag"] in VALID_TAGS, f"unknown tag {r['tag']}"
        assert r["notes"], "release notes must be non-empty"
        assert r["version"] not in seen_versions, "duplicate version"
        seen_versions.add(r["version"])


def test_guide_one_liners_match_metrics_md():
    """The GUIDE copy must be lifted verbatim from moaty-metrics.md."""
    md = METRICS_MD.read_text(encoding="utf-8")
    # normalize whitespace (the md wraps one-liners across lines)
    md_norm = re.sub(r"\s+", " ", md)
    for grp in _guide_one_liners():
        text = next(g for g in grp if g)
        text = text.replace("\\'", "'").replace('\\"', '"')
        assert text in md_norm, f"GUIDE one-liner not found verbatim in moaty-metrics.md: {text!r}"


# ── HUB-READ (2026-12-14): keep What's New and the Guide short ─────────────────
# The owner stopped reading both: 135 release entries (8 on one day), Guide details up to
# 1,400 characters. These caps keep new copy at "read it in a glance". Rules and examples:
# docs/CLAUDE.md § Writing What's New and Guide copy. Raise a cap only with a reason there.
RELEASE_TITLE_MAX = 60       # chars; one line on a phone
RELEASE_NOTES_MAX = 6        # bullets per entry
RELEASE_NOTE_MAX = 140       # chars per bullet; about two lines on a phone
RELEASES_PER_DATE_MAX = 2    # entries per date before every older one that day must be full
                             # (RELEASE_NOTES_MAX bullets); a full entry never blocks a PR
GUIDE_ONELINER_MAX = 170     # chars; shown on the closed row, clamped to 2 lines
GUIDE_DETAIL_ITEMS_MAX = 3   # bullets in an opened Guide entry
GUIDE_DETAIL_CHARS_MAX = 420 # chars across those bullets


def _releases():
    return json.loads(RELEASES.read_text(encoding="utf-8"))["releases"]


def test_release_entries_stay_short():
    for r in _releases():
        v = r["version"]
        assert len(r["title"]) <= RELEASE_TITLE_MAX, f"{v}: title over {RELEASE_TITLE_MAX} chars"
        assert len(r["notes"]) <= RELEASE_NOTES_MAX, f"{v}: more than {RELEASE_NOTES_MAX} notes"
        for n in r["notes"]:
            assert isinstance(n, str), f"{v}: notes must be strings (old app shells escape them)"
            assert len(n) <= RELEASE_NOTE_MAX, f"{v}: note over {RELEASE_NOTE_MAX} chars: {n[:60]}…"


def test_same_day_changes_share_an_entry():
    # Past RELEASES_PER_DATE_MAX entries on one date, a new entry is allowed only once the
    # one before it is full: every entry on that date except the newest has RELEASE_NOTES_MAX.
    from collections import defaultdict
    by_date = defaultdict(list)
    for r in _releases():  # newest first
        by_date[r["date"]].append(r)
    bad = {d: [r["version"] for r in rs[1:] if len(r["notes"]) < RELEASE_NOTES_MAX]
           for d, rs in by_date.items() if len(rs) > RELEASES_PER_DATE_MAX}
    bad = {d: v for d, v in bad.items() if v}
    assert not bad, f"fold into the newest same-day entry until it has {RELEASE_NOTES_MAX} bullets: {bad}"


# Lead words that are deliberately not tabs (render as plain text). Add here when needed.
NON_TAB_NOTE_LEADS = {"Fixes", "Charts", "Guide", "iPhone fixes"}


def test_release_note_tab_prefixes_are_real_tabs():
    """A note may start with a tab label ('Picks: ...'); the app turns it into a tab link.
    A near-miss like 'vs Market:' would silently render as plain text."""
    html = _index_html()
    m = re.search(r"const RELEASE_NOTE_TABS = \{([^}]*)\}", html)
    assert m, "RELEASE_NOTE_TABS not found in index.html"
    labels = dict(re.findall(r"'([^']+)':\s*'([^']+)'", m.group(1)))
    assert set(labels.values()) <= VALID_GUIDE_TABS | {"positions", "lab"}
    for r in _releases():
        if r.get("tab"):
            assert r["tab"] in labels.values(), f"{r['version']}: unknown tab {r['tab']}"
        for n in r["notes"]:
            lead = re.match(r"^([A-Za-z ]{2,12}): ", n)
            if lead and lead.group(1) not in labels and lead.group(1) not in NON_TAB_NOTE_LEADS:
                raise AssertionError(f"{r['version']}: note starts with unknown tab label {lead.group(1)!r}")


def _guide_entries():
    """(id, oneLiner, detail list) for each GUIDE metric; detail is a JSON-style array."""
    html = _index_html()
    start = html.index("const GUIDE = {")
    block = html[start:html.index("howto:", start)]
    out = []
    for mid, one, det in re.findall(
            r"\{ id: '([^']+)',[^\n]*\n\s*oneLiner: (\"(?:[^\"\\]|\\.)*\"),\n\s*detail: (\[.*?\]) \},", block):
        out.append((mid, json.loads(one), json.loads(det)))
    return out


def test_guide_entries_stay_short():
    entries = _guide_entries()
    assert len(entries) == len(_guide_metric_ids()), (
        "every GUIDE entry must use the generated layout: oneLiner \"...\" and detail [\"...\"] on their own lines")
    for mid, one, det in entries:
        assert len(one) <= GUIDE_ONELINER_MAX, f"{mid}: oneLiner over {GUIDE_ONELINER_MAX} chars"
        assert 1 <= len(det) <= GUIDE_DETAIL_ITEMS_MAX, f"{mid}: 1–{GUIDE_DETAIL_ITEMS_MAX} detail bullets"
        assert sum(map(len, det)) <= GUIDE_DETAIL_CHARS_MAX, f"{mid}: detail over {GUIDE_DETAIL_CHARS_MAX} chars"
