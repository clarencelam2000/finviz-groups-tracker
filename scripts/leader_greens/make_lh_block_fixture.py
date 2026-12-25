"""make_lh_block_fixture.py — tests/fixtures/leader_health_block.json: scripts/leader_health.py's nightly block on the study
panel's last 502 sessions (about the radar's 2 years), for the PWA tests (LEADER-HEALTH, 2026-12-24). Ours.
RS = theme_radar.rs_rating on that window (as the radar computes it each night); industries = each stock's first Finviz
industry. Keeps the items and gone entries the PWA tests name (KEEP_ITEMS / KEEP_GONE), so the fixture stays small.
Rerun: python3 -I make_lh_block_fixture.py
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import leader_health as lh  # noqa: E402
from parity_live import PANEL, load  # noqa: E402
from theme_radar import rs_rating  # noqa: E402

OUT = REPO / "tests" / "fixtures" / "leader_health_block.json"
WINDOW = 502
KEEP_ITEMS = ["NET", "SMMT", "AAMI", "AIR", "ACLS", "AMN", "CBRL"]
KEEP_GONE = ["CDNA", "ARCB", "ALKS"]


def main():
    P = {k: v.iloc[-WINDOW:] for k, v in load().items()}
    rs = rs_rating(P["c"].ffill(limit=5))
    ind = json.load(open(PANEL / "industry_members.json"))["industries"]
    t2i = {}
    for g, ms in ind.items():
        for m in ms:
            t2i.setdefault(m, g)
    b = lh.leader_health(P["c"], P["h"], P["l"], P["v"], rs, t2i, O=P["o"])
    print(f"{b['date']}: {len(b['items'])} items, {len(b['gone'])} gone")
    missing = [t for t in KEEP_ITEMS if t not in b["items"]] + [t for t in KEEP_GONE if t not in b["gone"]]
    if missing:
        print("not in tonight's block:", missing)
    b["items"] = {t: b["items"][t] for t in KEEP_ITEMS if t in b["items"]}
    b["gone"] = {t: b["gone"][t] for t in KEEP_GONE if t in b["gone"]}
    OUT.write_text(json.dumps({"source": f"scripts/leader_health.py on the study panel's last {WINDOW} sessions (to {b['date']}); "
                               "scripts/leader_greens/make_lh_block_fixture.py", "block": b}, indent=0) + "\n")
    print(OUT)


if __name__ == "__main__":
    main()
