# Reviewers' scripts, as they ran them (2026-12-25)

- `rebuild_signals.py` → `rebuild_account.py` → `rebuild_sensitivity.py`: reviewer 1's rebuild of the washout basket from the written rule, on the same price panel, without reading `scripts/early_leaders_hold/`.
- `break_t1.py` … `break_t6.py`: reviewer 2's attempts to break it (look-ahead check, sweep of switches, walk-forward, leave one washout out, shifted switches, entry result by year).

They read `/tmp/el` (the built panel) and `/tmp/rev1`, `/tmp/rev2` scratch paths; change those at the top to rerun. Results: § Reviews in `../../early-leaders-hold-2026-12.md`.
