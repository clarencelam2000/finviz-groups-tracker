"""Theme basket rules compared (THEME-HOME, 2026-12-18). Research only; writes nothing to data/.

Question: a stock in many Finviz themes (NVDA is in 17) makes every theme look alike. The old rule
dropped any stock in 4+ themes from all of them; Cybersecurity kept 6 of its 20 names. Which rule
keeps the themes distinct without throwing out their pure plays?

Rules (all built with the committed `theme_breadth.theme_baskets` / `dedupe_themes`):
  raw     every member counts in every theme it is in
  dedup   old rule: a stock in more than 3 themes is left out of all of them
  home3   a stock in more than 3 themes counts in its 3 home themes
  home2   a stock in more than 2 themes counts in its 2 home themes
  hybrid  shipped: a stock in at most 3 themes counts in all, more than 3 → its 2 home themes
Home themes = the themes most of the stock's Finviz sub-themes map to (`subtheme_parents`).

Two measures:
  corr    average pairwise correlation of the themes' daily median-member returns over the last
          CORR_SESSIONS sessions, and how many theme pairs move almost identically (r > CORR_HIGH).
          Lower = more distinct themes.
  early   the broad-thrust test from knowledge/theme-breadth-overheat-2026-12.md: on each date when
          25%+ of industries thrust (% above 21EMA ≤ 30 → ≥ 70 within 10 sessions; tb_core), do the
          themes that thrust in the 21 days up to it beat the other themes over the next 20 / 40
          sessions? Mean and median difference in pp and the episodes where it was positive.

Inputs: data/themes/theme_members.json (raw members), data/themes/theme_subthemes.json,
data/themes/industry_members.json, and daily bars cached by analyze_radar_stages.load_bars in
--bars-cache (default exports/bars_10y; ~40 min to fetch 2,083 symbols the first time, see
knowledge/theme-radar-study-2026-12.md § GROUP-EV "Rerun"). Survivorship: today's member lists
are used for all 10 years.

Run:
  python3 scripts/analyze_theme_baskets.py sizes
  python3 scripts/analyze_theme_baskets.py corr  [--bars-cache exports/bars_10y]
  python3 scripts/analyze_theme_baskets.py early [--bars-cache exports/bars_10y] [--rules hybrid,dedup]
Results 2026-12-18 are in knowledge/theme-breadth-overheat-2026-12.md § Theme baskets revisited.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import theme_breadth as tb  # noqa: E402

CORR_SESSIONS = 504      # ~2 years of daily returns for the correlation read
CORR_HIGH = 0.9          # a theme pair above this r "moves almost identically"
CORR_MIN_NAMES = 5       # themes with fewer priced members are left out of the correlation read
RULES = ("raw", "dedup", "home3", "home2", "hybrid")


def rule_sets(themes: dict[str, list[str]], subs: dict[str, list[str]]) -> dict[str, dict[str, list[str]]]:
    """PURE. Rule name → {theme: tickers}."""
    return {
        "raw": {k: list(v) for k, v in themes.items()},
        "dedup": tb.dedupe_themes(themes),
        "home3": tb.theme_baskets(themes, subs, max_shared=3, home_n=3),
        "home2": tb.theme_baskets(themes, subs, max_shared=2, home_n=2),
        "hybrid": tb.theme_baskets(themes, subs),
    }


def pair_corr(returns: pd.DataFrame, baskets: dict[str, list[str]], min_names=CORR_MIN_NAMES):
    """PURE. (avg pairwise r, max r, pairs above CORR_HIGH, baskets used) of median-member returns."""
    idx = {}
    for th, v in baskets.items():
        cols = [t for t in v if t in returns.columns]
        if len(cols) >= min_names:
            idx[th] = returns[cols].median(axis=1)
    if len(idx) < 2:
        return None
    m = pd.DataFrame(idx).corr().values
    iu = np.triu_indices_from(m, 1)
    return float(np.nanmean(m[iu])), float(np.nanmax(m[iu])), int((m[iu] > CORR_HIGH).sum()), len(idx)


def _load():
    themes = json.loads((ROOT / "data/themes/theme_members.json").read_text())["themes"]
    subs = tb.load_subthemes()
    if subs is None:
        raise SystemExit("data/themes/theme_subthemes.json missing")
    return themes, subs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["sizes", "corr", "early"])
    ap.add_argument("--bars-cache", default=str(ROOT / "exports/bars_10y"))
    ap.add_argument("--rules", default=",".join(RULES))
    a = ap.parse_args(argv)
    themes, subs = _load()
    sets = rule_sets(themes, subs)
    rules = [r for r in a.rules.split(",") if r in sets]

    if a.what == "sizes":
        print(f"{'theme':34s} " + " ".join(f"{r:>6s}" for r in rules))
        for th in sorted(themes, key=lambda k: len(sets["dedup"][k])):
            print(f"{th:34s} " + " ".join(f"{len(sets[r][th]):6d}" for r in rules))
        return 0

    from analyze_radar_stages import load_bars   # heavy import only when bars are needed
    from price_history import yahoo_symbol
    if a.what == "corr":
        need = sorted({yahoo_symbol(t) for r in rules for v in sets[r].values() for t in v})
        close = load_bars(Path(a.bars_cache), need, "10y")["close"].iloc[-CORR_SESSIONS:]
        ret = close.pct_change().iloc[1:]
        ret.columns = list(ret.columns)
        ren = {r: {k: [yahoo_symbol(t) for t in v] for k, v in sets[r].items()} for r in rules}
        print(f"priced {sum(t in ret.columns for t in need)} of {len(need)}")
        for r in rules:
            out = pair_corr(ret, ren[r])
            if out:
                print(f"{r:7s} baskets {out[3]:3d}  avg pair r {out[0]:.3f}  max {out[1]:.3f}  pairs>{CORR_HIGH} {out[2]}")
        return 0

    # early: tb_core is the committed research core of the original theme-breadth study.
    sys.path.insert(0, str(ROOT / "knowledge/theme-breadth"))
    import tb_core
    tb_core.BARS_DIR = Path(a.bars_cache)
    ind = json.loads((ROOT / "data/themes/industry_members.json").read_text())
    ind = ind.get("industries", ind)
    ind = {k: v for k, v in ind.items() if isinstance(v, list)}
    di = {k: tb_core.basket_stats(tb_core.load([yahoo_symbol(t) for t in v])) for k, v in ind.items()}
    ep, _ = tb_core.broad_episodes(di)
    print(f"broad episodes {len(ep)}: {[str(e.date()) for e in ep]}")
    for r in rules:
        d = {k: tb_core.basket_stats(tb_core.load([yahoo_symbol(t) for t in v])) for k, v in sets[r].items()}
        e = tb_core.early_thrusters(d, ep)
        for h in (20, 40):
            x = (e[f"early_x{h}"] - e[f"rest_x{h}"]).dropna()
            print(f"{r:7s} h{h}: early − rest mean {x.mean():+.2f}pp  median {x.median():+.2f}  "
                  f"positive {int((x > 0).sum())}/{len(x)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
