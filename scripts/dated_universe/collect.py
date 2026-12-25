"""collect.py — gather the rerun's outputs into knowledge/dated_universe/top_rs.json (DATED-UNIVERSE-RERUN; ours).
published = the app's constants before the rerun (read from git at PUBLISHED), today = the same scripts on today's names (the control that shows the method lands on
the published figure), dated = companies as they were, $1B+ on the evening; early / first = the dated list 2007-17 and 2001-07; liquid = $15M+ a day at any size.
Rerun: python3 scripts/dated_universe/collect.py OUT    after build_lab.py, run_lab.py, app_numbers.py and the rested-leg scripts wrote OUT/<arm>_<window>/."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DST = ROOT / "knowledge" / "dated_universe"
PUBLISHED = "7b94faa"        # the last default-branch commit with the figures on today's names
NAMES = ["QQQ_OB_TESTED", "QQQ_PB_TESTED", "LINKED_TESTED", "RECLAIM_HISTORY", "IND_FIRST_HISTORY", "OWN_MOVES_HISTORY", "STACK_GRID", "STACK_ALL", "STACK_DIP", "STACK_BEST", "STACK_SHAPE", "RESTED_HISTORY", "RESTED_BO"]


def constants(html, names):
    """The app's constants as JSON, read with node (they are JavaScript literals)."""
    js = "const s=require('fs').readFileSync(0,'utf8');const o={};for(const k of " + json.dumps(names) + "){const a=s.indexOf('    const '+k+' = ');const m=/;(?=[ \\t]*(\\/\\/[^\\n]*)?\\n)/g;m.lastIndex=a;const b=m.exec(s).index;o[k]=eval('('+s.slice(a+('    const '+k+' = ').length,b)+')');}console.log(JSON.stringify(o));"
    return json.loads(subprocess.run(["node", "-e", js], input=html, capture_output=True, text=True, check=True).stdout)


def linked_entries(md):
    """PURE. From analyze_leaders_linked.py's report: on how many entries the sign was ahead overall and in both halves, and the Top 30 ones it wasn't."""
    out = {}
    for key, head in (("entries", "## A. Every entry, Top 30"), ("wideEntries", "## A. Every entry, Ranks 31-100")):
        rows = [[c.strip() for c in ln.strip("| \n").split("|")] for ln in md.split(head)[1].split("\n## ")[0].splitlines() if ln.startswith("| ") and "(" in ln and "(control)" not in ln]
        f = [(re.sub(r" \(.*", "", r[0]), float(r[2]), float(r[3]), [float(v) for v in r[4].split("/")]) for r in rows]
        out[key] = [sum(a > b for _, a, b, _ in f), sum(a > b and min(h) > 0 for _, a, b, h in f), len(f)]
        if key == "entries":
            out["trailed"] = [n for n, a, b, h in f if a <= b or h[1] < 0]
    return out


def rested(o, sc):
    """PURE. analyze_rested_leg_outcomes.py's JSON in the shape of RESTED_HISTORY."""
    L = {k.split(" (")[0]: v for k, v in o.items() if isinstance(v, dict) and "R" in v}
    return {k: L[v] for k, v in sc.items()}


def tidy(v):
    """PURE. No minus zeros."""
    return {k: tidy(x) for k, x in v.items()} if isinstance(v, dict) else [tidy(x) for x in v] if isinstance(v, list) else v + 0. if isinstance(v, float) else v


def arm(d):
    """One arm's app.json with the sign's entries added when the report is there."""
    J = json.loads((d / "app.json").read_text())
    if (d / "linked.md").exists():
        J["LINKED_TESTED"].update(linked_entries((d / "linked.md").read_text()))
    return J


def main(out):
    out = Path(out)
    DST.mkdir(exist_ok=True)
    html = subprocess.run(["git", "-C", str(ROOT), "show", f"{PUBLISHED}:docs/index.html"], capture_output=True, text=True, check=True).stdout
    J = {"about": __doc__.split("\n")[0], "published": constants(html, [*NAMES, "TOP_RS_CHECKS_HISTORY"])}
    for k, d in (("today", "today_pub"), ("dated", "dated_pub"), ("early", "dated_early"), ("first", "dated_first"), ("liquid", "liquid_pub")):
        if (out / d / "app.json").exists():
            J[k] = arm(out / d)
    for k in ("today", "dated", "liquid"):
        p = out / f"rested_{k}.json"
        if p.exists():
            J.setdefault(k, {}).update(json.loads(p.read_text()))
    p = out / "rest_dated_early" / "outcomes.json"
    if p.exists() and "early" in J:
        J["early"]["RESTED_HISTORY"] = {k: {"r": v["R"], "n": v["n"]} for k, v in rested(json.loads(p.read_text()), {
            "quiet": "rested leg + dry-up + QQQ above its 200SMA", "heavy": "rested leg WITHOUT the dry-up", "list": "all Top 20 RS U&R trades"}).items()}
    (DST / "top_rs.json").write_text(json.dumps(tidy(J), indent=1) + "\n")
    print({k: list(v) if isinstance(v, dict) else v for k, v in J.items()})


if __name__ == "__main__":
    main(sys.argv[1])
