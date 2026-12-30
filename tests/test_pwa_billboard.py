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
  + ';({qqqObRead, qqqObFacts, qqqObPopupHtml, qqqPbNeeds, BILLBOARD_FAILED, QQQ_PB_TESTED, billboardLive, billboardPosts, billboardTagCounts, billboardHtml, billboardPicksHtml, BILLBOARD_TAGS, BILLBOARD_SIGNS, QQQ_OB_TESTED})');
const req = JSON.parse(process.argv[2]);
const out = {};
if (req.signs) out.signs = F.BILLBOARD_SIGNS.map(g => ({ id: g.id, title: g.title, tags: g.tags, lab: g.lab, study: g.study }));
if (req.tags) out.tags = F.BILLBOARD_TAGS.map(t => t.id);
if (req.pb) out.pb = F.QQQ_PB_TESTED;
if (req.failed) out.failed = F.BILLBOARD_FAILED;
if (req.tested) out.tested = F.QQQ_OB_TESTED;
// Every rendered piece of one sign for one ctx (on or off), for the contract checks.
if (req.render) out.render = req.render.map(([id, ctx]) => {
  const g = F.BILLBOARD_SIGNS.find(x => x.id === id); const r = g.read(ctx);
  if (r == null) return null;
  const opt = (f) => (typeof f === 'function' ? f(r) : '');
  return { on: g.on(r), asOf: g.asOf(r), run: opt(g.run), facts: g.facts(r), needs: g.needs(r), tested: g.tested(r), base: g.base, last: opt(g.lastOn), results: g.results(r), popup: opt(g.popup), banner: opt(g.banner),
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


def _pb(**kw):
    """2026-08-20, a day the pullback sign was on."""
    pb = {"on": True, "close": 710.93, "sma200": 652.37, "above_sma200": True, "pct_below_high": 4.7,
          "sessions_since_drop": 15, "on_sessions": 20, "last_on": {"start": "2026-07-24", "end": "2026-08-20"},
          "window": 20, "drop": 0.08, "last_date": "2026-08-20"}
    pb.update(kw)
    return {"date": pb["last_date"], "qqq_pullback": pb}


PB_OFF = dict(on=False, close=669.19, sma200=687.84, above_sma200=False, pct_below_high=11.91, sessions_since_drop=0,
              on_sessions=0, last_on={"start": "2026-11-11", "end": "2026-11-12"}, last_date="2026-12-22")


OFF = dict(on=False, rsi14=56.2, pct_below_high=10.75, sessions_since_drop=0, on_sessions=0, last_date="2026-12-21")

# One row per sign in BILLBOARD_SIGNS: a ctx where it is on and one where it is off.
# Adding a sign = adding its row here (test_every_sign_has_a_fixture fails until you do).
def _lk(share, on, run, last_on):
    return {"stack": {"date": "2026-12-21", "rules": {"share": .4, "list_n": 30}, "names": {}, "sign": {"share": share, "on": on, "on_sessions": run, "last_on": last_on}}}


def _gz(**kw):
    q = {"date": "2026-12-29", "below": 11.2, "worst": 19.9, "zone": True, "out": True, "on_sessions": 8, "last_on": None}
    q.update(kw)
    return {"schema": 1, "date": q["date"], "qqq": q, "names": {}}


def _tr(**kw):
    t = {"date": "2026-12-29", "state": "turn", "run": 4, "over50": 0.5, "rising": [1, 0, 1], "last_on": None}
    t.update(kw)
    return {**_gz(), "trend": t}


TURN_OFF = dict(state="", over50=-2.4, run=9, last_on={"start": "2026-11-20", "end": "2026-12-01"})


ZONE_OFF = dict(below=2.1, worst=2.4, zone=False, out=False, on_sessions=0, last_on={"start": "2026-11-20", "end": "2026-12-01"})


def _nn(now, on, run, hist=None):
    """A radar `narrow` block (scripts/narrow_live.py) with only the zone filled in."""
    hist = hist or [now] * 5
    return {"narrow": {"date": "2026-12-29", "fields": ["k"], "names": {}, "rules": {},
                       "zone": {"now": now, "lo": 0.32, "hi": 10.45, "on": on, "run": run, "n": 1850, "hist": hist,
                                "dates": [f"2026-12-{23 + i:02d}" for i in range(len(hist))]}}}


SIGNS = {
    "qqq_zone": {"on": {"gc": _gz()}, "off": {"gc": _gz(**ZONE_OFF)}},
    "nnh_zone": {"on": {"waves": _nn(3.2, True, 5)}, "off": {"waves": _nn(-1.4, False, 2, [2.1, 0.8, 0.2, -0.6, -1.4])}},
    "qqq_turn": {"on": {"gc": _tr()}, "off": {"gc": _tr(**TURN_OFF)}},
    "leaders_linked": {"on": {"waves": _lk([.3] * 8 + [.43, .5], True, 2, None)},
                       "off": {"waves": _lk([None, .43] + [.17] * 8, False, 0, {"start": "2026-06-17", "end": "2026-06-29"})}},
    "qqq_overbought": {"on": {"ms": _ms()}, "off": {"ms": _ms(**OFF)}},
    "qqq_pullback": {"on": {"ms": _pb()}, "off": {"ms": _pb(**PB_OFF)}},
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
        assert 1 <= len(on["tested"]) <= 3 and on["base"], f"{sid}: tested rows beside the list's"
        assert off["needs"], f"{sid}: says what would turn it on"
        for part in (on, off):
            for _, r_on, r_list, _note in part["tested"]:       # baseline beside every result, on or off
                assert isinstance(r_on, (int, float)) and isinstance(r_list, (int, float)), sid
            assert part["board"].count("whole list") >= 1, sid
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

def test_qqq_off_is_on_the_watch_list_with_its_result():
    [r] = _node(render=[["qqq_overbought", {"ms": _ms(**OFF)}]])["render"]
    h = r["board"]
    assert "Nothing posted" in h and "Signs we watch" in h and 'data-watch="qqq_overbought"' in h
    assert "Needs QQQ RSI(14) over 70 (now 56.2) and more than 120 sessions since a close 8% off its high (now 0)." in h
    assert "−0.57R" in h and "+0.09R" in h and "could be luck" in h
    assert "Last on in mid-2024." in h                # older than the file's 2 years: the study's answer


def test_qqq_on_posts_facts_results_and_tags():
    [r] = _node(render=[["qqq_overbought", {"ms": _ms()}]])["render"]
    h = r["board"]
    assert "QQQ overbought after a long calm run" in h and "on 6 sessions" in h
    for v in ("79.6", "0.0%", "172", "−0.57R", "+0.09R"):
        assert v in h
    assert "Wins 9% vs 17%" in h and "10R+ 1.2% vs 2.6%" in h       # payoff shape, not the average alone
    assert "could be luck" in h and "not tested enough (2 trades)" in h
    assert "Short-term overbought · 1" in h and "Late in a long run · 1" in h
    assert "Washout / reset" not in h                 # only tags with a post show
    assert "Signs we watch" not in h                  # nothing else is off in this ctx
    assert "Prior-day-high breaks tested <b>−0.57R</b> a trade vs +0.09R" in r["picks"]


def test_one_on_one_off_shows_both():
    ctx = {"ms": {**_ms(**OFF), **_pb()}}
    [h] = _node(calls=[["billboardHtml", [ctx]]])["calls"]
    assert "billboard-on" in h and "Nothing posted" not in h
    assert h.index('data-post="qqq_pullback"') < h.index("Signs we watch") < h.index('data-watch="qqq_overbought"')
    assert "Washout / reset · 1" in h and "Short-term overbought ·" not in h    # counts are posted signs only


# ── Sign: QQQ pullback above its 200-day ──────────────────────────────────────

def test_pullback_needs_covers_each_way_it_can_be_off():
    far = dict(PB_OFF, sessions_since_drop=33, pct_below_high=5.2)
    cases = [PB_OFF, far, dict(far, close=700.0, sma200=650.0, above_sma200=True), dict(far, sessions_since_drop=None)]
    near, both, above, never = _node(calls=[["qqqPbNeeds", [_pb(**c)["qqq_pullback"]]] for c in cases])["calls"]
    assert near == ("Needs a QQQ close above its 200-day (687.84) while its last close 8% off the high is 20 sessions back "
                    "or fewer (now 0). Last close 669.19, so 2.8% away.")
    assert "a close 8% off its high (now 5.2% off) and a close above its 200-day (687.84)" in both and "2.8% away" in both
    assert "still be above its 200-day (650.00)" in above and "away" not in above
    assert never == both


def test_pullback_off_and_on():
    off, on = _node(render=[["qqq_pullback", {"ms": _pb(**PB_OFF)}], ["qqq_pullback", {"ms": _pb()}]])["render"]
    assert "Last on Nov 11–Nov 12, 2026." in off["board"]
    for h in (off["board"], on["board"]):
        for v in ("+0.56R", "+0.09R", "+0.63R", "+0.22R", "3 of 12 nearby rules beat luck"):
            assert v in h
    assert "on 20 sessions" in on["board"] and "+9.0%" in on["board"]
    for part in (on["board"], off["popup"]):          # the caveats show on or off
        assert "without it, +0.24R vs −0.03R" in part and "+0.49R vs +0.14R" in part and "best of about a dozen" in part
    assert on["picks"] == ""                          # the study's table says Billboard only


def test_pullback_numbers_match_the_study_output():
    """QQQ_PB_TESTED is copied by hand from the study's output file: catch a typo or a rerun not carried over."""
    src = INDEX.read_text()
    block = src[src.index("const QQQ_PB_TESTED"):src.index("function qqqPbRead")]
    top = [[float(x) for x in row.split(",")] for row in re.findall(r"\[((?:10|20|30|50), [^\]]+)\]", block)]
    md = (ROOT / "knowledge" / "market_breadth" / "billboard_signs.md").read_text()
    def cells(setup, n):
        sec = md[md.index(f"## {setup}, r_sma50: every list"):]
        row = next(ln for ln in sec.splitlines() if ln.startswith(f"| pullback, QQQ above its 200-day | Top {n} |"))
        c = [x.strip().rstrip("*") for x in row.strip("|").split("|")]
        return float(c[3]), float(c[4])
    assert [int(t[0]) for t in top] == [10, 20, 30, 50]
    for n, a, al, b, bl in top:
        assert (a, al) == cells("pdh", int(n)) and (b, bl) == cells("uar_pdl", int(n)), n
    t = _node(pb=1)["pb"]
    by_year = next(ln for ln in md.splitlines() if ln.startswith("| all but 2020 |")).strip("|").split("|")
    for key, setup, col in (("uar", "uar_pdl", 5), ("pdh", "pdh", 6)):
        sec = md[md.index(f"## {setup}, r_sma50: every list"):]
        c = [x.strip().rstrip("*") for x in next(ln for ln in sec.splitlines() if ln.startswith(
            "| pullback, QQQ above its 200-day | Top 30 |")).strip("|").split("|")]
        e = t[key]
        assert (e["n"], e["r"], e["listR"]) == (int(c[2].replace(",", "")), float(c[3]), float(c[4])), key
        assert c[10:13] == [f"{e['win']}% ({e['listWin']}%)", f"{e['big']}% ({e['listBig']}%)", str(t["runs"])], key
        assert c[8] == t["years"].replace(" of ", "/")
        r, lst = re.match(r"([+-][\d.]+) \(\d+\); ([+-][\d.]+)", by_year[col].strip()).groups()
        assert e["no2020"] == [float(r), float(lst)], key


def test_failed_signs_are_listed_with_a_study_and_no_advice():
    out = _node(failed=1, calls=[["billboardHtml", [{"ms": _pb(**PB_OFF)}]]])
    assert f"didn't make the board ({len(out['failed'])})" in out["calls"][0]
    for f in out["failed"]:
        assert (ROOT / f["study"]).exists(), f["title"]
        assert " vs " in f["note"], f"{f['title']}: baseline beside the result"
        assert not any(w in f["note"].lower() for w in ADVICE + WORKING_NAMES), f["title"]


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


# ── Sign: the Nasdaq 4–15% below its high ─────────────────────────────────────

def test_nasdaq_zone_on_off_and_deeper():
    on, off, deep, first = _node(render=[["qqq_zone", {"gc": _gz()}], ["qqq_zone", {"gc": _gz(**ZONE_OFF)}], ["qqq_zone", {"gc": _gz(**{**ZONE_OFF, "below": 22.0})}],
                                         ["qqq_zone", {"gc": _gz(out=False, worst=11.2)}]])["render"]
    assert "on 8 sessions" in on["board"] and "Now climbing out" in on["board"] and "Now climbing out" not in first["board"] and "+0.52R" in on["board"] and "+0.12R" in on["board"]
    assert "close 4% or more below its 52-week closing high (now 2.1%)" in off["board"] and "Last on Nov 20–Dec 1, 2026." in off["board"]
    assert "close within 15% of its 52-week closing high (now 22.0% below)" in deep["board"]
    assert on["popup"].count("8–15%") == 1 and "Over 25%" in on["popup"] and "undefined" not in on["popup"] + on["board"] and "NaN" not in on["popup"]


# ── Sign: the Nasdaq back over a falling 50-day ───────────────────────────────

def test_nasdaq_turn_on_off_and_a_rising_average():
    on, off, up = _node(render=[["qqq_turn", {"gc": _tr()}], ["qqq_turn", {"gc": _tr(**TURN_OFF)}], ["qqq_turn", {"gc": _tr(state="up", over50=3.0, rising=[1, 1, 1])}]])["render"]
    assert "on 4 sessions" in on["board"] and "+1.02R" in on["board"] and "10% of the trades, 55% of all the R" in on["board"]
    assert "close over its 50-day (now 2.4% under); the average is falling already" in off["board"].replace("&#39;", "'")
    assert "50-day to be falling: it rises now, with QQQ 3.0% over it" in up["board"].replace("&#39;", "'")
    assert "Full downtrend" in on["popup"] and "−0.65R" in on["popup"] and "undefined" not in on["popup"] + off["board"] + up["popup"] and "NaN" not in on["popup"]
    out = _node(render=[["qqq_turn", {"gc": _tr(state=s, over50=o, rising=r)}] for s, o, r in (("", -2, [0, 0, 1]), ("", -2, [0, 1, 1]), ("", 2, [1, 1, 1]), ("up", 2, [1, 1, 1]), ("down", -2, [0, 0, 0]))])["render"]
    assert [x["popup"].split("qqq-now", 1)[1].split(">", 1)[1].split("<", 1)[0] for x in out] == ["Under a falling 50-day", "Under a rising 50-day", "Over a rising 50-day", "Full uptrend", "Full downtrend"]
