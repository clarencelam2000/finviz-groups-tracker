"""run_script.py — run one of the repo's study scripts as it stands, on this panel (DATED-UNIVERSE-RERUN; ours).
Usage: python3 run_script.py dated|today pub|early|first SCRIPT.py [its own arguments]. A path argument for the bar cache is asked for by the scripts and unused."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from patch import ROOT, install

if __name__ == "__main__":
    arm, window, script, *rest = sys.argv[1:]
    P = install(arm, window)
    import theme_radar as tr
    raw = tr.trend_template

    def trend_template(C):      # the momentum studies list a name by its distance from the high: only that evening's members have one
        t = raw(C)
        m = P["uni"].reindex(index=C.index, columns=C.columns).fillna(False)
        return {**t, "h52": t["h52"].where(m)}
    tr.trend_template = trend_template
    import analyze_entries_exits as ee
    ee.symbols = lambda: [*P["F"]["close"].columns, "SPY", "QQQ"]
    sys.argv = [script, *rest]
    runpy.run_path(str(ROOT / "scripts" / script), run_name="__main__")
