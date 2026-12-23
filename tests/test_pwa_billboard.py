"""
Today billboard, its signs and the Picks banner (TWIN-DISPLAY, 2026-12-22).

Runs the page's own billboard code (BILLBOARD_TAGS, BILLBOARD_SIGNS and the generic renderer)
under Node, extracted verbatim from docs/index.html, so no browser is needed. Skipped without
`node`.

Two parts:
- Contract tests run over EVERY sign in BILLBOARD_SIGNS: tags from BILLBOARD_TAGS, a Lab section
  that exists, a study doc that exists, no advice words or study working names in anything it
  renders, a fixture row in SIGNS below. Adding a sign (docs/CLAUDE.md § Billboard signs) means
  adding its row to SIGNS; the tests then cover it with no other change.
- Sign tests for the QQQ overbought read: older file shows nothing, off = one light line, on =
  facts + results + tags, banner only while on, the pop-up's RSI curve.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "docs" / "index.html"
LAB = ROOT / "data" / "research" / "lab.json"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")

_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const escapeHtml = v => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const guideInfoBtn = id => `[guide:${id}]`;
const F = eval(
    grab('const BILLBOARD_TAGS', "    // Opens a sign's pop-up in the shared slide-up sheet")
  + ';({qqqObRead, qqqObFacts, qqqObPopupHtml, billboardLive, billboardPosts, billboardTagCounts, billboardHtml, billboardPicksHtml, BILLBOARD_TAGS, BILLBOARD_SIGNS, QQQ_OB_TESTED})');
const req = JSON.parse(process.argv[2]);
const out = {};
if (req.signs) out.signs = F.BILLBOARD_SIGNS.map(g => ({ id: g.id, title: g.title, tags: g.tags, lab: g.lab, study: g.study }));
if (req.tags) out.tags = F.BILLBOARD_TAGS.map(t => t.id);
if (req.tested) out.tested = F.QQQ_OB_TESTED;
// Every rendered piece of one sign for one ctx (on or off), for the contract checks.
if (req.render) out.render = req.render.map(([id, ctx]) => {
  const g = F.BILLBOARD_SIGNS.find(x => x.id === id); const r = g.read(ctx);
  if (r == null) return null;
  const opt = (f) => (typeof f === 'function' ? f(r) : '');
  return { on: g.on(r), asOf: g.asOf(r), run: opt(g.run), facts: g.facts(r), off: g.offText(r), results: g.results(r), popup: opt(g.popup), banner: opt(g.banner),
           board: F.billboardHtml(ctx, [g]), picks: F.billboardPicksHtml(ctx, [g]) };
});
if (req.calls) out.calls = req.calls.map(([fn, args]) => F[fn](...args));
console.log(JSON.stringify(out));
"""


def _node(**req):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps(req)],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def _ms(**kw):
    ob = {"on": True, "rsi14": 79.6, "pct_below_high": 0.0, "sessions_since_drop": 172,
          "since_drop_capped": False, "on_sessions": 6, "rsi_level": 70, "calm_sessions": 120,
          "drop": 0.08, "last_date": "2024-07-10"}
    ob.update(kw)
    return {"date": ob["last_date"], "qqq_overbought": ob}


OFF = dict(on=False, rsi14=56.2, pct_below_high=10.75, sessions_since_drop=0, on_sessions=0, last_date="2026-12-21")

# One row per sign in BILLBOARD_SIGNS: a ctx where it is on and one where it is off.
# Adding a sign = adding its row here (test_every_sign_has_a_fixture fails until you do).
SIGNS = {
    "qqq_overbought": {"on": {"ms": _ms()}, "off": {"ms": _ms(**OFF)}},
}

ADVICE = ("skip", "avoid", "size down", "hold off", "don't buy", "reduce", "sell now", "buy now")
WORKING_NAMES = ("twin",)


# ── Contract: every sign ──────────────────────────────────────────────────────

def test_every_sign_has_a_fixture():
    ids = [g["id"] for g in _node(signs=1)["signs"]]
    assert len(ids) == len(set(ids)), "sign ids must be unique"
    assert set(ids) == set(SIGNS), "add a row to SIGNS for every sign in BILLBOARD_SIGNS (and drop removed ones)"


def test_every_sign_has_known_tags_lab_and_study():
    out = _node(signs=1, tags=1)
    lab_ids = {s["id"] for s in json.loads(LAB.read_text())["sections"]}
    for g in out["signs"]:
        assert g["tags"] and set(g["tags"]) <= set(out["tags"]), g["id"]
        assert g["lab"] in lab_ids, f"{g['id']}: Lab section {g['lab']} missing"
        assert (ROOT / g["study"]).exists(), f"{g['id']}: study {g['study']} missing"


def test_every_sign_renders_on_and_off_without_advice():
    req = [[sid, f[k]] for sid, f in SIGNS.items() for k in ("on", "off")]
    rendered = _node(render=req)["render"]
    for (sid, _), r in zip(req, rendered):
        assert r is not None, f"{sid}: read() gave null on its fixture"
    for i, sid in enumerate(SIGNS):
        on, off = rendered[2 * i], rendered[2 * i + 1]
        assert on["on"] is True and off["on"] is False, sid
        assert 2 <= len(on["facts"]) <= 3, f"{sid}: 2-3 fact tiles"
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", on["asOf"] or ""), f"{sid}: asOf gives YYYY-MM-DD"
        assert "billboard-on" in on["board"] and "billboard-empty" in off["board"], sid
        assert off["picks"] == "", f"{sid}: no Picks banner while off"
        assert on["results"], f"{sid}: a posted sign states its tested result"
        for part in (on, off):
            text = json.dumps(part).lower()
            for w in ADVICE + WORKING_NAMES:
                assert w not in text, f"{sid}: '{w}' in app copy"


def test_no_sign_data_shows_nothing():
    old = {"ms": {"date": "2026-12-21", "indices": {}}}
    out = _node(calls=[["billboardHtml", [old]], ["billboardPicksHtml", [old]], ["billboardHtml", [{"ms": None}]]])["calls"]
    assert out == ["", "", ""]


def test_tag_counts_follow_tag_order():
    signs = [{"sign": {"tags": ["late_run"]}}, {"sign": {"tags": ["st_overbought", "late_run"]}}]
    [c] = _node(calls=[["billboardTagCounts", [signs]]])["calls"]
    assert [(t["id"], t["n"]) for t in c] == [("st_overbought", 1), ("late_run", 2)]


# ── Sign: QQQ overbought after a long calm run ────────────────────────────────

def test_qqq_off_is_one_light_line():
    [r] = _node(render=[["qqq_overbought", {"ms": _ms(**OFF)}]])["render"]
    assert "nothing posted" in r["board"]
    assert "off · QQQ RSI(14) 56.2 · 10.8% below its 52-week closing high" in r["board"]
    assert "since an 8% drop" not in r["board"]       # 0 sessions: the % below already says it
    assert "−0.57R" not in r["board"]                 # results only while posted


def test_qqq_on_posts_facts_results_and_tags():
    [r] = _node(render=[["qqq_overbought", {"ms": _ms()}]])["render"]
    h = r["board"]
    assert "QQQ overbought after a long calm run" in h and "on 6 sessions" in h
    for v in ("79.6", "0.0%", "172"):
        assert v in h
    assert "−0.57R a trade</b> vs +0.09R" in h
    assert "Wins 9% vs 17%" in h and "10R+ 1.2% vs 2.6%" in h       # payoff shape, not the average alone
    assert "inside the noise line" in h and "not tested enough (2 trades)" in h
    assert "Short-term overbought · 1" in h and "Late in a long run · 1" in h
    assert "Washout" not in h                         # only tags with a post show
    assert "Prior-day-high breaks tested <b>−0.57R</b> a trade vs +0.09R" in r["picks"]


def test_qqq_capped_since_reads_over():
    [f] = _node(calls=[["qqqObFacts", [_ms(sessions_since_drop=299, since_drop_capped=True)["qqq_overbought"]]]])["calls"]
    assert f.endswith("over 299 sessions since an 8% drop")


def test_qqq_popup_curve_marks_where_rsi_sits():
    [p] = _node(calls=[["qqqObPopupHtml", [_ms()["qqq_overbought"]]]])["calls"]
    for lvl, e in ((55, "−0.27R"), (70, "−0.66R"), (80, "−0.74R")):
        assert f'data-level="{lvl}"' in p and e in p
    assert "Top 10 −0.80R · Top 20 −0.73R · Top 30 −0.66R · Top 50 −0.53R" in p
    row75 = p[p.index('data-level="75"'):p.index('data-level="80"')]   # RSI 79.6 sits over 75
    assert "font-semibold" in row75


def test_qqq_curve_is_monotonic():
    t = _node(tested=1)["tested"]
    edges = [e for _, e, _ in t["curve"]]
    assert edges == sorted(edges, reverse=True)       # worse as QQQ RSI rises
    assert t["pdh"]["r"] < t["pdh"]["listR"]


def test_tags_match_rule_15_list():
    """BILLBOARD_TAGS mirrors the tag list in the working agreement's rule 15 (the owner reads that one)."""
    rule = (ROOT / "knowledge" / "alpha-study-working-agreement.md").read_text()
    i = rule.index("4. The billboard")
    block = rule[i:rule.index("\n\n", i)].lower()
    res = subprocess.run(["node", "-e", _HARNESS.replace("const req = JSON.parse(process.argv[2]);",
                          "console.log(JSON.stringify(F.BILLBOARD_TAGS)); process.exit(0);"), str(INDEX), "{}"],
                         capture_output=True, text=True, check=True)
    for tag in json.loads(res.stdout):
        assert tag["label"].lower() in " ".join(block.split()), f"tag '{tag['label']}' missing from rule 15's list"
