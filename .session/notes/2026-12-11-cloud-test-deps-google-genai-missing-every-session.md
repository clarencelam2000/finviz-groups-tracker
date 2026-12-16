## 2026-12-11 — Cloud test deps (google-genai missing every session)

**Status:** safe to close.
- Root cause: cloud containers never installed requirements; `pip install -r requirements.txt` fails on Python 3.13 (old lxml/pandas pins). 11 `test_generate_ai.py` failures + 7 collection errors (pytz, playwright).
- Fix: added a setup script to the cloud environment that pip-installs the test deps unpinned. In-session: full suite (CI ignore list) 1462 passed. Unproven until the next fresh container.
- CLAUDE.md quick start now documents this and the manual fallback. CI (Python 3.12) unaffected, last 10 runs green.
- Next: confirm a fresh session runs `test_generate_ai.py` green with no manual install.
