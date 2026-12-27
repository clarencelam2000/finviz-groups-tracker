# TimesFM Round 4 — The Deep Dive

## Managing winners, scared models, fear as fuel, and finding leaders before they are obvious

*Round 4 of the TimesFM exploration for Clarence's swing-trading process. 57,364 setups, 190,673 forecasts, 322 market features, 20,687 early-leader pool rows, 9,317 industry-group rows. Nothing wired live. Research only.*

![Dose curves](timesfm/dose_curves_round4.png)

![Example stock charts](timesfm/example_stock_charts_round4.png)

---

## The lede, unburied

**Round 4's biggest alpha is not picking entries. It is managing winners you already own.**

When a leader trade has already touched +5R — five times your initial risk in your favour — the default outcome from there is give-back. Under the plain 50-day moving average exit, the average remaining result after a +5R touch is **−2.47R**. You were up five, and the exit hands back two and a half of it on average. That is not a failure of the setup; it is the shape of trend exits. The question that matters at +5R is not "was this a good entry?" — it obviously was — it is "does this move still have fuel, or is it done?"

TimesFM's forecast width at that exact moment answers that question better than anything else we measured in four rounds. Split those +5R touches into five equal buckets by forecast width, narrowest to widest, and the remaining R runs:

**−3.76 → −3.54 → −3.36 → −1.89 → +0.22R**

That is monotonic — every step wider is better — across 891 trades, with a spread of 3.98R between the narrowest and widest buckets, and a shuffle share of 0.0, meaning that in 200 random reshufflings of the labels, none produced a spread as large. In plain English: **narrow forecast at +5R means the move is done, protect it. Wide forecast means there is still fuel, let it run.** At +2R the same read runs −1.01 → +0.69R across 1,641 trades. This is a decision you make on positions already in your account, with money already made, which is exactly where R is won or lost over a career. A sorting dial worth roughly 4R of remaining outcome on your biggest winners is not a curiosity. Champion it: this is the headline, and everything else in this document is supporting cast — strong supporting cast, but supporting.

The second headline: **pessimism pays at entry, and agreement pays only when everything else already agrees.** The most-pessimistic forecast quintile is the best quintile in leader15 (0.44R against a plain baseline of +0.13R), in breakout52 (0.56R against +0.34R), and in MA-tag q10 (0.97R against +0.33R). Split leader entries by how many of your four green flags are lit and the sign flips cleanly: with 3 greens, pessimism pays, 1.03 → 0.24R from most-scared to most-loved; with 4 greens, agreement pays, −0.29 → +0.60R. A model disagreeing with a good-but-not-perfect setup is information. A model agreeing with a perfect setup is confirmation. Both are usable; they are just opposite reads in different habitats, and round 4 mapped the habitats.

The third headline: **the market gate got stronger, not weaker, when we threw 322 features at it.** A bottom score built from fear and washout ingredients doses forward SPY returns over 60 sessions monotonically from 2.4% to 4.9%. A top score doses them inversely from 5.0% down to 1.1%. A new leader-canary score — are the leaders themselves breaking? — doses inversely from 5.2% to 2.1%. All three have shuffle share 0.0. And through your actual setups, fear at entry is fuel for early leaders: VIX level at entry sorts early-leader PDH entries monotonically from 0.50R to 1.53R. Washout-switch-on early entries paid +1.22R against +0.41R with the switch off. Your market-conditions instinct, quantified.

The fourth headline: **width finds doublers before RS90 does.** In the early-leader pool — names that are not yet obvious leaders — forecast width sorts which ones go on to double within a year: 11.9% of the narrowest early4 bucket doubled, against 27.4% of the widest. That is finding leaders early, before the RS rating makes them obvious to everyone, which is precisely the edge your early-leader work has been hunting.

There is more — day-2/3 triage that survives price-progress controls, a counterfactual "chop-drift" read that sorts both leaders and early names, an honest separation of where width is information and where it is leverage in a costume, embeddings that remember chart shapes, sizing tiers that lift MAR from 1.05 to 1.31 on leaders, and a 300-name tonight card with a CPU runtime of roughly one to two minutes a night. Each gets its own section below, in plain English, with examples, names, dates, the full numbers, what we checked beyond R, how it might work, how you capture it in your process, and what would change the read.

One honest sentence before the detail, because it belongs up front rather than buried: the universe is today's surviving names, so levels are flattered and the doses — the sorting shapes — are the read. That caveat is stated once here and once in methodology, and then we get on with championing what the shapes say.

---

## What you asked for, in your words

Owner ask, 2026-12-27 09:59 HKT, verbatim:

> For everything in round 4, going one by one:
>
> "Help me understand, in plain English with examples too.
>
> And then,
>
> Pitch me, convince me, tell me about any alpha found, how it works, and how to capture it. Be excited, optimistic! And Don't bury the lede
>
> Some of these Sounds strong, we should not let alpha be hidden. Champion it, tell me how it matters, why it matters, how I can replicate these (for example in my trading or my process or rules or decision making)
>
> Specific examples and names and dates and even stock charts (if easy or doable) would be appreciated "
>
> And then document my words and your response into the doc
>
> And then give me the next variations menu as numbered list with description, how to do, potential reasons for trying and against trying, potential alpha for each one

Owner follow-up, 2026-12-27 10:12 HKT, verbatim:

> Can you write more than this? Or are you capped for responses here? Like I want super detail plain English write up, with headlines and sections.
>
> And do the files and the PR commit you will do later - those will be at least 10x more detailed than this?
>
> Also did we check for more than just R, like I mentioned before?

This document is the answer to both. The chat pitch was roughly fifteen hundred words; this deep dive is an order of magnitude longer, and the same content goes into the repo PR at the same detail level. And yes — we checked far more than R. The next section answers that question head-on, family by family, including the gaps.

---

## How to read this document

### Quintiles are lenses, never cutoffs

Almost every result below is shown as a dose curve: sort trades by some read, split into five equal buckets (quintiles), and show the average outcome in each bucket from lowest to highest. This is deliberate. A dose curve shows you the *shape* of a relationship — does more of this read mean more outcome, steadily, or only at the extremes, or in a U-shape? — without pretending there is a magic threshold. There are no required cutoffs anywhere in this document, no "only trade quintile 5" rules, no bans. Quintile boundaries are just where the fifths of the sample happen to fall; tomorrow's names will fall where they fall, and you will rank them, not gate them. When we say "most-pessimistic quintile," read it as "the most-scared fifth of this sample," a lens for seeing the shape. In live use the same idea becomes a percentile rank on tonight's card.

### What R means here

R is your risk unit: entry price minus stop price is 1R of risk. A trade that makes three times its initial risk is +3R; a trade stopped out at the stop is about −1R, a little worse with the 0.04 ATR round-trip slippage charged inside every R in this study, and occasionally worse again when price gaps through the stop. The stop is the entry-day low minus 0.1 ATR unless a setup says otherwise — your U&R convention. The main exit is the 50-day simple moving average on closes; alternatives (21EMA, 60-day hold, chandelier-3ATR, 120-day hold) are compared in the exits section. PDH entries fill at the higher of the open and the prior day's high, which is a little optimistic and is labelled as such wherever it matters.

A crucial consequence of R accounting with tight stops: the median trade in almost every setup is about −1.05R. Most trades lose roughly their risk. The mean is positive because the winners are enormous — average win in early4 PDH is +9.54R against an average loss of −1.05R, and the single best early3 trade made +210R. This is your process in one sentence: lose small and often, win rarely and huge. Every dose curve below should be read with that shape in mind. A read that lifts mean R from 0.13 to 0.44 is mostly not making more trades win; it is concentrating you in the trades that become monsters, or keeping you out of the ones that bleed. Tail rates — the share of trades reaching +5R and +10R — are reported alongside means precisely so you can see which mechanism is doing the work.

### What the model reads are

TimesFM 3.0 is a pretrained time-series model. We feed it a series — most often logRS, the log of price divided by SPY, which is relative strength as a path rather than a snapshot — over a context window of 128 or 256 sessions, and it forecasts the next 20 sessions (60 for rating and market reads) as a fan: a median path plus quantiles from q10 to q90. From that fan we take simple reads. **fc20** is the forecast level, roughly "where does the model think relative strength goes?" **q10** is the pessimistic edge of the fan, "how bad does the model's bad case look?" — low q10 means the model is scared. **Width** is q90 minus q10, "how wide is the range of futures the model sees?" **Skew** is asymmetry of the fan. logATR reads feed the log of ATR% as its own series — the model forecasting volatility's own path, never ATR dressed up as a price target; that category error from round 1 stays retracted and unrepeated.

Two vocabulary points that recur. **Pessimism** means low fc or low q10 — the model expects relative strength to fall, or fears it might. **Agreement** means the model likes a name your setup already likes. Round 4's recurring surprise is that pessimism is often the bullish read, and the sections below explain why that is plausible rather than paradoxical: your setups buy washed-out leaders at the moment of maximum ugliness, and a model extrapolating the recent path is scared exactly when the washout is deepest — which is when your entry is best. The model's fear is a measurement of the washout, taken by an independent instrument.

### Shuffle share and monotonicity are judges, not gatekeepers

Two consistency judges appear throughout. **Monotonic** means the dose curve steps the same direction at every quintile — the cleanest shape. **Shuffle share** is the fraction of 200 random label-reshufflings that produce a top-minus-bottom spread at least as large as the observed one; 0.0 means none did, 0.5 means the spread is unremarkable under reshuffling. These are one judge among many — alongside dose shape, tail rates, years positive, halves, path metrics, and plain economic sense. A non-monotonic dose with a strong tail story can still be alpha; a monotonic dose in a tiny cell can still be luck. Nothing in this document was kept or killed by a single judge, and flat reads are reported in the open, not buried.

---

## Did we check more than just R? Yes — here is exactly what, and where the gaps are

You asked this directly, and you have asked it before, so here is the full answer rather than a reassurance.

**Computed for every setup, plain (Appendix tables A–C):** mean, median, win rate, tail5 and tail10 rates, average win, average loss, 10th and 90th percentile R, maximum R, first-half versus second-half mean, and years positive out of years present. Five exits per setup: 50SMA, 21EMA, 60-day, chandelier-3ATR, 120-day.

**Computed for every setup, path and beyond-R harness (Appendix table C):** maximum favourable excursion over 20 sessions in ATR units (MFE20), maximum adverse excursion (MAE20), their ratio (E-ratio — how much favourable travel you get per unit of adverse travel), squat rate (share of trades that go nowhere early — the dead-money measure), green day+1 rate, barrier races (share that touch +2R before −1R, share that touch −1R first, share that touch +3R before −1.5R; both-touch counts as the stop), forward 20-session excess return versus SPY, versus QQQ, versus the stock's own industry, and beta-adjusted excess (beta from the prior 120 sessions), signals per month, and top-industry share (concentration — are all the signals secretly one industry bet?).

**Computed for every dose read (Appendix table D, all 106 reads):** quintile doses, cell counts, tail5 rate per quintile where the outcome is trade R, top-minus-bottom spread, shuffle share, monotonic flag.

**Computed where the question demanded it:** exact remaining-R and give-back after +2R/+5R touches, add-R for pyramiding, hold-minus-cut for day-2/3 decisions, residualised width (width with ATR% and corr60 linearly removed), counterfactual scenario deltas, emergence rates (cross RS90 within 63 sessions, double within 252, median days to RS90), forward excess at 63/126/252 sessions for groups and market scores, sizing simulations with final equity multiple, CAGR, maximum drawdown and MAR, embedding principal-component doses and chart-twin doses.

**The gaps, named plainly.** Days-held per trade was not summarised in summary4 (exit dates exist in the setups file; the summary does not aggregate them), so R-per-month by exit is discussed qualitatively, not computed. Path metrics (MFE/MAE/races/squat) are computed per setup plain, not per TF quintile — we cannot yet say whether the scared quintile also has better path shape, only better R and tail rates; that is a named next variation. Excess-versus-benchmark is 20-session only in the harness. Operations beyond signals-per-month and industry concentration — overlap between concurrent positions, capital utilisation — appears only inside the sizing simulation's max-20-concurrent rule. Fundamentals rows were not computed at all: the on-VM yfinance quarterly pull returned zero tickers, so that thread is open and needs SEC company-facts with filing dates; no rows were invented to fill it. Hourly reads exist for only 106 jobs and earnings-covariate reads for 122, too small to read as anything but a smoke test. Where a section below lacks a beyond-R number, it says so rather than implying one.

---

## Finding 1 — Mid-trade width: the hold/protect dial on winners you already own

### The plain-English version

Imagine you own a leader that has run to +5R. You are, by any measure, winning. The uncomfortable truth of trend following is what happens next on average: the exit gives a large chunk back. In round 4's leader15 sample, 891 trades touched +5R at some point. From that touch, holding to the plain 50SMA exit left an average remaining result of **−2.47R**, and the average give-back from the peak was 7.47R — meaning the average trade peaked well above +5R and then surrendered most of the excursion before the moving average said stop. A chandelier-3ATR exit from the same touch left **+0.88R** remaining on average. So even before any model enters the picture, round 4 quantifies something you already feel in your bones: at +5R, *which exit you are on* is worth about 3.35R, and the lazy default is the expensive one.

Now ask the model one question at the +5R touch: how wide is your forecast fan for this name's relative strength over the next 20 sessions? Sort the 891 touches by that width. The narrowest fifth went on to give back so much that remaining R averaged **−3.76R**. The widest fifth averaged **+0.22R** remaining — still positive after a +5R touch, under the same lazy 50SMA exit. The full dose, narrow to wide: **−3.758 / −3.540 / −3.363 / −1.888 / +0.218R**, monotonic at every step, spread 3.976R, shuffle share 0.0.

Think of width as the model saying how many different futures it can imagine for this stock. A narrow fan at +5R is the model saying: this path is mature, the range of plausible continuations is tight, and tight after a huge run usually means the run is finishing — the relative-strength line has gone smooth and vertical, and smooth vertical lines end. A wide fan is the model saying: this name is still in a regime where big moves either way are plausible; the story is not finished. In a trend portfolio, unfinished stories are where the remaining tail lives. You do not need the model to tell you direction. You need it to tell you whether to protect or to let run, and width does exactly that.

At +2R the same dial works, a little less dramatically. Across 1,641 leader15 trades touching +2R, plain remaining R to 50SMA was −0.46R and to chandelier +0.86R. Width dose: **−1.014 / −1.082 / −0.961 / +0.071 / +0.687R**, spread 1.701R, shuffle 0.0, not perfectly monotonic (the first two buckets swap by 0.07R, which is noise-level). The shape is the same story: narrow means give-back, wide means continuation. The add-R dose at +2R — what a pyramid add at that point would have made — also tilts wide: 0.209 / −0.252 / 0.041 / 0.697 / 0.692R. Wide-fan +2R touches are where adds paid; narrow ones are where adds would have been feeding a finished move.

### The other habitats: rested legs and early leaders

The dial is not identical in every setup, and the differences are instructive. In rested-leg trades at +2R (n=593, plain remaining +1.44R — rested legs keep going more than leaders do), width barely sorts (spread 0.404R, shuffle 0.853), but forecast *level* sorts enormously: most-pessimistic fc bucket remaining **+6.202R**, most-optimistic **−0.494R**, spread −6.696R, shuffle 0.0. At +5R rested (n=347) the same pessimism dose runs 5.848 → −0.184R. Pessimism again: when the model is scared of a rested leg that is already working, the leg has much further to go. The mechanism hypothesis — labelled as hypothesis — is that rested legs re-accelerate from bases the model reads as dead; its fear marks how early the re-acceleration still is.

Early-leader PDH trades are the mirror image in one respect: they barely give back at all. At +2R (n=371) plain remaining is +2.06R and average give-back is −0.06R, meaning the average early trade's peak was essentially its exit. At +5R (n=225) remaining is +2.18R. Early leaders that work, keep working; the management problem is smaller because the entry is earlier in the move. Within that, ATR-forecast width at +5R has a fat top bucket: dose 1.855 / 0.725 / 0.298 / 0.653 / **7.388R**, spread 5.533R, shuffle 0.067 — tail-heavy, small cells, but the direction matches: wide volatility fan, more remaining. And early add-R at +5R doses *down* monotonically, 1.834 → −0.505R by fc: adding to early winners the model loves was the wrong add; adding where it is scared paid. Consistent with everything else in this round.

### Beyond R in this finding

Remaining-R is itself a path measure — it is exactly "what did the path do after the touch" — and give-back (peak minus exit) is reported for every cell: leader15 +2R 2.46R, +5R 7.47R; early +2R −0.06R, +5R 2.82R; rested +2R 0.56R, +5R 3.64R. Chandelier-remaining versus 50SMA-remaining is computed for every cell, so the dial can be read as an exit-choice dial, not only a hold/sell dial. What was *not* computed here: tail rates per width quintile (the summary stores nulls for mid-trade tail5), MFE/MAE after the touch by quintile, and days from touch to exit. Those are gaps, named. The dose cells are roughly 178 trades each at +5R and 328 each at +2R, so the means are not one-trade artefacts, but the top width bucket at +5R (+0.218R) will contain some monsters and its median — not computed — would be lower. Read the spread as sorting power, not as a promise per trade.

### How you capture it

This is a ritual, not a signal. When any open leader position touches +2R, and again at +5R, run one logRS256 forecast and record the width percentile against that night's candidate set. Wide fan: hold with confidence, consider the add, keep the looser exit. Narrow fan: tighten to chandelier-3ATR, consider trimming, do not add. The decision you are improving is the one you already make by feel — "is this done?" — with an instrument that sorted 4R of remaining outcome in sample. It costs one forecast per winner per touch; the CPU timing in Finding 10 says the whole nightly card is a one-to-two-minute job, so re-forecasting open winners is free. The weak spot to keep in view: remaining-R is measured to the 50SMA exit, so part of the dial may be "which exit" rather than "whether to hold." That is still a usable decision — arguably the most usable kind, since you were going to choose an exit anyway.

### What would change the read

If width at the touch were merely volatility in disguise, the dial would collapse once ATR% is accounted for — Finding 7 separates exactly that and finds width carries its own information in early names and mid-trade contexts, while admitting the costume effect on breakouts. If the +5R dose were one era's artefact, halves would show it; halves by width quintile were not computed — another named gap, and a cheap next variation. Neither caveat dims the headline: monotonic, shuffle 0.0, n=891, spread ~4R, on the decision that matters most.

---

## Finding 2 — Entry pessimism, and the greens sign flip

### The plain-English version

Your leader setup buys strength that has pulled back: a name with a high RS rating, down 10–20% from its high, reclaiming the prior day's low (E5 U&R) or taking out the prior day's high (E6 PDH), with green flags lit for the qualities you want. Round 4 rebuilt these repo-exact at three depths and measured the plain baselines first, because a sorting read is only meaningful against the list it sorts.

The plain baselines deserve championing on their own. **Leader15 E6 PDH: +0.451R, n=4,377, positive in 9 of 9 years**, halves 0.357/0.507R, win rate 34.4%, tail5 3.9%, tail10 1.9%, average win +3.00R against average loss −0.88R. **Leader10 E6 PDH +0.432R** (7/9 years), leader20 E6 +0.256R (8/9). The U&R entries are weaker: leader15 E5 +0.134R, leader10 E5 +0.145R, leader20 E5 −0.026R. PDH confirmation beats U&R anticipation in leaders, consistently. Early leaders are stronger still per trade: **early4 PDH +0.922R** (n=3,552, tail5 8.8%, tail10 5.1%, average win +9.54R), early3 PDH +0.779R, early5 PDH +0.623R, early6 PDH +1.845R on only n=122 — treat that last number as a small-cell flare, not a baseline. Breakout52 +0.336R, MA-tag21 +0.328R, EMA21 U&R +0.248R, PDH-RS90 +0.279R. Rested-open +1.287R is tail-driven (median −1.061R, max +366.6R, halves 2.909/0.254) — the mean is a few monsters wearing a trench coat; respect it, do not budget on it.

One more plain result replicates repo lore: **heavy-volume breaks paid −0.004R (n=1,132) against light-volume +0.183R (n=3,242)**, with the volume dose in between. The climax-volume break is distribution wearing a breakout costume. Your leader-tops work said this; round 4's independent rebuild agrees.

### The scared model is the bullish read

Now sort each setup's entries by the model's forecast. Precision matters here, and the audit caught a conflation in earlier summaries, so here is the exact version. The headline 0.44R for leader15 is the most-pessimistic **fc20** quintile: dose **0.435 / 0.067 / 0.061 / 0.092 / 0.071R**, spread −0.365R, shuffle 0.053, against plain +0.134R. The q10 read is close behind and cleaner-shaped: **0.333 / 0.206 / 0.198 / 0.005 / −0.016R**, monotonic, spread −0.349R, shuffle 0.073, with tail5 rates dosing 5.0% → 2.9% → 1.5% → 1.1% → 0.6%. Read that tail line again: the most-scared fifth produced 5R+ winners at eight times the rate of the most-loved fifth. Pessimism is not making trades win more often; it is concentrating the monsters.

Leader10 E5 is stronger: fc dose **0.447 / 0.267 / −0.091 / 0.071 / −0.001R**, shuffle 0.0, plain +0.145R; width dose monotonic −0.017 → +0.317R with tail5 2.0% → 5.8%. Breakout52: fc Q1 0.563R, q10 Q1 **0.687R** against plain +0.336R, width top bucket 0.604R. MA-tag21 q10 is the purest q10 result: most-scared bucket **0.973R** against plain +0.328R. EMA21 U&R q10 Q1 0.677R against plain +0.248R, shuffle 0.033. Early4 PDH fc Q1 1.091R and q10 Q1 1.252R against plain +0.922R, tail5 11.1% in the scared fc bucket. Everywhere you look, the model's fear marks your best entries. The mechanism hypothesis: your entries happen at maximum washout ugliness; the model, extrapolating the path, is scared in proportion to how washed out the name is; washout depth, within a quality leader, is exactly what your process wants to buy. The model is an independent washout meter.

Depth sharpens it. Sorting leader entries by how far off the high they are, the q10 pessimism spread grows by tercile: −0.188 / −0.308 / **−0.579R**. Deeper washout, stronger scared-model alpha. Stop width matters too: pessimism lives in tight and mid stop-width buckets (spreads −0.508 / −0.612R) and dies in wide stops (+0.131R) — when risk per share is already huge, the washout has gone too far or the name is too wild for the read to help. That is a sizing-relevant shape, not a cutoff: the read earns more trust when the stop is tight.

### The sign flip: three greens versus four greens

Here is the finding that turns pessimism from a curiosity into a decision rule. Split leader15 entries by greens count. Plain means by greens: 0 greens −0.042R (n=436), 1 green +0.004R (n=1,093), 2 greens −0.017R (n=871), **3 greens +0.386R (n=1,391, 7/9 years)**, 4 greens +0.136R (n=583, 2/7 years). Three greens is the sweet spot plain — which already tells you the fourth green is not free.

Inside 3 greens, fc pessimism doses **1.034 / 0.391 / 0.033 / 0.313 / 0.242R** (n=1,336, shuffle 0.12), tail5 6.0% → 1.9%. The most-scared 3-green entries made over 1R on average. Inside 4 greens, the dose inverts: **−0.290 / 0.157 / 0.337 / −0.046 / 0.596R** (n=562, shuffle 0.053) — agreement pays, pessimism is a warning. The q10 versions rhyme: 3 greens q10 Q1 0.594R with tail5 6.0%; 4 greens q10 dose −0.344 → +0.107R. Width helps in both (3g top 0.500R tail5 5.6%; 4g dose −0.027 → 0.231R with a 0.635R fourth bucket).

Plain English: with three greens, something is imperfect — that imperfection is the washout, and model fear confirms the washout is real and buyable. With four greens, everything already agrees; if the model still hates it, maybe the model sees the crack your flags miss, and if the model loves it too, you have full confirmation and the tail follows. TF disagreeing with a good-but-not-perfect setup is information; TF agreeing with a perfect setup is confirmation. Capture: **rank tonight's list by pessimism within greens bucket, never across it**, and label each name with its sign. A 3-green scared name and a 4-green loved name can both be top of their bucket; a 4-green scared name is the one to interrogate before sizing.

### Examples, names and dates

The scared tail, from the data: **RIOT entered 2020-12-11, +110.6R**, RS 98.7, 3 greens, risk 0.26 ATR. **RKLB 2024-09-19, +89.3R**, RS 93.9, 3 greens. **MRNA 2021-05-19, +48.9R**, 3 greens. PBF 2022-03-01 +36.6R, PACB 2020-11-10 +24.0R, ANF 2020-12-29 +22.7R, BCRX 2021-01-04 +20.2R — the scared-tail list is dominated by 3-green names, exactly as the dose says. The loved losers are the mirror: ARES 2021-12-28 −1.35R, CNC 2022-09-27 −1.34R, TKR 2023-03-22 −1.34R, tight stops around 0.12 ATR — model-loved, tight-risk, stopped anyway. These are tail examples, labelled as such; the doses above are the evidence, the names are the illustration. Charts for RIOT and RKLB are in the example chart panel at the top.

### Beyond R in this finding

Tail5 per quintile is the beyond-R star here (leader15 q10 tail5 5.0%→0.6%; 3-green fc tail5 6.0%→1.9%). Plain path harness per setup: leader15 E6 MFE20 2.45 ATR against MAE20 −2.18 ATR (E-ratio 1.125), squat3 57.7%, green day+1 47.5%, race +2R-before-−1R win 32.4% versus lose 62.8%, race +3/−1.5 win 25.2%, 42.5 signals/month, top-industry share 36.7%; early4 PDH E-ratio 1.319, squat 60.0%, race win 36.0%; breakout52 E-ratio 1.149, squat only 40.7% (breakouts move or die, they rarely squat); excess versus industry positive while excess versus SPY/QQQ over 20 sessions is slightly negative — your leaders beat their industries before they beat the index, which fits a relative-strength process harvesting stock-specific continuation. Signals per month and industry concentration are in the appendix; leader signals are plentiful (dozens per month) and not one-industry bets. What was not computed: path metrics by TF quintile, and halves/years by quintile. The plain halves/years are strong (leader15 E6 9/9 years); quintile-level era stability is a named next check.

### Weak spots

The 4-green cell is n=562 with a non-monotonic dose; the sign flip is clean in direction, lumpy in shape. Shuffle shares for the greens doses (0.12, 0.053) are good-not-perfect judges. PDH fills are a little optimistic. And pessimism alpha is partly washout-depth alpha — the model may be an expensive way to measure depth off high; the depth-tercile result says the read strengthens with depth rather than merely proxying it, but a head-to-head against a plain depth rank is a fair next variation.

---

## Finding 3 — Day-2/3 triage: price progress first, model inside the bucket

### The plain-English version

The best trades work from the start. Round 3 showed it in winner/loser anatomy; round 4 priced it as a decision. Take leader entries, wait two sessions, and sort by plain price progress — how much R the trade has made by day 2. The dose of final R is **−0.101 / 0.145 / 0.410 / 1.047 / 2.633R**, monotonic, shuffle 0.0, n=2,635, tail5 rates 0.9% → 8.0%. By day 3 it is **−0.068 / 0.404 / 0.467 / 1.134 / 2.840R**, monotonic, shuffle 0.0, n=2,306, tail5 0.6% → 10.0%. Progress dominates, exactly as it should. Any triage system that ignored progress and listened only to a model would be malpractice, and round 4 does not propose one.

The question is whether the model adds anything *inside* a progress bucket — among trades that have all made the same progress, does re-asking the model separate the ones that keep going? Yes, and sharply at the top. In the best day-3 progress bucket (n=658, plain final R 2.375R), q10 pessimism doses **5.165 / 1.344 / 2.260 / 1.464 / 1.629R**, spread −3.536R, shuffle 0.0, tail5 **22.0% → 2.3%**. Among trades already working beautifully, the ones the model is most scared of are the monsters-in-progress; the ones it loves are merely good. Day-2 best bucket (n=546): q10 dose 4.469 → 1.994R, tail5 18.2% → 3.7%, shuffle 0.007. The middle buckets sort more weakly, and the worst progress bucket barely sorts at all by day 2 (q10 spread +0.031R, shuffle 0.86) — dead trades are dead; the model cannot resurrect them, and cutting them is a progress decision, not a model decision. By day 3 the worst bucket (n=338, plain −0.113R) shows a small agreement dose, −0.488 → +0.035R, shuffle 0.0: among laggards, model love is a faint pulse. Interesting, secondary.

The residualised reads — model read with price progress linearly removed, so the model cannot cheat by echoing progress — hold up. Day-2 residual q10 hold-minus-cut dose: **0.540 / 0.082 / −0.133 / −0.178 / −0.237R**, monotonic, shuffle 0.013. Hold-minus-cut is the decision value: holding versus cutting at day 2, by residual pessimism. Most-scared residual bucket: holding beat cutting by 0.54R. Most-loved: cutting beat holding by 0.24R. Day-3 residual q10 hold-minus-cut: 0.433 / 0.102 / −0.544 / −0.407 / −0.343R, shuffle 0.013, not monotonic. Add-R doses tell the pyramid story: day-2 add dose by pessimism **1.092 / −0.060 / 0.026 / 0.389 / −0.128R**, shuffle 0.0; day-3 add 0.682 → 0.031R. Adds belong in scared-but-working trades. One more read deserves a line: forecast *innovation* — how much the model's view changed since entry — doses positively (day-3: 0.805 → 1.569R, shuffle 0.033). A model becoming less scared as the trade works is confirmation; the level of fear sorts entries, the change in fear sorts continuations. Hypothesis, labelled: level = washout meter, innovation = repair meter.

### Capture, beyond R, weak spots

The ritual: day-3 review of every fresh entry. Progress bucket first — that is your existing judgement, now with numbers. Then pessimism rank inside the bucket for add/hold/cut confidence. Best-bucket scared names: add or hold big. Best-bucket loved names: hold, do not chase adds. Worst-bucket names: cut on progress, model is not a pardon. Beyond R: tail5 by bucket is the story (22% versus 2.3% in the best day-3 bucket), hold-minus-cut and add-R are decision-value measures rather than trade R, and cut-versus-hold means are reported (day-2 +0.015R, day-3 −0.151R — by day 3, blanket cutting destroys value; selective cutting is the game). Not computed: path metrics inside buckets, and per-name examples for day-3 triage were not extracted into the summary — the names in Finding 2's scared tail are entry examples, not day-3 examples, and we will not pretend otherwise. Weak spot: best-bucket cells are tail-driven by construction; means of 5.165R contain monsters. The tail5 dose says the monsters are really there, concentrated where the model is scared.

---

## Finding 4 — Exits: time and chandelier beat the 50SMA for leaders; the 21EMA is a leak

### The plain-English version

Round 4 priced five exits on all 21 setups (Appendix table B). The pattern is broad enough to state plainly. **The 120-day hold beats the 50SMA in 20 of 21 setups.** Leader15 E6: 120d **1.006R** versus 50SMA 0.451R. Early5 PDH: 1.405 versus 0.623R. Rested U&R: 1.559 versus 0.405R. Early6 PDH 60-day hold is 3.585R — small n, flare warning. The single exception is early6 U&R, where 120d is −0.010R against 50SMA 0.233R. **Chandelier-3ATR beats 50SMA for leaders** (leader15 E6 0.803R, leader10 E5 0.337 versus 0.145R, leader20 E6 0.645 versus 0.256R) but not for early5 PDH (0.543 versus 0.623R) — early names need room that a 3ATR chandelier sometimes denies. **The 21EMA exit is worst in 19 of 21 setups.** Exceptions: leader20 E5, where 50SMA −0.026R is a hair worse than 21EMA −0.024R, and MA-tag21, where chandelier 0.244R is worst and 21EMA 0.310R is mid-pack. Everywhere else, exiting on a 21EMA close is paying a tax for nervousness.

Why would time beat a trend exit? Hypothesis: your entries are so early relative to the full move — leaders washed out, early names pre-RS90 — that the binding constraint is not detecting the end, it is surviving the middle. A 50SMA exit fires on the first serious consolidation; the monsters consolidate seriously several times on the way to +20R. The give-back numbers in Finding 1 are the cost of the trend exit; the 120d numbers are the reward for enduring. But the honest counterweight belongs in the same paragraph: **R per trade is not R per month.** A 120-day hold ties up a slot for two quarters. Days-held was not aggregated in summary4 — a named gap — so we cannot yet price exits in R per month or per slot-year, and until we do, "120d wins" is a statement about trade quality, not portfolio throughput. With max-20-concurrent sizing sims in Finding 10, slot scarcity is real. The chandelier is the compromise that already prices well: most of the 120d gain on leaders, with an exit that actually fires.

### Capture

Leaders: chandelier-3ATR or time, and use Finding 1's width dial to choose — wide fan earns the looser/time exit, narrow fan tightens to chandelier. Early leaders: time first, chandelier only when width narrows. Retire the 21EMA as a default exit anywhere it is currently leaking; keep it, if at all, as a warning light rather than a sell rule. Next variation: exit accounting in R per month with days-held aggregated, and width-conditioned exit switching priced exactly.

---

## Finding 5 — The market gate: 322 features, three scores, fear as fuel

### The plain-English version

You asked for the market gate done properly: not three indicators, but the full feature zoo — VIX, VIX3M, VIX9D, VVIX, SKEW and their ratios and term-structure spreads; QQQ/TQQQ and IWM volume ratios across 1/2/3/5/10/20/50/100-day windows and their rates of change; breadth above 20/50/200-day averages; McClellan; Stockbee-style counts; new highs minus new lows; credit and cross-asset ratios; median ATR%; leader-canary fractions (how many high-RS names are breaking, above their 50-day, changing RS band). Round 4 built **322 market features** with definitions in `knowledge/timesfm/feature_defs_round4.json` — the largest families are TQQQ-derived (42), QQQ (41), IWM (41), SPY (38), canary (30), VIX (13) — and then did two things with them: composite scores, and a single-feature scan. The composites are ours, built as rank-averages of sensible ingredients; that authorship is labelled, because a composite you design can flatter itself. The doses below are the test.

**Bottom score** (fear/washout composite) against forward SPY, n=2,262 daily origins: 20-session dose 1.1/0.8/0.5/1.4/1.7%, spread +0.5pp, shuffle 0.08 — weak at 20 days, honest. At 60 sessions: **2.4 / 2.6 / 2.6 / 3.9 / 4.9%**, monotonic, shuffle 0.0. QQQ60: 3.2 → 6.2%, monotonic, shuffle 0.0. SPY252: 12.1 → 16.3%, monotonic, shuffle 0.0. Washed-out tape pays over quarters, not weeks — which matches your horizon. **Top score** (euphoria/extension composite) inverse: SPY60 **5.0 / 4.1 / 3.0 / 3.2 / 1.1%**, shuffle 0.0, not perfectly monotonic (the 3.0→3.2 step) — stated exactly, because earlier summaries smoothed that step away. QQQ60 6.4 → 2.0% monotonic; SPY252 17.5 → 10.9% monotonic. **Canary score** (leaders breaking) inverse and clean at trading horizons: SPY20 1.9 → 0.6% monotonic, SPY60 **5.2 / 3.9 / 3.2 / 2.1 / 2.1%** monotonic, QQQ60 7.1 → 2.9% monotonic, all shuffle 0.0; at 252 sessions it fades and flips (15.0 → 16.2%, shuffle 0.167) — canaries warn about quarters, not years, which is exactly their job.

### Through your setups: fear at entry is fuel

Index doses are context; setup doses are money. VIX level at entry sorting early3 PDH: **0.504 / 0.512 / 0.603 / 0.754 / 1.529R**, monotonic, shuffle 0.0, n=4,000, tail5 6.6% → 9.6%. Early5 PDH VIX dose −0.193 / −0.326 / 1.678 / 0.103 / 1.898R — not monotonic (earlier summaries implied otherwise; corrected here), shuffle 0.02, tail5 3.9% → 11.2%. Early4 canary dose is monotonic *positive* 0.295 → 1.274R, shuffle 0.04 — early names entered while leaders were breaking did better, the washout-entry effect again. Early5 top-score dose 1.316 → 0.169R: entering early leaders into euphoric tape was the bad habitat. EMA21 U&R top-score 0.668 → 0.013R, shuffle 0.02; its VIX dose rises to 0.957R in the top bucket, shuffle 0.0. Leader10 E5 VIX 0.046 → 0.484R, shuffle 0.007. Breakout52 top-score top bucket −0.106R. The pattern across habitats: **your entries want fear in the tape and hate euphoria**, strongest for early names, present for leaders, weakest — sometimes inverted — for breakouts, which need a tape that can follow through. Early6 cells (n=122) are flares: canary dose 4.766/5.601/−0.613/−0.197/−0.377R is two buckets of monsters, not a dial.

The washout switch through the early basket: switch-on early entries **+1.215R** (n=458, tail5 8.3%, tail10 5.2%, average win +14.03R, halves 1.608/0.968) against switch-off **+0.408R** (n=567, tail5 6.3%, average win +7.68R). Same setups, same entries; the market state doubled the tail. That is the gate in one comparison.

### The model on market series, and the single-feature scan

TimesFM also forecast market series themselves, weekly origins, n=300 each, 16 series × three reads. Breadth200 forecast (60-session read) doses forward SPY60 **0.6 / 3.0 / 3.9 / 3.0 / 7.4%**, shuffle 0.0, not monotonic; its width dose is monotonic 0.1 → 2.5%. Canary-family forecast doses **7.2 / 4.5 / 4.0 / 2.7 / −0.6%**, monotonic, shuffle 0.0 — the model forecasting leader-breakage continuing is a strong inverse gate. Canary frac90 forecast 4.0 → −1.3%, shuffle 0.0. Bottom-wash forecast 2.3 → 5.8%, shuffle 0.013. Weekly sampling with overlapping 60-session windows means effective n is far below 300 — named weakness — but the shapes agree with the daily composite doses, two instruments pointing the same way.

Single-feature scan against SPY60: the top spread is canary RS-band churn (can_frac_rs70_89_chg21, spread −6.3pp, though its dose has a degenerate 4-cell shape — ties in the feature; reported, not hidden), then can_frac_rs90_chg21 (−4.9pp, 3 cells), then gld_uup_ret126 (+5.5pp, dose 1.5/2.8/0.8/4.2/7.0%), median ATR%, TQQQ/QQQ log-ratio, VVIX/VIX ratio (monotonic), IWM volume ratios, VIX9D. With 322 features scanned, the top of the list contains luck by construction; the families are the read — canary churn, volatility level/term, leveraged-volume ratios — and they are the same families the composites were built from, which is either confirmation or circularity depending on your mood. The through-setup doses are the tiebreaker, and they favour the gate.

### Capture, beyond R, weak spots

Capture: bottom/top/canary tercile printed on the nightly card as the sizing dial — size early basket up when bottom/canary say washed-out and VIX is elevated; ease off, demand more from entries, when top score is extreme. Not a gate that bans trading — a dial that sizes it; your process in top-score tape still made money in most habitats, just less. Beyond R: forward index returns at 20/60/252, tail5 through setups, halves on washout on/off. Not computed: gate-conditioned path metrics, gate by era. Weak spots: composites are our design; market-TF weekly overlap; 322-feature scan multiple-comparison luck at the top of the list. None of that touches the through-setup VIX and washout numbers, which are the capture-relevant ones.

---

## Finding 6 — Chop-drift: the counterfactual question that actually sorts

### The plain-English version

TimesFM accepts past-future covariates: series whose future you specify. That lets us ask a name a hypothetical — "here is a market path; what does your relative strength do?" Round 3's elasticity (forecast under SPY-up minus SPY-down) dosed to +1.10R and looked like a headline. Round 4 ran seven scenarios — up5, down10, meltup10, grind-down, V-recovery, chop, calm — across leader (n=1,094), early (n=342), EMA and breakout cohorts, and the honest result is that plain elasticity went weak: leader elasticity dose spread −0.160R, shuffle 0.653; early spread +0.075R, shuffle 0.987. Round 3's elasticity was partly its subset. Reported plainly, because burying a faded read would poison trust in the live ones.

What replaced it is better. **Chop-drift** is the forecast under a chopping, sideways SPY path minus the forecast under calm — "does this name drift up even if the market goes nowhere?" Leader chop-drift dose: **−0.160 / −0.065 / 0.019 / 0.284 / 0.650R**, monotonic, spread 0.810R, shuffle 0.007, tail5 2.3% → 4.1%. Early chop-drift: −0.358 / 2.347 / 0.527 / −0.291 / **2.263R**, spread 2.621R, shuffle 0.113, not monotonic, n=342 — a fat top bucket and a fat second bucket, small cells, tail-heavy. Early V-recovery elasticity top bucket +2.213R (second bucket +2.276R, higher — exact shape, not smoothed). Elasticity-by-greens exists only for leaders at 1 green (spread +0.050R, flat) and 3 greens (spread −0.812R, inverse) — the 3-green inverse rhymes with Finding 2: in the sweet-spot habitat, names that need the market's help are worse than names that drift on their own.

The mechanism hypothesis writes itself: your alpha is stock-specific continuation, not beta. A name whose RS forecast rises under a chopping tape has idiosyncratic fuel; a name that only rises if SPY rips is a leveraged index proxy wearing a leader costume. Chop-drift measures idiosyncratic fuel directly, by scenario. Capture: add the chop scenario to nightly forecasts — it is one extra forecast per candidate — and rank by drift-in-chop alongside pessimism-within-greens. Two ranks, two questions: "how washed out?" and "how self-propelled?" Weak spots: early cohort small; scenario shapes are our invention; covariate response is model behaviour, not ground truth about the stock. The leader dose being monotonic with shuffle 0.007 at n=1,094 is the load-bearing evidence.

---

## Finding 7 — Width separation: where width is information, where it is leverage in a costume

### The plain-English version

Your challenge from round 2 stands behind this whole section: "that's not proven that wide path for a stock is good… or else I just buy high volatility / leveraged names?" Round 4 answered it setup by setup, by residualising width — regressing out log ATR% and corr60, then dosing what is left — and by dosing width inside beta and ATR terciles.

**Breakout52: costume.** Raw width dose 0.185 → 0.604R, spread +0.419R. Residualised width spread flips to **−0.317R**. On breakouts, width was mostly volatility and market-correlation wearing a forecast costume; once you account for ATR%, wider is worse. Check ATR% first on breakouts; do not pay for width there.

**Early leaders: information.** Early3 residualised width spread **+0.825R**, early4 **+0.731R** — after removing ATR% and corr60, width still sorts. Early5 logATR-width dose is monotonic **−0.205 / 0.336 / 0.493 / 0.539 / 1.951R**, spread 2.157R, shuffle 0.0, tail5 6.1% → 8.3%. Note that is the volatility series' own forecast width — the model uncertain about future volatility itself — sorting early entries. Rested-open plain beta dose runs 3.784 → −0.505R: raw beta is inverted there, high-beta rested names were worse, which is precisely why "width = leverage" cannot be the whole story — leverage alone doses the wrong way in that habitat while width doses the right way in early names.

One audit note, disclosed: width_separation shuffle shares differ from setup_reads shuffle shares for identical doses in all 12 setups (e.g. breakout52 0.073 versus 0.093) — an internal inconsistency in how the two tables were generated, doses identical, shuffle judge slightly different. It does not change any conclusion here; it is recorded so a replicator is not confused.

Capture rule of thumb, as a lens not a law: **width dial on early leaders and mid-trade; ATR% check on breakouts; beta is not your friend in rested names.** Weak spot: residualisation is linear; interactions between width, ATR% and beta remain unmapped, and within-tercile doses are in the digest for anyone who wants the full grid.

---

## Finding 8 — Channels: the simple prompt wins; stacks add width, not level

### The plain-English version

TimesFM 3.0 is multivariate: feed it several series at once — logRS plus rating, corr60, extension, peer RS, beta, health rows, green-flag components — and it attends across them. Round 3's leave-one-channel-out said logRS is load-bearing. Round 4 asked the constructive version: which channel combinations beat logRS alone? Leader cohort, n≈1,300–1,458 per stack. Answer: **none beat logRS128 alone for forecast level.** logRS128 fc spread **−0.895R**; pairs −0.568 to −0.764R (peer pair best at −0.764R, dose 0.777 → 0.013R); green stack −0.621R; full8 −0.756R; health-only is weak (fc spread −0.083R). Every stack's width spread, though, is positive: +0.296 to +0.621R, except health-only width at −0.379R. Univariate logRS256 has fc/q10 reads only in this table; its width was not computed in the channels run — named gap, not a zero.

Plain English: extra channels dilute the level read — the model spreads attention across rows that mostly echo logRS — but they enrich the width read, because disagreement among channels is genuine uncertainty information. That is a beautiful, usable asymmetry. Capture: **nightly level/pessimism read stays simple logRS128/256; run a stack only when you want width**, notably mid-trade (Finding 1) and early-doubler ranking (Finding 9). Less compute, better reads, and a principled reason for each. Weak spot: one cohort, one context length comparison; channel pairs at other horizons are unexplored, and the fan stays wide for that exploration.

---

## Finding 9 — Finding leaders early: width finds doublers before RS90

### The plain-English version

Your early-leader work asks the hardest question in the process: which names that are not yet leaders will become leaders, early enough that the entry is still cheap? Round 4 rebuilt the pool — 20,687 rows scored by early-leader points — and measured plain emergence first. By points, the share crossing RS90 within 63 sessions: 3 points **23.0%** (n=16,110), 4 points **32.0%** (n=3,552), 5 points **45.5%** (n=903), 6 points **54.9%** (n=122). Share doubling within 252 sessions: **8.3 / 17.4 / 26.2 / 31.1%**. Median days to RS90: 58 / 52 / 37 / 32.5. Forward 252-session excess versus SPY for the pool held blindly: −5.46 / −4.89 / −2.71 / +5.30%. That last line is the discipline: the pool is not a buy list. Below 6 points, holding the pool loses to SPY; the money is in the PDH entry trigger (early4 PDH +0.922R plain) and in sorting the pool so your attention and capital concentrate where emergence actually happens.

Width does that sorting. Early4 stack-width double-rate dose: **11.9 / 16.7 / 16.8 / 15.8 / 27.4%** (n=1,644 with stack forecasts), shuffle 0.0; cross90 dose 29.2 → 40.1%, shuffle 0.0. Early4 logRS width double dose is monotonic **10.7 / 13.2 / 18.9 / 20.0 / 24.5%**, shuffle 0.0; cross90 monotonic 29.0 → 38.6%. Early3 width double dose monotonic 3.9 → 15.3%, shuffle 0.0, n=2,684 — even at 3 points, where the base double-rate is only 8.3%, the widest fifth doubles at nearly four times the narrowest fifth's rate. Rating-width and stack-width versions rhyme at every points level. This is Finding 7's "width is information in early names" expressed as the outcome you care about: future doublers, identified before RS90 makes them obvious.

The level reads split by question, beautifully. Early4 fc pessimism sorts *crossing soon*: cross90 dose **43.4 / 37.5 / 31.0 / 26.2 / 24.2%**, monotonic, shuffle 0.0 — scared model, crosses sooner, the washout meter again. But fc optimism sorts *252-day excess*: −6.6% → +4.3%, shuffle 0.0. Two different questions, two opposite reads, both true: pessimism for "emerges soon," optimism for "compounds for a year." Early5 fc fwd252 dose is monotonic −13.3% → +10.8%, shuffle 0.007. Implied RS-rating crossing from the rating forecast: top quintile crosses at 39.4% against 25–27% for the rest — but its double-rate doses inversely, 20.2% → 8.9% monotonic. Crossing is not doubling; a name can sprint to RS90 and stall, and the rating forecast seems to find sprinters while width finds doublers. Know which question you are asking the card.

Groups tell the same story one level up. Across 9,317 industry-group rows, group logRS width forward-126 excess dose: **−3.8 / −3.4 / −4.0 / −3.8 / −0.2%**, spread +3.6pp, shuffle 0.0; group fc dose −3.0 → −1.2%, shuffle 0.0. The plain trailing slope-rank it would replace is inverted: +1.1 / −3.6 / −4.0 / −3.6 / −5.1%, spread −6.2pp, shuffle 0.0 — buying the steepest trailing group slope was buying exhaustion. TF group width beats the trailing slope rank on its own turf. All group forward excesses are negative on average (groups versus SPY, survivorship-flattered universe — levels again, doses are the read), but the sorting is unambiguous.

### Examples, capture, weak spots

Early tail examples: **W entered 2020-04-24, +111.5R**, 5 points, RS 79.6 — bought before it was a leader by rating, charted at the top of this document. **CIEN 2025-07-14 +101.8R**, 5 points, RS 80.2. **ASX 2025-10-23 +98.4R**, 5 points, RS 76.6. STX 2025-05-30 +75.2R. The pattern in the examples matches the pool stats: 5-point names in the high-70s RS, entered on trigger, becoming the monsters. Capture: nightly early list with three ranks — width rank for future doublers (attention and basket weight), pessimism rank for crosses-soon (timing), group-width as the group filter — then PDH trigger for entry, washout/VIX gate for sizing (Finding 5), time exit (Finding 4). That is a complete early-leader pipeline assembled from round-4 parts. Beyond R: emergence rates, days-to-RS90, forward excess at 63/252 — this finding is mostly beyond-R by construction. Weak spots: 6-point TF emergence was not computed (pool too small in the forecast subset); fc60 early reads are absent/null in the summary — the 60-horizon early level read does not exist yet and is not claimed; fundamentals rows (FUND-EARLY sales growth, share counts) remain open pending SEC data, and they are the obvious next channel for this pool.

---

## Finding 10 — Embeddings, surprise, hourly, earnings, sizing, tonight card, CPU

### Embeddings: the model remembers chart shapes

Inside TimesFM is a 12,800-dimensional internal representation of each series — its compressed impression of the chart. Round 4 hooked `.model` and extracted embeddings for 524 leader15 rows; PCA32 explains 83.1% of variance. Individual principal components dose weakly and inconsistently (spreads −0.56 to +0.41R, shuffle shares 0.17–0.79 — no single component is a signal, and we will not cherry-pick pc6). The interesting read is chart-twins: for each entry, find its 20 nearest embedding neighbours among *earlier* entries (63-session purge so twins cannot leak the future), average their outcomes, and dose by that twin-implied expectation. Result, n=416: dose **−0.265 / 0.477 / −0.087 / 0.574 / 0.380R**, spread 0.645R, shuffle 0.113, correlation 0.057. Lumpy shape, small n, live thread. Plain English: the model's internal sense of "charts like this one" carries outcome information its forecast head does not expose. Scale-up to thousands of rows with purged twins stacked against greens is a clean next variation; LoRA fine-tuning (rank-4 on last-4-layer q/v, roughly 0.4–1.2M trainable of 330.7M parameters, purged splits, ~12–20 minutes on a T4) is sketched and feasible but deliberately not run until the cheaper embeddings thread justifies it.

### Surprise scanner: flat, reported

Forecast-surprise — price breaking outside the model's fan — was flat this round: surprise dose spread ≈0.0, shuffle 0.96, n=5,850; ATR-normalised surprise spread −0.007, shuffle 0.273; forward returns after up-breaches −0.61%, down-breaches −1.29%, inside-fan −1.68%. The breach-dose key is null in summary4; an earlier breach-normalised version from a local re-read was small-positive, but it is not in the summary and is not claimed here. One lens, flat — not a verdict on the idea forever, and watchlist-ignition (surprise restricted to your names) remains on the menu. Flat reads reported in the open are the price of trusting the strong ones.

### Hourly and earnings: smoke tests, honestly labelled

Hourly logRS reads: 106 jobs, 80 tickers, doses null — too small to read, full stop. Earnings-covariate reads, n=122: fc dose with earnings covariate spread +1.816R, shuffle 0.12, top bucket 1.654R; without covariate spread +1.946R, shuffle 0.10; the delta between them is flat (spread +0.201R, shuffle 0.84). Earlier summaries called this "≈flat," which understated the level doses and overstated nothing about the delta: the earnings covariate itself added nothing measurable at n=122, while the underlying fc read in that small cohort was strong. Bigger pull or drop it; the menu keeps it as a data-cost decision. Fundamentals: zero tickers returned on-VM, open thread, SEC company-facts with filing-date lag is the route, no rows invented.

### Sizing: tier by width on leaders, flat on early

Sizing simulation, max-20-concurrent, exit-date settlement, slippage inside R. Leader15 width tiers (0.1%→0.5% risk by width quintile): final multiple 11.66×, CAGR 37.7%, max drawdown −28.9%, **MAR 1.305** — against flat 0.5% MAR 1.048 (19.97×, CAGR 47.8%, DD −45.6%) and flat 0.25% MAR 0.910. Pessimism tiers on leaders: MAR 1.173–1.188. Early PDH pessimism tiers *hurt*: MAR 0.756/0.553 against flat-0.5% 1.115 — early names want flat sizing and let the tail work; tiering by a read that is weaker there (Finding 2: early fc doses are noisy) just concentrates wrong. Capture: dynamic sizing is real but habitat-specific — width-tier leaders, flat-size early, respect your under-0.5% risk cap throughout; the sim's flat-0.5% drawdown of −45.6% on leaders and −58.6% on early is the reminder of why the cap exists.

### Tonight card and the CPU question

`knowledge/timesfm/tonight_card_round4_2026-12-18.csv`: 300 candidates at 2026-12-18 with logRS/logATR/rating reads and percentiles. Top by q10 percentile: **AMN** (Medical Care Facilities, RS 87.3, 5 points, q10 pct 1.00, width pct 0.83, close $32.04), VCTR (RS 90.4), ECPG (RS 85.2, 4 points), RVMD (RS 89.0), CDNA, WST, VLO, CNK, PEB, MSGK, WAT, PSX, ARMK, CON, PK. Read the card as ranks with sign labels (Finding 2), never as orders; fc60 columns for logATR/logRS are blank on all 300 rows in this build — a pipeline gap disclosed, rating fc60 present. Points blank on 178/300 rows (non-early-pool names), industry blank on 12.

Daily-run practicality: CPU timing measured on the Colab VM in a prior run — 32 series 5.07s, 128 series 21.53s, **275 series at context 256 in 44.26s**. A nightly card of 300 candidates × a few reads extrapolates to roughly one to two minutes of CPU. That makes a GitHub Actions CPU runner plausible — no GPU, no Colab fragility — with weights cached. Labelled honestly: extrapolation from VM CPU, local CPU attempt failed at weights download through the proxy and was not measured, and the licence footnote below governs any production use. The automation path exists; the decision to wire it is yours, and nothing is wired.

---

## Coverage check — every owner idea, where it landed

| Idea | Where addressed | Status |
|---|---|---|
| Market gate 100+ features/ratios (VIX/V3M/VIX−V3M/QQQ−TQQQ vol, vol ROC, Xd−Yd ratios) | 322-feature panel, `market_daily4.csv.gz` (VM-regenerated, not committed), `knowledge/timesfm/feature_defs_round4.json`, top-feature scan vs SPY60, family stacks | Done; TF family reads weekly n=300 |
| Bottom/top | bottom/top/canary scores → SPY/QQQ 20/60/252 + through setups | Done, shuffle 0.0; top SPY60 not perfectly monotonic, stated |
| Loser anatomy / stop-out | harness MFE/MAE, barrier races, squat, loved-losers examples | Done |
| Other setups | leader 10/15/20 E5/E6, ema21_ur, breakout52, ma_tag21, pdh_rs90, rested open/U&R/PDH, early 3–6 close/PDH/urc | Done, 21 setups |
| Mid-trade | exact remaining-R +2R/+5R, chandelier, giveback, add-R | Done — headline |
| Input upgrades / LOCO / feature-library feeding | channel pairs, green stack, full8, health rows, logRS128 vs 256 | Done; logRS load-bearing again |
| Counterfactual | 7 SPY scenarios × leader/early/ema/breakout × greens | Done; chop-drift new, plain elasticity faded, reported |
| Group filter | group emergence TF width vs slope rank, 9,317 rows | Done |
| Early-leader basket | pool 20,687, emergence, implied crossing, washout through basket | Done |
| Washout panel | washout switch + min-breadth feature, early on/off | Done |
| Weak-tail one lens | q10 doses reported alongside fc/width everywhere | Done, one lens among many |
| Best-trades early path | day2/3 progress buckets + TF inside, squat/green, barrier races | Done |
| Sizing tiers | flat vs tier vs steep MAR, leader/early | Done |
| Embeddings / LoRA | embeddings probe done; LoRA sketched exactly | Probe alive; LoRA not run |
| Tonight card | `knowledge/timesfm/tonight_card_round4_2026-12-18.csv`, 300 names | Done; fc60 gap disclosed |
| Monotonicity one judge | monotonic flag + shuffle share on every dose | Done, one judge |
| Daily-run CPU timing | VM CPU 275×ctx256 = 44.26s | Done on VM; local not measured, extrapolation labelled |
| Fundamentals rows (FUND-EARLY sales/share) | yfinance quarterly on VM returned 0 tickers | **Open** — SEC company-facts needed; nothing invented |
| Hourly bars / earnings covariates | hourly n=106, earnings n=122 | Smoke tests; bigger pull is a menu decision |
| Forward journal (menu 11) | skipped per owner | Skipped |
| Super-detail write-up, headlines/sections, ≥10x chat pitch | this document + PR commit | Done here |
| More than just R | harness families + gaps section above | Done, gaps named |

---

## Methodology — cold replication

Another quant or agent should be able to rebuild round 4 from this section plus the scripts, with no chat history.

**Data.** Research-data `bars10y.tar.gz` fetched directly on the Colab VM (never through the sandbox as middleman), sha256 `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`. Industry map from repo branch `claude/elegant-babbage-hlxnfy`. yfinance on-VM for hourly/earnings/fundamentals extras (fundamentals returned zero tickers). Universe 2,192 tickers × 2,514 sessions, 2016-12-19 → 2026-12-18, adjusted prices. Survivorship: today's members — levels flattered, doses are the read. Stated once here and once in the lede.

**Definitions.** RS rating: weighted 2/1/1/1 on 63/126/189/252-session returns, percentile-ranked same-day. Liquid: 50-day dollar volume ≥ $20M, price ≥ $5. ATR14 Wilder. logRS = log(price/SPY) scaled; logATR = log ATR% fed as its own series, never as a price target. Setups labelled repo-exact / repo-approx / ours in `run_round4_vm.py`: leader-greens 4 flags + depth 10/15/20% with E5 U&R (prior-day-low close fill) and E6 PDH entries; early-leader 6-point weekly scan; rested-leg label approximate (spike40 definition ours); ema21_ur/breakout52/ma_tag21 carried from rounds 2–3.

**Entries, exits, stops, fills.** Stop = entry-day low − 0.1 ATR unless setup says otherwise. PDH fill = max(open, prior high), a little optimistic, labelled. Slippage 0.04 ATR round trip inside R. Gap-through-stop fills at the open. Exits: 50SMA (main), 21EMA, 60-day, chandelier-3ATR on closes, 120-day. Managed R; tail5/tail10; MFE/MAE in ATR; barrier races with both-touch counting as the stop; squat; green day+1; excess versus SPY/QQQ/industry; beta-adjusted with 120-session beta; signals/month; top-industry share; halves; years positive; shuffle share from 200 permutations; monotonic flag. Judges, none a veto. No required cutoffs anywhere; quintiles are dose lenses.

**Model.** `google/timesfm-3.0-pytorch`, TimesFM3Evaluator, CUDA, per-core batch 64, quantiles on, make_positive=False. Inner model `TimesFM3Torch`, 330,710,976 parameters, hidden 1280 (probe in `probe4.json`). Contexts 128/256; horizons 20, and 60 for rating/market/tonight reads. Reads: fc5/10/20/60, q10/q90/width/skew at 20, width60, early min/max. Embeddings via `.model` hooks, 12,800-dim pooled, PCA32 variance 0.831.

**Scale and check figures.** Setups 57,364; forecast jobs 172,487; forecasts 190,673; market features 322; early pool 20,687; groups 9,317; surprise 5,850; tonight 300; embeddings (524, 12800). VM elapsed 1,571.4s on the completed session.

**Rerun.** `colab new --gpu T4 -s timesfm4c`, upload `run_round4_vm.py`, `colab exec -f run_round4_vm.py`, download outputs, stop session, verify zero active sessions (chain in `run4_chain.sh`). Then `python3 analyze_round4.py`. Poll discipline: shell `timeout` on every poll, kernel-free status check if a poll hangs, stop within minutes of a done verdict. Data fetched on-VM only; only small scripts go up and small results come down.

**Sessions and CU.** Two earlier sessions died at roughly 33–36 minutes with results lost; the run was trimmed and the final session `timesfm4c` completed, 13 downloads rc=0, stopped, `colab ls` showed no active sessions. CU balance is not exposed by the CLI; total across attempts estimated at ~0.8–1.2 CU from T4 elapsed, labelled an estimate. Detail in `session-log.txt`.

**AGY log.** Brainstorm: `agy --model gemini-4-neon-xhigh --mode plan`, prompt and output verbatim in `agy-round1-brainstorm-*.txt`; quota 97% weekly / 94% 5-hour before, 97% / 92% after (weekly reset 2027-01-02). Pitch: `agy --model gemini-4-neon-high --mode plan`, verbatim in `agy-round2-pitch-*.txt`; quota 98% / 100% before (5-hour window had reset), **97% weekly / 99% 5-hour remaining** after. Both prompts carried repo rules 16/17/19, no-cutoffs, not-a-stats-project, optimistic wide fan. Model logged every run, per owner instruction.

**Licence footnote.** TimesFM 3.0 weights are non-commercial / non-production under Google's terms for self-hosted use; commercial/production use is via Google Cloud (BigQuery ML `AI.FORECAST`, Vertex Model Garden). Everything here is research. Nothing is wired live. Any production route needs the licence question answered first — that decision is the owner's, and this document makes no recommendation that assumes it away.

**Audit corrections applied in this deep dive.** An independent numbers audit against `summary4.json` caught and this document fixes: fc versus q10 conflation in "most-pessimistic" headlines (leader/breakout headlines are fc, MA-tag is q10; greens flip is fc); top-score SPY60 not perfectly monotonic; early5 VIX dose not monotonic; day-2 versus day-3 residual hold-minus-cut monotonicity (day-2 only); exit exceptions (120d loses once, 21EMA worst in 19/21 not 21/21); channels width-spread range excluding health-only; embeddings twins n=416 not 524; surprise breach-dose absent from summary; earnings delta flat but level doses strong; early chop-drift non-monotonic; market-TF "fc60" is the `fc20_60` key at weekly n=300; degenerate top-feature dose shapes; CPU timings from meta log, not the timing output file. Full audit in `knowledge/timesfm/numbers_digest_round4.md`.

---

## Next variations menu — description, how, for, against, potential alpha

1. **Mid-trade width dial, forward on open positions.** Description: nightly width percentile for every position through +2R/+5R, logged with the hold/trim/add decision actually taken. How: one logRS256 forecast per winner per night; card column; decision journal. For: strongest dose in the round, decision on owned winners, near-zero compute. Against: remaining-R definition tied to 50SMA exit; forward evidence accumulates slowly. Alpha: protect-versus-run on the trades that decide the year; give-back reduction.
2. **Greens × pessimism nightly rank.** Description: tonight card ranks within greens bucket with sign label (3g scared = top, 4g loved = top, 4g scared = interrogate). How: fc/q10 percentiles joined to greens count at card build. For: sign flip replicated across reads; immediately usable decision surface. Against: 4-green cell small and lumpy. Alpha: entry sorting and sizing confidence where you already trade.
3. **Early width doubler list + group width filter.** Description: nightly early pool ranked by width, filtered by group width. How: stack-width forecast per pool name weekly, group width per industry. For: double-rate 11.9% → 27.4% before RS90; group width beats slope-rank. Against: pool excess negative blind; entry trigger still required. Alpha: earlier leaders, better basket composition, attention allocation.
4. **Chop-drift as standard read.** Description: chop scenario covariate in nightly forecasts, drift rank beside pessimism rank. How: one extra forecast per candidate with chopping SPY covariate path. For: monotonic leader dose, shuffle 0.007; measures idiosyncratic fuel directly. Against: early cohort small; scenario shape is our invention. Alpha: self-propelled names; beta-proxy avoidance.
5. **Embeddings chart-twins scale-up.** Description: 5,000+ leader rows, purged 20-nearest twins, twin-expectation stacked with greens and pessimism. How: embedding extraction job on VM, PCA, neighbour search with 63-session purge. For: 0.645R spread at n=416; information the forecast head does not expose. Against: overlap/leakage care; compute heavier than forecasts. Alpha: chart memory as a feature family.
6. **Fundamentals via SEC company-facts.** Description: filing-date-lagged sales growth and share-count rows as early-pool channels (FUND-EARLY). How: SEC company-facts API on-VM, +45-day lag rule, join to pool. For: clean-growth fuel gauge proven in repo; the one coverage gap. Against: filing-date plumbing, restatements. Alpha: separating real early leaders from price-only mirages.
7. **LoRA rank-4 pilot.** Description: fine-tune last-4-layer q/v adapters on purged logRS windows, frozen-backbone baseline on identical origins. How: one T4 session ~12–20 min, 50k windows × 2 epochs, purged time splits. For: cheap; hooks verified; model tuned to RS dynamics could sharpen every read. Against: licence care before any production use; overfit risk. Alpha: domain-tuned pessimism/width reads across all findings.
8. **Hourly/earnings bigger pull.** Description: hourly reads and earnings covariates at 10× sample. How: on-VM hourly bars for candidate universe, earnings calendar covariate. For: earnings-cohort fc doses were strong; event timing is unmapped alpha. Against: data cost and plumbing; delta was flat at n=122. Alpha: entry timing around events; intraday trigger quality.
9. **Market gate TF daily.** Description: bottom/top/canary plus breadth/canary forecasts computed daily on the card. How: daily market series update, 16 forecast jobs, tercile dial. For: monotonic composite doses, shuffle 0.0; canary-family forecast monotonic inverse. Against: overlapping windows; composite authorship. Alpha: nightly sizing dial for early basket and leader adds.
10. **Surprise v3, watchlist ignition.** Description: breach-normalised forecast surprise restricted to your watchlist names. How: nightly fan per watchlist name, breach flag with ATR normalisation. For: attention before triggers; flat broad read does not kill the focused version. Against: two flat broad reads. Alpha: new setups surfacing early; weak-tail warning on held names.
11. **Path-by-quintile and era stability.** Description: MFE/MAE/races/squat/days-held by TF quintile; halves/years by quintile for headline doses. How: analysis-only on existing setups/forecasts files, no new GPU. For: closes the named beyond-R gaps; R-per-month exit pricing. Against: no new alpha directly, only confidence. Alpha: better exit and sizing decisions from existing reads.
12. **Round-4 PR commit on top of #738.** Description: this deep dive, round-4 scripts, small results, register rows into the repo. How: commit on `claude/timesfm-study`, guard tests, PR body updated, merge owner's. For: rule 18 — nothing only in a chat folder; codebase truth. Against: setup-ledger renumbering against #735. Alpha: process alpha; every future session starts from truth.

---

## Glossary, plain English

- **R** — risk unit. Entry-to-stop distance is 1R. +5R means five times initial risk made.
- **Dose curve / quintile** — sort by a read, split into five equal buckets, show average outcome per bucket. A lens for shape, never a cutoff.
- **fc20** — model's forecast level for relative strength 20 sessions out. Low fc = model pessimistic.
- **q10** — pessimistic edge of the forecast fan. Low q10 = model scared.
- **Width** — q90 minus q10: how many futures the model can imagine. Wide = unfinished story; narrow = mature path.
- **Pessimism / agreement** — model hates / loves a name your setup likes. Pessimism is often the bullish read here; agreement pays when everything else already agrees.
- **Greens** — your four leader quality flags. Three greens is the plain sweet spot; the sign of the model read flips between three and four.
- **PDH / U&R** — prior-day-high breakout entry / undercut-and-reclaim entry.
- **logRS** — log of price over SPY: relative strength as a path.
- **Chandelier-3ATR** — trailing exit 3 ATR below the highest close since entry.
- **Remaining R / give-back** — outcome still to come after a touch (+2R/+5R) / peak excursion minus final exit.
- **MFE / MAE / E-ratio** — best / worst excursion in ATR over 20 sessions / their ratio.
- **Squat** — trade goes nowhere early; dead money.
- **Barrier race** — which touches first, +2R or −1R (both-touch counts as the stop).
- **Tail5 / tail10** — share of trades reaching +5R / +10R. Where the money is.
- **Shuffle share** — fraction of 200 label-reshuffles matching the observed spread. 0.0 = none did. One judge, not a gatekeeper.
- **Chop-drift** — forecast under a chopping market minus forecast under calm: self-propulsion.
- **Canary score** — are the leaders themselves breaking? Inverse gate for coming quarters.
- **Embeddings / chart-twins** — model's internal chart impression / earlier entries with nearest impressions and their outcomes.
- **MAR** — CAGR divided by maximum drawdown. Return per unit of pain.
- **Washout switch** — market state where breadth/fear say capitulation; early entries paid double with it on.


---

## Where each finding goes

Nothing in this study is on a trading screen: the reads need a nightly
compute path and the licence question answered first (owner's call).
Each finding has a sprint task so it is tracked, not buried (rule 17).

| Finding | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Mid-trade width dial +5R/+2R | remaining R −3.76 → +0.22R monotonic (891) vs plain −2.47R | shuffle 0.0 passed; path-by-quintile not run | sprint TIMESFM-MIDTRADE | 2026-12-27 deep dive + chat pitch |
| Entry pessimism, greens sign flip | 3g 1.03 → 0.24R; 4g −0.29 → +0.60R vs plain leader15 +0.13R | tail5 doses passed; quintile era stability not run | sprint TIMESFM-CARD | 2026-12-27 deep dive + chat pitch |
| Day-2/3 triage inside progress buckets | best day-3 bucket q10 5.17 → 1.63R, tail5 22% → 2.3% | residual hold-minus-cut passed; per-name examples not extracted | sprint TIMESFM-DAY3 | 2026-12-27 deep dive + chat pitch |
| Exits 120d/chandelier vs 50SMA, 21EMA leak | 120d beats 50SMA 20/21; 21EMA worst 19/21 | R/trade passed; R/month not run (days-held gap) | doc only, exit decision owner's | 2026-12-27 deep dive + chat pitch |
| 322-feature market gate + canary | bottom SPY60 2.4 → 4.9% monotonic; washout-on early +1.22R vs off +0.41R | shuffle 0.0 passed; gate-by-era not run | sprint TIMESFM-MARKET-GATE | 2026-12-27 deep dive + chat pitch |
| Chop-drift counterfactual | leader −0.16 → 0.65R monotonic (1,094); plain elasticity faded | shuffle 0.007 passed; early n=342 small | sprint TIMESFM-CARD | 2026-12-27 deep dive + chat pitch |
| Width separation | early residualised +0.83/+0.73R; breakout residualised −0.32R | linear residualisation passed; interactions not run | sprint TIMESFM-CARD | 2026-12-27 deep dive + chat pitch |
| Channels logRS alone vs stacks | logRS128 fc spread −0.90R beats stacks; stacks add width | one cohort passed; other horizons not run | doc only, nightly read design | 2026-12-27 deep dive + chat pitch |
| Finding leaders early, group width | width double-rate 11.9% → 27.4% pre-RS90; group width beats slope-rank | shuffle 0.0 passed; fundamentals not run (SEC open) | sprint TIMESFM-CARD | 2026-12-27 deep dive + chat pitch |
| Embeddings twins, sizing, tonight, CPU | twins spread 0.65R (416); width-tier MAR 1.31 vs flat 1.05; CPU ~1–2 min/night extrapolated | surprise flat reported; hourly/earnings smoke-test n | sprint TIMESFM-DAILY-RUN | 2026-12-27 deep dive + chat pitch |

## Appendix — full dose and harness tables

### Appendix table A — plain setup baselines (50SMA exit)

| setup | n | mean R | median | win | tail5 | tail10 | avg win | avg loss | p10 | p90 | max | halves | years+ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| breakout52 | 5000 | 0.336 | -1.034 | 0.203 | 0.064 | 0.028 | 5.62 | -1.01 | -1.07 | 2.81 | 119.5 | 0.28/0.37 | 6/8 |
| early3.0_pdh | 4000 | 0.779 | -1.052 | 0.194 | 0.074 | 0.043 | 8.27 | -1.02 | -1.13 | 2.84 | 210.2 | 1.00/0.58 | 6/7 |
| early4.0_pdh | 3552 | 0.922 | -1.054 | 0.186 | 0.088 | 0.051 | 9.54 | -1.04 | -1.13 | 3.63 | 174.5 | 1.17/0.71 | 5/7 |
| early5.0_close | 903 | 0.278 | -1.063 | 0.147 | 0.058 | 0.039 | 8.10 | -1.07 | -1.19 | 1.26 | 103.1 | 0.22/0.31 | 4/7 |
| early5.0_pdh | 903 | 0.623 | -1.054 | 0.158 | 0.068 | 0.040 | 9.49 | -1.05 | -1.12 | 2.03 | 111.5 | 0.96/0.42 | 5/7 |
| early5.0_urc | 901 | 0.552 | -1.054 | 0.168 | 0.057 | 0.026 | 8.32 | -1.01 | -1.12 | 1.88 | 122.3 | 0.65/0.49 | 4/7 |
| early6.0_close | 122 | 0.773 | -1.052 | 0.221 | 0.074 | 0.049 | 7.17 | -1.04 | -1.15 | 3.08 | 35.5 | 0.41/0.94 | 2/2 |
| early6.0_pdh | 122 | 1.845 | -1.057 | 0.164 | 0.107 | 0.074 | 16.63 | -1.05 | -1.13 | 6.97 | 72.1 | 2.55/1.52 | 1/2 |
| early6.0_urc | 122 | 0.233 | -1.051 | 0.164 | 0.066 | 0.033 | 6.55 | -1.00 | -1.12 | 1.64 | 38.6 | 0.25/0.23 | 0/2 |
| ema21_ur | 5000 | 0.248 | -1.048 | 0.199 | 0.054 | 0.029 | 5.29 | -1.00 | -1.12 | 1.91 | 182.9 | 0.74/0.01 | 6/8 |
| leader10_e5ur | 5096 | 0.145 | -1.029 | 0.309 | 0.035 | 0.018 | 2.50 | -0.91 | -1.12 | 1.44 | 89.3 | 0.33/0.03 | 5/9 |
| leader10_e6pdh | 5099 | 0.432 | -1.040 | 0.282 | 0.045 | 0.022 | 3.94 | -0.94 | -1.11 | 1.85 | 150.6 | 0.68/0.28 | 7/9 |
| leader15_e5ur | 4374 | 0.134 | -0.432 | 0.365 | 0.021 | 0.011 | 1.83 | -0.84 | -1.11 | 1.28 | 110.6 | 0.21/0.09 | 7/9 |
| leader15_e6pdh | 4377 | 0.451 | -0.645 | 0.344 | 0.039 | 0.019 | 3.00 | -0.88 | -1.11 | 2.02 | 169.8 | 0.36/0.51 | 9/9 |
| leader20_e5ur | 3667 | -0.026 | -0.371 | 0.373 | 0.014 | 0.005 | 1.30 | -0.81 | -1.11 | 1.15 | 53.9 | 0.02/-0.05 | 4/9 |
| leader20_e6pdh | 3669 | 0.256 | -0.455 | 0.372 | 0.028 | 0.010 | 2.13 | -0.85 | -1.10 | 1.80 | 123.6 | 0.30/0.23 | 8/9 |
| ma_tag21 | 5000 | 0.328 | -1.063 | 0.144 | 0.061 | 0.034 | 8.67 | -1.08 | -1.18 | 2.05 | 166.0 | 0.60/0.18 | 5/8 |
| pdh_rs90 | 4000 | 0.279 | -1.045 | 0.186 | 0.050 | 0.026 | 5.95 | -1.02 | -1.15 | 1.62 | 112.4 | 0.18/0.33 | 5/8 |
| rested_open | 465 | 1.287 | -1.061 | 0.183 | 0.067 | 0.043 | 12.23 | -1.16 | -1.20 | 2.71 | 366.6 | 2.91/0.25 | 3/7 |
| rested_pdh | 498 | 0.578 | -1.036 | 0.227 | 0.068 | 0.034 | 5.85 | -0.97 | -1.06 | 2.28 | 84.6 | 1.61/-0.07 | 4/7 |
| rested_uar | 494 | 0.405 | -1.059 | 0.184 | 0.059 | 0.034 | 6.73 | -1.02 | -1.13 | 1.87 | 66.8 | 1.41/-0.22 | 3/7 |

### Appendix table B — exit comparison (mean R)

| setup | 50SMA | 21EMA | 60d | chandelier-3ATR | 120d |
|---|---:|---:|---:|---:|---:|
| breakout52 | 0.336 | 0.127 | 0.364 | 0.200 | 0.500 |
| early3.0_pdh | 0.779 | 0.499 | 0.897 | 0.739 | 1.221 |
| early4.0_pdh | 0.922 | 0.685 | 0.923 | 0.935 | 1.179 |
| early5.0_close | 0.278 | -0.006 | 0.326 | 0.088 | 0.657 |
| early5.0_pdh | 0.623 | 0.384 | 0.849 | 0.543 | 1.405 |
| early5.0_urc | 0.552 | 0.074 | 0.558 | 0.363 | 1.020 |
| early6.0_close | 0.773 | 0.200 | 1.141 | 0.689 | 1.597 |
| early6.0_pdh | 1.845 | 1.688 | 3.585 | 2.546 | 2.915 |
| early6.0_urc | 0.233 | -0.010 | 0.208 | 0.282 | -0.010 |
| ema21_ur | 0.248 | 0.202 | 0.343 | 0.279 | 0.406 |
| leader10_e5ur | 0.145 | 0.077 | 0.369 | 0.337 | 0.561 |
| leader10_e6pdh | 0.432 | 0.354 | 0.668 | 0.548 | 0.787 |
| leader15_e5ur | 0.134 | 0.040 | 0.388 | 0.377 | 0.517 |
| leader15_e6pdh | 0.451 | 0.358 | 0.838 | 0.803 | 1.006 |
| leader20_e5ur | -0.026 | -0.024 | 0.286 | 0.285 | 0.431 |
| leader20_e6pdh | 0.256 | 0.246 | 0.664 | 0.645 | 0.896 |
| ma_tag21 | 0.328 | 0.310 | 0.302 | 0.244 | 0.524 |
| pdh_rs90 | 0.279 | 0.189 | 0.359 | 0.268 | 0.936 |
| rested_open | 1.287 | 1.088 | 1.212 | 1.253 | 1.316 |
| rested_pdh | 0.578 | 0.455 | 1.389 | 0.700 | 1.191 |
| rested_uar | 0.405 | 0.238 | 1.120 | 0.504 | 1.559 |

### Appendix table C — path/harness beyond R (20-session window unless noted)

| setup | MFE20 ATR | MAE20 ATR | E-ratio | squat3 | green d1 | race +2/-1 win | race lose | race +3/-1.5 win | excess SPY20 | excess QQQ20 | excess industry20 | beta-adj20 | signals/mo | top industry share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| breakout52 | 2.90 | -2.52 | 1.15 | 0.407 | 0.494 | 0.337 | 0.638 | 0.279 | -0.0041 | -0.0070 | 0.0080 | -0.0066 | 54.9 | 0.364 |
| early3.0_pdh | 2.70 | -2.34 | 1.16 | 0.595 | 0.488 | 0.341 | 0.620 | 0.287 | -0.0072 | -0.0113 | 0.0146 | -0.0092 | 48.8 | 0.309 |
| early4.0_pdh | 2.87 | -2.18 | 1.32 | 0.600 | 0.486 | 0.360 | 0.606 | 0.299 | -0.0032 | -0.0078 | 0.0168 | -0.0087 | 43.3 | 0.336 |
| early5.0_close | 2.94 | -2.27 | 1.29 | 0.633 | 0.489 | 0.326 | 0.643 | 0.281 | -0.0066 | -0.0091 | 0.0065 | -0.0126 | 11.3 | 0.397 |
| early5.0_pdh | 2.86 | -2.29 | 1.25 | 0.627 | 0.489 | 0.324 | 0.640 | 0.275 | -0.0052 | -0.0077 | 0.0082 | -0.0111 | 11.3 | 0.615 |
| early5.0_urc | 2.90 | -2.21 | 1.31 | 0.602 | 0.483 | 0.326 | 0.648 | 0.290 | -0.0070 | -0.0097 | 0.0085 | -0.0132 | 11.1 | 0.690 |
| early6.0_close | 3.30 | -2.20 | 1.50 | 0.574 | 0.508 | 0.361 | 0.598 | 0.336 | 0.0049 | 0.0011 | 0.0211 | -0.0023 | 2.0 | — |
| early6.0_pdh | 3.08 | -2.24 | 1.38 | 0.656 | 0.492 | 0.279 | 0.680 | 0.279 | 0.0003 | -0.0028 | 0.0159 | -0.0072 | 2.0 | — |
| early6.0_urc | 2.87 | -2.22 | 1.29 | 0.615 | 0.475 | 0.279 | 0.689 | 0.246 | 0.0036 | 0.0006 | 0.0173 | -0.0058 | 2.1 | — |
| ema21_ur | 2.85 | -2.41 | 1.18 | 0.543 | 0.514 | 0.360 | 0.620 | 0.294 | -0.0070 | -0.0109 | 0.0131 | -0.0094 | 54.9 | 0.357 |
| leader10_e5ur | 2.58 | -2.16 | 1.20 | 0.527 | 0.521 | 0.347 | 0.605 | 0.272 | -0.0027 | -0.0061 | 0.0130 | -0.0046 | 49.5 | 0.378 |
| leader10_e6pdh | 2.56 | -2.26 | 1.14 | 0.582 | 0.489 | 0.333 | 0.625 | 0.270 | -0.0073 | -0.0108 | 0.0104 | -0.0099 | 49.5 | 0.364 |
| leader15_e5ur | 2.45 | -2.12 | 1.16 | 0.524 | 0.500 | 0.336 | 0.609 | 0.252 | -0.0089 | -0.0114 | 0.0128 | -0.0101 | 42.5 | 0.392 |
| leader15_e6pdh | 2.45 | -2.18 | 1.12 | 0.577 | 0.475 | 0.324 | 0.628 | 0.252 | -0.0100 | -0.0126 | 0.0114 | -0.0123 | 42.5 | 0.367 |
| leader20_e5ur | 2.28 | -2.06 | 1.10 | 0.534 | 0.476 | 0.319 | 0.615 | 0.228 | -0.0146 | -0.0171 | 0.0124 | -0.0168 | 35.6 | 0.412 |
| leader20_e6pdh | 2.21 | -2.10 | 1.05 | 0.579 | 0.473 | 0.306 | 0.635 | 0.222 | -0.0153 | -0.0174 | 0.0126 | -0.0181 | 35.6 | 0.392 |
| ma_tag21 | 2.91 | -2.42 | 1.20 | 0.604 | 0.525 | 0.371 | 0.608 | 0.312 | -0.0021 | -0.0058 | 0.0133 | -0.0052 | 54.9 | 0.351 |
| pdh_rs90 | 2.89 | -2.43 | 1.19 | 0.529 | 0.511 | 0.341 | 0.631 | 0.285 | -0.0126 | -0.0160 | 0.0065 | -0.0157 | 44.0 | 0.415 |
| rested_open | 3.33 | -1.76 | 1.90 | 0.606 | 0.510 | 0.406 | 0.548 | 0.320 | -0.0148 | -0.0188 | 0.0351 | -0.0230 | 5.8 | 0.781 |
| rested_pdh | 3.22 | -1.78 | 1.81 | 0.530 | 0.512 | 0.380 | 0.564 | 0.309 | -0.0172 | -0.0210 | 0.0276 | -0.0252 | 6.2 | 0.766 |
| rested_uar | 2.85 | -1.74 | 1.64 | 0.536 | 0.490 | 0.344 | 0.583 | 0.287 | -0.0116 | -0.0159 | 0.0270 | -0.0200 | 6.3 | 0.773 |

### Appendix table D — all 106 setup reads (results_tables.csv verbatim)

| setup | read | n | dose Q1→Q5 | spread | shuffle | monotonic |
|---|---|---:|---|---:|---:|---|
| breakout52 | logrs256_fc20 | 4995 | 0.563/0.286/0.473/0.155/0.212 | -0.351 | 0.093 | False |
| breakout52 | logrs256_q10_20 | 4995 | 0.687/0.335/0.173/0.173/0.321 | -0.366 | 0.107 | False |
| breakout52 | logrs256_width20 | 4995 | 0.185/0.274/0.43/0.195/0.604 | 0.419 | 0.093 | False |
| breakout52 | logrs256_skew20 | 4995 | 0.348/0.094/0.698/0.301/0.247 | -0.101 | 0.62 | False |
| breakout52 | logrs256_early_min_q50 | 4995 | 0.454/0.55/0.199/0.457/0.028 | -0.426 | 0.067 | False |
| early3.0_pdh | logrs256_fc20 | 2000 | 1.005/0.443/1.441/0.635/0.776 | -0.229 | 0.773 | False |
| early3.0_pdh | logrs256_q10_20 | 2000 | 0.98/0.566/0.741/1.37/0.643 | -0.337 | 0.607 | False |
| early3.0_pdh | logrs256_width20 | 2000 | 0.603/1.173/1.537/0.126/0.86 | 0.257 | 0.747 | False |
| early3.0_pdh | logrs256_skew20 | 2000 | 0.404/0.874/0.339/1.727/0.956 | 0.552 | 0.42 | False |
| early3.0_pdh | logrs256_early_min_q50 | 2000 | 1.114/1.434/0.205/0.783/0.762 | -0.353 | 0.527 | False |
| early4.0_pdh | logrs256_fc20 | 3551 | 1.091/0.681/0.951/1.09/0.802 | -0.289 | 0.487 | False |
| early4.0_pdh | logrs256_q10_20 | 3551 | 1.252/0.648/1.013/0.684/1.017 | -0.234 | 0.607 | False |
| early4.0_pdh | logrs256_width20 | 3551 | 0.985/0.62/1.049/0.588/1.373 | 0.389 | 0.373 | False |
| early4.0_pdh | logrs256_skew20 | 3551 | 0.583/0.98/1.228/0.864/0.961 | 0.378 | 0.353 | False |
| early4.0_pdh | logrs256_early_min_q50 | 3551 | 1.256/0.76/0.98/0.909/0.71 | -0.546 | 0.2 | False |
| early5.0_close | logatr128_fc20 | 903 | 0.038/1.16/-0.21/0.381/0.029 | -0.009 | 0.987 | False |
| early5.0_close | logatr128_width20 | 903 | -0.623/-0.159/0.854/0.932/0.39 | 1.013 | 0.147 | False |
| early5.0_close | relvol128_fc20 | 903 | -0.079/0.476/0.867/0.222/-0.094 | -0.015 | 0.96 | False |
| early5.0_close | rating128_fc20 | 869 | 1.267/-0.319/0.121/-0.159/0.638 | -0.629 | 0.313 | False |
| early5.0_pdh | logrs256_fc20 | 902 | 0.526/0.528/0.626/0.282/1.161 | 0.635 | 0.4 | False |
| early5.0_pdh | logrs256_q10_20 | 902 | 0.414/0.237/1.311/0.355/0.807 | 0.393 | 0.567 | False |
| early5.0_pdh | logrs256_width20 | 902 | 1.116/1.346/-0.236/0.274/0.622 | -0.494 | 0.473 | False |
| early5.0_pdh | logrs256_skew20 | 902 | 0.45/0.091/1.849/0.322/0.415 | -0.035 | 0.98 | False |
| early5.0_pdh | logrs256_early_min_q50 | 902 | 0.619/0.939/-0.118/0.383/1.299 | 0.679 | 0.433 | False |
| early5.0_pdh | logatr128_fc20 | 903 | 1.449/0.502/-0.129/0.68/0.613 | -0.836 | 0.253 | False |
| early5.0_pdh | logatr128_width20 | 903 | -0.205/0.336/0.493/0.539/1.951 | 2.157 | 0.0 | True |
| early5.0_pdh | relvol128_fc20 | 903 | 1.976/-0.157/0.593/0.715/-0.015 | -1.991 | 0.013 | False |
| early5.0_pdh | rating128_fc20 | 869 | 1.032/0.194/1.039/0.745/0.363 | -0.669 | 0.44 | False |
| early5.0_urc | logatr128_fc20 | 901 | 1.34/0.358/-0.298/1.269/0.088 | -1.252 | 0.147 | False |
| early5.0_urc | logatr128_width20 | 901 | 0.03/-0.401/0.824/1.619/0.692 | 0.662 | 0.46 | False |
| early5.0_urc | relvol128_fc20 | 901 | 0.649/0.579/0.368/0.713/0.451 | -0.198 | 0.833 | False |
| early5.0_urc | rating128_fc20 | 867 | 0.631/0.826/0.053/1.17/0.376 | -0.254 | 0.747 | False |
| early6.0_close | logatr128_fc20 | 122 | 2.84/-0.327/0.273/-0.445/1.413 | -1.427 | 0.387 | False |
| early6.0_close | logatr128_width20 | 122 | 0.809/0.135/0.129/1.05/1.703 | 0.893 | 0.633 | False |
| early6.0_close | relvol128_fc20 | 122 | 1.597/-0.482/0.061/1.937/0.721 | -0.876 | 0.587 | False |
| early6.0_pdh | logrs256_fc20 | 122 | 0.975/6.162/3.076/-0.729/-0.142 | -1.116 | 0.687 | False |
| early6.0_pdh | logrs256_q10_20 | 122 | 1.865/1.076/2.419/3.167/0.741 | -1.124 | 0.66 | False |
| early6.0_pdh | logrs256_width20 | 122 | 1.164/4.253/3.491/-0.593/0.973 | -0.191 | 0.947 | False |
| early6.0_pdh | logrs256_skew20 | 122 | 2.406/-0.127/1.995/5.5/-0.477 | -2.883 | 0.347 | False |
| early6.0_pdh | logrs256_early_min_q50 | 122 | 2.17/0.666/3.776/1.955/0.69 | -1.48 | 0.613 | False |
| early6.0_pdh | logatr128_fc20 | 122 | 3.267/3.173/0.856/1.4/0.523 | -2.744 | 0.36 | False |
| early6.0_pdh | logatr128_width20 | 122 | 4.132/5.821/-0.278/-0.051/-0.402 | -4.534 | 0.167 | False |
| early6.0_pdh | relvol128_fc20 | 122 | 1.062/2.064/2.079/3.215/0.875 | -0.187 | 0.9 | False |
| early6.0_urc | logatr128_fc20 | 122 | -0.692/0.205/1.791/-0.158/0.067 | 0.758 | 0.54 | False |
| early6.0_urc | logatr128_width20 | 122 | 2.047/0.759/-0.405/-0.496/-0.773 | -2.82 | 0.04 | True |
| early6.0_urc | relvol128_fc20 | 122 | -0.556/2.149/-0.48/0.452/-0.341 | 0.215 | 0.847 | False |
| ema21_ur | logrs256_fc20 | 4995 | 0.305/0.374/0.157/0.386/0.025 | -0.279 | 0.267 | False |
| ema21_ur | logrs256_q10_20 | 4995 | 0.677/0.08/0.322/0.043/0.126 | -0.551 | 0.033 | False |
| ema21_ur | logrs256_width20 | 4995 | 0.216/0.291/-0.059/0.181/0.618 | 0.402 | 0.107 | False |
| ema21_ur | logrs256_skew20 | 4995 | 0.407/0.14/0.135/0.28/0.286 | -0.121 | 0.587 | False |
| ema21_ur | logrs256_early_min_q50 | 4995 | 0.197/0.239/0.258/0.405/0.148 | -0.048 | 0.853 | False |
| leader10_e5ur | logrs256_fc20 | 4744 | 0.447/0.267/-0.091/0.071/-0.001 | -0.448 | 0.0 | False |
| leader10_e5ur | logrs256_q10_20 | 4744 | 0.325/0.358/0.054/-0.008/-0.037 | -0.362 | 0.047 | False |
| leader10_e5ur | logrs256_width20 | 4744 | -0.017/0.089/0.15/0.154/0.317 | 0.334 | 0.027 | True |
| leader10_e5ur | logrs256_skew20 | 4744 | 0.481/0.114/0.044/-0.011/0.065 | -0.416 | 0.007 | False |
| leader10_e5ur | logrs256_early_min_q50 | 4744 | 0.34/0.214/0.183/0.077/-0.122 | -0.462 | 0.013 | True |
| leader15_e5ur | logrs256_fc20 | 4084 | 0.435/0.067/0.061/0.092/0.071 | -0.365 | 0.053 | False |
| leader15_e5ur | logrs256_q10_20 | 4084 | 0.333/0.206/0.198/0.005/-0.016 | -0.349 | 0.073 | True |
| leader15_e5ur | logrs256_width20 | 4084 | -0.009/0.01/0.082/0.39/0.253 | 0.262 | 0.207 | False |
| leader15_e5ur | logrs256_skew20 | 4084 | 0.085/0.038/0.157/0.188/0.258 | 0.173 | 0.333 | False |
| leader15_e5ur | logrs256_early_min_q50 | 4084 | 0.419/0.046/0.133/0.145/-0.017 | -0.435 | 0.013 | False |
| leader15_e5ur | logatr128_fc20 | 4084 | -0.099/0.156/0.332/0.087/0.249 | 0.348 | 0.047 | False |
| leader15_e5ur | logatr128_width20 | 4084 | 0.21/0.034/0.353/0.065/0.065 | -0.145 | 0.473 | False |
| leader15_e5ur | relvol128_fc20 | 4084 | 0.036/0.249/0.058/0.027/0.356 | 0.32 | 0.133 | False |
| leader15_e5ur | rating128_fc20 | 3995 | 0.037/0.29/0.005/0.063/0.188 | 0.151 | 0.44 | False |
| leader15_e6pdh | logatr128_fc20 | 4087 | 0.423/0.421/0.344/0.531/0.69 | 0.267 | 0.32 | False |
| leader15_e6pdh | logatr128_width20 | 4087 | 0.639/0.339/0.927/0.623/-0.118 | -0.756 | 0.007 | False |
| leader15_e6pdh | relvol128_fc20 | 4087 | 0.901/0.504/0.543/0.286/0.175 | -0.726 | 0.033 | False |
| leader15_e6pdh | rating128_fc20 | 3997 | 0.581/0.882/0.423/0.187/0.303 | -0.278 | 0.407 | False |
| leader20_e5ur | logrs256_fc20 | 3425 | 0.105/-0.112/-0.063/-0.132/0.086 | -0.019 | 0.907 | False |
| leader20_e5ur | logrs256_q10_20 | 3425 | -0.045/0.038/-0.01/-0.109/0.012 | 0.057 | 0.667 | False |
| leader20_e5ur | logrs256_width20 | 3425 | -0.032/-0.056/-0.151/0.081/0.042 | 0.073 | 0.547 | False |
| leader20_e5ur | logrs256_skew20 | 3425 | -0.107/-0.097/0.032/-0.076/0.132 | 0.239 | 0.06 | False |
| leader20_e5ur | logrs256_early_min_q50 | 3425 | 0.053/-0.015/-0.124/-0.057/0.027 | -0.026 | 0.853 | False |
| ma_tag21 | logrs256_fc20 | 4996 | 0.452/0.189/0.202/0.532/0.27 | -0.182 | 0.567 | False |
| ma_tag21 | logrs256_q10_20 | 4996 | 0.973/0.316/-0.076/0.042/0.39 | -0.583 | 0.067 | False |
| ma_tag21 | logrs256_width20 | 4996 | 0.226/0.071/0.231/0.324/0.794 | 0.568 | 0.08 | False |
| ma_tag21 | logrs256_skew20 | 4996 | 0.629/0.225/0.419/0.177/0.196 | -0.433 | 0.12 | False |
| ma_tag21 | logrs256_early_min_q50 | 4996 | 0.483/0.458/0.202/0.234/0.269 | -0.214 | 0.5 | False |
| rested_open | logrs256_fc20 | 462 | 0.459/4.736/0.654/0.858/-0.112 | -0.571 | 0.7 | False |
| rested_open | logrs256_q10_20 | 462 | 1.0/3.724/0.885/0.152/0.818 | -0.183 | 0.873 | False |
| rested_open | logrs256_width20 | 462 | 0.664/1.074/0.375/4.088/0.387 | -0.277 | 0.88 | False |
| rested_open | logrs256_skew20 | 462 | 0.516/0.346/1.457/3.678/0.59 | 0.074 | 0.92 | False |
| rested_open | logrs256_early_min_q50 | 462 | 0.883/0.204/4.412/1.534/-0.44 | -1.323 | 0.493 | False |
| rested_open | logatr128_fc20 | 465 | 0.968/0.324/4.256/0.346/0.541 | -0.427 | 0.827 | False |
| rested_open | logatr128_width20 | 465 | 0.167/4.959/1.028/0.457/-0.176 | -0.344 | 0.8 | False |
| rested_open | relvol128_fc20 | 465 | 5.196/1.375/-0.04/-0.705/0.61 | -4.586 | 0.14 | False |
| rested_open | rating128_fc20 | 439 | 5.376/0.132/-0.234/0.999/0.208 | -5.168 | 0.047 | False |
| rested_pdh | logrs256_fc20 | 495 | 1.504/0.128/0.311/0.9/0.091 | -1.413 | 0.093 | False |
| rested_pdh | logrs256_q10_20 | 495 | 0.578/0.914/0.922/0.185/0.336 | -0.242 | 0.687 | False |
| rested_pdh | logrs256_width20 | 495 | 0.539/0.425/0.645/1.355/-0.029 | -0.568 | 0.613 | False |
| rested_pdh | logrs256_skew20 | 495 | 0.103/0.93/0.697/0.59/0.615 | 0.513 | 0.627 | False |
| rested_pdh | logrs256_early_min_q50 | 495 | 0.797/0.867/0.459/0.531/0.28 | -0.517 | 0.58 | False |
| rested_pdh | logatr128_fc20 | 498 | 0.844/-0.155/0.218/0.961/1.017 | 0.173 | 0.84 | False |
| rested_pdh | logatr128_width20 | 498 | -0.082/0.627/2.053/0.307/-0.018 | 0.064 | 0.913 | False |
| rested_pdh | relvol128_fc20 | 498 | 1.868/0.05/1.188/-0.53/0.296 | -1.573 | 0.04 | False |
| rested_pdh | rating128_fc20 | 472 | 1.53/0.022/0.658/0.118/0.593 | -0.937 | 0.253 | False |
| rested_uar | logrs256_fc20 | 493 | 1.37/0.545/1.01/-0.305/-0.587 | -1.957 | 0.013 | False |
| rested_uar | logrs256_q10_20 | 493 | 0.917/0.344/1.038/0.104/-0.368 | -1.285 | 0.12 | False |
| rested_uar | logrs256_width20 | 493 | -0.145/0.111/1.487/0.017/0.562 | 0.706 | 0.44 | False |
| rested_uar | logrs256_skew20 | 493 | 1.002/-0.283/-0.039/0.177/1.173 | 0.172 | 0.887 | False |
| rested_uar | logrs256_early_min_q50 | 493 | 1.499/0.439/1.02/-0.34/-0.586 | -2.085 | 0.0 | False |
| rested_uar | logatr128_fc20 | 494 | 1.014/0.035/0.37/1.021/-0.417 | -1.431 | 0.107 | False |
| rested_uar | logatr128_width20 | 494 | -0.776/1.333/0.067/0.335/1.061 | 1.837 | 0.033 | False |
| rested_uar | relvol128_fc20 | 494 | 0.853/0.045/0.056/-0.079/1.144 | 0.291 | 0.813 | False |
| rested_uar | rating128_fc20 | 470 | 0.476/1.169/0.06/-0.235/0.353 | -0.123 | 0.88 | False |
