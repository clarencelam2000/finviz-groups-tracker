"""NARROW-NET-ZONE (2026-12-30): the nightly narrow-the-net block (scripts/narrow_live.py), the app's tested numbers against the study's
saved ones, its parity with the dated study, and the Picks rules / filter code run under Node."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import narrow_live as nl  # noqa: E402
import theme_radar as tr  # noqa: E402

INDEX = ROOT / "docs" / "index.html"
NUMBERS = ROOT / "knowledge" / "narrow_net" / "app_numbers.json"
PARITY = ROOT / "knowledge" / "narrow_net" / "live_parity.csv"


def _market(n=320, k=60, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2024-01-02", periods=n)
    drift = np.linspace(0.002, -0.001, k)            # the first names lead
    C = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(drift, 0.015, (n, k)), 0)), index=idx, columns=[f"S{i:02d}" for i in range(k)])
    H, L = C * 1.01, C * 0.99
    V = pd.DataFrame(2e6, index=idx, columns=C.columns)
    ind_of = {t: f"G{i % 6}" for i, t in enumerate(C.columns)}
    mc = {t: 5000.0 for t in C.columns}
    q = pd.Series(300 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n))), index=idx)
    return C, H, L, V, mc, ind_of, q


def _block(**kw):
    C, H, L, V, mc, ind_of, q = _market()
    a = dict(C=C, H=H, L=L, V=V, mc=mc, ind_of=ind_of, q=q)
    a.update(kw)
    return nl.block(a["C"], a["H"], a["L"], a["V"], tr.rs_score(a["C"]), a["mc"], a["ind_of"], a["q"], a["C"].index[-1]), a


def test_block_shape_and_rules_are_the_constants():
    b, a = _block()
    assert b["fields"] == nl.FIELDS and len(b["names"]) == nl.NN_LIST_N
    assert b["rules"] == {"ret63_max": 27.0, "ind_top_max": 5, "ind_trig_max": 2, "rsi_len": 21, "rsi_max": 65.0, "group_min": 63.0,
                          "off_high": -10.0, "qlow_sessions": 63, "list_n": 30}
    z = b["zone"]
    assert (z["lo"], z["hi"]) == nl.NN_ZONE == (0.32, 10.45) and len(z["hist"]) == len(z["dates"]) == nl.NN_HIST
    assert z["on"] == (z["lo"] <= z["now"] <= z["hi"]) and 1 <= z["run"] <= nl.NN_HIST
    ranks = sorted(r[0] for r in b["names"].values())
    assert ranks == list(range(1, 31))
    score = tr.rs_score(a["C"]).iloc[-1]
    best = max(b["names"], key=lambda t: score[t])
    assert b["names"][best][0] == 1                                     # rank by unrounded RS score
    for t, r in b["names"].items():
        it = dict(zip(b["fields"], r))
        assert it["ind"] == a["ind_of"][t]
        assert it["top"] == sum(1 for x in b["names"] if a["ind_of"][x] == it["ind"])
        assert it["rank"] == 1 + sum(score[x] > score[t] for x in a["C"].columns if a["ind_of"][x] == it["ind"])
        assert it["members"] == 10 and it["br50"] is not None
    assert b["qlow"] == a["q"].iloc[-nl.NN_QLOW_SESSIONS:].idxmin().strftime("%Y-%m-%d")


def test_universe_gates_cap_volume_and_price():
    C, H, L, V, mc, ind_of, q = _market()
    mc = dict(mc, S00=500.0)                          # under $1B
    V = V.copy()
    V["S01"] = 1e4                                    # thin
    C = C.copy()
    C["S02"] = C["S02"] / 20                          # under $5
    uni, _ = nl.universe(C, V, mc, C.index[-1])
    last = uni.iloc[-1]
    assert not last["S00"] and not last["S01"] and not last["S02"] and last["S03"]
    nocap = {k: v for k, v in mc.items() if k != "S03"}
    assert nl.universe(C, V, nocap, C.index[-1])[0].iloc[-1]["S03"]     # no cap: dollar volume decides, as the study did


def test_triggers_count_breaks_and_undercuts():
    idx = pd.bdate_range("2025-01-01", periods=3)
    C = pd.DataFrame({"A": [10, 10, 11], "B": [10, 10, 10.0], "C": [10, 10, 9.0]}, index=idx, dtype=float)
    H = pd.DataFrame({"A": [10.5, 10.5, 11.2], "B": [10.5, 10.5, 10.4], "C": [10.5, 10.5, 10.0]}, index=idx)
    L = pd.DataFrame({"A": [9.5, 9.5, 10.6], "B": [9.5, 9.5, 9.4], "C": [9.5, 9.5, 8.9]}, index=idx)
    e = C.copy() * np.nan
    t = nl.triggers(C, H, L, e, e, e, ["A", "B", "C"], 2)
    assert t == {"A": 1, "B": 1, "C": 0}             # A breaks the prior high; B undercuts the prior low and closes back over; C neither


def test_zone_counts_new_highs_minus_lows():
    idx = pd.bdate_range("2023-01-02", periods=270)
    up, dn, flat = np.linspace(10, 30, 270), np.linspace(30, 10, 270), np.full(270, 20.0)
    C = pd.DataFrame({"U": up, "D": dn, "F1": flat, "F2": flat}, index=idx)
    uni = pd.DataFrame(True, index=idx, columns=C.columns)
    z = nl.zone_series(C, uni)
    assert z.iloc[-1] == pytest.approx(0.0)           # one at a high, one at a low, of four
    z2 = nl.zone_series(C[["U", "F1", "F2"]].assign(F3=flat), uni.reindex(columns=["U", "F1", "F2", "F3"], fill_value=True))
    assert z2.iloc[-1] == pytest.approx(25.0)


def test_block_without_qqq_or_list():
    b, _ = _block(q=None)
    assert "qlow" not in b and all(r[nl.FIELDS.index("offq")] is None for r in b["names"].values())
    C, H, L, V, mc, ind_of, q = _market()
    b2 = nl.block(C, H, L, V, tr.rs_score(C), {t: 100.0 for t in C.columns}, ind_of, q, C.index[-1])
    assert b2["names"] == {} and b2["zone"]["now"] is not None         # no $1B names: no list, the zone still reads (dollar volume)
    assert nl.block(C.iloc[:200], H, L, V, tr.rs_score(C), mc, ind_of, q, C.index[199]) is None


def test_names_past_the_basket_get_their_industry():
    """industry_members.json keeps the 40 largest an industry; the block also counts names the screener pages tagged (load_industries)."""
    C, H, L, V, mc, ind_of, q = _market()
    bars = {t: pd.DataFrame({"open": C[t], "high": H[t], "low": L[t], "close": C[t], "volume": V[t]}) for t in C.columns}
    in_basket = [t for t in C.columns if ind_of[t] == "G0"][:5]
    extra = {t: "G0" for t in C.columns if ind_of[t] == "G0" and t not in in_basket}
    base = {"industry": {"G0": in_basket}, "theme": {"T": [t for t in C.columns if t not in in_basket]}}
    caps = {t: [5000, C.index[-1].strftime("%Y-%m-%d")] for t in C.columns}
    a = tr.build_payload(base, bars, sessions=20, generated_at="x", caps=caps)
    b = tr.build_payload(base, bars, sessions=20, generated_at="x", caps=caps, industries=extra)
    i = nl.FIELDS.index("members")
    g0 = lambda p: [r[i] for r in p["narrow"]["names"].values() if r[1] == "G0"]  # noqa: E731
    assert set(g0(a)) <= {5} and g0(b) and set(g0(b)) == {10}


def test_radar_carries_the_block_to_waves():
    assert tr.SCHEMA >= 15
    w = tr.waves_payload({"schema": 15, "generated_at": "x", "dates": [], "baskets": {}, "narrow": {"zone": {"now": 1}}})
    assert w["narrow"] == {"zone": {"now": 1}}


def test_rules_match_the_study():
    """The study's own cuts (scripts/narrow_net/r3_eval.py four_cuts, r4_eval ZONE, app_numbers) use the same lines as the nightly block."""
    src = (ROOT / "scripts" / "narrow_net" / "r3_eval.py").read_text()
    four = re.search(r"def four_cuts.*?return (.*?)\n", src, re.S).group(1)
    for frag in ("x.ret63 <= 27", "x.ind_top30 <= 5", "nind <= 2", "x.rsi21 > 65"):
        assert frag in four
    assert "ZONE = (0.32, 10.45)" in (ROOT / "scripts" / "narrow_net" / "r4_eval.py").read_text()
    n = json.loads(NUMBERS.read_text())
    assert tuple(n["zone"]) == nl.NN_ZONE
    app = (ROOT / "scripts" / "narrow_net" / "app_numbers.py").read_text()
    for frag in ("x.ind_rs_rank <= 1", "x.ind_br50 >= 63", "x.off_hi_at_qlow <= -10"):
        assert frag in app
    assert (nl.NN_RET63_MAX, nl.NN_IND_TOP_MAX, nl.NN_IND_TRIG_MAX, nl.NN_RSI_MAX, nl.NN_GROUP_MIN, nl.NN_OFF_HIGH) == (27, 5, 2, 65, 63, -10)


def test_app_numbers_are_the_studys():
    html = INDEX.read_text(encoding="utf-8")
    m = re.search(r"const NARROW_TESTED = (\{.*?\});\n", html)
    assert m, "NARROW_TESTED not found"
    n = json.loads(NUMBERS.read_text())
    assert json.loads(m.group(1)) == {"brk": n["brk"], "und": n["und"]}, "rerun scripts/narrow_net/app_numbers.py and paste NARROW_TESTED"


def test_live_block_matched_the_study_on_past_evenings():
    P = pd.read_csv(PARITY)
    lst = P[P.kind == "list"]
    assert (lst.live == lst.same).all() and (lst.live > 0).sum() >= 7
    f = P[~P.kind.isin(["list", "zone"])]
    assert (f.same == f.live).all(), f[f.same != f.live]
    z = P[(P.kind == "zone") & P["diff"].notna()]
    assert len(z) >= 6 and (z["diff"].abs() < 0.05).all()


# ── Picks code under Node ─────────────────────────────────────────────────────
_HARNESS = r"""
const fs = require('fs');
const s = fs.readFileSync(process.argv[1], 'utf8');
const grab = (start, end) => { const i = s.indexOf(start); if (i < 0) throw new Error(start); const j = s.indexOf(end, i); if (j < 0) throw new Error(end); return s.slice(i, j); };
const escapeHtml = v => String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const guideInfoBtn = id => `[guide:${id}]`;
const _obR = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(2) + 'R';
const _obMon = d => { const [, m, dd] = String(d || '').split('-'); return m ? ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+m - 1] + ' ' + (+dd) : ''; };
const _plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
const req = JSON.parse(process.argv[2]);
var state = { radarWaves: req.waves, radarData: null };
const window = {};
const F = eval(grab('    // ── NARROW-NET-ZONE (owner', '    // Tested market signs') + grab('    // ── NARROW-NET-ZONE on Picks rows', '    // ── VARS days (VARS-DAYS')
  + ';({narrowData, narrowItem, narrowRules, narrowStepOf, narrowAtLeast, narrowChipText, narrowChipHtml, narrowCardBody, narrowFilterPass, narrowPicksLineHtml, nnhRead, NARROW_STEPS})');
const nd = F.narrowData(), out = {};
out.items = Object.keys(nd.names).map(t => { const it = F.narrowItem(nd, t), r = F.narrowRules(it, nd);
  return { t, pass: r.map(x => x.pass), brk: F.narrowStepOf(r, 'brk'), und: F.narrowStepOf(r, 'und'), chip: F.narrowChipText(it, nd), card: F.narrowCardBody(nd, t),
           f: ['four', 'fg', 'full', 'add'].map(st => [F.narrowFilterPass(t, { narrow: 'brk', narrowStep: st }, nd), F.narrowFilterPass(t, { narrow: 'und', narrowStep: st }, nd)]) }; });
out.none = F.narrowChipHtml('ZZZ');
out.offlist = F.narrowFilterPass('ZZZ', { narrow: 'brk', narrowStep: 'four' }, nd);
out.line = F.narrowPicksLineHtml(F.nnhRead(req.waves));
console.log(JSON.stringify(out));
"""


def _nd(zone_on=True):
    F = nl.FIELDS
    rows = {
        # all pass, both kinds through the last rule
        "AAA": [1, "Semis", 12.0, 2, 1, 60.0, 1, 9, 70.0, -14.0, 2000],
        # RSI over the line: breakouts stop at the four cuts, undercuts go on
        "BBB": [2, "Software", 20.0, 1, 0, 71.0, 1, 12, 66.0, -12.0],
        # not #1: both stop at the four cuts
        "CCC": [3, "Banks", 5.0, 1, 0, 50.0, 2, 20, 80.0, -20.0],
        # 3-month move over 27%: nothing passes
        "DDD": [4, "Semis", 40.0, 2, 1, 60.0, 2, 9, 70.0, -3.0],
        # missing reads pass where the study let NaN pass (ret63, RSI, group)
        "EEE": [5, "Tiny", None, 1, 0, None, 1, 2, None, None],
    }
    z = {"now": 3.2 if zone_on else 12.4, "lo": 0.32, "hi": 10.45, "on": zone_on, "run": 4, "n": 1850, "hist": [3.0] * 5,
         "dates": ["2026-12-23", "2026-12-24", "2026-12-26", "2026-12-28", "2026-12-29"]}
    return {"narrow": {"date": "2026-12-29", "fields": F, "names": rows, "zone": z, "qlow": "2026-11-20",
                       "rules": {"ret63_max": 27.0, "ind_top_max": 5, "ind_trig_max": 2, "rsi_len": 21, "rsi_max": 65.0, "group_min": 63.0,
                                 "off_high": -10.0, "qlow_sessions": 63, "list_n": 30}}}


def _run(waves):
    res = subprocess.run(["node", "-e", _HARNESS, str(INDEX), json.dumps({"waves": waves})], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_picks_rules_steps_chip_and_filter():
    out = _run(_nd())
    it = {x["t"]: x for x in out["items"]}
    assert (it["AAA"]["brk"], it["AAA"]["und"]) == ("add", "add") and it["AAA"]["chip"] == "✂ full rule + off-high"
    assert (it["BBB"]["brk"], it["BBB"]["und"]) == (None, "add") and it["BBB"]["chip"] == "✂ breaks none · undercuts full rule + off-high"
    assert (it["CCC"]["brk"], it["CCC"]["und"]) == ("four", "four") and it["CCC"]["chip"] == "✂ four cuts" and it["DDD"]["chip"] == "✂ no step"
    assert (it["DDD"]["brk"], it["DDD"]["und"]) == (None, None)
    assert it["EEE"]["pass"] == [True, True, True, True, True, True, True, None] and it["EEE"]["und"] == "full"
    assert it["AAA"]["f"] == [[True, True]] * 4
    assert it["BBB"]["f"] == [[False, True]] * 4
    assert it["CCC"]["f"] == [[True, True], [False, False], [False, False], [False, False]]
    assert out["none"] == "" and out["offlist"] is False
    card = it["AAA"]["card"]
    assert card.count('class="narrow-mark') == 8 and "+1.02R" in card and "+1.52R" in card and "$1B+ test" in card and "Every line is ours" in card
    assert "Net new highs, 10-day: <b" in out["line"] and "inside the tested 0.32% to 10.45%" in out["line"]
    for x in out["items"]:
        for word in ("skip", "avoid", "size down", "hold off"):
            assert word not in (x["card"] + x["chip"]).lower()


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_zone_off_stops_the_full_rule():
    out = _run(_nd(zone_on=False))
    it = {x["t"]: x for x in out["items"]}
    assert (it["AAA"]["brk"], it["AAA"]["und"]) == ("fg", "fg") and it["AAA"]["chip"] == "✂ #1 and group"
    assert "outside the tested" in out["line"]
