"""build_lab.py — the Lab trade table (analyze_entries_exits.py build --app-list) on dated names. Rerun: python3 build_lab.py dated|today pub|early|first 100 OUT"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from patch import install

if __name__ == "__main__":
    arm, window, top, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), Path(sys.argv[4])
    P = install(arm, window)
    import analyze_entries_exits as ee
    ee.symbols = lambda: [*P["F"]["close"].columns, "SPY", "QQQ"]
    ee.build(Path("/nonexistent"), out / f"{arm}_{window}" / f"top{top}", top, app_list=True)
