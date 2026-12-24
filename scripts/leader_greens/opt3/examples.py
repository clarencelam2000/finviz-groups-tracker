"""examples.py — option 3: named groups and the dates each ignition definition flagged (ours). Writes examples.csv.
Rerun: python3 -I examples.py  (seconds; needs gevents.parquet)"""
from pathlib import Path

import pandas as pd

OUT = Path("/mnt/project-files/leader-greens/opt3")
GROUPS = ["I:Semiconductors", "T:Semiconductors", "I:Semiconductor Equipment & Materials", "I:Computer Hardware",
          "T:Hardware", "I:Utilities - Independent Power Producers", "I:Electrical Equipment & Parts", "I:Uranium",
          "T:Crypto & Blockchain", "I:Capital Markets", "I:Aerospace & Defense", "T:Defense & Aerospace", "T:Space Tech",
          "T:Quantum Computing", "I:Gold", "I:Silver", "I:Steel", "I:Solar", "T:Artificial Intelligence",
          "I:Software - Infrastructure", "I:Apparel Retail"]
DEFS = ["B_idxhi_base63", "C_thrust_20_80_21", "D_rslhi_base126", "F_idxhi63_thrust21", "E_top10_first63",
        "F_rs80jump_idxhi", "A_rs80jump_15_35"]


def main():
    ev = pd.read_parquet(OUT / "gevents.parquet")
    ev = ev[ev.group.isin(GROUPS) & ev["def"].isin(DEFS)]
    cols = ["group", "def", "date", "m_members", "m_sh_rs80", "m_pct_ab50", "g_ret63", "y_g_fwd63", "y_g_fwd126",
            "y_g_xsmed63", "y_g_xsmed126", "y_g_new90_126", "y_g_topdec_at63"]
    ex = ev[cols].sort_values(["group", "date", "def"])
    ex.to_csv(OUT / "examples.csv", index=False)
    pd.set_option("display.width", 250)
    for gname, d in ex.groupby("group"):
        print("==", gname)
        print(d[d.date >= "2019-01-01"].drop(columns="group").round(1).to_string(index=False))


if __name__ == "__main__":
    main()
