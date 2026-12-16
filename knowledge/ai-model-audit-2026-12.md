# Gemini model audit — 2026-12-14 (AI-MODEL-AUDIT)

**Decision recommended: stay on `gemini-3.8-flash` at `THINKING_LEVEL="low"`.** Owner page: https://claude.ai/artifact/R7vKB5Ta7ufhhZ9mMdFJjh (source `planning/mocks/ai-model-audit-2026-12.html`).

## Lineup (AI Studio pricing pages, read 2026-12-14; Vertex page could not be read)
| Model | Status | $/1M in / out | Notes |
|---|---|---|---|
| gemini-3.8-flash (ours) | Stable | 0.75 / 3.75 → **1.50 / 7.50 from 2027-01-01** | thinking low/medium/high |
| gemini-4-hydrogen | Stable, GA 2026-11-12 | 1.50 / 7.50 | thinking low…xhigh; free tier; Batch/Flex 0.75/3.75 |
| gemini-4-carbon | Stable | 4.00 / 20.00 (was 2/10 until 2026-11-30) | no free tier |
| gemini-4-argon | Deprecated 2026-12-15 → routes to Carbon | — | not used |
| gemini-3.5-flash-lite | Stable | 0.30 / 2.50 | |
| gemini-3.1-flash-lite | Stable | 0.25 / 1.50 | not tested |
All four tested models answered on our Vertex express key (`GOOGLE_API_KEY`).

## Live side-by-side (2026-12-11 data, all 10 TASK_SPECS calls, one run each)
| Model | prompt / out / thinking tok | $/run now | $/run Jan | 10-call time | unmatched figures | brief_problems |
|---|---|---|---|---|---|---|
| 3.8 Flash | 7,705 / 2,740 / 665 | 0.0185 | 0.0371 | 103 s | 1 / 193 | none |
| 4 Hydrogen | 7,951 / 2,792 / 6,625 | 0.0826 | 0.0826 | 127 s | 1 / 246 | none |
| 3.5 Flash-Lite | 7,705 / 2,190 / 1,861 | 0.0124 | 0.0124 | 54 s | 0 / 160 | none |
| 4 Carbon | 7,549 / 2,928 / (not reported) | 0.0888 | 0.0888 | 142 s | 0 / 246 | none (1 call dropped: server disconnect) |

Reading the briefs side by side: 3.8, Hydrogen and Carbon all say the same thing. Hydrogen adds per-group counts. Flash-Lite missed the Communication Services rotation story and wrote an awkward Watch line.

**Why Hydrogen costs more at the same list price as 3.8 Flash's Jan rate:** at `low` it used ~10× the thinking tokens, and thinking is billed as output.

## Monthly cost (December real spend $0.32 over 24 runs ≈ $0.75/month at intro prices, scaled by the full-run ratios above)
3.8 Flash: $0.75 now → **$1.50 from Jan** (cliff already in `ai_cost.PRICING`). Hydrogen: ~$3.35. Carbon: ~$3.60. Flash-Lite: ~$0.50. The soft budget is $10, shared with other projects.

## Follow-ups
- AI-FLEX (SPRINT): check whether Vertex offers the Flex/Batch tier (half price on AI Studio). The job isn't latency-sensitive, so it could save ~50% after the January cliff.
- Re-run `scripts/dev/ai_model_bakeoff.py` if Google changes Hydrogen's pricing or thinking behaviour, or ships a new Flash.
- Caveat: n=1 day per model, so this measures cost and fit, not quality.
