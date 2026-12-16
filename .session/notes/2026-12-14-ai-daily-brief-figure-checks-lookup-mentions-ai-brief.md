## 2026-12-14 — AI daily brief, figure checks, Lookup mentions (AI-BRIEF)

**Status:** PR open (owner merges). Safe to close once it merges.

**Owner ask:** improve the AI integrations (AI tab and maybe other tabs), autonomously.

**Found on the live AI tab:** cards are metric soup ("momentum_score 0.82"), the AI never saw SPY, breadth or the picks, and the group-chip linkify broke words ("Financial ›s"). A number check over the last 10 debug captures: 1,940 figures, 28 not in the prompt, almost all "500" (S&P 500) and thresholds; one real miss (0.467 on 12-02).

**Landed (one PR, no CSV change):**
- `scripts/ai_brief.py` (new): inputs for a `brief` task — tape (Python port of `computeTapeSeries`, parity-tested on the real benchmark file), SPY/QQQ rows, participation (member-weighted, vs 5 sessions earlier), Rotation top 14 + sustained leaders with sector and pick counts, Focus clusters via `replay_picks.replay(..., as_of=run date)`, Watch facts (earnings ≤10d, >3 ATR above 50MA). Checks: `figure_check` (every field), `brief_problems` (5 labels, figures, advice words).
- `generate_ai.py`: `brief` is the first TASK_SPEC (industry only); failed check → one retry, keep the better answer; `checks.<field>` and `signatures.<field>` stored; a rerun reuses any field whose prompt is unchanged (no call). Fixed: a resumed run overwrote provenance/captures with only the new fields.
- `generate_ai.yml` also runs after **Daily Picks Scrape** (picks land after the EOD AI run) — only `brief` regenerates.
- PWA: Daily brief card on top of the AI tab (labels open Today / Strength-participation / Momentum / Picks; tickers open Lookup), figure-check chips on brief/note/briefing cards, Lookup "In the AI notes" card for groups, chip linkify whole-word fix, share text leads with the brief. Guide entries `ai_brief`, `ai_figure_check` (+ moaty-metrics). Release folded into 12-14 (now 2026.12.14.3), sw v141.
- Docs: README (AI daily brief table, MAX_API_CALLS note), scripts/CLAUDE.md § AI daily brief, docs/CLAUDE.md § AI tab brief, root CLAUDE.md key-scripts row.
- Tests: `test_ai_brief.py` (18), `test_pwa_ai_brief.py` (3 Node + 3 Playwright), `test_generate_ai.py` (+5), prompt snapshot `brief_industry.txt` reading frozen `tests/fixtures/ai/brief_data/` with Focus replay stubbed. 1,635 non-browser + 175 browser tests pass; Streamlit lookback test can't start in the sandbox (same on base). Smoke: all clear.
- Spend: ~$0.02 of Gemini (owner's Vertex key) on real test calls; local run outputs reverted, nothing committed under data/.

Preview for the owner: https://claude.ai/artifact/CY61cN7aGQauTGEx2bFPCj (source `planning/mocks/ai-brief-2026-12-14/`).

**Next:** AI-BRIEF-LIVE (check first live brief + the picks rerun logs 1 call), AI-TASKS-TRADER (owner taste: which old cards to keep / feed them the brief's context), AI-FIGCHECK-ALERT.
