"""LAB-READING: data/research/reading.json lists every dossier and dated study, its items open, and dossiers follow the plain-word rules."""
import json
import re

from scripts import build_reading as br

INDEX = json.loads(br.OUT.read_text())
ITEMS = {x["id"]: x for x in INDEX["items"]}


def test_every_write_up_is_in_the_list():
    """Owner, 2026-12-30: "other sessions and agents know about this from me". A new study or dossier that isn't listed can't be read in the app."""
    missing = [p.name for p in br.sources() if p.stem not in ITEMS]
    old = [p.name for p in br.sources() if p.stem in ITEMS and br.item(p)["title"] != ITEMS[p.stem]["title"]]
    gone = [x["path"] for x in INDEX["items"] if not (br.KNOW / x["path"]).exists()]
    assert not missing and not gone and not old, f"run python3 scripts/build_reading.py (missing {missing}, gone {gone}, retitled {old})"


def test_items_have_what_the_app_reads():
    lab = {s["id"] for s in json.loads(br.LAB.read_text())["sections"]}
    for x in INDEX["items"]:
        assert x["title"] and x["topic"] in br.TOPICS and x["mins"] >= 1 and re.fullmatch(r"[a-z0-9-]+", x["id"]), x
        assert x["kind"] in ("dossier", "study") and x.get("lab") in lab | {None}, x["id"]
    app = (br.ROOT / "docs/index.html").read_text()
    assert re.findall(r"\['(\w+)', '[^']+'\]", re.search(r"const READ_TOPICS = (.*);", app)[1]) == ["all", *br.TOPICS]


def test_lab_findings_point_at_a_listed_study():
    for s in json.loads(br.LAB.read_text())["sections"]:
        assert s.get("study") in ITEMS, f"lab.json section {s['id']}: set `study` to the id of its write-up in reading.json"


def test_dossiers_are_built_from_their_front_matter_and_charts_parse():
    paths = sorted((br.KNOW / "dossiers").glob("*.md"))
    assert paths
    for p in paths:
        fm, body = br.front(p.read_text())
        assert {"title", "added", "topic", "lead"} <= fm.keys(), p.name
        assert ITEMS[p.stem] == br.item(p), f"{p.name} changed: run python3 scripts/build_reading.py"
        for spec in re.findall(r"```chart\n(.*?)\n```", body, re.S):
            c = json.loads(spec)
            assert len(c["labels"]) == len(c["values"]) == len(c.get("series2", c["values"])), p.name
        for link in re.findall(r"\]\((?!http)([^)#]+)", body):
            assert (p.parent / link).exists(), f"{p.name}: {link}"


def test_titles_and_leads_from_a_study():
    t = "# Opening over the high (GAP-THROUGH, 2026-12-29)\n\n> note\n\n**Short answer.** it `made` **+0.25R** in some_file.\n\nmore"
    assert br.title_of(t) == ("Opening over the high", "2026-12-29")
    assert br.lead_of(t) == "It made +0.25R in some_file."
    assert br.lead_of("# x\n\nOwner asks: why?") == "" and br.lead_of("# x\n\n**Question (owner):** why?") == ""
    assert br.title_of("# Rank chart, 2026-12-15") == ("Rank chart", "2026-12-15")
    assert len(br.cut("word " * 100)) <= br.LEAD_MAX + 1


def test_the_gap_story_matches_the_study():
    """The dossier's headline table against the study's saved results."""
    r = json.loads((br.KNOW / "gap_filters/results.json").read_text())
    story = (br.KNOW / "dossiers/gap-trade-rounds.md").read_text()
    for n, name in enumerate(["None", "1", "2", "All 3"]):
        rs = [round(r[k]["steps"][str(n)]["R"], 2) for k in ("top30_pub", "top30_early", "top30_first")]
        row = next(ln for ln in story.splitlines() if ln.replace("*", "").startswith(f"| {name} |") and ln.count("R") == 3)
        assert [float(x.replace("−", "-")) for x in re.findall(r"([+−]\d\.\d\d)R", row)] == rs, row
