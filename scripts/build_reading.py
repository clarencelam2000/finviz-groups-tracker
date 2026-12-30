#!/usr/bin/env python3
"""build_reading.py — the list behind Lab → Reading (LAB-READING, owner ask 2026-12-30: "docs and stuff or dossiers and write ups like this ... for some learning and reading for myself").

Reads    knowledge/dossiers/*.md (plain-word stories, front matter: title, added, topic, lead, optional lab = a data/research/lab.json section id) and every dated study, knowledge/*-20YY-MM*.md
Writes   data/research/reading.json (DERIVED, one item a line so two branches rarely clash). The app fetches the text itself from knowledge/ on the default branch when an item is opened.
Run      python3 scripts/build_reading.py            after adding or retitling a dossier or a study; tests/test_reading.py fails when one is missing from the list
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOW, OUT = ROOT / "knowledge", ROOT / "data/research/reading.json"
LAB = ROOT / "data/research/lab.json"
SCHEMA = 1
WORDS_A_MIN = 220          # reading speed behind "4 min"
LEAD_MAX = 210             # longest teaser in characters, cut at a word
TOPICS = ("method", "entries", "leaders", "market")          # the filter chips (READ_TOPICS in docs/index.html)
STUDY_RE = re.compile(r"-20\d\d-\d\d(-\d\d)?\.md$")
# Dated docs that aren't about trading: left out of the list.
SKIP = {"ai-model-audit-2026-12.md", "dev-process-audit-2026-07-10.md", "trade-lifecycle-design-review-2026-08-11.md"}
# A study's topic by the start of its file name; first match wins, anything else is "entries".
TOPIC_OF = [("method", ("noise-line", "buried", "r-to-account", "winners-losers", "rs-winners")),
            ("market", ("market-", "bottom-", "leaders-linked", "theme-", "rank-chart", "rotation", "atrp")),
            ("leaders", ("leader", "vars", "early-", "calm-", "position-", "stacked", "stockbee", "rank-volume", "spy-linked", "picks-", "timesfm"))]


def front(text: str) -> tuple[dict, str]:
    """PURE. (front matter as a dict, the text after it)."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    return dict((k.strip(), v.strip()) for k, v in (ln.split(":", 1) for ln in m[1].splitlines() if ":" in ln)), text[m.end():]


def plain(s: str) -> str:
    """PURE. Markdown out, one line. Underscores stay: they are in script names."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)
    return re.sub(r"\s+", " ", re.sub(r"\*{1,2}(?=\S)|(?<=\S)\*{1,2}|`", "", s)).strip()


def cut(s: str, n: int = LEAD_MAX) -> str:
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(",;:. ") + "…"


def title_of(text: str) -> tuple[str, str]:
    """PURE. A study's heading → (title without its code and date, the date in it or '')."""
    h = re.search(r"^# (.+)$", text, re.M)
    raw = plain(h[1]) if h else ""
    d = re.findall(r"20\d\d-\d\d-\d\d", raw)
    t = re.sub(r"\s*\([^)]*(20\d\d-\d\d|issue #)[^)]*\)", "", raw)          # "(GAP-FILTERS / GAP-CHECKS, 2026-12-30)"
    return re.sub(r"[\s,—-]*20\d\d-\d\d(-\d\d)?$", "", t).strip(), d[-1] if d else ""


NOT_ANSWER = re.compile(r"(question|script|owner|start here|superseded|decision|correction|status|check figures)\b", re.I)


def lead_of(text: str) -> str:
    """PURE. The study's answer in its own words, when it opens with one in bold ("**Short answer.** ..."); otherwise "" and the list shows the title alone."""
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip() and not re.match(r"\s*([#>|]|```|[-*] |\d+\. |---)", p)]
    if not paras or not paras[0].lstrip().startswith("**") or NOT_ANSWER.match(paras[0].lstrip("* \n")):
        return ""
    s = re.sub(r"^(Short answer|In one line|Lede[^.:]*)[.:]+\s*", "", plain(paras[0]))
    return cut(s[:1].upper() + s[1:])


def item(path: Path) -> dict:
    text = path.read_text()
    fm, body = front(text)
    mins = max(1, round(len(re.sub(r"```.*?```", "", body, flags=re.S).split()) / WORDS_A_MIN))
    rel = str(path.relative_to(KNOW))
    if fm:
        out = {"id": path.stem, "kind": "dossier", "title": fm["title"], "added": fm["added"], "topic": fm["topic"], "lead": fm["lead"], "mins": mins, "path": rel}
        return {**out, "lab": fm["lab"]} if fm.get("lab") else out
    t, d = title_of(text)
    topic = next((k for k, starts in TOPIC_OF if path.name.startswith(starts)), "entries")
    return {"id": path.stem, "kind": "study", "title": t or path.stem, "added": d or re.search(r"20\d\d-\d\d(-\d\d)?", path.name)[0], "topic": topic, "lead": lead_of(text), "mins": mins, "path": rel}


def sources() -> list[Path]:
    return sorted((KNOW / "dossiers").glob("*.md")) + sorted(p for p in KNOW.glob("*.md") if STUDY_RE.search(p.name) and p.name not in SKIP)


def build() -> dict:
    items = [item(p) for p in sources()]
    items.sort(key=lambda x: x["title"])
    items.sort(key=lambda x: x["added"], reverse=True)
    items.sort(key=lambda x: x["kind"])          # dossiers first, newest first within each
    return {"schema": SCHEMA, "items": items}


def dump(d: dict) -> str:
    rows = ",\n".join(json.dumps(x, ensure_ascii=False) for x in d["items"])
    return f'{{"schema": {d["schema"]}, "items": [\n{rows}\n]}}\n'


def main() -> int:
    d = build()
    bad = [x["id"] for x in d["items"] if x["topic"] not in TOPICS]
    if bad:
        print(f"::error::topic must be one of {', '.join(TOPICS)}: {bad}")
        return 1
    OUT.write_text(dump(d))
    print(f"wrote {OUT.relative_to(ROOT)}: {sum(x['kind'] == 'dossier' for x in d['items'])} dossiers, {sum(x['kind'] == 'study' for x in d['items'])} studies")
    return 0


if __name__ == "__main__":
    sys.exit(main())
