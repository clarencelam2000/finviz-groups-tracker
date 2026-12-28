"""growth_card_numbers.py - the study's numbers the app shows, in one file (GROWTH-LIST, DILUTION-FLAG, 2026-12-25). Computes nothing new.

In: knowledge/leader_greens/fundamentals/filed_*.csv (filed.py: every rule read on the day each report was filed, as the app does; basic share
count). Out: card_numbers.json beside them = GROWTH_TESTED in docs/index.html (a test checks they are equal).
Rerun: python3 -I scripts/leader_greens/fundamentals/growth_card_numbers.py       (after filed.py, once its tables are copied to knowledge/)
"""
import json
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parents[3] / "knowledge" / "leader_greens" / "fundamentals"
ERAS = ["2011-17", "2018-21", "2022-26"]
BANDS = {"all": "all", "lo": "RS under 40", "mid": "RS 40-69", "hi": "RS 70-89", "lead": "RS 90+", "early": "early list, 4+ points"}


def numbers():
    keys = ["count", "flag", "stocks"]
    R, T = pd.read_csv(D / "filed_reads.csv").set_index([*keys, "read"]).loc["basic"], pd.read_csv(D / "filed_trades.csv").set_index(keys).loc["basic"]
    S = pd.read_csv(D / "filed_steps.csv").query("count == 'basic'").set_index("new_shares").r

    def read(flag, stocks, what):
        x = R.loc[(flag, stocks, what)]
        return dict(r=[x.flagged, x.others], gap=[x.gap, x.p5, x.p95], yrs=x.years_higher)

    def trade(flag, stocks):
        x = T.loc[(flag, stocks)]
        return dict(n=int(x.n), r=[x.r, x.others], pl=[x.prior_low, x.others_prior_low], win=round(x.win), aw=round(x.avg_win, 1), no3=[x.without_top3, x.others_without_top3], eras=[[x[e], x[f"{e} others"]] for e in ERAS],
                    gap=[x.gap, x.p5, x.p95], yrs=x.years_higher)

    q = R.loc[("grower", "quiet", "x2")]
    return dict(version="2026-12-26", eras=ERAS,
                quiet=dict(x2=read("grower", "quiet", "x2") | dict(eras=[[q[e], q[f"{e} others"]] for e in ERAS], no10=[q.without_top10, q.others_without_top10]), fell=read("grower", "quiet", "fell")),
                lead=trade("grower", "RS 90+, industry rank 0.7-0.9"), under=trade("grower", "RS 90+, industry rank under 0.7")["r"], over=trade("grower", "RS 90+, industry rank 0.9+")["r"],
                issuer=dict(fell={b: read("issuer", k, "fell") for b, k in BANDS.items()}, x2={b: read("issuer", k, "x2")["r"] for b, k in BANDS.items()}, trade=trade("issuer", "RS 90+"), steps=[[k, v] for k, v in S.items()]))


if __name__ == "__main__":
    s = json.dumps(numbers(), separators=(",", ":"))
    (D / "card_numbers.json").write_text(s + "\n")
    print(s)
