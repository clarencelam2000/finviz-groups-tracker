# Working agreement for alpha-seeking studies

> Written 2026-09-08 after a session where the owner had to correct the same class of
> mistake five separate times. **Read this before starting any signal/alpha/backtest
> work in this repo.** It is not style guidance — it is a record of framings that were
> tried, rejected by the owner, and must not be re-proposed.

## Who the owner is

A momentum swing trader. Holds days to weeks. Reads charts. Trades individual names
inside a group the system points at. Not a quant, not publishing research, not
interested in statistical purity for its own sake. **The standard is whether an
analysis changes where money goes.**

## Rejected framings — do not re-raise these

Each of these was proposed in the 2026-09-08 session and explicitly shot down.

### 1. "We only have N days — wait for more data"

Rejected, and the owner's reasoning is better than the objection. Their hypothesis is
that signal efficacy is **regime-dependent** — a swing trader adapts to the tape, so a
strategy that works in a thrust may fail in chop. If that is true, a longer sample
spanning several regimes produces an average that is true in **no** regime. More data
would make the number worse, not better.

**Do instead:** condition on regime. Segment the history. Work with what exists.

### 2. "We should isolate the buckets / control for confounds"

Rejected. Bucket overlap (a group tagged Emerging *and* Accel *and* RS New High) is a
**conviction signal**, not contamination — the owner's phrase is "firing on more
cylinders." The goal is deciding where to look, not a clean experiment.

**Do instead:** if overlap might mislead a decision, say which decision and show both
numbers. Otherwise say nothing.

### 3. "This might just be momentum"

Rejected, and it is the worst of the five because it misunderstands the whole product.
**Momentum continuing is the thesis.** "Groups that have been going up keep going up"
is not a confound to be explained away — it is what the system is for.

**Do instead:** ask the comparative question. Not "is this momentum?" but **"does our
filter find momentum better than a simpler filter?"** That version produced the
session's only genuinely actionable finding: the two-floor emerging gate
(`regime_short_long > 0.15 AND rs_score > 0.5`, ~7 groups/day, +0.60pp over 10 sessions,
positive on 60% of days) is **beaten by simply taking the top decile by
`regime_short_long`** (~14 groups/day, +1.27pp, 71% of days). The extra floor costs
money. That is a finding; "we cannot cleanly attribute the effect" is not.

### 4. Publication vocabulary

p-values, "not yet powered", "report it as a case study, never with a p-value",
"the honest strongest claim this design could support". All rejected —
*"I'm not submitting this to the Quant Trader Association."*

**Do instead:** "48 observations, don't size on it." One line, owner's language, then
move on. Real limits still get stated; they just get stated once and never become the
headline.

### 5. Anthropomorphising a filter

*"the gate just along for the ride"* — the owner rightly asked why a filter is being
described as though it has market-moving power. A gate is a filter on a list.

**Do instead:** describe what it selects and whether that selection outperforms.

### 6. "Overlapping trades inflate the sample / trades aren't independent" (2026-12-07)

Raised in the PR #472 review: a ticker picked several days running creates a trade per
day, so "one price move gets counted several times". The owner rejected it:

> *"If a trigger warrants an entry then it's a valid entry! What is this independence
> requirement? It's not a stats experiment right? It's a trade tracker?"*

The owner **adds to positions** on re-triggers and treats **every trade independently, with
its own stop**. So each valid trigger is a real trade and is scored as one; repeated triggers
on the same name are not double-counting.

**Do instead:** score every valid trigger as its own trade. Don't flag trade counts as
"overstating independent evidence", don't dedupe re-triggers, don't cluster by ticker.

### 7. Penalising the long tail / low win rates (2026-12-07)

The owner trades for the tail: *"Winners win. Ariel Hernandez has a win rate of 35% and he's a
multi millionaire — because of the winners in the long tail."* Same position as the
2026-12-06 calls already in the code (no R capping, no ex-top-3 trims, tight U&R stops keep
their large R).

**Do instead:** judge a setup on expectancy including its tail (and how many dates the tail
came from, `tail_n`/`tail_dates`), not on win rate. Don't cap, trim or winsorise winners, and
don't call a low win rate or a tail-driven mean a weakness in itself. What still matters:
measurement errors that create fake tails (wrong prices, hindsight fills, slippage
assumptions). Those are worth flagging.

**The wording too (owner, 2026-12-23):** *"Nothing wrong with a long tail - I don't know why we keep flagging
'a few huge winners carry all of this' - I don't mind us getting the data but stop framing long tails as some big
issue."* The top 5% of trades making most of the gains is normal for swing trading. So:
- Keep the without-best-3 / best-5 rows in report tables, for comparing two rules or lists on the same trades.
- Don't put them in a headline, KPI, "main caution", or "but" clause, and don't write "carried by a few winners".
- Say the shape plainly when it helps: win rate, size of the wins, 10R+ count, losing runs.

**Tight stops are not a measurement error (2026-12-14).** Both theme-radar R tests got this wrong:
one clamped the stop to at least 0.5 ATR, the other labelled sub-0.25-ATR low-of-day stops "fake
tails" and led with a 1-ATR stop. A stop at the entry day's low is known at entry, and a tight
probe stop is how these traders trade. Keep it as the main read. Compare tail rates against the
control, which gets the same tight stops, and say once that the result rests on the slippage
charge.

**Small stops are good; check them, don't floor them (2026-12-18).** GROUP-EV filtered at "stop
≥ 0.25 ATR" as its robustness run and called 500R trades from 0.1-ATR stops "not useful as
examples". The owner corrected it: *"Assuming you increase the stop to 1ATR then it's still a 50R
trade?"* Yes: R ≈ move in ATR ÷ (stop in ATR + slippage), so a 500R trade on a 0.1-ATR stop is a
~50-ATR move, ~50R on a 1-ATR stop. The rules:
- **Main read: every stop, no floor** (`MIN_RISK_ATR` 0 since 2026-12-06).
- **Check run: stops ≥ 0.1 ATR** (`MIN_STOP_CHECK_ATR` in `analyze_group_ev.py`). Below it the
  0.04-ATR round-trip slippage (`SLIPPAGE_ATR` 0.02 per side) is 30%+ of the risk, so the result
  is mostly a bet on the slippage number. Never 0.25 again: that drops real probe trades.
- **Show a stop-width table** (bins 0–0.05 / 0.05–0.1 / 0.1–0.25 / 0.25–0.5 / 0.5–1 / 1+ ATR, full
  EV notes per bin) and give examples with both R and the move captured in ATR.
- **Watch the near-zero bin's losses, not its winners.** In GROUP-EV, stops under 0.05 ATR lost
  −3.9R on average: the next open gaps through a stop that close, so the −1R loss doesn't hold.
  That, not the big winners, is the real cost of a stop near the slippage size.

### 8. Testing a trader's scan with a pp buy-and-hold (2026-12-14)

THEME-RADAR tested the article's fast scan as "average return over a fixed 5/10/20 sessions, no
stop" and called it mixed. The traders run it as cheap probes with tight stops that let winners
run, so the owner caught it: *"swing trading is a game of long tails… even a win rate of 35% can
result in big portfolio gains where losses are kept small."* A managed R test (stop + trailing
exit) ranked the same triggers differently (fresh burst first, not volume surges).

**Do instead:** for any scan, setup or trigger a trader uses to *enter*, measure a managed trade
in R (stop, trailing exit, slippage) next to the pp view, and report win %, average win and
loss, expectancy, the ≥5R/≥10R count and how many years it held. Use more than one market (10
years of Yahoo daily bars is cheap), and say the survivorship of today's member lists. A rule
we reject this way goes on a revisit list, with why our test may be wrong, not in the bin.
See `knowledge/theme-radar-study-2026-12.md` § Follow-up.

### 9. Being "too careful" about selection bias / tuning (2026-12-17)

After the first RS-tuning round the handover hedged: "I settled on that market definition after
trying about 16 regimes, so it is partly fitted", and called the RS-line bucket "a candidate until
you answer". The owner:

> *"There's nothing wrong with figuring out what the best market conditions are to do that …
> Please try to tune and find what the right regime and market conditions are."*
> *"I'd push back on being too rigid or scientific or technical on selection bias. Seems like you
> got a bit too careful and just trying to say the right things."*
> *"Hmm I would push back on that veto. Seems a bit harsh."*

**Finding the conditions to trade a setup in is the job.** Tuning a market filter, a stop cap or a
trend condition over 10 years is how a trader builds rules, not a sin to apologise for.

**Do instead:**
- Tune openly: try many market rules, stop caps, entries and exits, and report the best ones
  with their numbers.
- Use the chronological halves (2017–21 / 2022–26) and the by-year row as a **check**: if one half
  carries it, say so in one line, show the years, and still report it. A check is not a veto.
- Never park a result as "candidate until you answer" or "vetoed". Say what it does, in which
  market, and what you'd build.
- State real measurement risks once (survivorship of today's member lists, the slippage charge,
  fills at the close), then move on. They don't go in the headline.

### 10. Lists vs entries (2026-12-17)

The owner on RSNH/RSNHBP: *"are you treating these as enter triggers? Or simply to put the name
in radar and then enter with other entry rules? We should do the latter right?"* Yes, and the
studies do: RS rank, RS-line highs, Leaders, Picks groups are **lists** (where to look). The trade
starts on an **entry** (U&R of a level, prior-day-high break) with a stop known at entry. Always
test a list through entries, never as "buy every name on the list at the close".

### 11. Report the full shape (2026-12-17)

The owner wants "everything" behind a headline finding: average risk (stop in ATR and % of price),
how trades end (stop / breakeven / trail / MA close, with the share and the average R of each),
hold times, the variants tested, and where the big winners went. Martin Luk's standard: *"lost 731
trades in 2025. He still set the record. Not because he was right more. Because his losses were 2%
and his winners ran."* Win %, average win, average loss, 10R+ share and median hold of the big
winners go in every table.

### 12. When something is the owner's call, give the exact change (2026-12-17)

"It's your call" needs the exact edit with it: which constant or knob, which file, what values,
per position or global, and the measured effect of each option. For example: "set
`meta.config.TWO_CLOSE_EXIT` to 999 on Top RS positions: +0.26 → +0.37R". See SPRINT
§ ENGINE-20SMA-TAIL for the worked example.

### 13. Every study must be rerunnable by another Claude from the repo alone (2026-12-18)

The owner is not confident in our testing process, and the GROUP-EV / theme-basket checks showed
why: the theme-rule scripts lived only in a session scratchpad, a study's summary skipped three of
its own sections, and nothing said which model ran which part. A reviewer could not rerun it.
Every study, by the main loop or a subagent, commits:
1. **The code.** Every script that produced a number, in `scripts/` (research scripts are fine).
   No scratchpad-only code, no one-off `python - <<EOF` that made a published figure.
2. **A Rerun block** in the study doc and the script docstring: exact commands in order, inputs
   and how to build them (caches, pickles, with run times), and one check figure to compare
   ("§11 top10_up_uar should read n 55,913, +0.174R").
3. **Definitions and constants**: entry, stop, exit, slippage, universe floor, look-ahead rule
   (what day each input is read), survivorship note. Constants follow the 3-places rule.
4. **What was run, including what didn't make the headline**: every variant, the check runs
   (stop ≥ 0.1 ATR, halves, years, tapes), a baseline and a control, and anything dropped.
5. **Who ran what**: for subagent work, the model, the effort level if set, a one-line summary of
   the prompt, and what the main loop re-checked (e.g. "reran §11, matched to 3 dp").
6. **Gaps**: what the data can't answer (e.g. the stages pickle has no exit reason or hold time,
   so rule 11's exit mix isn't reported) and the SPRINT item that would close it.
A tested setup also gets its row in the setup ledger. A study missing any of these is not done.

### 14. Record the standard metrics harness (2026-12-20)

The owner: *"the eval metrics harness metrics and info must be added into and committed and saved into our
codebase so we apply and use these in future as well"*. Each study records what
**`knowledge/eval-metrics-harness.md` § 4** lists for its type (stock setup, stock list, feature, group or
theme list), with `scripts/eval_harness.py`. Managed R with the EV notes still decides (rules 7, 8, 10, 11);
the path pillars describe a setup and never rank one whose edge comes from long holds. A Newey–West t is
shown, never a headline or a veto (rule 4), until the owner decides otherwise.

### 15. The bar for putting a study result in the app (FACT-BAR, 2026-12-21)

The owner, on the QQQ price twin: "I think we should show this twin thing on app, more than a fact line …
It's not a lucky setting, it's monotonical, holds up consistently. It's not a Thaddeus Young stat line. And also
if it's just a fact line I don't know what to do with it." And on the process: "shifting it left so future
sessions can pick it up earlier and know what to do without my input." So every study decides, **at study
time**, how the app should show its finding, and the session builds it (the PR still reaches the owner at
merge; app changes are owner tier).

**The Thaddeus Young test (owner).** (Our summary of the screenshots he sent: a 2018 Fox Sports Indiana graphic
put Thaddeus Young next to Magic, Bird, Jordan and LeBron as "players with 800 games to average 13.5 pts, 5.9
rebs, 1.4 stls, 49% FGs, 30% 3-pt FGs", thresholds set at his own career averages.) His test: if a number is cherry-picked like
that, mixes several stats that look random, or leaves it unclear what is good and what isn't, it "cannot be
slapped onto the app as a fact line". Its opposite is RS: "High RS generally good, low RS generally not good."
"Either it makes it as more than fact line or it doesn't go on the app at all."

**Read rule 17 first (2026-12-24): it relaxes this bar.**

**The bar (the floors, checklist and display levels are ours; on 2026-12-21 he called the restatement's inferences
"mostly good" but has not reviewed these thresholds).** A finding earns more than a fact
line when it passes all the floors and most of the checklist:
- Floors: both halves (2017–21 / 2022–26 or the study's own split) point the same way; it clears the
  shuffled-noise line (or the study's own noise test); it does not rest on one or two trades (drop the top
  1 and top 3 and say what's left).
  For a market-wide sign, also read it by *stretch* (`by_stretch` in `scripts/analyze_leaders_linked.py`): how many stretches were ahead, and the gap with the best 3 **and** worst 3 out. Show it; it is not a veto (rule 17).
  When several cuts were tried, rank each cut against its **own** shuffles and let the best rank count (`luck(fair=True)` in
  `scripts/analyze_reclaim_watch.py`). Comparing raw R gaps lets a cut with a few trades on one side set the line for all: it
  turned a 3% into a 47% (2026-12-23). A share of 10% means luck gets this far one time in ten, not a 10% chance it's luck.
  **When it's worth doing** (the owner, 2026-12-24: is the shuffling needed "or is that just obsession with statistics?"): when many rules were
  tried and the best kept. For one idea named up front, R, win rate, years and the same days' other trades answer it; a shuffle is a footnote.
  Failing it means not proven, not that the idea doesn't work. Report the trading result first.
- Checklist: it moves steadily one way as each setting is tightened (a dose curve, not one cell); moving each
  threshold a notch either side keeps the sign (the anti-Thaddeus-Young check for any combined rule); most
  years point the same way; it holds on more than one list or entry; the pieces of a combined rule each point
  the same way on their own.
- The twin passes for breakouts (50 SMA exit: curve over RSI 55–80 on Top 10/20/30/50, neighbours hold in the
  one-at-a-time sweep, both halves, 6/6 years) and fails for U&R (inside the noise), so breakouts get the
  tested result (billboard post plus a Picks banner; the owner chose "Banner only" on 2026-12-22, no per-row
  marker) and U&R gets no claim (the post says it is inside the noise line).

**Display levels (starting set, ours; the owner: "Good start. We can start with these. But It's still not enough I
think.").** "Doesn't go on the app at all" means the trading screens; the Lab tab still carries every study.
1. Fact only, when its direction is plain on its own (RS rating). A reading whose direction a momentum trader
   could read either way (QQQ RSI, % of stocks above the 50-day) is not level 1: it shows inside a card.
2. Fact plus a results card: the tested result in plain words, by entry type, with years and halves,
   the payoff shape (never the average alone) and what was not tested. No position size, no "skip" or
   "size down" (CLAUDE.md § facts, not advice). Where an entry, stop or exit was tested, the card names it as
   what was tested, never as an instruction.
3. Card plus markers on the rows it applies to, when it differs row by row (e.g. the rested-leg chip). A
   market-wide reading would say the same on every row, so it gets one banner instead (owner, 2026-12-22, on the
   twin: "Banner only").
4. The billboard (owner idea; built 2026-12-22, TWIN-DISPLAY, with its first sign, QQQ overbought after a long calm
   run; how to add a sign: `docs/CLAUDE.md` § Billboard signs): one place where signs that passed the bar get
   posted as they turn on, each with its tested result and one or more **tags** that say what it reads, and a
   count per tag. The owner: tags like "short term overbought" are "something I can read and infer" from (a
   situational read, like a trader's "breadth suggests little edge in new longs" post), and "st overbought
   doesn't really make sense to call a top", so tags name the reading, not a verdict. The board "shouldn't say
   hold off or size down. At least not yet." Starting tags: short-term overbought and short-term oversold (the
   owner's); late in a long run, washout / reset, turning up, names to watch (e.g. a new 90% leg that could
   become a rested-leg trade), and a top warning only for a sign tested as a top (ours). A sign may carry more
   than one tag; one that fits none goes under "other" with its own one-line read. The study's "Where
   each finding goes" table picks a sign's tags. What a count means (e.g. three short-term overbought signs at once) is stated
   only after the count itself is tested (issue #646).
   Levels 3 and 4 say where a result shows, not how strong it is; a finding can have both (the QQQ read does).
   **When a finding goes on the board** (ours, so future sessions don't ask): it passes the floors and most of
   the checklist above; it is a market-wide reading, the same for every stock that day (market, breadth, tape, an
   index), or a market-wide count of names (names to watch: e.g. how many new 90% legs are resting, tapping
   through to their own cards), since a result for one setup or one stock belongs on its own rows and cards; and its study's "Where each finding goes" table says "billboard" and
   picks the tags. Then the session builds it (owner-tier PR). A rerun that fails the bar takes the sign off in
   the same PR. A new tag is added to this list first.

Fact lines may get tap targets for more (owner idea, sprint FACT-TAP: "case by case though, like inline vs pop
up vs Labs vs Guide"). Starting mapping (ours): a definition opens inline, a tested result or dose ladder in a
small pop-up, the full study in Lab, the glossary in the Guide.

**Every study report ends with a "Where each finding goes" section** (heading `## Where each finding goes`;
before 2026-12-23 this was a paragraph called "App display"): **one table row for every finding in the study's
headline and for any other tested result that would change where, when or whether he'd trade**, good side and
bad side alike, not only the one the study set out to test. The breadth study (2026-12-21) judged the QQQ read
and late overheat and said nothing about its breadth thrust, so the owner found out by accident: "Claude is
finding things but not telling me." Columns:

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| what happens, no working names | both numbers, n | say which; "not run" is allowed, silence isn't | billboard / results card / marker / fact / Lab only / nowhere, and why in a few words | date it was said in chat, or "not yet" (a file, PR body or Lab entry doesn't count) |

- **A finding with checks "not run" gets them run in the study, or a sprint row.** It can't sit as a line in Lab.
- **Show the baseline beside every rate.** "QQQ up 76% of the time" needs "any day: 64%" next to it.
- **A status that carries a tested result doesn't go on a trading screen without it** ("last thrust: Apr 15"
  alone is a Thaddeus Young stat).

**Tell the owner in chat.** The final message of any session that ran a study has a short part, **"Found along
the way"**: up to three findings he hasn't been told about, plain words, result beside baseline, and where each one
went. A Lab entry, a PR body or a release note doesn't count as telling him.

**The rule has to make sense, not only score.** Before a setting is shown, write one sentence on why a trader
would expect it (a clock that restarts, a level, a window), and test the more natural reading beside it. (Owner,
2026-12-23, on the overbought sign counting from the last 8% close: "does it make sense? Conceptually in terms
of overbought complacency?")

A new study doc without the table fails `tests/test_repo_guards.py`.

### 16. Evaluation and success criteria: the owner's view (2026-12-24)

Context (ours): said while scoping the bullish twin of the leader-tops study; "Success for 1" is the success
measure for its first option, the leader pullback health check.

**Owner's view (his words, 2026-12-24):**

> *"Success for 1 - come up with more? Both here and in general for any studies, experiments, hypotheses
> testing, feature explorations we do - I don’t want our results to be affected / marked as false negative
> because of our own criteria / lack of creativity / our own understanding or limitations. Cause these that we
> test or evaluate for are kind of only heuristics of what appears on charts / alpha, in some sense. So our
> evaluations and metrics and success criteria are very very important - our results are heavily dependent on
> how good these are. Restate my intents, and then I’d want you to also write my thoughts into the codebase and
> anywhere else for future Claude’s to know my opinions and thoughts."*

The quote above is the owner's. Everything below in this rule is ours, except his quoted reply.

**Claude's restatement of his intent (ours, posted 2026-12-24; his reply is below):**
- What we test are heuristics for what shows up on charts. A "no edge" result can only be as good as the measure behind it.
- He doesn't want a real edge marked as a false negative because our criteria were narrow, too few, or limited by what we understand.
- So metrics and success criteria come first, in this study and in every study after it.
- He wants this written where every future Claude will read it.

**His reply (2026-12-24)**, to the question whether to merge this with the rewording so path results can count too:
*"Yes merge it"* and *"And also, the rest LGTM."*

**Metric kit:** `knowledge/eval-metrics-harness.md` § 7 (ours, not his words; its item 8 is applied on that yes). Owner-question pattern 24 is the checklist line for it.

**Earlier cases where a narrow yardstick gave a false negative (ours, for future sessions):**
- THEME-RADAR (2026-12-14, rule 8): the article's scan tested as a pp buy-and-hold looked mixed; a managed R
  test ranked the same triggers differently.
- Divergences (2026-12-22/23, `knowledge/divergence-study-2026-12.md`, `knowledge/divergence-followup-2026-12.md`):
  first reported as predicting nothing on a 20/40-session mean return; the owner asked what "predict" meant and
  whether the full evals were run. The MACD path effect found next was later corrected away (2026-12-23), but the
  follow-up found that the inherited 5-day wait hid an index effect: read at the close of the new high, index
  divergences went down 3 ATR before up 3 ATR more often (matched +10 to +12 points).

### 17. Don't be too "by the book" (owner, 2026-12-24)

**His words:**

> *"I'm concerned that we are trying to be too "by the book " statisticians."*

> *"any and all alpha should be surfaced in the app … Since hidden alpha (that doesn’t prompt me to act or help me make better or earlier decisions or surface top options for me to enter) is no alpha. This is a requirement."*

> *"Do not be shy and also do not just slap chips on there. You can get creative and surprise me with many things that are cool."*

> *"document into codebase these "too by the book" issues to ensure that future sessions do not make these same decisions - and that its clear to all Claude and engineers of my opinion and guidances."*

Earlier the same day, on shuffle tests: *"Is the shuffling really right? Do we need to do that or is that just obsession with statistics?"*

**What we got wrong (ours, so nobody repeats it):**

| What we did | Why it was wrong | Do this instead |
|---|---|---|
| Kept the leaders-with-SPY sign off the Billboard: no gap left without its best 3 of 51 stretches | It removed only winners. A tail strategy always fails that. The QQQ pullback sign, already live, does no better on it | Take out as many worst as best, and hold a new finding to the standard live ones met |
| Kept "stocks that move with SPY" in the Lab: level with the same day's others on ranks 51-100 | He trades the Top 30, where it climbed from −0.36R to +0.71R in seven steps | Judge on the list he trades; other lists are extra evidence |
| Kept the 21EMA undercut after a close under the 9EMA in the Lab: a shuffle test read 10-32% | It was ahead in 9 of 9 years on four list sizes, and it stacks with #1 in industry | A steady climb, both eras and most years outrank a shuffle share |
| Said the market sign was "breakouts only" from one weak cell | 23 of 25 entries said otherwise | Run every entry before narrowing a claim |
| Put real findings in small chips and Lab paragraphs | He can't act on what he doesn't see | Show the names, the price that triggers, and the tested R together |

**How to judge a finding now.** This order replaces the floors in rule 15 where they disagree:
1. How big is it, in R, next to the plain list?
2. Does it climb in steps, or hold across entries?
3. Is it there before 2022 and since, and in most years?
4. Does it make sense to a trader?
5. Shuffles, trims and same-day gaps: report them as footnotes. One failed footnote never keeps a finding off the app.

**It goes on a trading screen when 1 to 4 are mostly yes**, with its weak spot in one plain line. What still keeps one off: it loses money or adds nothing next to the plain list, the two eras disagree in sign, it rests on one or two trades,
a look-ahead or fill error made it, or it fails the Thaddeus Young test (rule 15). Being honest about weak spots stays; burying the finding because of them goes. The app still shows tested results, never advice.

**Surface it in the same PR as the study.** Best form first: tonight's names with trigger prices, then a sort, map or alert, then a results card, then a chip. **`knowledge/alpha-register.md`** lists every finding with its script,
study and place in the app. Add a row in each study; `tests/test_alpha_register.py` fails when a row's script, study or app code is gone, or a new study isn't in it.

### 18. Nothing is lost: every method documented and replicable (owner, 2026-12-24)

**His words (2026-12-24, quant-3 channel):**

> *"And just want you to double check that all of our methodology for every single thing is documented in detail, plus
> able to be replicated from scratch, committed to codebase, and nothing is lost. Especially all of the good findings
> that you told me in the write up and here at “I'm starting all of the next steps now except the paid data, which
> needs your yes. First, the case for each finding: what it is, why it should make money, and how we judged it.” We
> must ensure that any and all alpha is never lost and that our good work is well documented end to end."*

The same message carried the hidden-alpha line quoted in rule 17. The quote above is his; everything below is ours.

**How we carry it out (ours, FINDINGS-AUDIT 2026-12-24; he hasn't ruled on these):**
- **Two registers, one job each.** `knowledge/alpha-register.md` (rule 17) lists every finding with an edge and where it
  is in the app, or the task that will put it there. `knowledge/findings-index.md` lists every finding of every study,
  flat ones too, with where its evidence lives and whether it reruns from the repo alone. A study adds its rows to both
  in the same PR; `tests/test_alpha_register.py` and `tests/test_repo_guards.py` check each.
- **Nothing only in a chat folder.** A study's code, write-up and the case for each finding (what it is, why it should
  pay, how it was judged) go into the repo in the same session, even when the study ran in a channel without the repo.
- **Inputs.** Each study says exactly how to fetch its inputs (source, symbols, dates, script). An input that can't be
  refetched byte for byte (a bar cache, a pickle) is kept with its sha256 (findings-index § Data). Where the frozen copy
  lives is open: the owner asked on PR #718 (2026-12-24) whether keeping data in the repo is needed; until he decides,
  nothing new goes on the `research-data` branch.
- **"Prompt me to act or help me make better or earlier decisions", our reading:** the app shows the result at the moment
  the decision comes up (on the row, the card or the push where he would act), not only in Lab or a doc. How to judge
  whether a finding is alpha is rule 17's order.

### 19. Be optimistic, not by the book; pitch every finding (owner, 2026-12-24)

**His words (PR #718 review, 2026-12-24):**

> *"Do also add the guidance to be optimistic and to not be too "by the book""*

> *"I also encourage all engineers and agents and sessions to always "Talk about your findings and also the concept
> behind each one and logically how each one might be producing more alpha - in more detail. Pitch me and convince me
> and talk about the evals as well""*

He said we could paraphrase or improve the wording. The quotes above are his; the wording below is ours. Rule 17 has
his earlier words on "by the book" and how to judge a finding.

**In practice (our wording of his guidance):**
- **Start from "this might work".** A tested pattern is a heuristic of what shows on charts (rule 16). When a first test
  is flat, try the variations a trader would (another entry, stop, exit, market filter, list, horizon) before calling it
  dead, and say which were tried. A textbook threshold or a convention from papers is a starting point, not the bar.
- **Pitch every finding.** For each one: what it is, the concept behind it, the logic of why it should make money
  (marked as our hypothesis), and the evals (what it was measured against, how it held across years and eras, its weak
  spot). Write it to convince him, in the study doc's "case for each finding" section and in the post that tells him.
- **Optimistic is not loose.** No look-ahead, real fills, the losing years and the payoff shape shown (rule 17 keeps
  these). Optimism is about how hard we look for the edge and how we present it, not about the numbers.


**The PR and the hand-over are the pitch (owner, 2026-12-29, after PR #772):**

> *"I feel the PR description is a bit thin for all the work you did here that I've seen you update on this chat. A lot didn't make it into the PR description."*

> *"Pitch me, convince me, tell me about any alpha found or value added into app, why and how it matters, how it lets me make better or earlier decisions or how it's a cool change or delightful change or fixes something that
> was not as good before. Write more if it's a big or cool change! Be excited, optimistic! And Don’t bury the lede"*

> *"If there's findings that Sounds strong, we should not let alpha be hidden. Champion it, track it, tell me how it matters, why it matters, how I can replicate these in my trading"*

**In practice (ours):**
- **Lead with the best thing**, in the PR's first section and in the chat message: the edge found or the decision he can now make sooner, before any mechanics.
- **Every finding carries its recipe**: where to look, entry, stop, exit, what 10 such trades looked like (how many win, average win and loss), where the app shows it, and a real example. This goes in the PR, the study doc and the chat.
  App copy still states what was tested, never sizing or "buy this" (root `CLAUDE.md` § facts, not advice).
- **Champion and track**: a strong finding leaves the session with a place in the app or a sprint task that will put it there, a row in `knowledge/alpha-register.md`, and a live record or the task that starts one.
- **Length follows the work.** A big change gets a full story: what was bad before, what it does now, what else was fixed on the way, what review caught. A typo fix gets one line.
- **Excited about the true size.** The baseline sits beside every number, and what isn't proven is said once, plainly.


### 20. Test on dated history, and say what the missing names would do (owner, 2026-12-29)

**His words (TimesFM dated-retest doc comment, 2026-12-29):**

> *"How easy is this to run for all of previous studies? Is it doable by a junior / Claude Sonnet? So let's say we "did the
> right thing" here for TFM - is this being tracked for other studies as well? PLASTERED in our code and rules so future
> Claude know what to do and why and the data behind company failures at various mcap floors?"*

Earlier (quant-3 thread, 2026-12-28) he also said bigger caps "will reduce this survivorship bias thing a lot more", that big
names that leave "usually get bought out which is bullish", and he worried that we'd read survivorship results too
pessimistically and as ground truth when the data isn't perfect (paraphrased). The quotes are his; everything below is ours.

**How (ours, he hasn't ruled on these):**
- **Two biases, not one.** A list picked by who is big today (the radar's members, PR 738's 2,192 names) leans toward future
  winners: on the same dated 2018–26 trades, names on PR 738's list made +0.59R vs +0.32R for the rest on 15% prior-day-high
  leader breaks (`knowledge/timesfm-dated-2026-12.md`). A cap floor at the entry date doesn't undo that. Missing dead names are the
  second bias, and at $5B+ they are mostly buyouts.
- **The panel.** `scripts/early_leaders_hold/build_wide_panel.py` builds the dated $1B+ panel (defeatbeta Yahoo bars, 2001–26,
  each name counted only on dates it was $1B+). It lacks most names delisted before about mid-2024; how many, by size and year,
  is in `knowledge/investigations/delisted-coverage-2026-12-28.md` and `knowledge/delisted/coverage.csv`.
- **How the missing names ended.** `knowledge/delisted/gone.csv` (Form 25 and SEC filings, `scripts/delisted/`): about 80% bought
  out; in no year did more than 0.7% of $1B+ names fail within two years; at $5B+ failure is close to nil. So at $5B+ the
  panel errs, if anything, toward missing buyout premiums (results a little low); at $1–2B failures matter more.
- **Every study reports**: the dated result at cap floors $1B / $5B / $10B, the same years as the survivor run, and one line on
  which way the missing names would move it. Neither list is ground truth; where they differ, the matched years say why.
- **Effort.** A study whose script reads a price panel by symbol can switch to `wide_*.npz` plus the date gate in an hour or two;
  a junior session can do it with this rule and `scripts/timesfm_dated/build_events.py` as the worked example. The backlog is
  sprint DATED-PANEL-ALL.

### 21. Read every input before the fill (ours, 2026-12-29, after a second-reader review of TFM-DATED)

Entries that fill during the day (prior-day-high breaks, early-leader buys over a high, any buy-stop) must be judged only on
inputs known before the order: the prior session's close and earlier, plus the fill price and a stop that is already known
(the prior-day low). The entry day's close, low and volume come after the fill. TFM-DATED broke this first time round: its pick
score, "above the 50SMA at entry", the day-3 TimesFM add-on and the +5R "fast bounce" card all used a close that came after the
decision, and each lost most or all of its edge when read at the prior close or at the decision close
(`knowledge/timesfm-dated-2026-12.md`, "Timing check"). Rules (ours):
- A study saves prior-close versions of its features for intraday-fill entries and says, per feature, which close it uses.
- A read used for a decision made at a close (keep, add, take profit at day 3 or at +5R) measures the rest of the trade from that
  close, not from the entry or the touch level.
- A tight stop taken from the entry day's low is the owner's stop rule and fine as the outcome, but not as an input to choose
  the trade before the fill.
- Watch inputs hidden inside other inputs: in TFM-DATED the prior-day-low stop width was divided by the entry day's ATR (rank
  0.99 with the prior-day ATR, so minor, but still the wrong day).
- A close-filled entry (U&R, breakout, 21EMA tag, all "buy the close") may use that day's close.
Sprint ENTRY-DAY-AUDIT checks the earlier studies for the same slip.

### 22. The surface check: evident, pitched in the app, and written up to read (owner, 2026-12-30)

**His words, after PR #777 (the three gap checks):**

> *"keep going autonomously, maybe with high value changes, delightful additions, helping me make better or earlier decisions, cool surprises, etc - Write this thoughts from me into rules and code and guidance"*

> *"is there any "hidden alpha is no alpha" instances or issues? Do we surface everything? Champion and pitch to me the user in the app? Is it evident? Does it help my decisions? Anything else that can delight me? Cool surprises? Etc? Write this into rules and code and guidance"*

> *"I wonder if Lab tab can have a separate sub tab or section for docs and stuff or dossiers and write ups like this? For some learning and reading for myself if I want to know more about what's behind certain things in the app and the work we've put in so far too - and also track my request too so other sessions and agents know about this from me"*

**What the first check found.** #777 passed every test and review, yet Today, the first screen he opens, named none of the stocks that met all three checks. They sat one tab away, and Lookup and Picks didn't mark them at all. A finding can be "in the app" and still be hidden.

**In practice (ours).** Before a study's PR is called ready, its doc gets a `## Surface check` table, one row per question, each answered with a place in the app or a sprint task:
1. **Evident?** Would he meet it on Today without knowing where to look? Name the screen and what it says.
2. **Pitched in the app?** Tonight's stocks by name, the price that triggers, the tested stop, and the result beside its baseline, together in one place.
3. **Better or earlier?** Which decision changes, and when: the evening before, premarket, at the open. If it can be known the evening before, show it then.
4. **Everywhere the stock is?** Looking at one of these stocks on Lookup, Picks, Watchlist or Positions, does he see it? Not a chip on everything: one line where it changes what he'd think.
5. **Does it live on?** The live record or log that keeps scoring it.
6. **What would delight?** One thing he didn't ask for that makes it easier or more fun to use, built or on the board. A cool surprise is part of the job.

A study dated 2026-12-31 or later without the table fails `tests/test_repo_guards.py`. The template has the same questions, and the reviewer (OPS.md § 2) answers them from the live screens, not from the PR text.

**Write it up to read.** Lab → Reading opens every study in the app. A big finding, or a run of rounds on one question, also gets a **dossier** in `knowledge/dossiers/`: a five-minute story in plain words, for him, not for the next session. What we asked, what each round found, how the answer changed, what we got wrong,
what isn't settled, what it changed on screen. Charts and small tables welcome; no code names. Then `python3 scripts/build_reading.py`. `tests/test_reading.py` fails when a study or dossier isn't in the list. Update an old dossier when a later round changes its answer.

### 23. From any stock to everything, and from any edge to its stocks (owner, 2026-12-30)

**His words:**

> *"do we package or are able to connect / join tables or rows every single signal, edge, everything we know to a certain stock? As in we are able to go from HNGE or GKOS or PANW to all of its attributes, firing edges, edges that are close or forming, signals, rankings everywhere, lists, filters and scans it matches, studies and how it matches or doesn't match or how far away it is from matching, etc"*

> *"currently we're just operating on best intentions in, in terms of where we are building these filters or scans or these tested edges"* *"I'm not fully confident that we are attaching them to names and stocks and that we are actually showing them on the surfaces that matter"*

> *"I have to hold mental load to remember - "gap trade? Hmm ok to find it I need to go to... Picks? My list? What's my list? Hmm can I find it on scanner?""*

> *"make high value changes, delightful additions, helping me make better or earlier decisions, cool surprises, reduce mental load, etc - Write this thoughts from me into rules and code and guidance"* *"This all goes along with the "hidden alpha is no alpha" motto? Do we surface everything? Champion and pitch to me the user in the app? Is it evident? Does it help my decisions? Anything else that can delight me? Cool surprises? Reduce mental load?"*

**What the check found.** Each screen joined the pieces by hand and nothing looked for misses: sales growers, new shares, 3+ green flags and the best Top 30 boxes had a tested result but no scanner switch, and no screen said how close a stock was to an edge.

**In practice (ours).**
1. **One list, `SIGNALS` in `docs/index.html`.** A new edge, nightly list or stock-level finding gets a row there in the same PR: name, other words for search, its edge ids, scanner switches, Today card, study, Guide entry, and `read()`: on, close (with what's missing and by how much) or not (with why). Its sheet, edge page, search and Today's "Your names" follow from the row.
2. **A scanner switch, or the written reason it has none** (`noSwitch`).
3. **Guarded, not remembered.** `tests/test_signals.py` fails when an edge, switch or nightly list has no signal, and when a stock on tonight's real lists doesn't show it on its own sheet. Fix the row, never the test.
4. **Nobody should need to know where a thing lives.** If finding it takes knowing the tab, it isn't surfaced. It must be reachable from the stock and by its name in search.
5. **Say how far, not only yes or no.** The nearest miss is the earlier decision: "correlation 0.496, needs 0.5" tonight is tomorrow's name.
6. **Take a result from `alpha-register.md`, never from the card or Lab table that happens to be open.** The checklist's Lab table says +2.52R (today's companies); the register's later row says +1.24R, +0.29R without 2020. The old number nearly shipped on the new sheet.
7. **Walk it as the user before calling it ready.** Pick three real tickers and one edge name and read every line on a phone-sized screen. That walk is what caught "Not in the Top 30" on a stock ranked #20.

### 24. The value bar, the brief, and table stakes (owner, 2027-01-02)

**His words (chat, 2027-01-02 05:04 UTC):**

> *"What's the Kanban me? And then be very specific on what's next. Brief me as if I'm an executive, right? And then let's keep the ball rolling. Tell me what needs me. Don't bury the lead. If there's anything alpha, any potential alpha, anything that's good, pitch me, convince me, sell me on it, be optimistic. Make things clear, very clear. Give options as well as your recommendations and why you're recommending as such. … And obviously the work that you do should be high value, right? It should either be high value, have potential alpha, or be delightful, or be a cool surprise, or help me make better decisions, or make decisions earlier, or make decisions easier, or reduce my mental load, or some data that we can add into our processes. And you can note these down as well as my thoughts into the repo and make sure that future sessions also abide by this."*

**His words (chat, 2027-01-02 03:28 UTC), after a rules audit found four studies run without reading this file:**

> *"All of this is table stakes as / and I've also requested before for all our studies to be detailed enough and able to be replicated and assumptions and evals and criteria documented - table stakes and I'd hope you please follow and treat these as table stakes in the future. I think my repo also has study rules and guidelines as well - did we check those? Please ensure to check those and follow all repo rules in future."*

The quotes are his. Everything below is ours, and he hasn't ruled on it.

**The value bar.** Every piece of work (a study, a feature, a data pull, a compute run) names which of these it serves, in its plan and in its PR:
1. high value;
2. potential alpha;
3. delightful;
4. a cool surprise;
5. better decisions;
6. earlier decisions;
7. easier decisions;
8. less mental load;
9. data we can add to his processes.

Work that can name none of them isn't started. A run with no plan behind it ("throwing random stuff around", his words 2027-01-01) fails this bar, however cheap it is.

**The brief.** Follow the `exec-brief` skill, in this order:
1. What needs him, first, with the date if one is due.
2. A Kanban when he asks where things stand: done, doing now, next (specific: what, in what order, what it needs), parked.
3. Options with a recommendation and the reason for it. Leave no open question without one.
4. Any alpha or potential alpha pitched with optimism, as rule 19 says: the number beside its baseline, why it works, what it changes for him, and the catch in one line.

**Table stakes, before and during every study.** None of this is optional, and none waits to be asked for:
1. Read this file, `eval-metrics-harness.md`, `owner-question-patterns.md`, the PR template and `OPS.md` § 2 before the study's plan is written.
2. The plan names the rules that apply and how each is met. It also writes down the evals, pass bars and success criteria (rule 16) before any result is seen.
3. The write-up is replication-grade (rules 13 and 18). Every assumption is listed, and each one is marked as his or ours.
4. The study is read on his own list through entries (rules 8, 10 and 14).
5. The study is run on dated history (rule 20).
6. The study has a surface check (rule 22).
7. A fresh-context reviewer rebuilds one headline number from the write-up alone before the PR is called ready. Whatever the reviewer couldn't rebuild at first goes in the write-up.

The audit, with what each study missed, is `knowledge/investigations/rules-audit-2027-01-02.md` (added in PR 797).

### Where findings go: the setup ledger

Every tested entry/exit/market combination goes into **`knowledge/setup-ledger.md`**: one row,
fixed columns, definitions and how to rerun. Add to it in every study.

## The h=1 mistake (worth its own entry)

An adviser recommended trusting the **1-session-forward** result above all others,
because 1-day windows do not overlap and so are statistically cleanest. This was
relayed to the owner more or less intact, with hedging about "smoke alarms" and
"warning lights."

The owner's response: *"so are we day trading now?"*

**They were right.** h=1 means holding for one day. It is not their trade. Statistical
cleanliness is not a reason to elevate a horizon the owner will never hold. The correct
move was to report h=5 and h=10 — the horizons they actually trade — note in one line
that shorter windows are noisier evidence, and stop.

**Rule:** measurement horizons follow the trading horizon. Always. If the tradeable
horizon has weaker statistics, say that in one sentence and carry on measuring it.

## Concerns the owner accepted

Not everything was rejected. These landed and are worth raising again in future work:

- **Row-pooling bias.** Averaging per-row lets a day with 16 firing groups outvote a day
  with 3, and busy days are usually strong-market days. Collapse to one number per date.
- **The two arithmetic defects** (§ below) — real, and the owner wanted them fixed.
- **Only seeing part of the signal.** `picks.csv` caps Emerging at 4 slots, so it holds
  202 of the 393 group-days where the gate actually fires. Replay from `deltas.csv`.
- **A negative control.** Running the same measurement on randomly-picked groups, to
  check the harness does not manufacture an edge from nothing.

### The two arithmetic defects (keep these fixed)

1. **Count-dependent gain.** `mean(fire) − mean(nonfire)` equals
   `N/(N−k) × (mean(fire) − mean(all))`. With k = 3..16 over N ≈ 144 that is a
   1.02x..1.12x multiplier — and k is regime-correlated (more groups fire in a trending
   tape), so it inflates exactly the days a regime analysis is about. **Always subtract
   the full cross-sectional mean.**
2. **Compound-then-subtract.** Differencing simple compounded returns leaves a
   market×spread cross term. A group beating the market by 1%/day for 10 sessions shows
   an 11.4pp gap in a +1%/day market but 10.5pp in a flat one — same skill, 9% bigger
   reading. **Compound in log space, convert back only for display.** Compounding is not
   discarded; only the double-count is.

## The playbook — how to answer "does bucket X earn its place?"

**This is now one command.** `scripts/analyze_signals.py` scores any selection rule
against every other on identical dates and identical forward windows, so the answer to
"should we drop Accel", "are Leaders giving us alpha", "is top-10 better than top-20"
is a leaderboard, not a new study.

```bash
python3 scripts/analyze_signals.py --compare --horizons 5,10        # everything
python3 scripts/analyze_signals.py --compare leaders,top14_regime   # head-to-head
```

Rules live in `RULES` in that file. Adding one is a function plus a dict entry. The
deployed buckets (`emerging`, `leaders`, `accel`, `rs_new_high`) import their floors
from `picks_config.py`, so they track the live selector instead of drifting.

**Always include a single-variable baseline.** A multi-condition screen has to beat
"rank on one column, take the top N" to justify its complexity. That comparison is what
found the 2026-09-08 result; without it the emerging gate looked fine in isolation.

**Always split by regime** (thrust vs chop) before recommending anything. A rule that
loses in both tapes is dead. A rule that loses in one is a scheduling question, not a
deletion question.

### Results as of 2026-09-08 (54 dates, mostly chop, one thrust 07-28..08-14)

Excess return vs the day's average industry group, 10 sessions forward:

| Rule | Picks/day | All dates | Thrust | Chop | Hit rate |
|---|---|---|---|---|---|
| `top5_regime` | 5 | **+1.72pp** | — | — | 54% |
| `top10_regime` | 10 | **+1.64pp** | +3.35 | +0.94 | 73% |
| `top14_regime` | 14 | +1.30pp | +2.43 | +0.84 | 73% |
| `top28_regime` | 28 | +0.87pp | — | — | 75% |
| `emerging` (deployed gate) | 7 | +0.60pp | +0.79 | +0.51 | 60% |
| `accel` (deployed) | 18 | **−1.02pp** | −2.26 | −0.40 | 36% |
| `rs_new_high` (deployed) | 8 | **−1.36pp** | −3.43 | −0.39 | 41% |
| `leaders` (deployed) | 11 | **−2.00pp** | −1.56 | −2.16 | 31% |
| `top10_momentum` | 10 | **−2.69pp** | −2.06 | −2.93 | 25% |

**Three of the four deployed buckets lose money against simply holding the average
industry group, in BOTH tapes.** Leaders is the worst and has the most slots (11 of a
27-name daily budget). Only `regime_short_long` cuts are positive, and they are positive
in both regimes.

`momentum_score`-ranked cuts are strongly negative, which says high-momentum groups
mean-reverted over 10 sessions across this sample. 14 thrust dates is thin — but the
signs are consistent across both segments and both horizons, which is the part to trust.

**Do not treat this as settled product direction.** It is a measurement. Changing
`picks_config.py` is a product change and needs the owner's explicit sign-off.

### Re-run 2026-12-02 (99 dates) and what shipped

Same harness, nearly twice the dates, same ordering. 10 sessions forward, excess vs the
day's average group: `top10_regime` **+1.34pp / 68%**, `top14_regime` +1.08 / 66%,
`emerging_regime_only` +0.62 / 69%, `emerging` −0.57 / 48%, `accel` −0.98 / 43%,
`leaders` −1.38 / 37%, `rs_new_high` −1.39 / 44%, `top10_momentum` −2.11 / 40%. No
thrust/chop split for the 45 post-September dates yet (SPRINT EMRG-18).

The owner signed off on EMRG-14 the same day, triggered by Advertising Agencies: #1 of 144
by 1-month performance for 18 sessions and never picked, because every v3 bucket needs the
6–12 month record to agree. **Selector v4** adds a top-priority `rotation` bucket (top 10 by
`regime_short_long`, no floor) and funds it from leaders (13 → 7), accel (3 → 1) and
rs_new_high (3 → 1). The deployed bucket is rule `rotation` in `analyze_signals.py`.

**Pre-merge check (2026-12-02, PR #443 review).** Full `select_groups` replayed per date
(v3 vs v4 constants), 10 sessions forward, excess vs the day's average group; tape split at
the median SPY efficiency ratio (43 chop / 44 trend dates, 16 unclassified):

| set | all | chop | trend |
|---|---|---|---|
| v3 full selection | −1.07 / 38% | −0.57 | −1.05 |
| v4 full selection | −0.26 / 52% | −0.15 | −0.06 |
| v4 rotation only | +1.34 / 68% | +0.59 | +1.92 |
| v4 leaders (7) | −1.23 / 44% | −0.07 | −1.23 |
| v4 emerging, new groups only | −0.55 / 47% | −1.03 | −0.08 |
| alt: rotation 14, emerging 0 | −0.10 / 54% | −0.05 | +0.14 |

Rotation is positive in both tapes, so the v4 shift is not a trend-only artifact (partly
answers EMRG-18). Because emerging sorts on the same `regime_short_long`, under v4 its
natural top picks are already rotation and it backfills ranks ~11–14 — so v4 emerging rows
are **not comparable** to v3 emerging rows on the scoreboard. Moving emerging's 4 slots to
rotation scored +0.16pp better overall: within noise on ~100 overlapping-window dates, so not
shipped; revisit with EMRG-18.

### Round 3 lessons (2026-12-17, `knowledge/rs-lab-round3-2026-12.md`)

- **Market exits cut winners.** Selling every position when the indices turn (Webster
  up/FTD lost, a Webby bear stage, QQQ under its 50SMA) took the "both" result from +0.61R to
  +0.13–0.29R. The win rate went up and the average winner halved. Gate *entries* on the
  market; exit on the stock's own line.
- **Look for a step, not a slope.** $ volume is flat at about 0R below $175M a day and +1.3–2.7R
  above. A linear score or a quintile average hides that. Bin finely (`mono.py`) before you pick a
  cutoff.
- **Stack the survivors into a points score.** No single filter beat "both" by much. Six facts,
  one point each, made a ladder (3 → −0.70, 4 → −0.25, 5 → +1.12, 6 → +3.31R) that holds in both
  halves. Always run leave-one-out and the by-year table with it.
- **"N stops in a row" throttles don't work for an 11% win-rate system.** They are on most of the
  time. Use a rolling average of closed trades.

## Communication

`.claude/skills/exec-brief` is mandatory and now carries the examples rule. The short
version: headline first, one decision with a recommendation and the cost of not
deciding, **a worked numeric example for every concept**, and detail layered so the
owner can stop reading at any point. Mental load is the binding constraint — when the
owner says it is rising, that is a signal the answer is too long and too abstract, not
that they need more caveats.

### EMRG-15..18 (2026-12-02, owner delegated the calls)

`--compare` now splits every rule by tape automatically (median SPY 10d efficiency ratio over
the scored dates). 10 sessions, excess vs the average group:

| rule | all | chop (41) | trend (46) |
|---|---|---|---|
| `rotation` / `top10_regime` | +1.34 / 68% | +0.54 | +1.91 |
| `top14_regime` | +1.08 / 66% | +0.29 | +1.64 |
| `emerging_regime_only` | +0.62 | +0.17 | +0.80 |
| `emerging` (gate) | −0.57 | −1.25 | +0.07 |
| `leaders` | −1.08 | +0.18 | −1.01 |
| `accel` | −0.98 | −0.67 | −1.08 |
| `rs_new_high` | −1.39 | −0.98 | −1.75 |

Shipped as selector v5 (rotation 13, emerging 1). Regime ranks 11–14 are the weakest part of
rotation: roughly +0.97 in trend, −0.34 in chop. That is a scheduling question for EMRG-19,
not a reason to cut them. Leaders is slightly positive in chop and negative in trend.

### Rank new-high study + selector v6 (2026-12-06)

Owner asked whether a "rank at its best in the last N sessions" flag earns alpha, for
weekly and monthly rank. Ad-hoc rules on top of `compare_rules`, **scored on the same 54
dates for every rule** (the first pass compared 84 dates vs 99 and overstated the weekly
rule — always restrict to common dates). 10 sessions forward, excess vs the average group;
`t` is the mean of the 10 non-overlapping subsample t-stats (overlapping windows otherwise
inflate confidence ~10x):

| rule | picks | excess | hit | t | 1st half | 2nd half |
|---|---|---|---|---|---|---|
| rotation | 13 | +0.95 | 67% | 1.07 | −0.64 | +2.53 |
| rs_new_high | 9 | −1.25 | 49% | −0.68 | +0.75 | −3.16 |
| random 10 (control) | 10 | −0.19 | 46% | −0.36 | | |
| week rank at 20-session best | 12 | +0.61 | 59% | 0.64 | +0.67 | +0.54 |
| same, minus rotation's picks | 9 | +0.35 | 67% | 0.53 | +1.01 | −0.32 |
| month rank at 5/10/20/50-session best, also top 20 | 10/8/7/5 | −0.86/−1.13/−1.26/−1.93 | ~40% | −0.8 to −1.6 | | |

Reading: month-rank new highs among top-20 groups mean-revert, worse with longer windows
(same family as `top10_momentum` and `rs_new_high`). Weekly-rank new highs add nothing
over rotation. Nothing here, rotation included, clears t≈2 yet. Owner rule: don't keep a
strategy that loses money → **selector v6: `RS_NH_SLOTS` 1 → 0, `ROTATION_SLOTS` 13 → 14**
(rs_new_high negative in all four runs: −1.36, −1.39, −1.39, −1.25).

### Re-check 2026-12-11 (103 dates, fixed tape split)

`efficiency_series` now counts sessions, not SPY rows (TAPE-1), so the November SPY gap no
longer stretches a 10-session window. 10 sessions, excess vs the average group: ranks 1–10
by `regime_short_long` +1.25pp (chop +0.59 / trend +1.92), ranks 11–14 +0.34 (−0.17 / +0.95),
ranks 15–40 a flat ~+0.3. Deployed `rotation` (14) +0.98. Decile gradient is a staircase
overall but reverses in September and November. Details:
`knowledge/rotation-depth-recheck-2026-12-11.md`.

### Stock-level sources for Picks (2026-12-16, PICKS-SOURCES)

First study of which STOCKS reach Picks rather than which groups. Managed trades in R over 10 years
of the radar universe (`scripts/analyze_picks_sources.py`, details in
`knowledge/picks-sources-study-2026-12.md`). 50SMA exit: top 20 by the prior day's RS rating, any
group, +0.25R per trade vs −0.04R for the gated universe and −0.04R for a random 20; positive with
SPY above and below its 50-day; 7/9 years. Stocks inside a proxy of the selected groups −0.06R.
Shipped as selector v7 `top_rs` (20 tickers, group buckets unchanged). Weak in 2018, 2021 and the
2026 live window. Single-variable baseline won again: RS ≥ 80 + template as a broad cut did nothing;
the rank (top 10 > 20 > 30 > 40) is what moves it.
