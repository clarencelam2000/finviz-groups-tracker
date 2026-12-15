"""
check_static.py — syntax checks for the PWA's static files (CI-GATES).

GitHub Pages serves docs/ the moment a PR merges, so a single stray brace in the inline
<script> of docs/index.html blanks the whole app on the owner's phone. Python tests never
parse that JavaScript, so this script does:

  - every inline <script> block in docs/index.html  -> `node --check`
  - docs/sw.js                                      -> `node --check`
  - docs/releases.json, docs/manifest.json          -> json.loads
  - every git-tracked text file                     -> no NUL / control bytes (CTRL-BYTES)

`node --check` only catches syntax errors. Runtime errors (e.g. a ReferenceError) are caught by
the Playwright PWA job and the post-merge live smoke check (scripts/smoke_live.py).

CTRL-BYTES (2026-12-15): a raw NUL or other control byte makes search tools treat a text file
as binary. docs/index.html had 4 NUL bytes (chip placeholders, since 2026-06-09): ripgrep, and
the search tools agents use, stopped reading it at byte 145,455 (about line 1,929 of 14,530),
so most of the app was invisible to a repo search. Write the escape (`\u0000` in JS) instead
of the byte; the string is the same at runtime. ESC (\x1b, ANSI colour in a log) counts too:
don't commit coloured logs. Binary files are skipped by suffix (BINARY_SUFFIXES); add a new
binary type there.

Exit 0 = all pass, 1 = any failure, 2 = node not installed.
"""

from __future__ import annotations

import json
import os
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


# Bytes that make a text file look binary to grep/ripgrep. Tab, LF and CR are fine.
CONTROL_BYTES_RE = re.compile(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
# Tracked files that are binary on purpose and are not scanned.
BINARY_SUFFIXES = (".gz", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".webp", ".woff", ".woff2",
                   ".ttf", ".otf", ".xlsx", ".mp4", ".webm", ".wasm", ".svgz",
                   ".parquet", ".db", ".pdf", ".zip")


def tracked_files(root: Path = ROOT) -> list[Path]:
    """Files git tracks under root (empty list outside a git checkout or without git)."""
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True)
    except FileNotFoundError:
        return []
    if r.returncode != 0:
        return []
    return [root / os.fsdecode(p) for p in r.stdout.split(b"\0") if p]


def control_byte_errors(paths: list[Path], root: Path = ROOT) -> list[str]:
    """One error per text file holding a NUL/control byte, with the first line it is on."""
    errors = []
    for p in paths:
        if p.suffix.lower() in BINARY_SUFFIXES or not p.is_file():
            continue
        data = p.read_bytes()
        m = CONTROL_BYTES_RE.search(data)
        if m:
            line = data.count(b"\n", 0, m.start()) + 1
            n = len(CONTROL_BYTES_RE.findall(data))
            rel = p.relative_to(root) if p.is_relative_to(root) else p
            errors.append(f"{rel}:{line}: {n} control byte(s) (first {m.group()!r}); search tools "
                          "will treat this file as binary. Use an escape such as \\u0000 instead.")
    return errors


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
    tracked = tracked_files()
    if not tracked:
        print("check_static: control-byte scan skipped (not a git checkout)")
    ctrl = control_byte_errors(tracked)
    try:
        errors = ctrl + run()
    except FileNotFoundError as e:
        for c in ctrl:
            print(f"::error::{c}")
        print(f"::error::{e}")
        return 2
    for e in errors:
        print(f"::error::{e}")
    print(f"check_static: {'FAIL' if errors else 'OK'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
