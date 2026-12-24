# SPY makes a lower low, the stock a higher one (RS-PAIR-STUDY and RS-PAIR-SCREEN, 2026-12-24)

Owner's go, 2026-12-24, on the pitch from the chart's Tall RS mark, adding: "you can try different swing windows as well. And maybe even you try weekly candles too …
I'm not sure if we should be comparing bar closes or bar wicks". The pass lines below were committed before each result was read (commits "bar written before results" and
"old-low rule written before earlier years").

## Headline

1. **Not proven, small at best: no mark.** Top 30 undercuts within 20 sessions of a SPY lower low, 2018–26: marked **+0.13R**, the rest **+0.21R**. Prior-day-high breaks +0.11 against
   +0.08R, off-list reclaims +0.20 against +0.16R. It fails the bar.
   On 2008–18 it did better: +0.13 against −0.04R, ahead of the same day's rest in 9 of 10 years. A small edge on the Top 30 can't be ruled out; on ranks 31–100 it came and went.
2. **No setting rescues it.** Swings of 2, 3, 5 and 10 bars, closes or wicks, daily or weekly, with and without the 2-session wait: 16 versions, two entries, none beats luck.
3. **As a list it is no early warning.** Among stocks rated 80+ outside the Top 30, 13.5% of the held ones not recently on the list joined it within 65 sessions, against 13.9% of the rest.
4. **One lead looked excellent on 2018–26 and failed on 2008–18.** When SPY broke a low more than 20 sessions old, stocks 6+ ATR above their own level of then made +1.04 against
   +0.20R on undercuts. On ten earlier years this search had not used: +0.12 against −0.01R, and breaks 0.00 against +0.08R.
5. **"Moves on its own", the app's mark, leans the same way on 2008–18** once trades are compared within the same month or day (−0.51R and −0.07R on Top 30 undercuts), too noisily to confirm it alone. It stays.

So: no Leaders screen, no Picks mark. The chart lines stay as a drawing of what happened, not a signal.

Tables: `entries_exits/spy_pairs.md` (main), `spy_pairs_followups.md`, `spy_pairs_oldlow.md` (2018–26), `spy_pairs_followups_early.md`, `spy_pairs_early.md` and `spy_linked_early.md` (2008–18), `spy_pairs_features.md`.

## Definitions

- **SPY break:** SPY's swing low (lowest close of 2 bars each side) under its lowest earlier swing low since it last closed that low. Known 2 sessions later. 127 in ten years.
- **Held:** the stock's low near SPY's second low is above its low near SPY's first, and no close is back at that first low. Same rules as the chart (`rsPairs()` in `docs/index.html`; the
  Python twin `scripts/spy_pairs.py` is tested against it).
- **The rest:** trades in the same 20 sessions after a SPY break without that mark. A third of them did have a higher low by a plain check, but no clean swing pair (next section). **Same day:** against that day's trades in the rest.
- **Undercuts:** undercut and rally of the prior low, 9EMA, 21EMA or 50-day; 21EMA rising; stop within 1 ATR; one per stock and day. All facts read the evening before. App's exits.

## The bar, line by line (Top 30 undercuts, 4,139 held, 5,684 not)

| Written before the run | Result | |
|---|---|---|
| Ahead of the rest | +0.13 vs +0.21R | Failed |
| Ahead of the same day's rest | −0.09R, ahead in 6 of 9 years | Failed |
| Both halves agree | +0.15R before 2022, −0.23R since | Failed |
| Ahead without its top three stocks | −0.09 vs 0.00R | Failed |
| Ahead inside "RS line up over 20 sessions" and inside "fell less than SPY" | −0.21R and −0.03R | Failed |
| A stronger pair does better | Highest third of distance above the first low +0.59R, lowest −0.12R | Passed, followed up below |

On 2008–18 the same test leans the other way: held +0.13R, the rest −0.04R, ahead of the same day's rest in 9 of 10 years. Both decades together: +0.13 against +0.08R, 10% winners on
both sides. Inside the same month: −0.01R on 2018–26, +0.31R on 2008–18. Too small and too uneven to act on.

**Did the strict mark hide an edge?** Counting any higher low, R a trade on Top 30 undercuts:

| | Marked | Higher low, no clean pair | A lower low |
|---|---|---|---|
| 2018–26 | +0.13 (4,139) | +0.35 (1,845) | +0.14 (3,839) |
| 2008–18 | +0.13 (5,313) | −0.12 (1,740) | −0.01 (4,556) |

Any higher low against a lower low, same day: +0.18R and +0.23R; breaks +0.10 and +0.14R. Same sign in both eras on the Top 30, about zero on ranks 31–300 in 2008–18. This cut was added after the review, so it is a
lead, not a result (sprint RS-PAIR-PLAIN).

**By year, Top 30 undercuts, marked / the rest:** 2018 −0.34 / −0.65, 2019 +0.10 / +0.03, 2020 +1.28 / +0.99, 2021 −0.39 / −0.32, 2022 −0.40 / −0.36, 2023 +0.48 / +0.61, 2024 −0.04 / +0.82,
2025 +1.36 / +1.03, 2026 −0.50 / −0.22. Market up by the owner's rule: +0.24 / +0.24R; not up: +0.02 / +0.17R.

**Beyond R:** the +3 ATR before −1 race (28% each), best and worst move in 20 sessions, and staying on the Top 30 after 20, 40 and 65 sessions are level. Held stocks made a new 252-day high
within 20 sessions more often (62 vs 56%), mostly because they start nearer to it: at under 1 ATR from the high there is no gap, at 1–4 ATR 4 to 8 points. That part is real but bought no extra R.

## Swing size, closes or wicks, weekly

Top 30 undercuts, held / the rest:

| | 2 bars | 3 bars | 5 bars | 10 bars |
|---|---|---|---|---|
| Daily closes | +0.13 / +0.21R | −0.05 / +0.26R | −0.02 / +0.47R | +0.57 / +0.88R |
| Daily wicks | +0.13 / +0.21R | −0.04 / +0.16R | −0.06 / +0.33R | +0.30 / +0.78R |

| Weekly | 1 bar | 2 bars |
|---|---|---|
| Closes | +0.20 / +0.46R | +0.30 / +0.49R |
| Wicks | +0.30 / +0.17R | +0.13 / +0.92R |

- **Closes or wicks:** no difference. On the same trades: held on both +0.20R, closes only +0.05R, wicks only +0.08R, neither +0.25R. The chart keeps closes.
- **Bigger swings are worse, not better.** Skipping the 2-session wait: closes +0.13 vs +0.33R, wicks +0.24 vs +0.18R.
- Best luck reading of all 32 rows: 4.4% for breaks with a 40-session window, 37% once all versions are paid for.

## As a stop or an exit (Top 30)

- **Sell on a close under the stock's first low:** changes 4 of 4,139 undercuts. The app's stop is nearly always closer (0.46 ATR against 4.0).
- **First low as the stop:** wins rise from 10 to 30%, R falls from +0.13 to +0.02. On breaks, +0.36 to +0.06R.
- **Sell when the reverse mark confirms** (SPY higher high, stock lower high): +0.29 to +0.32R on undercuts, but −0.02R since 2022. No change on breaks.
- **The reverse mark before a buy** isn't a warning: undercuts +0.22 vs +0.25R, breaks +0.14 vs +0.05R.

## As a list

112 SPY breaks, 158,815 stock readings outside the Top 30. Joined the Top 30 within 65 sessions, held / the rest: RS 80–89 7.2 / 8.7%, 90–94 27.4 / 29.0%, 95–99 65.4 / 59.7%.
Over SPY after 60 sessions, 95–99: +3.3 / +4.3%. A typical break leaves 341 names holding, a quarter of the liquid stocks: too many to be a list.
Through entries: ranks 31–100 undercuts +0.28 vs +0.02R (7 of 9 years), breaks +0.07 vs −0.03R; ranks 101–300 −0.03 vs +0.03R and −0.07 vs −0.05R. On 2008–18 ranks 31–100 were level (+0.08 vs +0.06R).

## The lead that failed (OLD-LOW)

About forty cuts were read after the main test. The strongest: SPY's broken low more than 20 sessions old, stock holding and 6+ ATR above its first low.

| | 2018–26 | 2008 to Feb 2018 (never looked at) |
|---|---|---|
| Undercuts, Top 30 | +1.09 / +0.24R | +0.31 / −0.17R |
| Breaks, Top 30 | +0.78 / +0.20R | +0.04 / +0.03R |
| Undercuts, 31–100 | +1.01 / +0.19R | −0.01 / +0.05R |
| Breaks, 31–100 | +0.42 / +0.17R | −0.02 / +0.10R |

It needed 3 of 4 on the earlier years and got one. On 2018–26 it had everything else: both entries, neighbours from 4 to 8 ATR, 8 of 8 years ahead of the same day's undercuts, own luck of 0.1%, ahead of five
simpler rules. **Lesson: halves, years and shuffles all reuse the years the idea came from. The 2008–17 bars are one request away (`range=20y`), so a found rule can be tried on them the same day.** (Studies on "10 years" already use 2017.) Read those years within the same month too, not only as a plain average.

## The "Moves on its own" mark on the earlier years

`spy-linked-study-2026-12.md`'s 0.2 level, unchanged, drug industries left out as in the app. Marked minus the rest:

| Top 30 | Plain | Same year | Same month | Same day | Same-month range (90%) |
|---|---|---|---|---|---|
| Undercuts, 2008–18 (1,608) | +0.23R | +0.01 | −0.51 | −0.07 | −1.11 to +0.15 |
| Breaks, 2008–18 (2,669) | +0.11R | +0.01 | −0.52 | −0.42 | −1.04 to +0.06 |
| Undercuts, 2018–26 | −0.73R | −0.75 | −0.56 | −0.61 | −0.86 to −0.31 |
| Breaks, 2018–26 | −0.50R | −0.53 | −0.26 | −0.21 | −0.47 to −0.09 |

- **The plain average flips for a calendar reason.** About half of the marked undercuts on 2008–18 came in 2016 and 2017, two strong years, against 15% of the rest.
- Compared within the same month or the same day, marked stocks trail in all six rank and entry cuts, as on 2018–26. The earlier years lean the mark's way but are too noisy to confirm it alone.
- **The mark stays.** The first version of this study said it reversed and suggested removing it; the pull request review found the calendar effect.

## Shared feature list

201 features on held Top 30 undercuts, held breaks, and all Top 30 undercuts; five new ones in a family "spy pair". None of the five sorts trades (own luck 9% at best).
The known ones do again: #1 in industry (+0.91R on held undercuts), wider stops, close near the day's high.

## Limits

- Metric families not run: money path (drawdown, Sortino), entry timing cuts (next open), excess over QQQ in managed trades.
- Today's stock lists. Names that delisted are missing, more of them the further back: 1,667 stocks in the earlier years, 2,305 in the later. This flatters levels more than same-day gaps.
- Both studies' trades are within 4 ATR of the 50-day and $15M+ a day (not adjusted for inflation, so fewer names pass in 2008).
- Daily bars can't order a breakout and its stop on the same day; such days count as stopped, on both sides alike.
- Rank bands use the app's list as rebuilt from Yahoo bars, not saved lists.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Stock holds a higher low while SPY breaks | Top 30 undercuts +0.13 vs +0.21R, breaks +0.11 vs +0.08R | Failed: same day, halves, top three out, simpler rules. Passed: dose; 2008–18 (+0.13 vs −0.04R, 9 of 10 years) | Lab; chart lines stay, no mark | 2026-12-24, chat |
| Held stocks reach a new 252-day high sooner | Within 20 sessions 62 vs 56% on undercuts | Mostly a nearer start; no extra R | Study only | Not told: no use on its own |
| Ranks 31–100 undercuts, held | 2018–26 +0.28 vs +0.02R; 2008–18 +0.08 vs +0.06R | Failed on the earlier years | Study only | Not told: did not repeat |
| Any higher low, not only a clean pair | Same day, Top 30 undercuts +0.18R and +0.23R in the two eras | Not run: luck, simpler rules. Added after the review | Sprint RS-PAIR-PLAIN | 2026-12-24, chat |
| Swing size, closes or wicks, weekly | 16 versions, none ahead beyond luck | Failed: luck 37% at best, all versions paid for | Lab; chart keeps 2 bars and closes | 2026-12-24, chat |
| Held stocks as a list | Joined the Top 30 in 65 sessions: 13.5 vs 13.9% (RS 80+) | Failed; 341 names on a typical break | No Leaders screen | 2026-12-24, chat |
| First low as stop or exit, reverse mark as exit | +0.13 to +0.02R; 4 trades changed; +0.03R | Failed since 2022 | Lab | 2026-12-24, chat |
| SPY breaks an old low, stock far above it | 2018–26 +1.04 vs +0.20R; 2008–18 +0.12 vs −0.01R | Failed: 1 of 4 cuts on earlier years | Lab, as a warning about our own checks | 2026-12-24, chat |
| "Moves on its own" on 2008–18 | Same month: Top 30 undercuts −0.51R, breaks −0.52R; plain +0.23 and +0.11R | Same sign in 6 of 6 cuts within month and day; range includes zero | Mark stays; noted in the Lab | 2026-12-24, chat |

## Rerun

```bash
python3 scripts/analyze_entries_exits.py fetch --cache /tmp/bars10y                                   # ~25 min, once
python3 scripts/analyze_spy_pairs.py build    --cache /tmp/bars10y --out /tmp/pairs                   # ~6 min
python3 scripts/analyze_spy_pairs.py read     --cache /tmp/bars10y --out /tmp/pairs                   # ~1 min, as are the next three
python3 scripts/analyze_spy_pairs.py report   --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs.md
python3 scripts/analyze_spy_pairs.py follow   --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs_followups.md
python3 scripts/analyze_spy_pairs.py old-low  --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs_oldlow.md
python3 scripts/analyze_spy_pairs.py features --cache /tmp/bars10y --out /tmp/pairs --md knowledge/entries_exits/spy_pairs_features.md --log    # ~3 min
python3 scripts/analyze_spy_pairs.py early-fetch --cache /tmp/bars20y                                 # ~20 min, once
python3 scripts/analyze_spy_pairs.py build    --cache /tmp/bars20y --out /tmp/pairs_early
python3 scripts/analyze_spy_pairs.py read     --cache /tmp/bars20y --out /tmp/pairs_early
python3 scripts/analyze_spy_pairs.py old-low  --cache /tmp/bars20y --out /tmp/pairs_early --md knowledge/entries_exits/spy_pairs_early.md
python3 scripts/analyze_spy_pairs.py follow   --cache /tmp/bars20y --out /tmp/pairs_early --md knowledge/entries_exits/spy_pairs_followups_early.md
python3 scripts/analyze_spy_pairs.py linked   --cache /tmp/bars20y --out /tmp/pairs_early --md knowledge/entries_exits/spy_linked_early.md
```

Check figures: Top 30 undercuts, held, **+0.13R on 4,139 trades** (2018–26) and **+0.13R on 5,313** (2008–18); linked Top 30 breaks come out at +0.58R on 5,819, as in the SPY-LINKED study (5,818).
All work in one session's main loop; subagent work: the pull request review only (Opus; asked to look for look-ahead, hidden effects and wrong numbers). It found the calendar effect in the mark's check and the under-reported 2008–18 result; both were
recomputed in the main loop.
