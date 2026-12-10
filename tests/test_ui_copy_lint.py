"""REPO-GUARDS-6: banned-phrase lint on app copy (owner directive 2026-12-05).

The app shows facts, not trading advice: no sizing, stop or entry instructions in UI copy,
tooltips, GUIDE entries or release notes (root CLAUDE.md § "The app shows facts, not advice").
This only catches the obvious phrasings; subtle cases stay with review. Patterns are
multi-word on purpose so JavaScript identifiers like `skip` or `size` never match.

If a phrase is a false positive (e.g. quoting the rule itself), reword it; don't widen ALLOWED
without the owner's say-so.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FILES = ["docs/index.html", "docs/releases.json"]

# Advice phrasings the owner has called "overreach". Case-insensitive.
BANNED = [
    r"\bsize (it )?(down|up)\b",
    r"\b(smaller|reduce[ds]?|cut|half) (your )?(position )?size\b",
    r"\bfewer shares\b",
    r"\b(use|set|place|give it) an? (wider|tighter|looser) stop\b",
    r"\b(wider|tighter) stop (is|would be) (better|safer)\b",
    r"\bskip (this|it|these|that) (name|trade|setup|pick)s?\b",
    r"\bget chopped\b",
    r"\b(you )?should (buy|sell|enter|exit|trim|add)\b",
    r"\b(don'?t|do not|avoid) (buy|buying|chas(e|ing)|enter|entering)\b",
    r"\bconsider (buying|selling|trimming|adding|exiting)\b",
    r"\b(good|bad) (entry|time to buy)\b",
]
ALLOWED: set = set()  # exact matched strings the owner has approved


def _hits(text):
    out = []
    for pat in BANNED:
        for m in re.finditer(pat, text, re.I):
            if m.group(0).lower() not in ALLOWED:
                line = text.count("\n", 0, m.start()) + 1
                out.append(f"line {line}: {m.group(0)!r}")
    return out


@pytest.mark.parametrize("rel", FILES)
def test_no_advice_phrases_in_app_copy(rel):
    hits = _hits((ROOT / rel).read_text(encoding="utf-8"))
    assert hits == [], f"{rel}: advice-style copy (see CLAUDE.md, facts not advice): {hits}"


@pytest.mark.parametrize("phrase", [
    "Size down on this one", "use a wider stop", "buy fewer shares", "skip this setup",
    "tight entries get chopped", "You should buy the open", "don't chase it", "consider trimming",
])
def test_lint_catches_the_owner_examples(phrase):
    assert _hits(phrase)


@pytest.mark.parametrize("phrase", [
    "if (skip) return;", "fontSize", "Stop: 12.40", "position size", "Trim at 7 ATR (engine rule)",
])
def test_lint_ignores_code_and_facts(phrase):
    assert _hits(phrase) == []
