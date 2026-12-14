"""
AI-BRIEF (2026-12-14): the AI tab's Daily brief card, the per-card figure check, the brief's
links (labels → tabs, tickers → Lookup), the Lookup "In the AI notes" card, and the group-name
link boundary fix ("Financials" no longer renders as "Financial ›s").

Pure helpers (parseAiBrief, aiMentions, aiFigureCheckHtml) run under Node; the rest in Chromium
against the real data CSVs with a fixture AI file built from data/ai/2026-07-02.json.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from tests.pw_waits import wait_app_ready
from tests.static_server import start_static_server

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"

BRIEF = ("- **Tape:** Trending down; SPY -3.2% over 10 sessions.\n"
         "- **Participation:** 31% above the 21EMA, from 59% five sessions earlier.\n"
         "- **Leadership:** Aerospace & Defense and Entertainment lead Rotation.\n"
         "- **Picks:** Focus names cluster in Aerospace & Defense; top names AMX, VZ and CAH.\n"
         "- **Watch:** No earnings within 10 days among the top Focus names.")


def _ai_fixture():
    d = json.loads((ROOT / "data" / "ai" / "2026-07-02.json").read_text(encoding="utf-8"))
    d["sectors"]["note"] = ("**TL;DR:** Technology slipped while Financials held.\n\n"
                            "Energy leads. Technology fell 2 spots.")
    d["sectors"]["checks"] = {"note": {"figures": 2, "unmatched": ["0.467"]}}
    d["industries"]["brief"] = BRIEF
    d["industries"]["checks"] = {"brief": {"figures": 6, "unmatched": []}}
    return d


# ---------------------------------------------------------------------------
# Pure helpers under Node
# ---------------------------------------------------------------------------

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const window = {};
const escapeHtml = (x) => String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
const escapeRegex = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const fns = eval(
    grab('const AI_MENTION_SOURCES', '    function aiMentionsHtml')
  + grab('const AI_BRIEF_SECTIONS', '    window.__aiBriefOpen')
  + grab('function aiFigureCheckHtml', '    function aiBriefCardHtml')
  + ';({aiMentions, parseAiBrief, aiFigureCheckHtml})');
const inp = JSON.parse(process.argv[2]);
const out = {};
for (const [k, [fn, ...args]] of Object.entries(inp)) out[k] = fns[fn](...args);
console.log(JSON.stringify(out));
"""


def _node(calls):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(calls)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")


@needs_node
def test_parse_ai_brief_splits_labels_and_tolerates_no_dashes():
    out = _node({
        "dash": ["parseAiBrief", BRIEF],
        "nodash": ["parseAiBrief", "**Tape:** A.\n\n**Participation:** B.\n\n**Watch:** C."],
        "plain": ["parseAiBrief", "just text"],
    })
    assert [p["label"] for p in out["dash"]] == ["Tape", "Participation", "Leadership", "Picks", "Watch"]
    assert out["dash"][0]["text"] == "Trending down; SPY -3.2% over 10 sessions."
    assert [p["text"] for p in out["nodash"]] == ["A.", "B.", "C."]
    assert out["plain"] is None


@needs_node
def test_ai_mentions_whole_name_bullets_and_sentences():
    ai = {"industries": {"brief": BRIEF, "note": "Gold fell. Aerospace & Defense rose 2%. Other."},
          "sectors": {"note": "Financials up. Financial leads.",
                      "risk_radar": {"risks": "- Financial looks thin"}}}
    out = _node({"ind": ["aiMentions", ai, "Aerospace & Defense", "industries"],
                 "sec": ["aiMentions", ai, "Financial", "sectors"],
                 "none": ["aiMentions", None, "X", "sectors"]})
    assert [m["source"] for m in out["ind"]] == ["Brief", "Brief", "Daily note"]
    assert out["ind"][2]["text"] == "Aerospace & Defense rose 2%."
    assert [m["text"] for m in out["sec"]] == ["Financial leads.", "Financial looks thin"]
    assert out["none"] == []


@needs_node
def test_ai_mentions_sector_skips_industries_containing_its_name():
    # Review finding (PR #533): "Technology" matched inside "Information Technology
    # Services" and "Utilities" inside "Utilities - Regulated Electric".
    ai = {"industries": {"brief": "- **Leadership:** Information Technology Services and "
                                  "Utilities - Regulated Electric lead.\n- **Picks:** Semiconductors "
                                  "(Technology) has 4 names."},
          "sectors": {"note": "Utilities held up."}}
    names = ["Technology", "Information Technology Services", "Utilities",
             "Utilities - Regulated Electric", "Semiconductors"]
    out = _node({"tech": ["aiMentions", ai, "Technology", "sectors", names],
                 "util": ["aiMentions", ai, "Utilities", "sectors", names],
                 "ind": ["aiMentions", ai, "Information Technology Services", "industries", names]})
    assert [m["text"] for m in out["tech"]] == ["**Picks:** Semiconductors (Technology) has 4 names."]
    assert [m["text"] for m in out["util"]] == ["Utilities held up."]
    assert len(out["ind"]) == 1


@needs_node
def test_figure_check_chip_states():
    out = _node({"ok": ["aiFigureCheckHtml", {"figures": 5, "unmatched": []}],
                 "bad": ["aiFigureCheckHtml", {"figures": 5, "unmatched": ["0.467"]}],
                 "zero": ["aiFigureCheckHtml", {"figures": 0, "unmatched": []}],
                 "old": ["aiFigureCheckHtml", None]})
    assert "All 5 figures found" in out["ok"] and "emerald" in out["ok"]
    assert "4 of 5 figures" in out["bad"] and "0.467" in out["bad"] and "amber" in out["bad"]
    assert out["zero"] == "" and out["old"] == ""


# ---------------------------------------------------------------------------
# Browser
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def server():
    proc = start_static_server(ROOT / "docs")
    yield proc
    proc.terminate()
    proc.wait()


def _file_route(path):
    return lambda route: route.fulfill(path=str(path), content_type="text/plain")


def _open(page, port, ai=None):
    papaparse_js = (ROOT / "tests" / "fixtures" / "papaparse.min.js").read_text(encoding="utf-8")
    page.route("**/cdn.tailwindcss.com/**",
               lambda r: r.fulfill(body="/* tailwind stub */", content_type="application/javascript"))
    page.route("**/cdnjs.cloudflare.com/**",
               lambda r: r.fulfill(body=papaparse_js, content_type="application/javascript"))
    for g in ("sectors", "industries"):
        for f in ("snapshots", "deltas"):
            page.route(f"**/{g}/{f}.csv", _file_route(ROOT / "data" / g / f"{f}.csv"))
    page.route("**/fetch_log.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/finviz_sector_industry_map.json", lambda r: r.fulfill(
        path=str(ROOT / "data" / "finviz_sector_industry_map.json"), content_type="application/json"))
    page.route("**/picks/picks_latest.csv", lambda r: r.fulfill(
        path=str(ROOT / "tests" / "fixtures" / "picks_latest.csv"), content_type="text/plain"))
    page.route("**/picks/sessions/morning_latest.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/picks/sessions/pre_close_latest.csv", lambda r: r.fulfill(body="", content_type="text/plain"))
    page.route("**/themes/breadth_recent.json", lambda r: r.fulfill(
        path=str(ROOT / "data" / "themes" / "breadth_recent.json"), content_type="application/json"))
    page.route("**/ai/index.json", lambda r: r.fulfill(
        body='{"entries":[{"date":"2026-07-02","status":"complete"}]}', content_type="application/json"))
    body = json.dumps(ai if ai is not None else _ai_fixture())
    page.route("**/ai/2026-07-02.json", lambda r: r.fulfill(body=body, content_type="application/json"))
    page.route("**/ai/provenance/2026-07-02.json", lambda r: r.abort())
    page.route("**/ai/spend.json", lambda r: r.fulfill(status=404, body="nf"))
    page.route("**/releases.json", lambda r: r.fulfill(body='{"current":"","releases":[]}',
                                                        content_type="application/json"))
    page.add_init_script("try { localStorage.setItem('fvt_intro_seen_v3','true'); } catch(e){}")
    page.goto(f"http://localhost:{port}/", wait_until="domcontentloaded")
    wait_app_ready(page)
    page.click("[data-tab='ai']")
    page.wait_for_selector("#ai-content", state="visible")


@pytest.mark.functional
def test_brief_card_links_chip_and_note_check(server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open(page, server.port)
        page.wait_for_selector("#ai-brief")
        labels = page.eval_on_selector_all("#ai-brief .ai-brief-label", "els => els.map(e => e.textContent)")
        assert [l.replace(" ›", "") for l in labels] == ["Tape", "Participation", "Leadership", "Picks", "Watch"]
        assert "All 6 figures found in the data" in page.inner_text("#ai-brief")
        # Sectors note: amber chip lists the unmatched figure; "Financials" is not split
        text = page.inner_text("#ai-content")
        assert "1 of 2 figures found in the data" in text and "0.467" in text
        assert "Financial ›s" not in text
        # Tickers only on Picks/Watch lines
        tickers = page.eval_on_selector_all(".ai-brief-ticker", "els => els.map(e => e.textContent)")
        assert tickers == ["AMX", "VZ", "CAH"]
        # Participation label opens Strength → Participation
        page.click("#ai-brief .ai-brief-label:has-text('Participation')")
        page.wait_for_function("() => document.querySelector('.tab-btn.tab-active').dataset.tab === 'strength'")
        assert page.eval_on_selector(".strength-view-btn.bg-slate-600", "e => e.dataset.view") == "participation"
        # A ticker opens Lookup with that symbol
        page.click("[data-tab='ai']")
        page.click(".ai-brief-ticker:has-text('VZ')")
        page.wait_for_function("() => document.querySelector('.tab-btn.tab-active').dataset.tab === 'lookup'")
        assert page.input_value("#ticker-input") == "VZ"
        browser.close()


@pytest.mark.functional
def test_no_brief_in_old_files_renders_nothing(server):
    ai = json.loads((ROOT / "data" / "ai" / "2026-07-02.json").read_text(encoding="utf-8"))
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open(page, server.port, ai=ai)
        page.wait_for_selector("#ai-content :text('Daily Note')")
        assert page.query_selector("#ai-brief") is None
        assert page.query_selector(".ai-figure-check") is None
        browser.close()


@pytest.mark.functional
def test_lookup_group_shows_ai_mentions(server):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        _open(page, server.port)
        page.click("[data-tab='lookup']")
        page.fill("#ticker-input", "Technology")
        page.press("#ticker-input", "Enter")
        page.wait_for_selector("#lookup-ai-mentions")
        text = page.inner_text("#lookup-ai-mentions")
        assert "fell 2 spots." in text  # group names render as chips ("Technology\xa0›")
        assert "3 mentions" in text  # 2 in the patched note + 1 in the real vs-S&P line
        page.fill("#ticker-input", "Aerospace & Defense")
        page.press("#ticker-input", "Enter")
        page.wait_for_function("() => (document.querySelector('#lookup-ai-mentions')||{}).innerText?.includes('Brief')")
        browser.close()
