"""INLINE-HANDLER-SCOPE guard (2026-12-11). The app script in docs/index.html runs inside an
IIFE, but inline `on*="..."` attributes run in global scope. Any bare function an inline
handler calls must therefore be exposed on `window` (e.g. `window.posRetryLoad = ...`), and
an inline handler must never touch the closure's `state`. Two real ReferenceErrors were found
this way: the watchlist "Try again" button (WS5-WATCHADD-FIX) and four links that called the
closure-private `switchTab`. CI runs no browser on these paths, so this static check is the guard.
"""
import re
from pathlib import Path

HTML = (Path(__file__).resolve().parent.parent / "docs" / "index.html").read_text(encoding="utf-8")

# Globals the browser provides (or JS keywords that look like calls).
BUILTINS = {
    "event", "this", "if", "return", "function", "typeof", "new", "encodeURIComponent",
    "decodeURIComponent", "parseInt", "parseFloat", "Number", "String", "setTimeout", "alert",
    "confirm", "JSON", "Math", "location", "history", "navigator", "document", "window",
    "localStorage", "console",
}


def _handlers():
    for m in re.finditer(r'\son[a-z]+="([^"]*)"', HTML):
        code = re.sub(r"'(?:\\.|[^'])*'", "''", m.group(1))   # string literals
        code = re.sub(r"\$\{[^}]*\}", "X", code)               # template interpolations
        yield HTML[: m.start()].count("\n") + 1, code


def test_inline_handlers_only_call_window_exposed_functions():
    exposed = set(re.findall(r"window\.([A-Za-z_$][\w$]*)\s*=", HTML))
    bad = []
    for line, code in _handlers():
        for name in re.findall(r"(?<![\w$.])([A-Za-z_$][\w$]*)\s*\(", code):
            if name not in exposed and name not in BUILTINS:
                bad.append((line, name))
    assert not bad, f"inline handler calls a closure-private function (expose it on window): {bad}"


def test_inline_handlers_never_touch_closure_state():
    bad = [line for line, code in _handlers() if re.search(r"(?<![\w$.])state\.", code)]
    assert not bad, f"inline handler references the closure's `state` at lines {bad}"
