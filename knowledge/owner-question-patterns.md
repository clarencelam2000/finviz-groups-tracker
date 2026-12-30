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
| 12 | **Give me everything behind the headline** | "Say more? Give me more data? Avg risk / stop, the data between the exit rules, what exit rules you tested, what happened to get 6.4R, give me everything." | For any headline finding: stop size (ATR and %), how trades end (share and avg R of each exit reason), hold times, every variant tried, where the big winners went. |
| 13 | **Exact change, not "your call"** | "Be very specific on what to change and how to make the adjustments in the engine / our app." | Name the file, the constant/knob, the values, global or per position, and the measured effect of each option. |
| 14 | **Make it a table future sessions add to** | "Can we start a new knowledge or backtest or setup table … that future Claude sessions can keep adding to?" | Put every tested setup in `knowledge/setup-ledger.md`, with definitions and how to rerun. |
| 15 | **Try my variant, and the neighbours** | "What if we try this exit … trim 10–20% at 3R–5R … first close under the 9EMA … stop < 3% … U&R of the 9EMA? 21EMA? … different combinations." | Run the owner's rule exactly as stated, then the grid around it (each parameter a step either side, every entry × exit), and say which part of the rule moves the result. |
| 16 | **Explain a bad year** | "2021 — was this a chop and bear year?" | Check a claim about a year against the index and the list before stating it. 2021 was an index uptrend with growth leaders falling. |
| 17 | **Winners vs losers, every study** | "Bifurcating between winners and losers … keep doing it. Should we advise future sessions to do the same?" | After any new list or setup: (a) compare the 10R+ winners with the stop-outs feature by feature, (b) bin each feature and check the R/trade is **monotonic** (or a clean step), (c) stack the features that survive into one points score, (d) drop each item once (leave-one-out), (e) check the score by year. **Start from the shared list: `knowledge/feature-library.md` (165 features, one command), and add three new ones.** Older scripts: `knowledge/picks-sources/feat*.py`, `mono.py`, `combo.py`. |
| 18 | **EV notes on every row** | "Take notes on the win rate, avg winner, avg loser, etc … for each experiment." | Every result row carries n, R/trade, win %, avg win, avg loss, 10R+ share, halves, years positive (`evlib.ev()`). |
| 19 | **Put it in the app, in one place** | "A tab or section in our app with all our recent findings … at the end?" | Findings show only in the PWA **Lab** tab (`data/research/lab.json`), labelled as backtest research. Trading screens show a finding only if it passes the bar (pattern 21); otherwise it stays in Lab. Update lab.json when a study changes a headline. |
| 20 | **Is it a Thaddeus Young stat?** | "If something is a Thad young stat - for example something that is cherry picked or not evidently clear what I should be looking for or what is good and what is not, or if it's an amalgamation of multiple stats that seem random - it cannot be slapped onto the app as a fact line." | Before adding any fact line: is its direction plain on its own (like RS)? Does a combined rule survive moving each threshold a notch? If not, it either passes the bar for more than a fact line or stays off the app. |
| 21 | **More than a fact line, decided at study time** | "If it's just a fact line I don't know what to do with it." … "future sessions can pick it up earlier and know what to do without my input." | End every study with the "Where each finding goes" table (working agreement rule 15): the level each finding earns, the checks behind it, what stays fact. Build it; don't wait to be asked. |
| 22 | **Did you find something and not tell me?** | "Claude is finding things but not telling me. Like this breath thrust … That's a very good finding." | One table row per finding, and up to three "Found along the way" lines in the last chat message, each with its baseline. Lab, a PR body or a release note doesn't count as telling. |
| 23 | **Does the rule make sense?** | "This seems like a suspect approach lol does it make sense? Conceptually in terms of overbought complacency?" | For any clock, window or level: one sentence on why a trader would expect it, and the more natural version tested beside it. |
| 24 | **Could our yardstick have made this a false negative?** | "I don’t want our results to be affected / marked as false negative because of our own criteria / lack of creativity / our own understanding or limitations." (2026-12-24) | Before writing "no edge" or "predicts nothing": which measures was it judged on, and which families of the kit in `eval-metrics-harness.md` § 7 weren't run? Run them, or list them beside the result. Working agreement rule 16. (This line is ours; the quote is his.) |
| 25 | **Are we being too by the book?** | "I'm concerned that we are trying to be too "by the book " statisticians." (2026-12-24) | Before keeping a finding off the app: does it climb in steps, hold in both eras, and make sense to a trader? Then a failed shuffle or trim is a footnote. Would a live sign pass the same test? Working agreement rule 17. |
| 26 | **Is the alpha in the app, where I'd act on it?** | "hidden alpha … is no alpha. This is a requirement." / "do not just slap chips on there" (2026-12-24) | Row in `knowledge/alpha-register.md`; tonight's names with the trigger price and the tested R, in the same PR as the study. |
| 27 | **Is it evident, and would it delight me?** | "Do we surface everything? Champion and pitch to me the user in the app? Is it evident? Does it help my decisions? Anything else that can delight me? Cool surprises?" (2026-12-30) | The `## Surface check` table (working agreement rule 22), answered from the live screens. "In the app" one tab away from where he looks is still hidden. |
| 28 | **What's behind this?** | "For some learning and reading for myself if I want to know more about what's behind certain things in the app" (2026-12-30) | A dossier in `knowledge/dossiers/` for a big finding or a run of rounds, then `scripts/build_reading.py`; it opens on Lab → Reading. |

## Earlier owner directives that are the same patterns

- Pattern 5: `alpha-study-working-agreement.md` § regime-dependent efficacy ("condition on regime").
- Pattern 9 and "don't manufacture objections": root `CLAUDE.md` 2026-08-19 entry. The owner is the
  domain authority; test their idea before arguing with it.
- Pattern 3: the D14 empty-scrape guard, FRESHNESS stale-data issues, RADAR-STALE. Silent
  degradation has come up again and again.
- Pattern 10: `exec-brief` skill. Plain words, definitions included.

## What the owner does NOT ask for (don't add these)

Also: over-hedging about selection bias, or parking a result as "candidate until you answer"
(`alpha-study-working-agreement.md` § 9). Tune the conditions; halves are a check, not a veto.


"Wait for more data", publication statistics, isolating buckets for purity, horizons they don't
trade (see `alpha-study-working-agreement.md` § Rejected framings).
