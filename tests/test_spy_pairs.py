"""spy_pairs.py: same pairs as the app's rsPairs(), and nothing read from later bars."""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import spy_pairs as sp  # noqa: E402


def _walk(seed, n=400):
    rng = np.random.default_rng(seed)
    m = rng.normal(0, .01, n)
    return 100 * np.exp(np.cumsum(m)), 50 * np.exp(np.cumsum(.8 * m + rng.normal(0, .01, n)))


def test_same_pairs_as_the_app():
    h = (ROOT / "docs/index.html").read_text()
    a = h.index("function rsPairs(")
    src = h[a:h.index("\n    }\n", a) + 6]
    s = int(re.search(r"const PC_SWING_BARS = (\d+)", h).group(1))
    assert s == sp.SWING
    data = [tuple(x.tolist() for x in _walk(i)) for i in range(12)]
    js = (f"const PC_SWING_BARS={s},RS_PAIR_NEXT=10;{src};const D={json.dumps(data)};"
          "console.log(JSON.stringify(D.map(([b,c])=>['low','high'].map(side=>{const r=rsPairs(c,c.map((v,i)=>v/b[i]),c.length,0,side);"
          "return [r.old.map(w=>[w.a,w.b,w.sa,w.sb,w.k,w.end]),r.live&&[r.live.a,r.live.b,r.live.sa,r.live.sb]]}))))")
    got, seen = json.loads(subprocess.run(["node", "-"], input=js, capture_output=True, text=True, check=True).stdout), 0
    for (b, c), sides in zip(data, got):
        for up, (old, live) in zip((1, -1), sides):
            B, C = np.array(b) * up, np.array(c) * up
            p = [[w[k] for k in ("a", "y", "sa", "sb", "k", "end")] for w in sp.pairs(C, sp.events(B, up=up), up=up)]
            want = old + ([[*live, max(live[1], live[3]) + s, None]] if live else [])
            assert sorted(p, key=lambda x: x[1]) == sorted(want, key=lambda x: x[1])
            seen += len(p)
    assert seen > 100


def test_no_look_ahead():
    for wait in (True, False):
        for s in (2, 3):
            b, c = _walk(3)
            full = sp.pairs(c, sp.events(b, s, wait=wait), s, wait=wait)
            for cut in range(150, 400, 25):
                part = sp.pairs(c[:cut], sp.events(b[:cut], s, wait=wait), s, wait=wait)
                strip = lambda w: tuple(w[k] for k in ("a", "y", "sa", "sb", "k"))  # noqa: E731
                assert {strip(w) for w in part} == {strip(w) for w in full if w["k"] < cut}
                assert np.array_equal(sp.held(part, cut) >= 0, (sp.held(full, 400) >= 0)[:cut])


def test_missing_bars_and_short_history():
    b, c = _walk(5)
    c[:200] = np.nan
    ps = sp.pairs(c, sp.events(b))
    assert ps and min(w["sa"] for w in ps) >= 200
    assert sp.pairs(np.array([1.0, 2.0]), []) == [] and not sp.swings(np.array([1.0, 2.0])).any()
    assert (sp.held([], 3) == -1).all() and sp.last_known([1], 3).tolist() == [-1, 1, 1]
