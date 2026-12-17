"""MA-TAG-DEPTH-FMT: a tag undercut under 0.005 ATR reads "<0.01", not "0.00"."""
import json, shutil, subprocess
from pathlib import Path
import pytest

INDEX = Path(__file__).resolve().parent.parent / "docs" / "index.html"
_H = r"""
const s = require('fs').readFileSync(process.argv[1], 'utf8');
const i = s.indexOf('    function maTagDepth('); const j = s.indexOf('    function maTagText(', i);
const f = eval(s.slice(i, j) + ';maTagDepth');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(f)));
"""


def test_tiny_depth_shows_under_a_hundredth():
    if shutil.which("node") is None:
        pytest.skip("node not installed")
    out = subprocess.run(["node", "-e", _H, str(INDEX), json.dumps([0.003, 0.005, 0.25, 0])],
                         capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == ["<0.01", "0.01", "0.25", "0.00"]
