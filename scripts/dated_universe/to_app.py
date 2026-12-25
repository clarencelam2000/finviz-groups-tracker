"""to_app.py — put the dated figures into docs/index.html (DATED-UNIVERSE-RERUN; ours). Constants only; the sentences around them are written by hand.
Reads knowledge/dated_universe/top_rs.json (the `dated` arm of app_numbers.py, run_lab.py's rested legs and linked entries); tests/test_dated_universe.py holds
the app equal to it. Rerun: python3 scripts/dated_universe/to_app.py"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "knowledge" / "dated_universe" / "top_rs.json"
KEYS = {   # app constant -> the fields it shows
    "QQQ_OB_TESTED": lambda d: {"list": "Top 30 RS", "exit": "50 SMA exit", "span": "2018–26",
                                "pdh": {k: d["pdh"][k] for k in ("r", "listR", "n", "win", "listWin", "avgWin", "listAvgWin", "big", "listBig", "edgeH1", "edgeH2", "runs")} | {"years": f"{len(d['pdh']['behind'])} of {d['pdh']['years']}"},
                                "uar": {k: d["uar"][k] for k in ("r", "listR", "n", "win", "listWin", "big", "listBig")}, "curve": d["curve"], "topN": d["topN"]},
    "QQQ_PB_TESTED": lambda d: {**{k: {f: d[k][f] for f in ("r", "listR", "n", "win", "listWin", "big", "listBig", "no2020")} for k in ("pdh", "uar")},
                                "years": f"{d['pdh']['better']} of {d['pdh']['years']}", "neighbours": d["pdh"]["neighbours"], "pdhClear": d["pdh"]["neighboursClear"], "uarClear": d["uar"]["neighboursClear"], "runs": d["pdh"]["runs"],
                                "under200": [d["pdh"]["under200"], d["uar"]["under200"]], "noPullback": [d["pdh"]["noPullback"], d["uar"]["noPullback"]],
                                "behind": [d["pdh"]["behind"], d["uar"]["behind"]], "lost": sorted(set(d["pdh"]["lost"]) & set(d["uar"]["lost"])), "topN": d["topN"]},
    "LINKED_TESTED": lambda d: {**{k: {f: d[k][f] for f in ("r", "listR", "off", "n", "trim", "halves")} for k in ("pdh", "uar")}, "wide": {k: d[k]["wide"] for k in ("pdh", "uar")}, "behind": [d["pdh"]["behind"], d["uar"]["behind"]], "runs": d["runs"], **{k: d[k] for k in ("entries", "wideEntries", "trailed")}},
    "TOP_RS_CHECKS_HISTORY": lambda d: d, "RECLAIM_HISTORY": lambda d: d, "IND_FIRST_HISTORY": lambda d: d, "OWN_MOVES_HISTORY": lambda d: d,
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


def shown():
    D = json.loads(SRC.read_text())["dated"]
    return {k: f(D[k]) for k, f in KEYS.items() if k in D}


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
    p.write_text(t)
    print("wrote", len(KEYS), "constants")


if __name__ == "__main__":
    main()
