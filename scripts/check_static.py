"""
check_static.py — syntax checks for the PWA's static files (CI-GATES).

GitHub Pages serves docs/ the moment a PR merges, so a single stray brace in the inline
<script> of docs/index.html blanks the whole app on the owner's phone. Python tests never
parse that JavaScript, so this script does:

  - every inline <script> block in docs/index.html  -> `node --check`
  - docs/sw.js                                      -> `node --check`
  - docs/releases.json, docs/manifest.json          -> json.loads

`node --check` only catches syntax errors. Runtime errors (e.g. a ReferenceError) are caught by
the Playwright PWA job and the post-merge live smoke check (scripts/smoke_live.py).

NOTE: docs/index.html contains a few deliberate NUL bytes, so it is read as bytes and decoded
here; plain `grep` treats the file as binary (use `grep -a`).

Exit 0 = all pass, 1 = any failure, 2 = node not installed.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script>", re.S | re.I)
# Inline blocks with these types are data, not JavaScript (e.g. JSON-LD).
NON_JS_TYPE = re.compile(r"type\s*=\s*['\"](application/(ld\+)?json|text/template)['\"]", re.I)


def inline_scripts(html: str) -> list[str]:
    """Return the JavaScript bodies of inline <script> blocks (skips src= and non-JS types)."""
    out = []
    for attrs, body in SCRIPT_RE.findall(html):
        if re.search(r"\bsrc\s*=", attrs, re.I) or NON_JS_TYPE.search(attrs):
            continue
        if body.strip():
            out.append(body)
    return out


def node_check(code: str, label: str, node: str) -> str | None:
    """Run `node --check` on code; return an error string or None. Module syntax is tried as
    a fallback so top-level import/export doesn't false-fail."""
    with tempfile.TemporaryDirectory() as tmp:
        for ext in (".js", ".mjs"):
            p = Path(tmp) / f"check{ext}"
            p.write_text(code)
            r = subprocess.run([node, "--check", str(p)], capture_output=True, text=True)
            if r.returncode == 0:
                return None
            last = r.stderr
    first = "\n".join(last.strip().splitlines()[:6])
    return f"{label}: JavaScript syntax error\n{first}"


def run(docs: Path = DOCS) -> list[str]:
    node = shutil.which("node")
    if not node:
        raise FileNotFoundError("node not found on PATH")
    errors = []
    html = (docs / "index.html").read_bytes().decode("utf-8", errors="replace")
    blocks = inline_scripts(html)
    if not blocks:
        errors.append("docs/index.html: no inline <script> found (file truncated?)")
    for i, code in enumerate(blocks):
        e = node_check(code, f"docs/index.html inline script #{i + 1}", node)
        if e:
            errors.append(e)
    sw = docs / "sw.js"
    if sw.exists():
        e = node_check(sw.read_text(), "docs/sw.js", node)
        if e:
            errors.append(e)
    for name in ("releases.json", "manifest.json"):
        p = docs / name
        if p.exists():
            try:
                json.loads(p.read_text())
            except json.JSONDecodeError as ex:
                errors.append(f"docs/{name}: invalid JSON ({ex})")
    return errors


def main() -> int:
    try:
        errors = run()
    except FileNotFoundError as e:
        print(f"::error::{e}")
        return 2
    for e in errors:
        print(f"::error::{e}")
    print(f"check_static: {'FAIL' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
