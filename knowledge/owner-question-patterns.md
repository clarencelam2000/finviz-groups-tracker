# Owner question patterns — what to answer before handing work over

> Started 2026-12-17 from the owner's follow-up to PR #584 (Top RS picks bucket), when the owner
> asked: "look for patterns in my questions … maybe Claude can ask Claude these in the future,
> reducing my need to get involved in autonomous loops." Add a dated example when a new owner
> question fits a pattern, and a new pattern when one doesn't.

**Use:** before calling a study, a selector change or a pipeline change done, answer each
pattern below that applies, **in the handover**. The reviewer subagent (OPS.md § Review step)
runs the same list on research and selection PRs. Most of the owner's follow-ups are answerable
without them. On 2026-12-17, 9 of 10 questions could have been answered before the handover, and
answering them found 2 real bugs.

## The patterns

| # | Pattern | Owner's words (example) | Ask yourself before handing over |
|---|---|---|---|
| 1 | **Explain the surprising number** | "209 of 248 weren't in Picks. Why? Where did Picks go wrong?" | Every headline number gets its mechanism. Break it into causes with counts (here: 180 of 185 in unselected groups, 5 cut by filters). |
| 2 | **Account for every shortfall** | "Why only 17 of 20?" | Any "N of M" with N < M: name the missing items and the reason before reporting (here: 3 under the $2B screener floor → a fix). |
| 3 | **Will we know when it fails?** | "Does it fail silently?" | For every fallback/skip: what does the owner see (annotation, issue, red run, app badge)? A `print` in a log is silent. |
| 4 | **Is this timing/order intended?** | "Is the lag ok? Why does Radar run after Picks?" | For each ordering or lag quirk: is it deliberate, why, and what does it cost (measured)? Check the live run log, not just the code: that found the 2-session lag bug. |
| 5 | **De-aggregate the average** | "Any data not flattened over ten years? Month by month? SPY/QQQ over/under 200MA, 21MA, stage 2 vs 4?" | Never report only a pooled multi-year average. Show by year, month concentration (best-5 months share), and tape: SPY & QQQ vs 21EMA/50/200, stage 2/4, rebound after a correction. |
| 6 | **Dose / size curve** | "Is 20 enough? Should we expand?" | For any top-N or threshold: show the curve (top 10/20/30/50/100 and the marginal slices), not one point. |
| 7 | **Can we get more of it?** | "Should we get even more of these stocks in? How?" | If a source works, say how to widen it and what widening costs (marginal edge, pages, noise). |
| 8 | **Siblings of the source** | "And RS groups, themes, ETFs?" | Run the same harness on the neighbouring sources the app already has before the owner asks. |
| 9 | **Test the owner's conditional hypothesis** | "I'd think RSNH and RSNHBP have alpha when the market is in an uptrend or turning up." | A signal that's null on average may work in one tape. Test the owner's stated condition before calling the signal useless (here it held: +0.26R in an up tape). |
| 10 | **Unpack terse verdicts** | "Tell me more about each of these sentences." | A one-line conclusion ("no trims", "kept as chips") needs its definition, the numbers, and what was compared. If you can't say it plainly, it isn't finished. |
| 11 | **Meta: improve the process** | "Analyze my questions … reduce my need to get involved." | Turn repeated asks into a checklist, a test, or a guard (this file). |

## Earlier owner directives that are the same patterns

- Pattern 5: `alpha-study-working-agreement.md` § regime-dependent efficacy ("condition on regime").
- Pattern 9 and "don't manufacture objections": root `CLAUDE.md` 2026-08-19 entry. The owner is the
  domain authority; test their idea before arguing with it.
- Pattern 3: the D14 empty-scrape guard, FRESHNESS stale-data issues, RADAR-STALE. Silent
  degradation has come up again and again.
- Pattern 10: `exec-brief` skill. Plain words, definitions included.

## What the owner does NOT ask for (don't add these)

"Wait for more data", publication statistics, isolating buckets for purity, horizons they don't
trade (see `alpha-study-working-agreement.md` § Rejected framings).
