#!/usr/bin/env python3
"""Git merge drivers for the files every PR edits (MERGE-DRIVERS, 2026-12-16).

Why: after notes went one-file-per-PR (NOTES-PER-PR), the merges that still conflicted were
almost all "two PRs added a line at the same spot": `docs/releases.json` (both prepend an entry
or fold into the newest one, both set `current`), `docs/sw.js` (both bump CACHE from vN to
vN+1), and markdown tables/lists every PR appends to (`.session/SPRINT.md`, `docs/CLAUDE.md`,
README/CLAUDE.md constant rows). Nothing about those conflicts needs judgement, so these drivers
resolve them and leave anything else (both sides rewrote the same line) as a normal conflict.
Replay and numbers: `knowledge/investigations/merge-conflicts-2026-12-16.md`.

Wired by `.gitattributes` (which file uses which driver) and `install` below, which writes the
`merge.<name>.driver` entries into `.git/config` (git never reads driver commands from the repo,
so every clone runs `python3 scripts/dev/merge_drivers.py install` once; the SessionStart hook
does it in cloud sessions). With no driver
installed git falls back to its normal text merge, so nothing breaks for a clone without them.
GitHub's own merge button / "Update branch" ignore custom drivers: a PR that conflicts there is
fixed by merging default into the branch locally (`git merge origin/<default>`), where these run.

`python3 scripts/dev/merge_drivers.py sync` is the one command for "this PR has conflicts": it
installs the drivers, merges the default branch in, fixes an identical CACHE / version bump
(git merges two identical edits without asking a driver, so both PRs would keep v171), and runs
the release checks. It lists any file that still needs a hand merge.

Drivers (git calls `merge_drivers.py <kind> %O %A %B %P`; result goes in %A; exit 0 = clean):
  lines     3-way text merge; a conflict hunk where at most one side changed or removed base
            lines (the other only added) is resolved as: that side, then the other side's added
            lines. A hunk of markdown table rows is then matched row by row on the first cell,
            and a row both sides edited is merged word by word (the always-loaded CLAUDE.md
            rows run to 3,000+ characters and several PRs append to the same one). Both sides
            rewrote the same words → left as a conflict.
  releases  docs/releases.json: entries keyed as whole objects; ours' new or edited entries go
            on top of theirs (an entry both sides edited gets ours' bullets folded into theirs'),
            versions renumbered to sort above theirs, `current` = the newest version. Prints a
            warning when an entry or date passes the caps in tests/test_guide_releases.py.
  swcache   docs/sw.js: the rest of the file merged as `lines`; when both sides bumped
            `const CACHE = 'finviz-vN'` the result is max(N)+1, so it differs from what is live
            whichever side was deployed (true for rebase too, where ours/theirs swap).
"""
from __future__ import annotations

import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Marker length for the internal `git merge-file` call. Longer than git's default 7 so a line in
# a doc that quotes a conflict marker (e.g. this repo's OPS.md) is never mistaken for one.
INTERNAL_MARKER_SIZE = 23

# Caps mirrored from tests/test_guide_releases.py, only used for the warning printed after a
# releases.json merge (the test is the enforcement). Keep equal to the test's constants.
RELEASE_MAX_PER_DATE = 2
RELEASE_MAX_NOTES = 6

# `const CACHE = 'finviz-v170';` in docs/sw.js.
CACHE_RE = re.compile(r"^(const CACHE = ')([A-Za-z-]*?)(\d+)(';)[ \t]*$", re.M)

# The default branch `sync` merges in. Used only when `gh` can't say (no network/auth).
# TODO(D1): change with the default-branch rename (also tests.yml / deploy-workers.yml).
DEFAULT_BRANCH_FALLBACK = "claude/elegant-babbage-hlxnfy"
SW_PATH, RELEASES_PATH, INDEX_PATH = "docs/sw.js", "docs/releases.json", "docs/index.html"

# The driver table `install` writes into .git/config. name -> (description, kind).
DRIVERS = {
    "fvt-lines": ("finviz-groups-tracker: union of added lines", "lines"),
    "fvt-releases": ("finviz-groups-tracker: docs/releases.json entries", "releases"),
    "fvt-swcache": ("finviz-groups-tracker: docs/sw.js CACHE bump", "swcache"),
}


# ---------------------------------------------------------------------------- lines

def _git_merge_file(ours: str, base: str, theirs: str, marker_size: int = INTERNAL_MARKER_SIZE,
                    diff3: bool = True) -> tuple[str, int]:
    """3-way merge of three strings via `git merge-file -p`; returns (text, n_conflicts)."""
    with tempfile.TemporaryDirectory(prefix="fvt-merge-") as tmp:
        paths = []
        for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
            p = Path(tmp) / name
            p.write_bytes(text.encode("utf-8"))
            paths.append(str(p))
        cmd = ["git", "merge-file", "-p", f"--marker-size={marker_size}",
               "-L", "ours", "-L", "base", "-L", "theirs", *paths]
        if diff3:
            cmd.insert(3, "--diff3")
        r = subprocess.run(cmd, capture_output=True)  # bytes: keep CRLF and a missing final \n
    if r.returncode < 0 or r.returncode > 127:
        raise RuntimeError(f"git merge-file failed: {r.stderr.decode(errors='replace')}")
    return r.stdout.decode("utf-8"), r.returncode


def _added_blocks(base: list[str], side: list[str]) -> list[list[str]]:
    """Runs of lines `side` inserted or put in place of base lines, in order."""
    sm = difflib.SequenceMatcher(a=base, b=side, autojunk=False)
    return [side[j1:j2] for tag, _i1, _i2, j1, j2 in sm.get_opcodes()
            if tag in ("insert", "replace") and j2 > j1]


def _contains_run(lines: list[str], run: list[str]) -> bool:
    n = len(run)
    return any(lines[i:i + n] == run for i in range(len(lines) - n + 1))


def resolve_hunk(o: list[str], b: list[str], t: list[str]) -> list[str] | None:
    """One diff3 conflict hunk → merged lines, or None when both sides rewrote base lines.

    The side that dropped or changed a base line (or theirs, when neither did) is kept whole;
    each run of lines the other side added follows it, unless the same run is already there
    (both sides added it). Runs, not single lines, so a second table's `| --- |` header or a
    blank line is never mistaken for a duplicate.
    """
    o_keeps_base = _contains_all(o, b)
    t_keeps_base = _contains_all(t, b)
    if not (o_keeps_base or t_keeps_base):
        return None
    first, other = (o, t) if not o_keeps_base else (t, o)
    runs = _added_blocks(b, other)
    if _deletes_lines(b, first) and any(ln[:1] in (" ", "\t") for run in runs for ln in run):
        # `first` removed base lines (e.g. moved a task to Done) and `other` added indented
        # lines, likely under one of them: re-attaching them would be a guess.
        return None
    out = list(first)
    for run in runs:
        if not _contains_run(out, run):
            out.extend(run)
    return out


def _deletes_lines(base: list[str], side: list[str]) -> bool:
    """True when `side` removed base lines outright (not replaced them with others)."""
    sm = difflib.SequenceMatcher(a=base, b=side, autojunk=False)
    return any(tag == "delete" for tag, *_ in sm.get_opcodes())


def _contains_all(side: list[str], base: list[str]) -> bool:
    """True when `side` kept every base line, in order (it only added lines)."""
    sm = difflib.SequenceMatcher(a=base, b=side, autojunk=False)
    return all(tag in ("equal", "insert") for tag, *_ in sm.get_opcodes())


# A markdown table row and its first cell: `| key | ...`.
ROW_KEY_RE = re.compile(r"^\|\s*([^|]*?)\s*\|")
# Word-level tokens for merging two edits to one long row: words and the whitespace between.
TOKEN_RE = re.compile(r"\S+|\s+")


def _merge_row(o: str, b: str, t: str) -> str | None:
    """Three versions of one table row (no newline) → merged row, word by word, or None."""
    if o == b or o == t:
        return t
    if t == b:
        return o
    tok = lambda s: "".join(x + "\n" for x in TOKEN_RE.findall(s))  # noqa: E731
    text, n = merge_lines(tok(o), tok(b), tok(t), _rows=False)
    return None if n else text.replace("\n", "")


def resolve_rows(o: list[str], b: list[str], t: list[str]) -> list[str] | None:
    """A hunk of markdown table rows both sides edited → rows matched by first cell and merged.

    A row edited on one side takes that edit; a row edited on both is merged word by word
    (both appended text: both kept; both rewrote the same words: None). Rows one side added
    keep their place after the row that preceded them. Any line that isn't a table row, a
    repeated key, or a row deleted on one side and edited on the other → None (hand merge).
    """
    sides = []
    for lines in (o, b, t):
        rows: dict[str, str] = {}
        order: list[str] = []
        for line in lines:
            m = ROW_KEY_RE.match(line)
            if not m or not line.endswith("\n") or m.group(1) in rows:
                return None
            rows[m.group(1)] = line[:-1]
            order.append(m.group(1))
        sides.append((rows, order))
    (orow, oord), (brow, _), (trow, tord) = sides
    out: list[tuple[str, str]] = []
    for k in tord:
        if k in brow and k in orow:
            row = _merge_row(orow[k], brow[k], trow[k])
        elif k in brow:  # ours deleted it
            if trow[k] != brow[k]:
                return None
            continue
        elif k in orow and orow[k] != trow[k]:  # both added the same key, differently
            row = _merge_row(orow[k], "", trow[k])
        else:
            row = trow[k]
        if row is None:
            return None
        out.append((k, row))
    have = {k for k, _ in out}
    for i, k in enumerate(oord):
        if k in have:
            continue
        if k in brow:  # theirs deleted it
            if orow[k] != brow[k]:
                return None
            continue
        prev = next((p for p in reversed(oord[:i]) if p in have), None)
        at = next((j + 1 for j, (kk, _) in enumerate(out) if kk == prev), len(out)) \
            if prev is not None else 0
        out.insert(at, (k, orow[k]))
        have.add(k)
    return [row + "\n" for _, row in out]


def merge_lines(ours: str, base: str, theirs: str, path: str = "file",
                _rows: bool = True) -> tuple[str, int]:
    """3-way merge with additive hunks resolved. Returns (text, unresolved hunk count).

    Unresolved hunks are written back with git's usual 7-character markers.
    """
    text, n = _git_merge_file(ours, base, theirs)
    if n == 0:
        return text, 0
    m = "<" * INTERNAL_MARKER_SIZE, "|" * INTERNAL_MARKER_SIZE, "=" * INTERNAL_MARKER_SIZE, \
        ">" * INTERNAL_MARKER_SIZE
    out: list[str] = []
    unresolved = 0
    state = None
    o: list[str] = []
    b: list[str] = []
    t: list[str] = []
    for line in text.splitlines(keepends=True):
        bare = line.rstrip("\r\n")
        if state is None and (bare.startswith(m[0] + " ") or bare == m[0]):
            state, o, b, t = "o", [], [], []
        elif state == "o" and (bare.startswith(m[1] + " ") or bare == m[1]):
            state = "b"
        elif state in ("o", "b") and bare == m[2]:
            state = "t"
        elif state == "t" and (bare.startswith(m[3] + " ") or bare == m[3]):
            merged = resolve_hunk(o, b, t)
            if merged is None and _rows:
                merged = resolve_rows(o, b, t)
            if merged is None:
                unresolved += 1
                out.append(f"<<<<<<< ours ({path})\n")
                out.extend(_ensure_nl(o))
                out.append("=======\n")
                out.extend(_ensure_nl(t))
                out.append(f">>>>>>> theirs ({path})\n")
            else:
                if out and merged and not out[-1].endswith("\n"):
                    out[-1] += "\n"
                # A side's last line can lack "\n" at end of file; only the final line may.
                out.extend([ln if ln.endswith("\n") else ln + "\n" for ln in merged[:-1]]
                           + merged[-1:])
            state = None
        elif state == "o":
            o.append(line)
        elif state == "b":
            b.append(line)
        elif state == "t":
            t.append(line)
        else:
            out.append(line)
    if state is not None:  # malformed output: give up and hand back git's own result
        raise RuntimeError("unterminated conflict hunk from git merge-file")
    return "".join(out), unresolved


def _ensure_nl(lines: list[str]) -> list[str]:
    if lines and not lines[-1].endswith("\n"):
        return lines[:-1] + [lines[-1] + "\n"]
    return lines


# ---------------------------------------------------------------------------- releases.json

def _vkey(version: str) -> tuple[int, ...]:
    """'2026.12.16.5' → (2026, 12, 16, 5); '2026.12.16' → (2026, 12, 16, 0)."""
    parts = [int(p) for p in str(version).split(".")]
    while len(parts) < 4:
        parts.append(0)
    return tuple(parts)


def _vnext(version: str) -> str:
    """Next same-day version: '2026.12.16' → '2026.12.16.2', '2026.12.16.5' → '2026.12.16.6'."""
    y, mo, d, n = _vkey(version)
    return f"{y}.{mo:02d}.{d:02d}.{max(n, 1) + 1}"


def _canon(e) -> str:
    return json.dumps(e, sort_keys=True, ensure_ascii=False)


def _descends(entry: dict, candidates: list[dict]) -> dict | None:
    """The base entry `entry` was edited from: most shared bullets, else same title."""
    best, best_score = None, 0
    notes = set(entry.get("notes") or [])
    for c in candidates:
        score = 2 * len(notes & set(c.get("notes") or [])) + (c.get("title") == entry.get("title"))
        if score > best_score:
            best, best_score = c, score
    return best


def _fold(o: dict, b: dict, t: dict) -> dict:
    """Entry both sides edited from base entry b: theirs' version plus ours' changes."""
    merged = dict(t)
    for key in set(o) | set(b) | set(t):
        if key == "notes":
            continue
        if o.get(key) != b.get(key) and t.get(key) == b.get(key):
            if key in o:
                merged[key] = o[key]
            else:
                merged.pop(key, None)
    b_notes, o_notes = b.get("notes") or [], o.get("notes") or []
    notes = [n for n in t.get("notes") or [] if n not in b_notes or n in o_notes]
    notes += [n for n in o_notes if n not in b_notes and n not in notes]
    merged["notes"] = notes
    return merged


def merge_releases(ours: str, base: str, theirs: str) -> tuple[str, list[str]]:
    """Merge three releases.json texts. Returns (text, warnings). Raises ValueError on bad JSON.

    Ours' entries are of three kinds (each compared with base as a whole object):
    - new (no base entry it came from): goes on top, renumbered above everything in theirs;
    - folded (edited from a base entry AND given a new version, the What's New "fold into the
      newest entry" rule): on top if that base entry is still theirs' newest or the fold is
      dated as late as theirs' newest (hand merge 59f42822), else edited in place with its old
      version and theirs' newest entry gets the next version, so the dot still fires (hand
      merge ed215c3b);
    - quiet edit (same version, e.g. a typo): edited in place.
    An entry theirs also edited gets ours' changes folded into theirs' copy, with a warning.
    An entry theirs already has (same object, or same title with theirs' bullets a subset) is
    not added twice: a branch that went on after its PR was squash-merged.
    Meant for merges (`sync`); in a rebase ours/theirs swap, so the upstream's entry would go on
    top. Content and a rising `current` hold either way.
    """
    O, B, T = (json.loads(s) for s in (ours, base, theirs))
    ob, bb, tb = (list(d.get("releases") or []) for d in (O, B, T))
    canon_b = {_canon(e) for e in bb}
    canon_o = {_canon(e) for e in ob}
    canon_t = {_canon(e) for e in tb}
    o_new = [e for e in ob if _canon(e) not in canon_b]
    t_new = [e for e in tb if _canon(e) not in canon_b]
    o_gone = [e for e in bb if _canon(e) not in canon_o]  # base entries ours edited or dropped
    t_gone = [e for e in bb if _canon(e) not in canon_t]
    t_gone_keys = {_canon(e) for e in t_gone}
    warnings: list[str] = []

    result = list(tb)
    top: list[dict] = []
    bump_newest = False
    placed_src: set[str] = set()
    for e in o_new:
        if _canon(e) in canon_t:  # theirs already has it (a squash-merged or stacked PR)
            continue
        twin = next((x for x in t_new if x.get("title") == e.get("title")
                     and set(x.get("notes") or []) <= set(e.get("notes") or [])), None)
        if twin is not None and twin in result:
            # Ours kept adding to an entry theirs already shipped: add ours' bullets in place.
            i = result.index(twin)
            notes = list(twin.get("notes") or [])
            notes += [n for n in e.get("notes") or [] if n not in notes]
            result[i] = dict(twin, notes=notes)
            bump_newest = bump_newest or notes != list(twin.get("notes") or [])
            if i == 0 and bump_newest:
                top.append(result.pop(0))
                bump_newest = False
            continue
        src = _descends(e, [x for x in o_gone if _canon(x) not in placed_src])
        if src is None:
            top.append(e)
            continue
        placed_src.add(_canon(src))
        folded = e.get("version") != src.get("version")
        # Where theirs keeps that base entry: unchanged, or theirs' own edit of it.
        slot = next((i for i, x in enumerate(result) if _canon(x) == _canon(src)), None)
        if slot is None and _canon(src) in t_gone_keys:
            t_edit = _descends(src, t_new)
            slot = next((i for i, x in enumerate(result) if x is t_edit), None)
            if slot is not None:
                warnings.append(f"both sides edited the entry '{src.get('title')}': "
                                "check its title and bullets")
                e = _fold(e, src, result[slot])
                e["version"] = result[slot].get("version")
                e["date"] = result[slot].get("date")
        if slot is None:  # theirs dropped it (rolled up): keep ours' text as a new entry
            top.append(e)
            continue
        # A fold goes on top when its base entry is still theirs' newest, or when it is dated
        # as late as theirs' newest (a fold made today stays the newest news). An older fold
        # into an entry theirs has since covered is edited in place.
        newest_date = result[0].get("date", "") if result else ""
        if folded and (slot == 0 or e.get("date", "") >= newest_date):
            result.pop(slot)
            top.append(e)
            continue
        if folded:
            e = dict(e, version=result[slot].get("version", src.get("version")),
                     date=result[slot].get("date", src.get("date")))
            bump_newest = True
        result[slot] = e
    # Base entries ours dropped (a roll-up) that theirs left unchanged go too.
    for x in o_gone:
        if _canon(x) not in placed_src:
            result = [r for r in result if _canon(r) != _canon(x)]

    # Every version on either side so far; ours' top entries must sort above all of them.
    seen = [x.get("version") for x in tb + bb if x.get("version")]
    floor_v = max(seen, key=_vkey) if seen else None
    if bump_newest and not top and result:
        result[0] = dict(result[0], version=_vnext(floor_v or result[0]["version"]))
    for e in reversed(top):  # oldest first
        if floor_v is not None and _vkey(e.get("version", "0")) <= _vkey(floor_v):
            e["version"] = _vnext(floor_v)
            y, mo, d, _ = _vkey(e["version"])
            e["date"] = f"{y}-{mo:02d}-{d:02d}"
        floor_v = e.get("version", floor_v)
    releases = top + result

    merged = dict(T)
    for key in set(O) | set(B):
        if key in ("releases", "current"):
            continue
        if O.get(key) != B.get(key) and T.get(key) == B.get(key):
            if key in O:
                merged[key] = O[key]
            else:
                merged.pop(key, None)
    merged["releases"] = releases
    if releases and "version" in releases[0]:
        merged["current"] = releases[0]["version"]
    ordered = {"current": merged.pop("current")} if "current" in merged else {}
    ordered.update(merged)

    per_date: dict[str, int] = {}
    for e in releases:
        per_date[e.get("date", "")] = per_date.get(e.get("date", ""), 0) + 1
    for e in top + [r for r in result if _canon(r) not in canon_t]:
        if len(e.get("notes") or []) > RELEASE_MAX_NOTES:
            warnings.append(f"entry {e.get('version')} has {len(e['notes'])} bullets "
                            f"(max {RELEASE_MAX_NOTES}): merge or trim bullets")
    for e in top:
        n = per_date.get(e.get("date", ""), 0)
        if n > RELEASE_MAX_PER_DATE:
            warnings.append(f"{n} entries dated {e.get('date')} (max {RELEASE_MAX_PER_DATE}): "
                            "fold the newest into the one below it")
    return json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", list(dict.fromkeys(warnings))


# ---------------------------------------------------------------------------- sw.js

def merge_swcache(ours: str, base: str, theirs: str, path: str = "docs/sw.js") -> tuple[str, int]:
    """Merge sw.js: CACHE line handled by number, the rest as `lines`."""
    found = [CACHE_RE.search(s) for s in (ours, base, theirs)]
    if not all(found):
        return merge_lines(ours, base, theirs, path)
    mo, mb, mt = found
    no, nb, nt = (int(x.group(3)) for x in found)
    placeholder = "const CACHE = '@@FVT_CACHE@@';"
    texts = [CACHE_RE.sub(placeholder, s, count=1) for s in (ours, base, theirs)]
    text, unresolved = merge_lines(*texts, path)
    if no == nb:
        num, prefix = nt, mt.group(2)
    elif nt == nb:
        num, prefix = no, mo.group(2)
    else:
        num, prefix = max(no, nt) + 1, mt.group(2)
    return text.replace(placeholder, f"const CACHE = '{prefix}{num}';", 1), unresolved


# ---------------------------------------------------------------------------- CLI

def run_driver(kind: str, base_p: str, ours_p: str, theirs_p: str, path: str) -> int:
    read = lambda p: Path(p).read_bytes().decode("utf-8")  # noqa: E731
    ours, base, theirs = read(ours_p), read(base_p), read(theirs_p)
    if kind == "releases":
        try:
            text, warnings = merge_releases(ours, base, theirs)
        except (ValueError, KeyError, TypeError) as exc:
            print(f"merge_drivers: {path}: not mergeable as JSON ({exc}); text merge",
                  file=sys.stderr)
            text, unresolved = merge_lines(ours, base, theirs, path)
            Path(ours_p).write_bytes(text.encode("utf-8"))
            return 1 if unresolved else 0
        Path(ours_p).write_bytes(text.encode("utf-8"))
        print(f"merge_drivers: {path}: merged entries, current = "
              f"{json.loads(text).get('current')}", file=sys.stderr)
        for w in warnings:
            print(f"merge_drivers: {path}: WARNING {w}", file=sys.stderr)
        return 0
    if kind == "swcache":
        text, unresolved = merge_swcache(ours, base, theirs, path)
    elif kind == "lines":
        text, unresolved = merge_lines(ours, base, theirs, path)
    else:
        print(f"merge_drivers: unknown driver kind {kind!r}", file=sys.stderr)
        return 2
    Path(ours_p).write_bytes(text.encode("utf-8"))
    if unresolved:
        print(f"merge_drivers: {path}: {unresolved} hunk(s) need a hand merge "
              "(both sides rewrote the same lines)", file=sys.stderr)
    return 1 if unresolved else 0


def install(repo: Path) -> None:
    """Install the drivers into this clone (idempotent; the SessionStart hook reruns it).

    - copies this script to .git/fvt-merge-drivers.py and points merge.<name>.driver at that
      copy, so the drivers still run while an older branch without scripts/dev/ is checked out;
    - copies .gitattributes' merge lines to .git/info/attributes, because git reads attributes
      from the checked-out branch: merging default into a branch cut before this file existed
      would otherwise use the plain text merge.
    """
    # The common dir, not --absolute-git-dir: in a worktree that is .git/worktrees/<name>,
    # which disappears with the worktree while the shared config would still point there.
    common = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
                            capture_output=True, text=True, check=True).stdout.strip()
    git_dir = (Path(repo) / common).resolve() if not Path(common).is_absolute() else Path(common)
    target = git_dir / "fvt-merge-drivers.py"
    if Path(__file__).resolve() != target.resolve():
        shutil.copyfile(Path(__file__).resolve(), target)
    for name, (desc, kind) in DRIVERS.items():
        # %O base, %A ours (result is written here), %B theirs, %P path in the repo.
        # Fail safe: with the copy or python3 missing, fall back to git's own marker merge so
        # %A never ends up holding only ours with no markers (review of PR #577).
        cmd = (f'sh -c \'if [ -f "$0" ] && command -v python3 >/dev/null; then '
               f'exec python3 "$0" {kind} "$@"; else '
               f'exec git merge-file -L ours -L base -L theirs "$2" "$1" "$3"; fi\' '
               f'"{target}" %O %A %B %P')
        subprocess.run(["git", "-C", str(repo), "config", f"merge.{name}.name", desc], check=True)
        subprocess.run(["git", "-C", str(repo), "config", f"merge.{name}.driver", cmd],
                       check=True)
    # Which attribute lines to install: the checked-out .gitattributes if it names the drivers,
    # else the default branch's (an older branch is checked out). If the default branch no
    # longer names them, the block is removed, so dropping the lines from the repo turns the
    # drivers off in every clone at its next install.
    attrs_src = Path(repo) / ".gitattributes"
    text = attrs_src.read_text(encoding="utf-8") if attrs_src.exists() else ""
    if "merge=fvt-" not in text:
        r = subprocess.run(["git", "-C", str(repo), "show",
                            f"origin/{DEFAULT_BRANCH_FALLBACK}:.gitattributes"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            # Default has no .gitattributes at all (e.g. before this change merged): nothing
            # says "off", so keep whatever an earlier install wrote.
            print(f"merge_drivers: installed {', '.join(DRIVERS)} (kept .git/info/attributes)")
            return
        text = r.stdout
    begin, end = "# fvt-merge-drivers begin", "# fvt-merge-drivers end"
    lines = [ln for ln in text.splitlines()
             if "merge=" in ln and not ln.lstrip().startswith("#")] \
        if "merge=fvt-" in text else []
    info = git_dir / "info" / "attributes"
    info.parent.mkdir(parents=True, exist_ok=True)
    kept, inside = [], False
    for ln in (info.read_text(encoding="utf-8").splitlines() if info.exists() else []):
        if ln == begin:
            inside = True
        elif ln == end:
            inside = False
        elif not inside:
            kept.append(ln)
    block = [begin, *lines, end] if lines else []
    info.write_text("\n".join(kept + block) + ("\n" if kept or block else ""), encoding="utf-8")
    print(f"merge_drivers: installed {', '.join(DRIVERS)} ({len(lines)} attribute lines)")


def _sh(*cmd: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(list(cmd), capture_output=True, text=True, check=check)


def _default_branch() -> str:
    r = _sh("gh", "api", "repos/{owner}/{repo}", "--jq", ".default_branch")
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else DEFAULT_BRANCH_FALLBACK


def bump_above(head_sw: str, head_rel: str, base_sw: str, base_rel: str) -> tuple[str, str, list[str]]:
    """The fix for two PRs that bumped to the same number (a clean merge, no driver call):
    CACHE and releases `current` set just above the default branch's. Returns new texts + notes."""
    notes = []
    mh, mb = CACHE_RE.search(head_sw), CACHE_RE.search(base_sw)
    if mh and mb and int(mh.group(3)) <= int(mb.group(3)):
        n = int(mb.group(3)) + 1
        head_sw = CACHE_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{n}{m.group(4)}", head_sw, 1)
        notes.append(f"{SW_PATH}: CACHE {mh.group(3)} → {n} (default is at {mb.group(3)})")
    H, Bd = json.loads(head_rel), json.loads(base_rel)
    ch, cb = H.get("current"), Bd.get("current")
    if ch and cb and H.get("releases") and _vkey(ch) <= _vkey(cb):
        top = H["releases"][0]
        top["version"] = _vnext(cb) if _vkey(top.get("version", ch)) <= _vkey(cb) else top["version"]
        y, mo, d, _ = _vkey(top["version"])
        top["date"] = f"{y}-{mo:02d}-{d:02d}"
        H = {"current": top["version"], **{k: v for k, v in H.items() if k != "current"}}
        head_rel = json.dumps(H, indent=2, ensure_ascii=False) + "\n"
        notes.append(f"{RELEASES_PATH}: newest entry {ch} → {top['version']} (default is at {cb})")
    return head_sw, head_rel, notes


def sync() -> int:
    """Merge the default branch into this branch with the drivers, then check the release surface.

    One command for "this PR has conflicts": fetch, merge, auto-fix an identical CACHE/version
    bump, run tests/test_guide_releases.py and check_pr_guards.py. Commits nothing it can't
    explain; stops with the list of files that still need a hand merge.
    """
    top = Path(_sh("git", "rev-parse", "--show-toplevel", check=True).stdout.strip())
    os.chdir(top)
    if _sh("git", "status", "--porcelain", "--untracked-files=no").stdout.strip():
        print("sync: commit or stash your changes first")
        return 2
    install(top)
    branch = _default_branch()
    ref = f"origin/{branch}"
    f = _sh("git", "fetch", "origin", branch)
    if f.returncode:
        print(f"sync: git fetch failed:\n{f.stderr}")
        return 2
    pre = _sh("git", "rev-parse", "HEAD", check=True).stdout.strip()
    mbase = _sh("git", "merge-base", pre, ref).stdout.strip()
    # Only bump what the PR itself bumped: a no-release PR keeps default's numbers.
    pr_changed = {p for p in (SW_PATH, RELEASES_PATH)
                  if mbase and _sh("git", "diff", "--quiet", mbase, pre, "--", p).returncode}
    m = subprocess.run(["git", "merge", "--no-edit", ref], text=True)
    left = _sh("git", "diff", "--name-only", "--diff-filter=U").stdout.split()
    if left:
        print("sync: still conflicted (a hand merge; the rest is merged and staged):")
        for p in left:
            print(f"  {p}")
        print("Fix them, `git add` them, `git commit --no-edit`, then run sync again.")
        return 1
    if m.returncode:
        return m.returncode
    # Identical bumps merge cleanly and keep the number already live; push them above default.
    if pr_changed == {SW_PATH, RELEASES_PATH} and \
            _sh("git", "diff", "--quiet", ref, "--", INDEX_PATH).returncode:
        head_sw, head_rel = Path(SW_PATH).read_text(), Path(RELEASES_PATH).read_text()
        base_sw = _sh("git", "show", f"{ref}:{SW_PATH}").stdout
        base_rel = _sh("git", "show", f"{ref}:{RELEASES_PATH}").stdout
        if base_sw and base_rel:
            new_sw, new_rel, notes = bump_above(head_sw, head_rel, base_sw, base_rel)
            if notes:
                Path(SW_PATH).write_text(new_sw)
                Path(RELEASES_PATH).write_text(new_rel)
                _sh("git", "add", SW_PATH, RELEASES_PATH, check=True)
                _sh("git", "commit", "-q", "-m", "chore: release numbers above default after sync",
                    "-m", "\n".join(notes), check=True)
                for n in notes:
                    print(f"sync: {n} (committed)")
    t = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_guide_releases.py"],
                       text=True, capture_output=True)
    print("sync: tests/test_guide_releases.py " + ("passed" if t.returncode == 0 else
                                                   "FAILED:\n" + t.stdout[-2000:]))
    g = _sh(sys.executable, "scripts/check_pr_guards.py", "--base", ref)
    print("sync: " + (g.stdout.strip() or g.stderr.strip()))
    return 0 if t.returncode == 0 and g.returncode == 0 else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["sync"]:
        return sync()
    if len(argv) >= 1 and argv[0] == "install":
        install(Path(argv[1]) if len(argv) > 1 else Path.cwd())
        return 0
    if len(argv) == 5 and argv[0] in ("lines", "releases", "swcache"):
        try:
            return run_driver(*argv)
        except Exception as exc:  # never leave %A holding only ours with no markers
            print(f"merge_drivers: {argv[4]}: driver failed ({exc}); plain text merge",
                  file=sys.stderr)
            _kind, base_p, ours_p, theirs_p, _path = argv
            read = lambda p: Path(p).read_bytes().decode("utf-8")  # noqa: E731
            text, n = _git_merge_file(read(ours_p), read(base_p), read(theirs_p),
                                      marker_size=7, diff3=False)
            Path(ours_p).write_bytes(text.encode("utf-8"))
            return 1 if n else 0
    if len(argv) >= 4 and argv[0] in ("lines", "releases", "swcache"):
        # Called as a driver with the wrong arguments: still leave git's markers in %A.
        _kind, base_p, ours_p, theirs_p = argv[:4]
        rd = lambda p: Path(p).read_bytes().decode("utf-8")  # noqa: E731
        text, n = _git_merge_file(rd(ours_p), rd(base_p), rd(theirs_p), marker_size=7, diff3=False)
        Path(ours_p).write_bytes(text.encode("utf-8"))
        return 1
    print(__doc__, file=sys.stderr)
    print("usage: merge_drivers.py sync | install [repo] | "
          "<lines|releases|swcache> BASE OURS THEIRS PATH",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
