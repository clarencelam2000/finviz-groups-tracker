"""aliases.py — one company, one column (DATED-UNIVERSE-RERUN; ours).
The price file holds a renamed company under both its old and its new ticker, each with the same whole history (MMC and MRSH, PSTG and P, about 110 pairs), so a list
could buy it twice. This finds columns whose daily moves are the same and says which one to keep: today's radar ticker, else the one with the longer history.
Two share classes of one company (GOOG, GOOGL) move differently and both stay.
Rerun: python3 scripts/dated_universe/aliases.py    reads $EL/wide_C.npy, writes knowledge/dated_universe/aliases.json {dropped: kept}"""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "knowledge" / "dated_universe" / "aliases.json"
SAME = .98          # share of shared moving sessions with the same move (to 0.02%)
MIN_SHARED = 40     # shared sessions that moved
WINDOW = 20


def candidates(R):
    """PURE. Pairs of columns with an identical 20-session window anywhere."""
    got = set()
    q = np.round(R, 3)
    for s in range(0, len(R) - WINDOW + 1, WINDOW):
        w = q[s:s + WINDOW]
        ok = np.isfinite(w).all(0) & (np.count_nonzero(w, axis=0) >= WINDOW // 2)
        d = defaultdict(list)
        for j in np.flatnonzero(ok):
            d[(w[:, j] + 0.0).tobytes()].append(j)
        for g in d.values():
            got |= {(a, b) for i, a in enumerate(g) for b in g[i + 1:]}
    return got


def same(a, b):
    """PURE. Are two return columns the same company?"""
    m = np.isfinite(a) & np.isfinite(b) & ((a != 0) | (b != 0))
    return m.sum() >= MIN_SHARED and (np.abs(a[m] - b[m]) < 2e-4).mean() >= SAME


def groups(pairs):
    """PURE. Connected sets of columns."""
    up = {}

    def root(x):
        while up.setdefault(x, x) != x:
            x = up[x]
        return x
    for a, b in pairs:
        up[root(a)] = root(b)
    g = defaultdict(list)
    for x in list(up):
        g[root(x)].append(x)
    return [sorted(v) for v in g.values()]


def main():
    sys.path.insert(0, str(ROOT / "scripts"))
    import theme_radar as tr
    from price_history import yahoo_symbol
    EL = Path(os.environ.get("EL", "/tmp/el"))
    names = list(pd.read_pickle(EL / "wide_meta.pkl")["names"])
    C = np.load(EL / "wide_C.npy").astype(float)
    with np.errstate(all="ignore"):
        R = C[1:] / C[:-1] - 1
    now = {yahoo_symbol(t) for v in tr.load_baskets()["industry"].values() for t in v}
    n = np.isfinite(C).sum(0)
    out = {}
    for g in groups([p for p in candidates(R) if same(R[:, p[0]], R[:, p[1]])]):
        keep = max(g, key=lambda j: (names[j] in now, n[j], -len(names[j])))
        for j in g:
            if j != keep:
                out[names[j]] = names[keep]
                gap = np.isfinite(C[:, j]) & ~np.isfinite(C[:, keep])
                if gap.sum() > 5:
                    print("kept", names[keep], "lacks", int(gap.sum()), "sessions that", names[j], "has")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(dict(sorted(out.items())), indent=1) + "\n")
    print(len(out), "columns dropped of", len(names))


if __name__ == "__main__":
    main()
