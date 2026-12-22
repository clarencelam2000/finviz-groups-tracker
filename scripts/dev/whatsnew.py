#!/usr/bin/env python3
"""Tidy check for docs/releases.json (WHATS-NEW-2, 2026-12-22).

    python3 scripts/dev/whatsnew.py            # compare with the default branch
    python3 scripts/dev/whatsnew.py --base HEAD

Agents may move, merge and reword bullets as long as no information is lost. This prints:
  1. every base bullet whose exact text is gone, with the closest bullet there is now, so you can
     read the pair and see that nothing went missing (moves with the same text are only counted);
  2. the entries of the last week with their bullets, to pick a home for a new one.
Advice only: always exits 0. The hard caps are in tests/test_guide_releases.py.
"""
import argparse
import difflib
import json
import subprocess
from datetime import date
from pathlib import Path

RELEASES = "docs/releases.json"
DEFAULT_BASE = "origin/claude/elegant-babbage-hlxnfy"  # TODO(D1): change with the default-branch rename
RECENT_DAYS = 7  # how far back a new bullet may join an entry on its topic (docs/CLAUDE.md)


def compare(base: dict, head: dict) -> tuple[int, list[tuple[str, str, float]]]:
    """(bullets moved unchanged, [(gone bullet, closest bullet now, similarity 0-1)])."""
    def where(d):
        return {n: r["title"] for r in d["releases"] for n in r["notes"]}
    b, h = where(base), where(head)
    moved = sum(1 for n in b if n in h and h[n] != b[n])

    def score(a, c):
        return difflib.SequenceMatcher(None, a.lower(), c.lower(), autojunk=False).ratio()
    # A kept bullet can't be where a reworded one went, unless nothing else is new.
    pool = [n for n in h if n not in b] or list(h)
    gone = []
    for n in b:
        if n not in h:
            best = max(pool, key=lambda c: score(n, c))
            gone.append((n, best, score(n, best)))
    return moved, gone


def recent(head: dict, days: int = RECENT_DAYS) -> list[dict]:
    """Entries dated within `days` of the newest one: the ones a new bullet may join."""
    newest = date.fromisoformat(head["releases"][0]["date"])
    return [r for r in head["releases"] if (newest - date.fromisoformat(r["date"])).days <= days]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=DEFAULT_BASE)
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[2]
    head = json.loads((root / RELEASES).read_text(encoding="utf-8"))
    base = json.loads(subprocess.run(["git", "show", f"{args.base}:{RELEASES}"], cwd=root, check=True,
                                     capture_output=True, text=True).stdout)
    moved, gone = compare(base, head)
    print(f"{moved} bullet(s) moved unchanged, {len(gone)} reworded or gone since {args.base}\n")
    for old, new, sc in sorted(gone, key=lambda g: g[2]):
        print(f"  was  {old}\n  now? {new}  ({sc:.0%} alike)\n")
    print(f"Entries from the last {RECENT_DAYS} days (a new bullet joins the one on its topic):")
    for r in recent(head):
        print(f"\n  {r['version']}  {r['title']}  ({len(r['notes'])} bullets)")
        for n in r["notes"]:
            print(f"    - {n[:110]}")


if __name__ == "__main__":
    main()
