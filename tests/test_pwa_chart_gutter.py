"""PC-GUTTER: pcGutterLabels spreads gutter labels apart (Node, no browser)."""
import json, re, subprocess
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "docs" / "index.html"


def _run(expr):
    s = SRC.read_text()
    fn = re.search(r"    function pcGutterLabels\(items, gap\) \{.*?\n    \}\n", s, re.S).group(0)
    out = subprocess.run(["node", "-e", fn + f"\nconsole.log(JSON.stringify({expr}));"],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_far_apart_labels_stay_put():
    r = _run("pcGutterLabels([{y:20},{y:60}], 7.5)")
    assert [x["at"] for x in r] == [20, 60]


def test_close_labels_are_spread_in_order():
    r = _run("pcGutterLabels([{y:12,k:'a'},{y:10,k:'b'},{y:14,k:'c'}], 7.5)")
    assert [x["k"] for x in r] == ["b", "a", "c"]
    ats = [x["at"] for x in r]
    assert all(b - a >= 7.5 - 1e-9 for a, b in zip(ats, ats[1:]))


def test_labels_at_bottom_are_pushed_up_inside():
    r = _run("pcGutterLabels([{y:98},{y:99},{y:100}], 7.5)")
    ats = [x["at"] for x in r]
    assert max(ats) <= 100 - 3.75 + 1e-9 and ats[1] - ats[0] >= 7.5 - 1e-9


def test_non_numbers_dropped():
    r = _run("pcGutterLabels([{y:NaN},{y:2}], 7.5)")
    assert len(r) == 1 and r[0]["at"] == 3.75
