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
import importlib.util
import json
import subprocess
import re
from pathlib import Path

import pytest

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
RELEASES_PER_DATE_MAX = 4    # entries per date; one per topic, so past this two topics are
                             # probably one (WHATS-NEW-2 dropped "fill 6 bullets first")
RELEASE_WHY_MAX = 160        # chars; the one-line pitch above the bullets
RELEASE_WHY_FROM = "2026-12-22"  # `feature` entries from this date need a `why`
RELEASE_SHOTS_MAX = 3        # pictures per entry
SHOT_MAX_KB = 90             # per picture; same as MAX_KB in scripts/dev/whatsnew_shot.js
SHOTS_TOTAL_MAX_KB = 3000    # docs/whatsnew/ in all; drop the oldest pictures at roll-up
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


def test_no_bullet_is_in_two_entries():
    from collections import Counter
    twice = [n for n, k in Counter(n for r in _releases() for n in r["notes"]).items() if k > 1]
    assert not twice, f"two sessions may have moved the same bullet, keep one: {twice}"


def test_few_entries_per_day():
    from collections import Counter
    per_day = Counter(r["date"] for r in _releases())
    bad = {d: n for d, n in per_day.items() if n > RELEASES_PER_DATE_MAX}
    assert not bad, f"over {RELEASES_PER_DATE_MAX} entries on a date, merge two on the same topic: {bad}"


def test_feature_entries_have_a_pitch():
    for r in _releases():
        if r["tag"] == "feature" and r["date"] >= RELEASE_WHY_FROM:
            assert r.get("why"), f"{r['version']}: say in one line what the owner can now do (`why`)"
        assert len(r.get("why", "")) <= RELEASE_WHY_MAX, f"{r['version']}: why over {RELEASE_WHY_MAX} chars"


def _webp_size(path):
    """(width, height) from a .webp header (VP8, VP8L or VP8X), without an image library."""
    b = path.read_bytes()
    assert b[:4] == b"RIFF" and b[8:12] == b"WEBP", f"{path.name} is not a webp"
    if b[12:16] == b"VP8 ":
        return tuple(int.from_bytes(b[i:i + 2], "little") & 0x3FFF for i in (26, 28))
    if b[12:16] == b"VP8L":
        bits = int.from_bytes(b[21:25], "little")
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    return tuple(int.from_bytes(b[i:i + 3], "little") + 1 for i in (24, 27))


def test_pictures_exist_are_small_and_all_used():
    used = set()
    for r in _releases():
        shots = r.get("shots", [])
        assert len(shots) <= RELEASE_SHOTS_MAX, f"{r['version']}: over {RELEASE_SHOTS_MAX} pictures"
        for x in shots:
            assert x.get("cap"), f"{r['version']}: a picture needs a caption"
            for src in filter(None, (x["src"], x.get("before"))):
                assert re.fullmatch(r"whatsnew/[\w.-]+\.webp", src), src
                f = ROOT / "docs" / src
                assert f.stat().st_size <= SHOT_MAX_KB * 1024, f"{src} is over {SHOT_MAX_KB} KB"
                assert _webp_size(f) == (x["w"], x["h"]), f"{src}: w/h don't match the file"
                used.add(f.name)
    files = {f.name: f.stat().st_size for f in (ROOT / "docs" / "whatsnew").iterdir()}
    assert set(files) == used, f"pictures no entry uses: {sorted(set(files) - used)}"
    assert sum(files.values()) <= SHOTS_TOTAL_MAX_KB * 1024, "docs/whatsnew/ is too big: drop the oldest"


def test_release_note_tab_prefixes_are_real_tabs():
    """A note may start with a tab label ('Picks: ...'); the app turns it into a tab link.
    A near-miss like 'vs Market:' would silently render as plain text."""
    html = _index_html()
    m = re.search(r"const RELEASE_NOTE_TABS = \{([^}]*)\}", html)
    assert m, "RELEASE_NOTE_TABS not found in index.html"
    labels = dict(re.findall(r"'([^']+)':\s*'([^']+)'", m.group(1)))
    assert set(labels.values()) <= VALID_GUIDE_TABS | {"positions", "lab"}
    m = re.search(r"const RELEASE_NOTE_AREAS = \{([^}]*)\}", html)
    areas = {a or b for a, b in re.findall(r"(?:'([^']+)'|\"([^\"]+)\"):", m.group(1))}
    assert "Charts" in areas
    known = set(labels) | areas
    demos = re.search(r"const WN_DEMOS = \{(.*?)\n    \};", html, re.S).group(1)
    for r in _releases():
        if r.get("tab"):
            assert r["tab"] in labels.values(), f"{r['version']}: unknown tab {r['tab']}"
        if r.get("demo"):
            assert f"'{r['demo']}': {{" in demos, f"{r['version']}: no demo {r['demo']!r} in WN_DEMOS"
        for n in r["notes"]:
            lead = re.match(r"^([A-Za-z' ,]{2,60}?)( → [^:]+)?: ", n)
            if not lead:
                continue
            names = [lead[1]] if lead[2] else re.split(r", (?:and )?| and ", lead[1])
            bad = [x for x in names if x not in known]
            assert not bad or not any(x in known for x in names) and len(lead[1]) > 12, (
                f"{r['version']}: unknown tag {bad} in {n[:50]!r}")



def _guide_entries():
    """(id, oneLiner, detail list) for each GUIDE metric, as the app builds them: lines with backtest figures read the cards' constants."""
    html = _index_html()
    a = html.index("    const _gR = ")
    src = html[a:html.index("\n    };\n", a) + 8]
    for name in sorted(set(re.findall(r"\$\{(?:_g\w\()?([A-Z][A-Z_]+)\b", src))):
        src += "\n" + re.search(rf"const {name} = \{{.*?\}};", html, re.S).group(0)
    js = src + "\nconsole.log(JSON.stringify(GUIDE.metrics.map(m => [m.id, m.oneLiner, [].concat(m.detail)])))"
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True)
    return [tuple(x) for x in json.loads(r.stdout)]


def test_guide_entries_stay_short():
    entries = _guide_entries()
    assert len(entries) == len(_guide_metric_ids()), (
        "every GUIDE entry needs an id, a oneLiner and a detail list")
    for mid, one, det in entries:
        assert not re.search(r"undefined|NaN|null", " ".join(det)), f"{mid}: a figure is missing"
        assert len(one) <= GUIDE_ONELINER_MAX, f"{mid}: oneLiner over {GUIDE_ONELINER_MAX} chars"
        assert 1 <= len(det) <= GUIDE_DETAIL_ITEMS_MAX, f"{mid}: 1–{GUIDE_DETAIL_ITEMS_MAX} detail bullets"
        assert sum(map(len, det)) <= GUIDE_DETAIL_CHARS_MAX, f"{mid}: detail over {GUIDE_DETAIL_CHARS_MAX} chars"


# ── WHATS-NEW-2: bullet tags and the tidy tool (the browser tests are in test_whats_new.py) ──
@pytest.mark.parametrize("note,labels,text", [
    ("Picks: a", ["Picks"], "a"), ("Today and Picks: a", ["Today", "Picks"], "a"),
    ("Picks, Morning, Lookup: a: b", ["Picks", "Morning", "Lookup"], "a: b"),
    ("Morning → Watchlist: a", ["Morning → Watchlist"], "a"),
    ("Lab → Stockbee v2 and the harness: a", ["Lab"], "Stockbee v2 and the harness: a"),
    ("Picks, Nowhere: a", [], "Picks, Nowhere: a"), ("no lead", [], "no lead"),
    ("constructor: a", [], "constructor: a")])
def test_note_tags(note, labels, text):
    html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    code = "".join(re.search(rf"    {p}.*?\n    \}};?\n", html, re.S).group(0) for p in ("const NAV_VIEWS = ", "function releaseNoteParts"))
    code += "".join(re.search(rf"    const {c} = .*?;[^\n]*\n", html, re.S).group(0) for c in ("RELEASE_NOTE_TABS", "RELEASE_NOTE_AREAS", "WN_SUB_MAX"))
    r = subprocess.run(["node", "-e", f"{code}\nconsole.log(JSON.stringify(releaseNoteParts({json.dumps(note)})))"],
                       capture_output=True, text=True, check=True)
    got = json.loads(r.stdout)
    assert [t["label"] for t in got["tags"]] == labels and got["text"] == text


def test_tidy_tool_reports_moves_and_rewordings():
    spec = importlib.util.spec_from_file_location("whatsnew", ROOT / "scripts/dev/whatsnew.py")
    wn = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wn)
    base = {"releases": [{"title": "A", "date": "2026-12-20", "notes": ["Picks: one", "Charts: slide to read a day"]},
                         {"title": "B", "date": "2026-12-01", "notes": ["Lab: z"]}]}
    head = {"releases": [{"title": "C", "date": "2026-12-21", "notes": ["Charts: slide to read any day", "Picks: one"]},
                         {"title": "B", "date": "2026-12-01", "notes": ["Lab: z"]}]}
    moved, gone = wn.compare(base, head)
    assert moved == 1 and [(a, b) for a, b, _ in gone] == [("Charts: slide to read a day", "Charts: slide to read any day")]
    assert [r["title"] for r in wn.recent(head)] == ["C"]
