"""PART-TDZ guard (2026-12-10): the `state` object literal in docs/index.html is evaluated at
startup, so every UPPER_CASE constant it references must be declared ABOVE it. A `const`
declared later is in its temporal dead zone: the reference throws a ReferenceError, the
whole app script stops, and every tab is blank. PR #497 shipped exactly this
(`participationMin: PART_MIN_STOCKS_DEFAULT`). CI skips the browser tests, so this static
check is the guard. No browser needed.
"""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "docs" / "index.html").read_text(encoding="utf-8")


def _state_block():
    start = HTML.index("    const state = {")
    depth, i = 0, HTML.index("{", start)
    for j in range(i, len(HTML)):
        if HTML[j] == "{":
            depth += 1
        elif HTML[j] == "}":
            depth -= 1
            if depth == 0:
                return start, HTML[i:j + 1]
    raise AssertionError("unterminated state literal")


def test_state_initializer_only_uses_constants_declared_above_it():
    start, block = _state_block()
    code = re.sub(r"//[^\n]*", "", block)                      # comments
    code = re.sub(r"(['\"`])(?:\\.|(?!\1).)*\1", "''", code)   # string literals
    used = set(re.findall(r"\b([A-Z][A-Z0-9_]{2,})\b", code))
    declared_after = {
        name for name in used
        if re.search(rf"\b(?:const|let|function)\s+{name}\b", HTML[start:])
        and not re.search(rf"\b(?:const|let|function|var)\s+{name}\b", HTML[:start])
    }
    assert not declared_after, (
        f"`state` reads {sorted(declared_after)} before they are declared (TDZ crash at boot); "
        "move the declarations above `const state` or resolve the value lazily")
