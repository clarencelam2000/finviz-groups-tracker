"""growth_card_numbers.py - the study's numbers the app shows, in one file (GROWTH-LIST, 2026-12-25). Reads the committed tables, computes nothing new.

Out: knowledge/leader_greens/fundamentals/card_numbers.json = GROWTH_TESTED in docs/index.html (a test checks they are equal).
Rerun: python3 -I scripts/leader_greens/fundamentals/growth_card_numbers.py       (after dated.py, once its tables are copied to knowledge/)
"""
import json
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[3] / "knowledge" / "leader_greens" / "fundamentals"
BANDS = {"all": "all", "lo": "RS under 40", "mid": "RS 40-69", "hi": "RS 70-89", "lead": "RS 90+"}
ERAS = ["2011-17", "2018-21", "2022-26"]


def numbers():
    q = pd.read_csv(D / "dated_quiet.csv").set_index("quiet_names")
    t = pd.read_csv(D / "dated_trades.csv").set_index(["group", "stop"])
    b = pd.read_csv(D / "dated_basket.csv").set_index("basket")
    f = pd.read_csv(D / "dated_dilution.csv").set_index(["stocks", "read"])
    st = pd.read_csv(D / "dated_shares_steps.csv").set_index("new_shares").own
    two = lambda k: [q.loc["clean growth", k], q.loc["not clean growth", k]]  # noqa: E731
    own, prl = "0.1 ATR under the entry day's low", "prior day's low"

    def trade(name):
        a, p = t.loc[(name, own)], t.loc[(name, prl)]
        return dict(n=int(a.n), r=a["mean"], pl=p["mean"], win=round(a.win), aw=round(a.avg_win, 1), t3=a.without_top3, up=a.qqq_up, dn=a.qqq_down, eras=[a[e] for e in ERAS], yrs=a.years_up)

    ev = pd.read_csv(D / "dated_same_evening.csv").set_index(["group", "stop"])
    e, es = ev.loc[("RS 90+", own)], ev.loc[("RS 90+, strong group", own)]
    n = ev.loc[("RS 90+: sales growth with new shares against the rest", own)]
    return dict(version="2026-12-25", eras=ERAS,
                quiet=dict(x2=two("doubled"), eras=[two(e) for e in ERAS], no2=two("without_2020_2025"), no10=two("without_top10_doublers"), fell=two("fell40"), doublers=int(q.loc["clean growth", "doublers"]), n=int(q.loc["clean growth", "n"]),
                           trade=[t.loc[("Quiet: clean growth", own), "mean"], t.loc[("Quiet: rest", own), "mean"]]),
                lead=dict(on=trade("RS 90+: clean growth"), off=trade("RS 90+: rest"), gap=[e.gap, e.p5, e.p95], ahead=e.years_ahead),
                strong=dict(on=trade("RS 90+: clean growth + strong group"), off=trade("RS 90+: strong group only"), gap=[es.gap, es.p5, es.p95]),
                basket=[[b.loc[k, e] for e in ERAS] for k in ("Clean growth", "Not clean growth", "QQQ")],
                # the same growth paid for with new shares (DILUTION-FLAG): [flagged, other stocks, gap to stocks of the same date, volatility and RS, years higher]
                dilution=dict(fell={b: [f.loc[(k, "fell40"), c] for c in ("flagged", "others", "gap", "years_higher")] for b, k in BANDS.items()},
                              year={b: f.loc[(k, "xsu252"), "gap"] for b, k in BANDS.items()}, eras=[f.loc[("all", "fell40"), e_] for e_ in ERAS], x2=[f.loc[("all", "x2"), c] for c in ("flagged", "others")],
                              on=trade("RS 90+: sales growth with new shares"), gap=[n.gap, n.p5, n.p95], ahead=n.years_ahead,
                              steps=[[k, st[k]] for k in ("0-5%", "5-10%", "10-20%", "20-50%", "50%+")], listed=st["10%+, a year after listing"]))


if __name__ == "__main__":
    s = json.dumps(numbers(), separators=(",", ":"))
    (D / "card_numbers.json").write_text(s + "\n")
    print(s)
