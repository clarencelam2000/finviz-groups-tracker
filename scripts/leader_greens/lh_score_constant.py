"""lh_score_constant.py — the PWA's LEADER_HEALTH_SCORE constant from the score study's card table (LEADER-HEALTH score,
2026-12-24). Ours.

Reads knowledge/leader_greens/lh_score_card_table.json (analyze_score.py's card_table.json), lh_score_regimes.csv and
score/summary.json, keeps what the card shows (15% depth: during the pullback and at the break), rounds, and prints the
JS line to paste into docs/index.html. tests/test_pwa_leader_health.py checks the constant in the app equals compact().
Rerun after the score study: python3 -I lh_score_constant.py   (then paste its output over the constant)
Keys: pull = any session from the break to +126 while under the old peak (the score that night, the tested entry the next
session); brk = the break close (the tested entry = the first U&R within 40 sessions). base = all rows; lv[score] per level:
rows, ev (breaks), nh (new closing high within 120 sessions), fin (none within 250), x2 (a 2x leg within 250), rs90 (RS 90+
63 sessions later), p (walk-forward calibrated new-high rate, pull only); r = the tested R: n, m mean, md median, w win
share, aw / al average win / loss, b10 share at 10R+, t1 / t3 without the best 1 / 3, yp of yn years positive, h1 / h2
halves (2017-21 / 2022-26 in the study's split; its data start in 2018), by = mean by year; t60 = mean with a 60-session
exit. tape = pull rows with QQQ above / below its 200SMA: R and n at the top and bottom level, new-high AUC. auc = new-high
ranking (AUC) of LH and of the 4-green count, pull and brk; neg = years whose top-minus-bottom R was negative.
"""
import csv
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KN = REPO / "knowledge" / "leader_greens"
LEVELS = ["-2", "-1", "0", "1", "2", "3"]


def _r(x, nd):
    return None if x is None else round(float(x), nd)


def _rstats(R: dict) -> dict:
    yp, yn = (int(x) for x in R["years_positive"].split("/"))
    return {"n": int(R["n"]), "m": _r(R["mean"], 2), "md": _r(R["median"], 2), "w": _r(R["win"], 4),
            "aw": _r(R["avg_win"], 2), "al": _r(R["avg_loss"], 2), "b10": _r(R["share_10r"], 4),
            "t1": _r(R["mean_drop_top1"], 2), "t3": _r(R["mean_drop_top3"], 2), "yp": yp, "yn": yn,
            "h1": _r(R["halves"]["2017-21"], 2), "h2": _r(R["halves"]["2022-26"], 2),
            "by": {y: _r(v, 2) for y, v in sorted(R["by_year"].items())}}


def _rates(x: dict) -> dict:
    return {"nh": _r(x["nh120"], 4), "fin": _r(x["final250"], 4), "x2": _r(x["leg2x"], 4), "rs90": _r(x["rs90_at63"], 4)}


def _moment(m: dict) -> dict:
    out = {"base": {**_rates(m["base_rates"]), "r": _rstats(m["base_rates"]["R"])}, "lv": {}}
    cal = (m.get("calibrated") or {}).get("nh120")
    for k in LEVELS:
        x = m["levels"][k]
        lv = {"rows": int(x["n_rows"]), "ev": int(x["n_events"]), **_rates(x), "r": _rstats(x["R"]),
              "t60": _r(x.get("R_t60_exit_mean"), 2)}
        if cal:
            lv["p"] = _r(cal[k], 4)
        out["lv"][k] = lv
    out["neg"] = [y for y in out["lv"]["3"]["r"]["by"] if out["lv"]["3"]["r"]["by"][y] - out["lv"]["-2"]["r"]["by"][y] < 0]
    return out


def compact(card: dict | None = None, regimes: list[dict] | None = None, summary: dict | None = None) -> dict:
    card = card or json.loads((KN / "lh_score_card_table.json").read_text())
    if regimes is None:
        with (KN / "lh_score_regimes.csv").open() as f:
            regimes = list(csv.DictReader(f))
    summary = summary or json.loads((KN / "score" / "summary.json").read_text())
    M = card["moments"]
    tape = {}
    for side, val in (("up", "1.0"), ("down", "0.0")):
        rows = {r["LH"]: r for r in regimes if r["moment"] == "pull15" and r["regime"] == "qqq_up" and r["value"] == val}
        tape[side] = {"r3": _r(float(rows["3"]["R"]), 2), "n3": int(float(rows["3"]["nR"])),
                      "rb": _r(float(rows["-2"]["R"]), 2), "nb": int(float(rows["-2"]["nR"])),
                      "auc": _r(float(rows["auc_nh120"]["nh120"]), 3)}
    h = summary["head_to_head"]
    auc = {"pull": _r(h["pull15"]["LH"]["auc_nh120"], 3), "pullG": _r(h["pull15"]["greens4"]["auc_nh120"], 3),
           "brk": _r(h["break15"]["LH"]["auc_nh120"], 3), "brkG": _r(h["break15"]["greens4"]["auc_nh120"], 3)}
    return {"first": "2018", "last": "2026", "version": card["version"], "pull": _moment(M["depth15_during_pullback"]),
            "brk": _moment(M["depth15_at_break"]), "tape": tape, "auc": auc}


if __name__ == "__main__":
    print("    const LEADER_HEALTH_SCORE = " + json.dumps(compact(), separators=(", ", ": ")) + ";")
