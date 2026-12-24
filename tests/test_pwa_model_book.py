"""MODEL-BOOK-LAB (2026-12-24): the Lab's model-book list (data/research/model_book.json, built by
scripts/leader_greens/export_model_book.py from knowledge/leader_greens/model_book.csv). Node for the PWA's pure
helpers (filters, sorts, rows, chart window), Python for the export."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
BOOK = json.loads((ROOT / "data" / "research" / "model_book.json").read_text())
sys.path.insert(0, str(ROOT / "scripts" / "leader_greens"))
import export_model_book as emb  # noqa: E402

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const a = s.indexOf('    // ── MODEL-BOOK-LAB (owner');
const b = s.indexOf('    function renderLab() {');
const grabFn = f => { const i = s.indexOf('\n    function ' + f + '('); if (i < 0) throw new Error(f); return s.slice(i, s.indexOf('\n    }\n', i) + 7); };
const shift = s.slice(s.indexOf('    const labShift = '), s.indexOf('\n', s.indexOf('    const labShift = ')));
const [fn, args] = JSON.parse(process.argv[2]);
const BASE = 'https://x';
const window = {};
const api = eval(grabFn('escapeHtml') + shift + s.slice(a, b) + ';({modelBookRows, modelBookChoices, modelBookHtml, modelBookRowHtml, modelBookWindow, modelBookLevels, modelBookRun})');
const book = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const v = api[fn](...args.map(x => (x === '$BOOK' ? book : x)));
console.log(JSON.stringify(v));
"""


def _js(fn, *args):
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    r = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps([fn, list(args)]), str(ROOT / "data" / "research" / "model_book.json")],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


UI = {"year": "", "ind": "", "core": True, "sort": "gain", "q": "", "shown": 30}


def test_file_matches_the_csv():
    df = pd.read_csv(ROOT / "knowledge" / "leader_greens" / "model_book.csv")
    assert BOOK["n"] == len(df) == 3176 and BOOK["core"] == int(df.core.sum()) == 797
    assert emb.build(df, BOOK["updated"]) == BOOK          # the committed file is the export of the committed csv


def test_core_filter_sort_and_counts():
    rows = _js("modelBookRows", "$BOOK", UI)
    assert len(rows) == 797 and all(r["core"] == 1 for r in rows)
    assert rows[0]["t"] == "MNST" and all(rows[i]["g"] >= rows[i + 1]["g"] for i in range(len(rows) - 1))
    assert len(_js("modelBookRows", "$BOOK", {**UI, "core": False})) == 3176


def test_year_industry_ticker_and_other_sorts():
    y = _js("modelBookRows", "$BOOK", {**UI, "year": "2023"})
    assert y and all(r["s"][:4] <= "2023" <= r["pk"][:4] for r in y)
    semis = _js("modelBookRows", "$BOOK", {**UI, "ind": "Semiconductors"})
    assert semis and {r["ind"] for r in semis} == {"Semiconductors"}
    nv = _js("modelBookRows", "$BOOK", {**UI, "q": "nvd"})
    assert nv and {r["t"] for r in nv} == {"NVDA"}
    fast = _js("modelBookRows", "$BOOK", {**UI, "sort": "fast"})
    assert all(fast[i]["d"] <= fast[i + 1]["d"] for i in range(len(fast) - 1))
    recent = _js("modelBookRows", "$BOOK", {**UI, "sort": "recent"})
    assert recent[0]["pk"] == max(r["pk"] for r in recent)
    rs = _js("modelBookRows", "$BOOK", {**UI, "sort": "rs"})
    assert rs[0]["rs"] == 99


def test_html_has_filters_rows_more_and_no_advice():
    h = _js("modelBookHtml", "$BOOK", UI)
    assert "3,176 runs, 797 core" in h and "Showing <b class=\"lab-book-count text-slate-200\">797</b>" in h
    assert h.count('class="lab-book-row ') == 30 and "More (767)" in h
    assert "lab-book-year" in h and "lab-book-ind" in h and "Core only" in h
    assert not re.search(r"\b(buy|sell|skip|avoid|size)\b", re.sub(r"<[^>]+>", " ", h), re.I)
    assert "didn’t load" in _js("modelBookHtml", False, UI) and "Loading" in _js("modelBookHtml", None, UI)
    assert "No run passes" in _js("modelBookHtml", "$BOOK", {**UI, "q": "ZZZZZ"})


def test_chart_window_and_levels():
    run = {"s": "2023-01-05", "pk": "2023-06-01", "sp": 10, "pp": 30}
    w = _js("modelBookWindow", run, "2026-12-24")
    assert w == {"from": "2022-09-07", "to": "2023-08-30", "cut": False}
    long = _js("modelBookWindow", {**run, "s": "2016-01-04"}, "2026-12-24")
    assert long["cut"] and long["to"] == "2023-08-30" and long["from"] == "2021-07-01"
    late = _js("modelBookWindow", {**run, "pk": "2026-12-01"}, "2026-12-24")
    assert late["to"] == "2026-12-24"
    assert [x["label"] for x in _js("modelBookLevels", run)] == ["Start 2023-01-05", "Peak 2023-06-01"]


def test_lab_section_wires_the_list():
    html = INDEX.read_text(encoding="utf-8")
    assert "sec.book === true" in html and 'class="lab-book mt-2"' in html and "__labBook(this.open,this)" in html
    lab = json.loads((ROOT / "data" / "research" / "lab.json").read_text())
    sec = next(s for s in lab["sections"] if s.get("id") == "model-book")
    assert sec["book"] is True and sec["kpis"][0]["value"] == f"{BOOK['n']:,}"
