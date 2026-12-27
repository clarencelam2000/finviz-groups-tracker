## 2026-12-27 — TimesFM rounds 1–3 study into the repo

Status: PR open, owner merge; nothing wired into the app.
What landed: `knowledge/timesfm-2026-12.md` (pitch, methodology, owner
words/corrections, next variations), `scripts/timesfm/` (round 1–3 VM +
analysis scripts, AGY prompts/outputs, run order), small results in
`knowledge/timesfm/`, findings-index + alpha-register rows, setup-ledger
rows 283–297, sprint tasks TIMESFM-CARD/DAY3/MIDTRADE/MARKET-GATE/
SIZING/DAILY-RUN, `tests/test_timesfm.py`.
Blockers: none. Merge order vs open PRs touching the same registers
(#735 ledger rows 283–287 especially) may need renumbering.
Next: owner reads the pitch; TIMESFM-DAILY-RUN (compute + licence route)
before anything reaches a trading screen.

Round 4 added 2026-12-27: `knowledge/timesfm-round4-2026-12.md` deep dive
(~14,700 words, beyond-R families + gaps, audit corrections),
`scripts/timesfm/round4/`, small results `knowledge/timesfm/*_round4*`,
findings/alpha rows, setup-ledger 298–305, sprint round-4 note.
Headline: mid-trade width +5R remaining R −3.76 → +0.22R monotonic.
Nothing wired; merge owner's.
