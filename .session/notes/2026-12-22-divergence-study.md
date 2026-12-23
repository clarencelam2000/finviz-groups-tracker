## 2026-12-22 — Divergence study (DIVERGENCE)

Status: research PR open (owner tier because of the Lab section in data/research/lab.json), waiting for the owner's merge.
- Owner's ask: divergence studies (RSI, MACD, etc), divergence as a feature in our other studies, and his hypothesis that good RS (new highs, above RS MAs, still rising) cancels a bearish divergence; optionally weak RS cancelling a bullish one.
- Script `scripts/analyze_divergence.py` (build ~5 min, report ~1 min); doc `knowledge/divergence-study-2026-12.md`; ledger rows 170–177 [dv1]; Lab section `divergence`.
- Findings: divergences alone predict nothing on 2,300 liquid names; on Top 20 RS U&R a MACD-line divergence at a swing high in the prior 10 sessions → −0.07R vs +0.66R confirmed (holds without any year); RS line still rising over 20 sessions cancels RSI/histogram divergences at a new high (+0.53R vs −0.54R when RS turned down); RS at new highs doesn't cancel; weak RS doesn't cancel bullish divergence (the reverse).
- App display: Lab only (rested leg flips with a 3-bar window; the RS-falling combo's pieces don't point alone). SPRINT DIVERGENCE-RS-CARD / DIVERGENCE-EXIT / DIVERGENCE-LISTS.
- Gotcha: a bounce entry starts under its EMA21, so "first close under EMA21" exits next day; the bull-entry test uses an armed exit (close under after a close above).
Next: owner's merge; the RS-card dose check if he wants the sign on Picks.

## Methodology review (11:22 UTC owner question: "what does predict mean? was the full eval run?")
- It wasn't: the first pass read only the mean 20/40-day log excess return. Added § A3 (full harness, path outcomes, matched control, NW t, dose, IC) and § X (`exits`: sell / stop to the day's low on the first divergence while open).
- Two more fresh-context reviewers: cold replicator (byte-identical report; listed code-only definitions now in the doc) and methodology critic (unbalanced control, power ~0.4 pts, ~12% of 253 G cells clear of zero vs ~10% chance, survivorship toward null).
- **Withdrawn 2026-12-23 (matching flaw, see the study's § A3 correction):** MACD-line / histogram divergences predict a deeper, longer pause (~5 pts lower odds of a new high within 20, 4–6 pts more 10% pullbacks first), not the return; RSI neither. As a sell signal nothing beat holding (RS line tied). Write-up: Claude Doc "Divergence study: methodology review".
