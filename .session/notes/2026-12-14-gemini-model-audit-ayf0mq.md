
## 2026-12-14 — Gemini model and cost audit (AI-MODEL-AUDIT)

**Status:** safe to close once the PR merges. No model change was made, on purpose.

**What landed:**
- A live test on 2026-12-11 data: all 10 daily prompts sent to 3.8 Flash, 4 Hydrogen, 3.5 Flash-Lite and 4 Carbon on Vertex, about $0.20 of calls. All four answered with correct numbers. Hydrogen costs 2.2× as much as 3.8 Flash at January prices because it uses about 10× the thinking tokens at `low`, and its answers read the same. Flash-Lite is cheaper but its brief is weaker.
- Recommendation: stay on `gemini-3.8-flash`. The cost goes from about $0.75 to $1.50 a month on 2027-01-01, a rise `ai_cost.PRICING` already accounts for.
- `ai_cost.PRICING` now prices Hydrogen, Carbon and 3.5 Flash-Lite, with tests. The reusable `scripts/dev/ai_model_bakeoff.py` was added. Write-up in `knowledge/ai-model-audit-2026-12.md`; owner page at https://claude.ai/artifact/R7vKB5Ta7ufhhZ9mMdFJjh.

**Next:** AI-FLEX: check whether Vertex has the half-price Flex tier.
