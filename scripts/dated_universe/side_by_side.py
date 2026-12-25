"""side_by_side.py — every rerun figure of the app, old beside new (DATED-UNIVERSE-RERUN; ours).
Old = what the app showed before (today's $1B+ names used for past years), new = companies as they were each evening. Writes knowledge/dated_universe/side_by_side.json (the Lab's
table reads the same rows) and prints the study's Markdown table. Rerun: python3 scripts/dated_universe/side_by_side.py    after gather.py and the leader studies' card files."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "knowledge" / "dated_universe"
CARDS = {"leader": "knowledge/leader_greens/card_numbers.json", "score": "knowledge/leader_greens/lh_score_card_table.json", "edges": "knowledge/leader_greens/edges/card_numbers.json",
         "proofs": "knowledge/entry_proofs/card_numbers.json", "board": "knowledge/edge_board/backtest.json"}


def r(v):
    return "–" if v is None else ("" if abs(v) < .005 else "−" if v < 0 else "+") + f"{abs(v):.2f}R"


def rows(top, leader=None, score=None, edges=None, proofs=None, board=None):
    """PURE. [group, edge, what it's compared with, [with, without, trades with]] on one set of files; the leader rows only where their files are given."""
    g, a, sh = top["STACK_GRID"], top["STACK_ALL"], top["STACK_DIP"]
    ck, ob, pb, ln = top["TOP_RS_CHECKS_HISTORY"], top["QQQ_OB_TESTED"], top["QQQ_PB_TESTED"], top["LINKED_TESTED"]
    i1, own, rc, q = top["IND_FIRST_HISTORY"], top["OWN_MOVES_HISTORY"], top["RECLAIM_HISTORY"], top["RESTED_HISTORY"]
    out = [
        ["RS Top 30", "Checklist 5–6 of 6, undercuts", "4 or fewer", [ck["hi"]["r"], ck["lo"]["r"], ck["hi"]["n"]]],
        ["RS Top 30", "QQQ pullback above its 200-day, breaks", "whole list", [pb["pdh"]["r"], pb["pdh"]["listR"], pb["pdh"]["n"]]],
        ["RS Top 30", "QQQ pullback above its 200-day, undercuts", "whole list", [pb["uar"]["r"], pb["uar"]["listR"], pb["uar"]["n"]]],
        ["RS Top 30", "QQQ overbought, breaks", "whole list", [ob["pdh"]["r"], ob["pdh"]["listR"], ob["pdh"]["n"]]],
        ["RS Top 30", "Leaders move with the market, breaks", "whole list", [ln["pdh"]["r"], ln["pdh"]["listR"], ln["pdh"]["n"]]],
        ["RS Top 30", "Leaders move with the market, undercuts", "whole list", [ln["uar"]["r"], ln["uar"]["listR"], ln["uar"]["n"]]],
        ["RS Top 30", "Best box (#1, RS top 10, with SPY), undercuts", "whole list", [g["undercuts"]["lead10"]["with"][0], a["undercuts"], g["undercuts"]["lead10"]["with"][1]]],
        ["RS Top 30", "Best box, breaks", "whole list", [g["breaks"]["lead10"]["with"][0], a["breaks"], g["breaks"]["lead10"]["with"][1]]],
        ["RS Top 30", "#1 in its industry, 21EMA undercuts", "the rest", [i1["r"], i1["rest"], i1["n"]]],
        ["RS Top 30", "Moves on its own, breaks (a red flag)", "the rest", [own["brk"], own["brkRest"], own["nBrk"]]],
        ["RS Top 30", "Moves on its own, undercuts (a red flag)", "the rest", [own["und"], own["undRest"], own["nUnd"]]],
        ["RS Top 30", "#1s: 21EMA dip after a close under the 9EMA", "straight down", [sh["first"][0], sh["first"][1], None]],
        ["RS Top 30", "Off the list, coming back", "same day's others", [rc["r"], rc["base"], rc["n"]]],
        ["RS Top 30", "Rested leg, quiet, QQQ over its 200-day", "whole list", [q["quiet"]["r"], q["list"]["r"], q["quiet"]["n"]]],
        ["RS Top 30", "Rested leg, heavy volume", "whole list", [q["heavy"]["r"], q["list"]["r"], q["heavy"]["n"]]],
    ]
    if leader is None:
        return out
    e, fl, by, lv = edges["em"]["e"], edges["fl"]["t"], leader["by_greens"], score["moments"]["depth15_during_pullback"]["levels"]
    m = lambda k: lv[k]["R"]["mean"]  # noqa: E731
    mix = lambda ks: sum(by[k]["e5"]["r"] * by[k]["e5"]["n"] for k in ks) / sum(by[k]["e5"]["n"] for k in ks)  # noqa: E731
    cb, f = proofs["cb"], proofs["fl"]
    return out + [
        ["Leaders", "Early leaders, next break", "all others", [e["pdh"]["flag"]["r"], e["pdh"]["rest"]["r"], e["pdh"]["flag"]["n"]]],
        ["Leaders", "Early leaders, prior-low stop", "all others", [e["pdh"]["flag"]["pl"], e["pdh"]["rest"]["pl"], None]],
        ["Leaders", "Health score +3 in a 15% pullback", "every score", [m("3"), score["moments"]["depth15_during_pullback"]["base_rates"]["R"]["mean"], int(lv["3"]["R"]["n"])]],
        ["Leaders", "3–4 green flags at the 15% break", "0–2 flags", [mix("34"), mix("012"), by["3"]["e5"]["n"] + by["4"]["e5"]["n"]]],
        ["Leaders", "Half the drop won back, RS 70+", "under half, RS 70+", [cb["half"]["r"], cb["under"]["r"], cb["half"]["n"]]],
        ["Leaders", "Ex-leader back over its 200-day", "never-leaders", [fl["ma200"]["pdh_pl"]["exl"]["r"], fl["ma200"]["pdh_pl"]["never"]["r"], fl["ma200"]["pdh_pl"]["exl"]["n"]]],
        ["Leaders", "Ex-leader, RS line 40%+ back", "under 40%", [f["hi"]["r"], f["lo"]["r"], f["hi"]["n"]]],
        ["Leaders", "Ex-leader, RS back over 80", "never-leaders", [fl["rs80"]["close_owner"]["exl"]["r"], fl["rs80"]["close_owner"]["never"]["r"], fl["rs80"]["close_owner"]["exl"]["n"]]],
    ]


def verdict(old, new):
    """PURE. Ours: keeps = the gap is on the same side and at least half as wide; smaller = same side, thinner; gone = under 0.05R or on the other side."""
    a, b = old[0] - old[1], new[0] - new[1]
    return "gone" if a * b <= 0 or abs(b) < .05 else "keeps" if abs(b) >= abs(a) / 2 else "smaller"


def same_way(published, early):
    """PURE. In the years before the studies: is the gap on the published side by 0.05R or more?"""
    a, b = published[0] - published[1], early[0] - early[1]
    return "yes" if a * b > 0 and abs(b) >= .05 else "no"


def load():
    J = json.loads((D / "top_rs.json").read_text())
    J["dated"]["TOP_RS_CHECKS_HISTORY"] = json.loads((D / "checklist.json").read_text())["dated_pub"]["app"]
    old = {k: json.loads((D / "published" / f"{k}.json").read_text()) for k in CARDS}
    new = {k: json.loads((ROOT / p).read_text()) for k, p in CARDS.items()}
    J["early"]["TOP_RS_CHECKS_HISTORY"] = json.loads((D / "checklist.json").read_text())["dated_early"]["app"]
    return (J["published"], *old.values()), (J["dated"], *new.values()), J["early"]


def main():
    a, b, e = load()
    old, new, early = rows(*a), rows(*b), {x[1]: x[3] for x in rows(e)}
    out = [{"group": x[0], "edge": x[1], "against": x[2], "old": x[3], "new": y[3], "verdict": verdict(x[3], y[3]), "early": early.get(x[1]),
            "early_verdict": same_way(x[3], early[x[1]]) if x[1] in early else None} for x, y in zip(old, new)]
    (D / "side_by_side.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print("| Edge | Compared with | Before, 2018–26: with / without | As they were, 2018–26 | Trades | The gap | As they were, 2008–17 | Same way there |\n|---|---|---|---|---|---|---|---|")
    for x in out:
        n, q = x["new"][2], x["early"]
        print(f"| {x['edge']} | {x['against']} | {r(x['old'][0])} / {r(x['old'][1])} | {r(x['new'][0])} / {r(x['new'][1])} | {f'{n:,}' if n else 'not counted'} | {x['verdict']} | {f'{r(q[0])} / {r(q[1])}' if q else 'not run'} | {x['early_verdict'] or 'not run'} |")


if __name__ == "__main__":
    main()
