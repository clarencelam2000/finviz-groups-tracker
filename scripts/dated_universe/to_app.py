"""to_app.py — put the dated figures into docs/index.html (DATED-UNIVERSE-RERUN; ours). Constants only (the checklist's three come from checklist.py app); the sentences around them are written by hand.
Reads knowledge/dated_universe/top_rs.json (the `dated` arm of app_numbers.py, run_lab.py's rested legs and linked entries); tests/test_dated_universe.py holds
the app equal to it. Rerun: python3 scripts/dated_universe/to_app.py"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "knowledge" / "dated_universe" / "top_rs.json"
KEYS = {   # app constant -> the fields it shows
    "QQQ_OB_TESTED": lambda d: {"list": "Top 30 RS", "exit": "50 SMA exit", "span": "2018–26",
                                "pdh": {k: d["pdh"][k] for k in ("r", "listR", "n", "win", "listWin", "avgWin", "listAvgWin", "big", "listBig", "edgeH1", "edgeH2", "runs")} | {"years": f"{len(d['pdh']['behind'])} of {d['pdh']['years']}"},
                                "uar": {k: d["uar"][k] for k in ("r", "listR", "n", "win", "listWin", "big", "listBig")}, "curve": d["curve"], "topN": d["topN"]},
    "QQQ_PB_TESTED": lambda d: {**{k: {f: d[k][f] for f in ("r", "listR", "n", "win", "listWin", "big", "listBig", "no2020")} for k in ("pdh", "uar")},
                                "years": [f"{d[k]['better']} of {d[k]['years']}" for k in ("pdh", "uar")], "neighbours": d["pdh"]["neighbours"], "pdhClear": d["pdh"]["neighboursClear"], "uarClear": d["uar"]["neighboursClear"], "runs": d["pdh"]["runs"],
                                "under200": [d["pdh"]["under200"], d["uar"]["under200"]], "noPullback": [d["pdh"]["noPullback"], d["uar"]["noPullback"]],
                                "behind": [d["pdh"]["behind"], d["uar"]["behind"]], "lost": sorted(set(d["pdh"]["lost"]) & set(d["uar"]["lost"])), "topN": d["topN"]},
    "LINKED_TESTED": lambda d: {**{k: {f: d[k][f] for f in ("r", "listR", "off", "n", "trim", "halves")} for k in ("pdh", "uar")}, "wide": {k: d[k]["wide"] for k in ("pdh", "uar")}, "behind": [d["pdh"]["behind"], d["uar"]["behind"]], "runs": d["runs"], **{k: d[k] for k in ("entries", "wideEntries", "trailed")}},
    "RECLAIM_HISTORY": lambda d: d, "IND_FIRST_HISTORY": lambda d: d, "OWN_MOVES_HISTORY": lambda d: d,
    "STACK_GRID": lambda d: d, "STACK_ALL": lambda d: d, "STACK_DIP": lambda d: d, "STACK_BEST": lambda d: {k: {f: v[f] for f in ("old", "now", "sym", "without", "listWithout")} for k, v in d.items()}, "STACK_SHAPE": lambda d: d,
    "RESTED_HISTORY": lambda d: d, "RESTED_BO": lambda d: d,
}


KEY = re.compile(r"[A-Za-z_]\w*")


def js(v):
    """A value as the app writes it."""
    if isinstance(v, dict):
        return "{ " + ", ".join((k if KEY.fullmatch(k) else json.dumps(k)) + ": " + js(x) for k, x in v.items()) + " }"
    if isinstance(v, list):
        return "[" + ", ".join(map(js, v)) + "]"
    return "'" + v.replace("'", "\\'") + "'" if isinstance(v, str) else json.dumps(v)


def health_history(n, old):
    """PURE. LEADER_HEALTH_HISTORY from the study's card_numbers.json; `hourly` is the review's check on hourly bars and stays."""
    def row(g, md=True):
        e, t = g["e5"], g["e5_tight"]
        return {"n": g["n"], "md": e["median"], "nh": g["nh120"], "fin": g["final250"], "x2": g["leg2x"], "rs90": g["rs90_at63"], "days": g["days_to_nh_med"], "tn": e["n"], "r": e["r"], "win": e["win"],
                "aw": e["avg_win"], "al": e["avg_loss"], "t3": e["no_top3"], "h1": e["h1"], "h2": e["h2"], "yp": e["years_pos"], "yn": e["years"], "big": e["share_10r"], "tr": t["r"], "tnn": t["n"]}
    t = n["three_plus"]["e5_tight"]
    return {"first": n["first"][:4], "last": n["last"][:4], "events": n["events"], "all": row(n["all"]), "by": [row(n["by_greens"][str(g)]) for g in range(5)],
            "tight3": {"r": t["r"], "n": t["n"], "h1": t["h1"], "h2": t["h2"], "yp": t["years_pos"], "yn": t["years"], "big": t["share_10r"]}, "hourly": old["hourly"]}


def cards():
    """The leader cards' constants, each equal to its study's JSON (the studies' own generators, rerun on companies as they were)."""
    from gather import constants
    sys.path[:0] = [str(ROOT / "scripts" / "leader_greens")]
    import lh_score_constant
    import stop_width_numbers
    K = ROOT / "knowledge"
    get = lambda f: json.loads((K / f).read_text())  # noqa: E731
    proofs = get("entry_proofs/card_numbers.json")
    html = (ROOT / "docs" / "index.html").read_text()
    return {"LEADER_HEALTH_HISTORY": health_history(get("leader_greens/card_numbers.json"), constants(html, ["LEADER_HEALTH_HISTORY"])["LEADER_HEALTH_HISTORY"]), "LEADER_HEALTH_SCORE": lh_score_constant.compact(),
            "LEADER_HEALTH_STOP_WIDTH": stop_width_numbers.compact(), "LEADER_HEALTH_AT_CLOSE": {k: {s: v[2:] for s, v in g.items()} for k, g in get("dated_universe/at_the_close.json").items()}, "LEADER_EDGES": get("leader_greens/edges/card_numbers.json"), "LEADER_COMEBACK": proofs["cb"], "FALLEN_RSL": proofs["fl"],
            "POSITION_HEALTH": get("leader_greens/position_health.json")}


def early_years(E):
    """PURE. EARLY_YEARS: [with, compared with, trades] of the app's Top 30 edges on the 2008-17 arm."""
    s = lambda c, k: [E[c][k]["r"], E[c][k]["listR"], E[c][k]["n"]]  # noqa: E731
    box = lambda e: [E["STACK_GRID"][e]["lead10"]["with"][0], E["STACK_ALL"][e], E["STACK_GRID"][e]["lead10"]["with"][1]]  # noqa: E731
    i, o, rc, q = E["IND_FIRST_HISTORY"], E["OWN_MOVES_HISTORY"], E["RECLAIM_HISTORY"], E["RESTED_HISTORY"]
    return {"pbB": s("QQQ_PB_TESTED", "pdh"), "pbU": s("QQQ_PB_TESTED", "uar"), "obB": s("QQQ_OB_TESTED", "pdh"), "obU": s("QQQ_OB_TESTED", "uar"), "lkB": s("LINKED_TESTED", "pdh"), "lkU": s("LINKED_TESTED", "uar"),
            "boxB": box("breaks"), "boxU": box("undercuts"), "ind1": [i["r"], i["rest"], i["n"]], "ownB": [o["brk"], o["brkRest"], o["nBrk"]], "ownU": [o["und"], o["undRest"], o["nUnd"]],
            "rc": [rc["r"], rc["base"], rc["n"]], "rl": [q["quiet"]["r"], q["list"]["r"], q["quiet"]["n"]]}


def shown():
    J = json.loads(SRC.read_text())
    D = J["dated"]
    return {**{k: f(D[k]) for k, f in KEYS.items() if k in D}, "EARLY_YEARS": early_years(J["early"])}


def main():
    p = ROOT / "docs" / "index.html"
    t = p.read_text()
    for k, v in shown().items():
        a = t.index(f"    const {k} = ")
        b = re.compile(r";(?=[ \t]*(//[^\n]*)?\n)").search(t, a).start()
        body = js(v)
        if isinstance(v, dict) and len(body) > 170:
            body = "{\n" + "".join(f"      {x}: {js(y)},\n" for x, y in v.items()) + "    }"
        t = t[:a] + f"    const {k} = {body}" + t[b:]
    for k, v in cards().items():
        a = t.index(f"    const {k} = ")
        t = t[:a] + f"    const {k} = " + json.dumps(v, separators=(",", ":"), ensure_ascii=False) + t[re.compile(r";(?=[ \t]*(//[^\n]*)?\n)").search(t, a).start():]
    p.write_text(t)
    print("wrote", len(KEYS) + 8, "constants")


if __name__ == "__main__":
    main()
