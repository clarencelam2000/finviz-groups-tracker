# Narrow the net: fewer, better trades (NARROW-NET, 2026-12-29)

**Owner's ask (his words, 2026-12-29):** *"We've currently been more a "take everything, wide net" style - next phase let's see if we can
narrow the net - as in not take so many trades … the other is to cut down on losses, perhaps earlier, or smaller losses, or even stay out of
and don't take losing trades / lower EV trades. Maybe we go at a study by study level, revisiting previous studies and setups, just adjusting
or removing all trades that don't fit a certain criteria from the current trades list - such as don't count any trade that we took that was
not above a rising 9 that was above a rising 21 EMA? … freeze everything else and just try cutting something one by one, and monotonically or
band-testing?"* Also: stack ranking a day's triggers (*"on any given day with a 30 name Ready list, that might make a 12 stock Focus list, and
6 triggers. But which of the 6 do we take?"*), ATR extension bands from the 9, 21 and 50 (*"0-1,1-2,2-3,3-4 … 0-2,2-4"*), RSI at many lengths,
ATR move in X sessions, P *"up 30% in 7 sessions"* bought at the Dec 24 close, and *"Avoid or reduce risk when coming into earnings"*.

Everything below the quotes is ours: the lists, the feature definitions, every threshold and window not in his words.

## In the app (NARROW-NET-ZONE, built 2026-12-30 on the owner's "Build into the app")

Every rule and line is ours, as tested below. The nightly radar computes them (`scripts/narrow_live.py`, top-level `narrow`, schema 15)
for tonight's Top 30 read the way the dated study read it: $1B+ names ($20M+ a day over 50 sessions, $5+) over their 50-day, $15M+ a day,
within 20% of the 252-session closing high, ranked by unrounded RS score. A stock's industry is its Finviz industry; the app's
industry lists keep 40 names each, so names past the 40 take theirs from the screener pages (`market_caps.json` `industry`, filled by
the theme and sub-theme page refreshes, since the industry pages stop at 40; until then, 67 of 1,818 $1B+ names in 11 big
industries have none and fail "#1"). The live list also reads only the radar's names (tonight 1,769 $1B+ with a 200-day), not the
full panel; the parity run used the panel, so how much of the list that changes is not measured. On eight past evenings the block, run on the dated panel, gave
the study's list and every field of the next day's breaks (`scripts/narrow_net/live_parity.py`, `narrow_net/live_parity.csv`).

| Where | What it shows |
|---|---|
| Billboard sign "Net new highs in the middle band" | On while the 10-day net new highs sit in 0.32-10.45%; rows: every break / undercut and breaks after the four cuts; pop-up with the bands, the rules in order at $1B / $5B / $10B and the account lines |
| Picks, under the banners | Tonight's net new highs, inside or outside the band, with the in / out R |
| Picks row chip ✂ | The last tested step breakouts and undercuts get through, in order (a count of single rules was never tested) |
| Picks card and sheet | One ✓ / ✗ per rule with tonight's reading, its line, kept vs dropped R ($5B) for breaks and undercuts, and the step reached with its R at the stock's own floor |
| Picks → Filters → Narrow the net | Breakout or undercut rules, passed up to a chosen step |

The app's numbers (`NARROW_TESTED`) are `narrow_net/app_numbers.json` from `scripts/narrow_net/app_numbers.py`: every trade, breaks with
the prior day's same-industry count, undercuts with the same day's (as tested), plain means. The single-cut R there (for example the
3-month move on breaks, +0.33 vs -0.03R) is lower than round 2's table (+0.46 vs +0.02R), which counted one trade per stock-day on its
own list build; the steps and the zone match rounds 3-4. Undercuts are bought at the close, so their reads were taken on the undercut's
own day; the app's are from the evening before, and the same-industry count for undercuts (the same day's undercuts) isn't known until
that close.

## Round 4 (2026-12-30): go wide, redo the survivor-only reads, try to break round 3

**Owner's words:** *"Sure go with your suggestion to keep testing. Remember everything I've told you and my feedback and opinions and go
wide, test many things, think big, etc"*. Everything below is ours: every feature, threshold and reading.

### What was tested, by count

| Piece | Count | Where |
|---|---|---|
| New features | 33: listing age (panel first bar = listing date after 2001; checked on META, TSLA, V, UBER), big-volume gaps up and down (1+ ATR on 2x volume; a price-only stand-in for earnings gaps that covers delisted names), leadership while QQQ dipped (down/up capture, distance from the high at QQQ's 63-day low, first new high after QQQ's 50-day low), pivot vs the 20-day high, ATR contraction, weekly close location and up weeks, the undercut's depth and reclaim, the stock's last closed trade, sector breadth and rank, Top 30 rotation and concentration, five more versions of the market zone, a survivor flag | `scripts/narrow_net/r4_features.py` |
| Single cuts | 18,921 (11,533 stock, 7,388 market) on 28 lists; passed 346 stock, 117 market | `r4_eval.py`, `r4/stock_cuts.csv.gz`, `r4/market_cuts.csv.gz` |
| Stress tests of round 3 | about 90 rows: zone by window, size, trailing rank, each line alone, without 2008-09 / 2020 / 2025, inside QQQ-stretch terciles, random-day controls; group by industry size, rank 1-3, health 40-90%, sector | `r4_stress.py`, `r4/stress.csv` |
| Permutation checks | 3 adds x 2 setups x 1,000 shuffles on the full-rule list | (inline in the study run) |
| Accounts | round 3 rules rerun on a fixed clock, 10 variants x 3 floors x 2 eras, 6 add rules x 3 floors x 2 eras | `r3_account.py`, `r4_stress.py`, `r4_account.py` |

Luck ($5B, 4 shuffles): market cuts on all breaks 31 real vs 3, undercuts 21 vs 2, four-cut lists 9 vs 8 and 21 vs 20 (luck-sized).
Stock cuts: 57 vs 1, 56 vs 12, 58 vs 16, 66 vs 25.

### Today's names beside stocks as they were ($5B, kept R, all names / still trading at the panel's end)

| Rule | Breaks | Undercuts |
|---|---|---|
| Every trigger | +0.11 / +0.13 | +0.26 / +0.28 |
| Four cuts | +0.52 / +0.56 | +0.61 / +0.65 |
| Market zone | +0.23 / +0.25 | +0.41 / +0.42 |
| Four + #1 + group | +0.85 / +0.89 | +1.07 / +1.10 |
| Full rule | +1.03 / +1.08 | +1.27 / +1.30 |

97% of $5B+ trades are in names still trading (93-94% at $1B).

### Earnings and listing age

Every trade with an EPS row is a name still trading, so earnings reads cannot be dated with this file. With rows, $5B: breaks +0.13R vs
+0.04R without. Inside the rows (a lead): last earnings reaction top fifth -0.24R vs bottom +0.56R (breaks), -0.09 vs +0.87R
(undercuts); latest-quarter EPS growth top +0.07 vs bottom +0.18R; acceleration top +0.00 vs +0.23R; trailing-year growth top +0.22 vs
+0.02R; surprise top +0.28 vs +0.19R. Dated stand-in: 2+ big-volume gaps up in 126 sessions +0.30R vs +0.01R (breaks), +0.42 vs +0.17R
(undercuts), both eras, 4 floors.

Listing age, $5B, 2006-26: under 2 years +0.64R breaks / +0.72R undercuts; 2-5 years +0.23 / +0.33; 5-10 +0.07 / +0.27; 10+ -0.12 /
+0.07; listed before 2001 -0.01 / +0.10. Mostly 2015-26 (under 5 years +0.42 vs -0.02R then, +0.16 vs 0.00R in 2006-14); fails at $10B in
2006-14. Lead.

### Three adds on round 3's full rule (four cuts + #1 + healthy group + zone), lines set before looking

| $5B full-rule list | Breaks kept vs dropped | Undercuts kept vs dropped | Real gap vs 99th pct of 1,000 shuffles (breaks) |
|---|---|---|---|
| 10%+ under its 52-week high at QQQ's 63-day low | 47%, +1.62 vs +0.50R | 43%, +2.24 vs +0.54R | +1.12 vs +0.42R |
| ATR at most 1.1x its level 50 sessions back | 61%, +1.29 vs +0.62R | 60%, +1.70 vs +0.62R | +0.67 vs +0.46R |
| 1+ big-volume gap down in 126 sessions | 33%, +1.69 vs +0.71R | 33%, +2.14 vs +0.84R | +0.98 vs +0.46R |

All three: both eras ahead at $1B, $5B and $10B. Off-high OR ATR contracting keeps about three quarters and lifts $5B breaks +1.03 ->
+1.27R, undercuts +1.27 -> +1.66R. Win rates 19-32%; gaps hold with the top 1% of trades removed.

### Stress of round 3 ($5B)

Zone: 5-day, 20-day and $5B-only versions all hold; trailing-3-year rank version holds on whole lists, fails 2003-14 on four-cut breaks;
without 2020, 2020+2025 and 2008-09 it holds; random days skipping the same share never matched it (200 tries per list). The top line
(skip euphoric days) does the work on whole lists (dropped -0.27R, -0.53R in 2015-26); the bottom line on the four-cut lists. Inside QQQ
over-200-day terciles it holds on whole lists in both eras; 3 misses in 12 cells on four-cut lists.

Group: #1 in industry is trivial in 1-3 name industries (90% of trades), where the non-#1 twin earns -0.30R; in 4-9 names +0.44 vs
+0.14R, 10+ names +0.53 vs +0.36R (four-cut breaks). Rank 4 and below loses (-0.17R). Group health rises smoothly: 40%+ +0.61R, 63%+
+0.66R, 80%+ +0.78R, 90%+ +0.98R (four-cut breaks), every line both eras. Sector health and sector rank fail an era each.

### Did not help

Held up best at QQQ's low (nearest the high: -0.28R breaks); rising on QQQ down days (top fifth -0.18R); breaking a fresh 20-day high
(-0.02R vs up to +0.18R inside the range); first new high after QQQ's low (no slope); early in the rally (2003-14 only); the stock's last
trade (U-shaped); sector reads. Lead: 8+ new names entering the Top 30 in 5 sessions, +0.27 vs -0.01R breaks, +0.42 vs +0.12R undercuts,
4 floors.

### Account clock fix

The account sims (account2.account, used since round 2) ran their clock on days that had at least one trigger, which skips 0.3-5% of
sessions (most at $10B in 2008-14), mostly sharp down days. That overstated the yearly return a little and made "QQQ held" wrong inside
the sim. Round 4 passes the full trading calendar. Round 3's accounts are rerun below; round 2's are not rerun (same small direction).

### Accounts (full calendar; zone lines 0.32-10.45; 10 slots, 0.5% risk, 20% cap, 8 shuffles)

| $5B | 2008-14 a year, worst drop | 2015-26 a year, worst drop |
|---|---|---|
| Round 3 full rule | +13.9%, -28% | +26.6%, -35% |
| + 10%+ off its high at QQQ's low | **+16.4%, -20%** | **+28.6%, -31%** |
| + ATR contracting | +15.0%, -26% | +22.8%, -38% |
| + off-high or ATR contracting | +14.7%, -23% | +25.7%, -39% |
| + any of the three | +16.7%, -24% | +23.9%, -39% |
| Full rule, idle cash in QQQ | +10.3%, -51% | +31.8%, -35% |
| Four + #1 + group, half risk outside the zone (dial, not skip) | +7.3%, -49% | +23.4%, -38% |
| Full rule, 5 / 20 slots | +7.2%, -20% / +19.4%, -39% | +20.5%, -27% / +38.6%, -45% |
| Full rule, 0.25% / 1% risk | +8.9%, -20% / +18.7%, -32% | +16.4%, -22% / +33.2%, -46% |
| QQQ held, same calendar (total return) | +11.6%, -49% | +18.0%, -35% |

Off-high add at $1B +16.3% (-29%) / +30.9% (-39%) vs full +13.7% (-23%) / +31.5% (-43%); $10B +17.2% (-20%) / +23.6% (-24%) vs
+18.8% (-20%) / +24.4% (-32%). Round 3's own account table rerun on the full calendar (its zone lines 0.26-10.45 from the account's
one-per-stock-day list): $5B full rule +13.3% (-28%) / +25.8% (-35%), was +13.9% / +26.0%.


## Round 3 (2026-12-29, evening): what we were light on

**Owner's push (his words):** *"Keep testing first. Identify what factors and aspects and edges we were light in, such as market conditions,
and keep testing. Work from top level quality swing trader type reasoning and what a USIC champion might do … we want many many many
features, tests, evals, metrics, possibilities etc. If you want you can also check what we have in the app as far as potential alpha and
moaty metrics too."* Everything below the quote is ours: every feature definition, threshold and the "champion" reading of them.

**Why market conditions were light.** Round 2's bar needed the dropped trades to trail the same day's other trades. Every trade on a day
shares one market value, so no market read could pass it. Round 3 judges market reads by day: kept days beat dropped days with each day
weighted once, 60%+ of years ahead, both eras, 3 of 4 floors, and a luck check that shuffles days (or whole months) inside each era.

### What was tested, by count

| Piece | Count | Where |
|---|---|---|
| New features | 103: 62 stock (trend template, base length / depth / contraction, volume and accumulation, price action, RS line, group strength and rank, earnings growth / surprise / reaction), 38 market (QQQ trend, drawdown, volatility, distribution days, a follow-through-day state, breadth, net new highs, advance-decline, mega-cap lead, small caps, Top 30 health, the setup's own recent results), 3 calendar; plus the 9 round-2 market reads re-judged | `scripts/narrow_net/r3_features.py` |
| Lists | 28: dated breaks, undercuts, leader-break undercuts and breaks, 52-week breakouts at $1B / $5B / $7B / $10B, plus breaks and undercuts after the four round-2 cuts | `r3_eval.py` |
| Cuts | 68,687 (37,214 stock, 31,473 market); passed 1,000 stock and 185 market | `r3/stock_cuts.csv.gz`, `r3/market_cuts.csv.gz` |
| Walk-forward (every threshold re-picked on 2003–14, read on 2015–26, held at $1B, $5B and $10B) | 261 | `r3_stack.py`, `r3/walkforward_held.csv` |
| Greedy stacks on the four-cut lists, picked on 2003–14 | 6 list × floor cells, up to 5 steps | `r3/stack3.csv` |
| Accounts | 36 (6 rules × 3 floors × 2 eras, 8 shuffles each) | `r3_account.py`, `r3/account3.csv` |

Luck ($5B, 4 shuffles): market cuts on all breaks 70 real vs 3 by luck; on all undercuts 35 vs 27; on the four-cut lists 38 vs 35 and
47 vs 60 (luck-sized). Stock cuts: breaks 110 vs 4, undercuts 137 vs 19, four-cut breaks 157 vs 57, four-cut undercuts 186 vs 108.

### The market zone (net new highs, 10-day average, between 0.32% and 10.45% of $1B+ names)

Each day: $1B+ names at a 252-session closing high minus those at a closing low, over names with a 200-day; 10-session average. The band
is the middle 60% of 2003–14 days. About two thirds of days are inside.

| $5B, every trigger | ≤ −5% | −5 to 0 | 0–2 | 2–4 | 4–6 | 6–8 | 8–10 | 10–12 | 12%+ |
|---|---|---|---|---|---|---|---|---|---|
| Breaks R | +0.04 | −0.12 | +0.22 | +0.49 | +0.27 | +0.05 | +0.05 | −0.19 | −0.25 |
| Undercuts R | +0.00 | −0.08 | +0.52 | +0.51 | +0.42 | +0.28 | +0.17 | +0.25 | −0.20 |

In the zone vs out: breaks +0.15 vs −0.20 / +0.23 vs −0.14 / +0.29 vs −0.10R ($1B / $5B / $10B), total R 274% / 139% / 121%; undercuts
+0.31 vs −0.13 / +0.41 vs −0.03 / +0.54 vs +0.01R. After the four cuts ($5B): breaks +0.73 vs +0.24R, undercuts +0.90 vs +0.21R. 20
nearby bands (low line −2 to +2, high line 6 to 15) all keep more than they drop in both eras on $5B breaks. Month shuffle (each month
given another month's reading inside its era, 1,000 times): the real zone beat every shuffle on the four-cut lists and all undercuts, and
997 of 1,000 on all breaks.

### Adds on top of the four cuts (prior-day crowding count for breaks)

| $5B, four-cut list | Breaks kept vs dropped | Undercuts kept vs dropped |
|---|---|---|
| #1 in its industry by RS score | 71%, +0.64 vs +0.24R | 65%, +0.81 vs +0.26R |
| 63%+ of the industry's $1B+ members above the 50-day | 54%, +0.66 vs +0.37R | 56%, +0.77 vs +0.42R |
| 4 or fewer distribution days (down close, volume over the 50-day average) in 25 | 56%, +0.66 vs +0.36R | 57%, +0.82 vs +0.34R |

| Floor | Breaks: four cuts | + #1 + group | + zone | Undercuts: four cuts | + #1 + group | + zone |
|---|---|---|---|---|---|---|
| $1B | 23%, +0.35R | 10%, +0.52R | 7%, +0.71R | 34%, +0.48R | 14%, +0.74R | 9%, +1.01R |
| $5B | 25%, +0.52R | 10%, +0.85R | 7%, +1.03R | 38%, +0.61R | 14%, +1.07R | 10%, +1.27R |
| $10B | 26%, +0.70R | 10%, +1.15R | 7%, +1.41R | 39%, +0.81R | 15%, +1.44R | 10%, +1.73R |

The group read does nothing on the whole list (breaks +0.09 vs +0.15R); it works only after the crowding cut. Fewer accumulation days also
did better (4 or fewer in 25: +0.27 vs +0.03R, all $5B breaks, all 4 floors).

**Correction to round 2:** the same-day industry trigger count is not fully known at a break's fill. The prior day's count does as well or
better (four cuts on $5B breaks +0.52R vs +0.48R; $10B +0.70 vs +0.65R).

### Account ($5B, breaks + undercuts one per stock-day, 10 slots, 0.5% risk, 20% cap, 8 shuffles; idle cash earns nothing)

| Rule | 2008–14 a year, worst drop | 2015–26 a year, worst drop | Trades taken R (2008–14 / 2015–26) |
|---|---|---|---|
| Every trigger | −16.4%, −85% | −2.9%, −71% | −0.05 / +0.06 |
| Four cuts | −6.9%, −81% | +17.0%, −47% | +0.16 / +0.39 |
| Zone alone | +7.2%, −38% | +7.1%, −70% | +0.48 / +0.24 |
| Four cuts + zone | +8.9%, −36% | +31.8%, −51% | +0.54 / +0.96 |
| Four cuts + #1 + group | +3.4%, −67% | +22.3%, −44% | +0.27 / +0.84 |
| **Four cuts + #1 + group + zone** | **+13.9%, −28%** | **+26.0%, −35%** | +0.56 / +1.08 |
| QQQ held | +11.9%, −49% | +18.0%, −35% | |

Same full rule: $1B +13.4% (−24%) / +30.7% (−43%); $10B +18.9% (−20%) / +24.0% (−37%). The zone's band came from 2003–14 days, so
2008–14 is partly in-sample for it; 2015–26 is the clean read.

### Textbook signals that did not help ($5B, kept vs the rest)

Pocket pivot (breaks +0.11 vs +0.11R, undercuts +0.15 vs +0.27R); RS at a new 126-day high (+0.07 vs +0.15R, +0.18 vs +0.30R); QQQ 50-day
over its 200-day (+0.07 vs +0.28R, +0.24 vs +0.33R); a follow-through-day uptrend, our O'Neil-style state (+0.10 vs +0.17R, +0.26 vs
+0.26R); close over the close 5 sessions earlier (+0.09 vs +0.16R, +0.19 vs +0.35R); the 10-point trend template (no spread on Top 30
names); inside day / NR7 (NR7 on undercuts +0.46 vs +0.23R in 2003–14 only); EPS growth, acceleration and last earnings reaction (no
fifth passed; survivors only); the setup's own last 20 sessions of results; mega-cap lead, IWM vs SPY, day of week, month, options week.

Lead, not a finding: names young in our data ($5B breaks from 2008, 1–2 years of bars +0.73R vs 10+ years +0.01R). The panel's first bar
is when a name entered the data, not always its listing; needs IPO dates.

### Still open

- Earnings fields exist only for names still listed (70% of trades have EPS rows, 30% a past reaction).
- Industry labels are today's; the group adds lean on them.
- The full rule keeps 5–10% of triggers; drawdowns of 28–35% at 0.5% risk; exits and sizing frozen (NARROW-NET-EXITS).
- Market cuts other than the zone are luck-sized on undercuts and after the four cuts; none is pitched.

## Round 2 (2026-12-29, later the same day): 40x wider, on stocks as they were

**Owner's push (his words):** *"I'm not fully pleased with our entry and exit rules, and not enough things we've tried … We need to do at least
20x more"*; *"My intents is to still focus on cutting entries"*; *"Testing is cheap … Missing and never looking back and coming into bad
conclusions and false statements is expensive … Taking a bad trade or low EV trade is losing from the start … We cannot spray and hope for the
best"*; and on the dated universe: *"if we just set the floor to 5B or 7B or 10B, that reduced the survivorship issues to very very low right?"*
Exits stayed frozen at his ask (sprint NARROW-NET-EXITS). Everything below the quotes is ours.

### What was tested, by count

| Piece | Count | Where |
|---|---|---|
| Trade lists | 47: 10 dated setups × 4 cap floors ($1B, $5B, $7B, $10B), 7 today's-names lists | `scripts/narrow_net/batch.py` |
| Dated trades rebuilt (stocks as they were, 2003–26) | 271,466: Top 30 prior-day-high breaks 91,484, Top 30 undercuts 62,529 (prior low 35,060, 9EMA 18,730, 21EMA 6,278, 50-day 2,461), leader 15% break undercuts 15,437 and breaks 15,636, 52-week closing-high breakouts 86,380 | `scripts/narrow_net/dated_lists.py` |
| Features | 294: 80 dated (trend, ATR distance from 9/21/50/200, RSI 2–21, moves over 1–126 sessions in % and ATRs, volume, size, industry crowding, peers, RS line, market, breadth, earnings) + the 198-feature shared library on today's names | `dated_lists.py`, `library.py` |
| Single cuts | 115,220 (each fifth alone, keep above / below each tenth, the middle 60%, fixed 1- and 2-ATR bands, 10-point RSI bands, earnings windows) | `knowledge/narrow_net/r2/all_cuts.csv.gz` |
| Passed our bar | 5,994 (lift +0.05R, both eras, 30%+ kept, dropped trades behind the same day's others, 3 of 4 floors); with a z of 2+ as well: 3,653 | `robust_cuts.csv` |
| Luck check | R shuffled inside each era, 4 times, on 6 lists: big dated lists pass 47–140 real against 3–39 by luck; small lists (rested legs, Lab, Top 30 today's names) pass 245–742 real against 191–564 by luck | `scripts/narrow_net/luck.py` |
| Pairs and stacks, picked on 2003–14, read on 2015–26 | 2,998 pairs, 75 greedy stack steps, 15 list × floor cells | `combos.py`, `r2/pairs.csv.gz`, `r2/stacks.csv` |
| Walk-forward ML ranker | 19 LightGBM models, retrained each January on all earlier years, 2008–26 | `account2.py` |
| Accounts at 0.5% risk | 36 (6 rules × 3 floors × 2 eras; random orders = 8 shuffles each) | `r2/account2.csv` |

Round 1 tested about 3,000 rows (16 named cuts, their bands and sweeps). Round 2 tested about 118,000.

### The four cuts that held on stocks as they were

Dated Top 30 triggers, one trade per stock-day, frozen 50-day exit. Kept R vs dropped R; eras 2003–14 / 2015–26; years where kept beat dropped.

| Cut (keep) | Breaks $1B / $5B / $10B | Undercuts $1B / $5B / $10B | Eras (5B, kept vs dropped) | Years ahead |
|---|---|---|---|---|
| 3-month move 27% or less (his "overbought", over 63 sessions; threshold picked on 2003–14) | +0.38 vs −0.03 / +0.46 vs +0.02 / +0.58 vs +0.00 | +0.40 vs +0.00 / +0.51 vs +0.06 / +0.67 vs +0.09 | breaks +0.59/−0.16, +0.26/+0.15; undercuts +0.61/−0.03, +0.37/+0.11 | 20–22 of 24 |
| 5 or fewer industry peers on the Top 30 (crowding) | +0.16 vs −0.40 / +0.24 vs −0.45 / +0.29 vs −0.58 | +0.21 vs −0.42 / +0.32 vs −0.44 / +0.42 vs −0.52 | breaks +0.21/−0.60, +0.27/−0.43; undercuts +0.33/−0.37, +0.31/−0.45 | 16–19 of 21 |
| 2 or fewer same-industry triggers that day | +0.18 vs −0.07 / +0.25 vs +0.03 / +0.30 vs +0.07 | +0.24 vs +0.00 / +0.37 vs +0.06 / +0.46 vs +0.16 | both eras ahead at 5B | 14–19 of 24 |
| Breaks only: RSI(21) 65 or less at the prior close | +0.20 vs +0.00 / +0.31 vs +0.03 / +0.42 vs −0.02 | — | +0.38/−0.08, +0.24/+0.12 | 20–21 of 24 |
| **All four** | 20–22% kept: +0.48 / +0.67 / +0.87R vs base +0.11 / +0.19 / +0.23R | 27–31% kept: +0.47 / +0.69 / +0.91R vs +0.16 / +0.26 / +0.36R | breaks 5B +0.75 / +0.53; undercuts +0.72 / +0.63 | 20–22 of 24 |

The crowding cut removes 7–9% of trades and *raises* total R by 10–32% (the removed trades lose −0.40 to −0.58R each). The other three cost
total R (the four together keep 77–88% of it) and pay in an account, where slots are short (below).

### Ranking the day, on stocks as they were

ML ranker (walk-forward, never trained on the year it scores), days with 3+ triggers: the top-scored trigger made +0.50 / +0.56 / +0.60R in
2008–14 against +0.09 / +0.17 / +0.14R for all ($1B / $5B / $10B); 2015–26 +0.28 / +0.37 / +0.39R against +0.10 / +0.19 / +0.28R; the
bottom one +0.00 / −0.01 / −0.23R and +0.19 / +0.12 / +0.21R. The four cuts beat it on R kept (2015–26 $5B +0.59R vs the top pick's +0.37R).

### The account: why narrowing pays more than the trade averages say

In a 10-slot account the trades you actually get are not the list's average. Winners hold slots for weeks; in choppy stretches stops free
slots every few days, so the account takes more trades exactly when the list is weakest. Dated Top 30 triggers at $5B: list R +0.17 (2008–14)
and +0.19 (2015–26), but the trades a random-order account took made −0.03R and +0.08R. After the four cuts the list makes +0.44R / +0.59R and
the account's trades +0.14R / +0.34R.

| $5B+, 10 slots, 0.5% risk, 20% position cap | 2008–14 a year, worst drop | 2015–26 a year, worst drop |
|---|---|---|
| Every trigger, random order | −16.4%, −85% | −2.9%, −71% |
| The four cuts, random order | −8.2%, −81% | +13.2%, −58% |
| The four cuts, ML order | −10.2%, −85% | +17.0%, −54% |
| The four cuts, ML order, at most 3 new a day | −6.5%, −80% | +17.6%, −54% |
| QQQ held | +11.9%, −49% | +18.0%, −35% |

So the cuts turn a losing account into a working one in 2015–26 and halve the loss in 2008–14, but on these frozen exits and stocks as
they were, no rule here beats holding QQQ. The entries now do their part; the exits are the next lever (sprint NARROW-NET-EXITS, his call).

### Corrections to round 1 (today's-names bias)

Read on stocks as they were, three round-1 statements reverse. The today's-names lists keep only stocks that survived and grew, and the
hot ones among them were the big winners, so those lists reward chasing.

- **"RSI(14) 70+ and hot 20-session moves did better on pullbacks" is wrong.** Same years (2018–26), Top 30 undercuts: today's names with a
  3-month move over 27% made +0.38R vs +0.25R; stocks as they were made +0.08R vs +0.39R ($5B+). His overbought read holds.
- **"Under the 21EMA at a U&R close loses" is wrong.** Dated undercuts closing under the 21EMA made +0.25 / +0.47 / +0.71R ($1B / $5B / $10B),
  the best band. 2–3 ATR over it is still dead (+0.00 / −0.05 / −0.01R), and more than 1 ATR over the 9EMA still lags (+0.11–0.12R vs
  +0.24–0.47R): the round-1 cut "21EMA 0–2 ATR" should read "under 2 ATR over the 21EMA".
- **His stack rule (rising 9 over rising 21) helps breaks, not undercuts.** Dated breaks $5B: +0.20R in the stack vs +0.09R out. Undercuts:
  +0.23R in vs +0.33R out. The undercut that pays is a real pullback: down over the last 5 sessions (+0.35R vs +0.13R for 2–4 ATR up).

### Case for each round-2 finding (pitch)

**Not more than 27% in 3 months.** Concept: his "overbought" in the horizon a swing trade lives on. A stock up 30–100% in a quarter has its
easy money behind it; the next breakout is late buyers meeting early sellers. Why it should pay: it keeps the stocks still early in their
move. Evals: picked on 2003–14 only, held on 2015–26 at every floor, 20–22 of 24 years, both entry types. Weak spot: it drops about 60% of
trades and some of those are the monsters; in total R it keeps 87–116%.

**Crowding: 6+ names from one industry on the Top 30.** Concept: when a whole group floods the list, it is a theme late in its run;
sympathy names break out together and fail together. Why it should pay: it is the cleanest loser filter found, −0.40 to −0.58R on the
dropped trades, at every floor, both eras, and the total R goes up. Its twin, 3+ same-industry triggers the same day, points the same way.
Weak spot: industries are the panel's labels as of today.

**Breaks with RSI(21) over 65.** Concept: the same overbought read for breakouts at the prior close; a break from an already-hot tape
fails. +0.31R vs +0.03R at $5B, 20 of 24 years.

**Ranking the day.** Concept: let a model trained only on earlier years score the day's triggers on all 80 facts. The top pick makes 2–6
times the day's average in every era. Weak spot: the four plain cuts do as well or better, and are readable; the model is a sort order, not a
rule to show.

### What still isn't settled

- Leader 15% breaks and 52-week breakouts: 2003–14 picks did not carry to 2015–26 (top-10 pairs' lift −0.06 to +0.01R); those setups have no
  selectable edge in these features on stocks as they were.
- The today's-names small lists (rested legs, 6 checks, #1 in industry): most passing cuts there are luck-sized; trust only what also holds
  on the dated lists.
- Industry labels and earnings dates are today's; delisted names lack earnings rows.
- Thresholds for crowding, same-day triggers and RSI(21) were read off all years in the batch (ret63's off 2003–14 only); all four hold in
  both eras.

## Round 1 headline (read with the corrections above)

1. **Cutting works in the account more than per trade.** Three cuts on pullback buys (21EMA distance 0–2 ATR, 2+ ATR above the 50-day,
   5-session move under 2 ATR) keep 53% of the Lab Top RS undercuts. Per trade +0.46R → +0.69R. In a 10-slot account at 0.5% risk, same
   random fill order: 2018–21 5.3% → 26.4% a year (worst drop −42% → −35%), 2022–26 26.3% → 55.7% (−50% → −41%). Weak spot: outside 2020
   and 2025 the per-trade gap is gone (kept +0.11R vs dropped +0.07R).
2. **The 21EMA band is the cleanest single cut.** At a U&R close, 1–2 ATR above the 21EMA is the best band on both pullback lists (+0.68R,
   +0.81R); 2–3 ATR is flat (+0.01R, +0.04R) and under the 21EMA loses (−0.05R, +0.11R; same-day −0.34R, −0.27R). Keeping 0–2 ATR drops
   9–13% of trades that made −0.07R / +0.07R, keeps 99–103% of total R, and holds outside 2020/2025 (dropped −0.17R vs kept +0.01R).
3. **His stack rule (above a rising 9 over a rising 21) helps one pullback list, not the other.** Lab U&R +0.56R vs +0.25R, 8 of 9 years
   ahead, same-day +0.11 vs −0.22R. Top 30 undercuts +0.35R vs +0.32R (that list already requires a rising 21EMA). Breakouts: no change.
4. **"Overbought" works in the stock's own ATRs, not in percent or RSI.** Up 2–4 ATR in 5 sessions at a U&R close: −0.16R (356) and +0.13R
   (340) against +0.45R / +0.63R for names that fell over those 5 sessions, both halves on the Top 30 list. In percent, the hottest names win
   (up 20%+ in 5 sessions +1.91R / +2.42R, small and lumpy). RSI(14) 70+ trades did *better* on pullbacks (+0.81R, +0.92R; 2022–26 only).
   On breakouts RSI(14) 75+ at the prior close lost −0.55R (109, both halves), 70+ made −0.02R (1,067).
5. **Ranking a day's triggers works.** A score averaging six ranks within the day (RSI(21), nearness to 1.5 ATR over the 21EMA, ATRs over
   the 50-day, 9EMA-21EMA spread, 20-session move, dollar volume): the top 1 of a day with 3+ triggers made +0.70R / +0.88R / +0.34R
   (Top 30 undercuts / Lab U&R / breaks) against +0.32R / +0.46R / +0.15R for all; the bottom 1 lost on all three; both eras. Account (Lab U&R,
   10 slots): 2018–21 11.0% vs 4.9% random, 2022–26 48.3% vs 25.6%.
6. **Earnings: smaller losses, not better trades.** Entries 0–2 sessions before a report lose more when they lose (−1.49R vs −1.02R, −1.82R vs
   −1.22R average loss) but their mean is mixed (+0.09R, +1.04R). Half risk for 0–5 sessions before earnings leaves the account where it was
   (20.5% vs 21.0% a year, −61.9% vs −62.7%). "41+ sessions to the next report" lifts R per trade (+0.62R vs +0.17R on undercuts) but is a
   calendar effect: every stock reports in the same weeks, the same-day gap is about 0, and as a day-ranker it does worse than random.
7. **Breakouts: $100M+ a day is the cut.** Half the Top 30 prior-day-high breaks trade under $100M a day (20-session) and made +0.00R; the rest
   +0.28R, both halves (+0.49/+0.14R), total R 99% kept. Already known in another form ($1B+ breakouts, feature library). Above the 21EMA at
   the prior close is the second: drops 13% at −0.03R.

## What we had already done to narrow trades (inventory for "tell me what we've done!")

| Earlier work | What it cut or ranked | Result | Where it lives |
|---|---|---|---|
| Lab base rule | Top 30 by prior RS, inside 0–4 ATR of the 50-day, stop at most 1 ATR, $15M+/day, within 20% of the 52-week high | the frozen list here (9,343 trades, +0.46R) | `scripts/lab_trades.py`, `data/research/lab_trades.json` |
| Top RS 6 checks | RS 98+, $175M+/day, ADR 3+, stop size, 21EMA distance, not crowded; 5–6 of 6 | +1.44R vs −0.06R; account sized 0.5%/0.1% 20.8% vs 16.9% | `buried-findings-2026-12.md`, `entry-proofs-2026-12.md`, Picks pill |
| Stacked edges | #1 in industry + RS top 10 + moves with SPY | U&R +3.10R, breaks +1.19R | `stacked-edges-study-2026-12.md`, Today map |
| Moves on its own (corr under 0.2) | cut | breaks −0.27R vs +0.23R | `spy-linked-study-2026-12.md`, Picks chip |
| Prior-low U&R with a falling 9EMA | cut | −0.12R vs +0.31R | `entries-exits-study-2026-12.md`, "9EMA ↓" chip (no result) |
| 21EMA undercut 2+ ATR off the 20-day high | keep | +0.59R vs +0.23R | same, sprint UAR-DEPTH |
| Prior close above the close 5 sessions before (leader breaks) | keep | +1.12R vs +0.47R | `timesfm-dated-2026-12.md`, sprint LEADER-ENTRY-50 |
| Stop up to 0.5 ATR on breaks | keep | +1.44R hourly vs −0.13 to +0.45R | `leader-greens-2026-12.md`, sprint UAR-5MIN-RECHECK |
| Rested leg (90%+ in 40 sessions, 3+ quiet) and RS bands 1–10 / 11–20 | keep | +3.27R; ranks 1–10 +2.0R vs 11–20 +0.3R | `stockbee-momentum-rank-2026-12.md`, `rested-leg-entries-2026-12.md` |
| Rested-leg cool-offs, skip after 2–4 up closes | cut | no cool-off beats every trigger; skipping after up days barely binds | `rested-leg-entries-2026-12.md` § 8 |
| Bonde triage (spikes, messy charts, event gaps) | cut | in the momentum-rank study's triage section | `stockbee-momentum-rank-2026-12.md` § Triage |
| QQQ overbought after a calm run / QQQ stretched above its 21EMA | market cut | breaks −0.57R vs +0.09R; reclaims −0.35R vs +0.82R | Billboard, Picks banner; sprint QQQ-STRETCH-21 |
| Few VARS days inside RS 90+ | cut | next break −0.22R vs +0.02R | Amber mark in Lookup and Leaders |
| Sales growth with share count up 10%+ | cut | +0.17R vs +0.50R | Lookup red flag |
| Low near a gap zone without testing it | cut | −0.01R vs +0.54R | sprint GAP-NEAR-CARD |
| RSI(3) 70+ on prior-day-high buys (38–89 dates) | cut | −0.37R, never rechecked on 10 years | `r-expectancy-2026-12.md`, sprint RSI3-RECHECK (this study is that recheck) |
| Earnings: day volume in the top fifth; EPS acceleration; a recent earnings gap at a 15% break | rank / cut | +0.10R, +0.06R; after an earnings gap −0.34R | `leader-next-2026-12.md`, sprint EARNINGS-REACTION-LINE |
| Feature library: 165 features on five lists | rank | `ret5` on 21EMA U&R −1.47R top vs bottom fifth; `ext_e21` +0.37R on breaks | `feature-library.md` |
| Sizing by recent batting average; dynamic 0.2–0.5% | size | MAR 0.41 vs 0.31 | `entry-proofs-2026-12.md`, sprint BATTING-AVG-LIVE |
| App screener MA-distance filters (PR 591) | filter | tool, not a tested result | app Picks filters |

What was missing: one place where each of his named cuts is run on the same frozen lists with everything else held, in bands, with the
removed trades' EV, plus day-level ranking. That is this study.

## Method

**Frozen lists** (nothing re-simulated; each trade keeps its own study's R; plain means, winners never capped, rule 7):

| List | Source | Trades | Base R | Entry | Features read at |
|---|---|---|---|---|---|
| Top 30 prior-day-high breaks | `knowledge/entries_exits/top30_trades.csv.gz` kind `pdh`, 2018–26 | 20,820 | +0.14R (app exits), 50-day exit +0.18R | bought during the day over the prior high | prior close (rule 21) |
| Top 30 undercuts | same file, kinds `uar`, `u21` | 11,915 | +0.34R, +0.39R | bought at the U&R close | entry close (close-filled, rule 21) |
| Lab Top RS U&R | `data/research/lab_trades.json` | 9,343 | +0.46R (50-day exit), 21EMA exit +0.23R | bought at the U&R close | entry close |

Bars: the 10-year Yahoo cache (`bars10y`, sha256 `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`, findings-index § Data).
Earnings dates: the Yahoo calendar the leader-next study fetched (`next/fund/quarters.parquet`, `scripts/leader_greens/next/fund/fetch_earnings.py`):
a report before the open counts on its own day, after the close on the next session. **Look-ahead note:** report dates are announced weeks
ahead, but a few move; we use the date as reported.

**Features** (`scripts/narrow_net/build_features.py`; ATR = 14-session mean true range): ATRs from the 9EMA, 21EMA, 50-day, 200-day;
9EMA-21EMA and 21EMA-50-day spreads; 9EMA / 21EMA rising (1 and 5 sessions); his stack rule (close > 9EMA > 21EMA, both above their value
1 session before; a 5-session version beside it); RSI 2, 3, 5, 7, 9, 14, 21; % move and ATR move over 3, 5, 7, 10, 20 sessions; % above the
7-session low; up closes in a row and of the last 10; off the 20-day high and the 52-week closing high; volume ratio; $ volume; ATR %;
the session's range in ATRs; where it closed in its range; sessions to the next earnings and since the last.

**Evals** for every cut: kept vs dropped vs the whole list, the dropped trades' own EV (are we cutting losers or winners?), n, R, median,
win %, avg win, avg loss, 10R+ share, min/max, sum R and share of the list's total R kept, 2018–21 / 2022–26, years where kept beat dropped,
the same-day gap (R minus the same day's other trades), the second exit's R, a worst run of R in date order, and a walk-forward search
(threshold picked on 2018–21 only, read on 2022–26). Ranking: days with 3+ triggers, top K by a feature vs all, the within-day rank
correlation (IC), and a 10-slot account. **Account rules (ours):** close-bought, exits after the frozen hold, 0.5% of equity at risk to the
stop, a position at most 20% of equity (so a gap through a tight stop costs what the capped position loses), compounding; random fill order
is the mean of 20–30 shuffles.

## Results

### One cut at a time (`knowledge/narrow_net/cuts.csv`, bands in `bands.csv`, every threshold in `sweeps.csv.gz`)

Kept R vs dropped R (base in brackets); h = 2018–21 / 2022–26 kept; same-day = dropped trades' gap to the same day's others.

| Cut (keep) | Breaks (+0.14) | Top 30 undercuts (+0.34) | Lab U&R (+0.46) |
|---|---|---|---|
| Owner: above a rising 9 over a rising 21 | 69% kept, +0.14 vs +0.15 | 64%, +0.35 vs +0.32 | 67%, **+0.56 vs +0.25**, 8/9 yrs, same-day −0.22 |
| 21EMA distance 0–2 ATR (his bands) | — | 87%, **+0.40 vs −0.07**, same-day −0.41 | 91%, +0.49 vs +0.07, same-day −0.57 |
| Above the 21EMA | 87%, +0.17 vs −0.03, same-day −0.16 | 90%, +0.39 vs −0.08 | 94%, +0.48 vs +0.09 |
| 9EMA distance under 1 ATR | 81%, +0.14 vs +0.15 | 97%, +0.35 vs −0.08 (h1 −0.47) | 96%, +0.47 vs +0.07 (h1 −0.47) |
| 50-day 2+ ATR | 58%, +0.13 vs +0.16 | 55%, **+0.53 vs +0.10** | 58%, **+0.63 vs +0.22** |
| 5-session move under 2 ATR | 88%, +0.15 vs +0.08 | 97%, +0.35 vs −0.16 (both halves) | 96%, +0.47 vs +0.14 |
| RSI(14) under 70 | 95%, +0.15 vs −0.02 | 98%, +0.33 vs +0.81 (h1 −0.41, h2 +1.72) | 98%, +0.45 vs +0.92 |
| RSI(2) under 90 | 80%, +0.15 vs +0.12 | 97%, +0.32 vs +0.83 | 97%, +0.44 vs +0.86 |
| Under 4 up closes in a row | 92%, +0.15 vs +0.07 | 98%, +0.34 vs +0.21 | 98%, +0.46 vs +0.19 |
| No entry 0–2 sessions before earnings | 96%, +0.15 vs +0.09 (avg loss −1.02) | 97%, +0.35 vs +0.09 (avg loss −1.49) | 97%, +0.44 vs +1.04 (avg loss −1.82) |
| 41+ sessions to the next report | 35%, +0.24 vs +0.09 | 37%, +0.62 vs +0.17 | 39%, +0.62 vs +0.36 (same-day −0.17 kept) |
| $100M+ a day | 51%, **+0.28 vs +0.00** | 49%, +0.60 vs +0.08 | 45%, +0.86 vs +0.13 |

Fixed bands, 21EMA distance at the U&R close: under −1 ATR −0.50 / −0.27R; −1–0 −0.05 / +0.11R; 0–1 +0.27 / +0.32R; **1–2 +0.68 / +0.81R**
(3,142 / 2,995, 5 and 7 years positive, both halves); 2–3 +0.01 / +0.04R (263 / 257). The same shape his intuition expects, just with the
top at 1–2 ATR rather than at the average.

His P example in numbers: up 30%+ in 7 sessions made −0.06R (90) on undercuts and −0.14R (91) on the Lab list against +0.34R / +0.46R, and
+0.20R (453) on breaks against +0.14R. Too few to stand alone; the ATR version (above) is the general form.

Walk-forward (`walk_forward.csv`, threshold picked on 2018–21, read on 2022–26): best out-of-sample lifts were a quiet last week on undercuts
(5-session move at most +1.4%: kept +0.54R vs dropped −0.04R, 62% kept), moving with SPY on breaks (corr 0.34+: +0.28R vs −0.20R),
RSI(9) 55+ and 2+ quiet sessions on the Lab list (+0.69R vs +0.16R; +0.69R vs +0.25R).

### Stacked, with each cut taken out once (`stack.csv`)

| List | Kept | R kept vs dropped | 2018–21 / 2022–26 | Top 3 out | Total R kept | Most of the work |
|---|---|---|---|---|---|---|
| Top 30 undercuts, 4 cuts | 4,666 (39%) | +0.61 vs +0.16 | +0.85 / +0.42 | +0.50 | 71% | 50-day 2+ ATR (without it +0.38R) |
| Lab U&R, 4 cuts | 3,838 (41%) | +0.77 vs +0.24 | +0.82 / +0.73 | +0.61 | 70% | 50-day 2+ ATR, then his stack rule (+0.69R without it) |
| Breaks, 3 cuts | 8,053 (39%) | +0.32 vs +0.03 | +0.61 / +0.13 | +0.30 | 86% | $100M+ a day |

By year (three U&R cuts, Top 30 undercuts): kept beat dropped in 6 of 9 years; 2020 (+3.91 vs +0.14R) and 2025 (+2.12 vs +0.74R) carry the
average; without those two years, kept −0.01R vs dropped −0.02R. Lab list 5 of 9. **The cuts concentrate risk in the trend years' best
trades; in flat years they neither help nor hurt per trade.** In a slot-limited account that is what pays (next section).

### Ranking a day's triggers (`rank_days.csv`, `score_rank.csv`, `account.csv`, `account_variants.csv`)

Within-day rank correlation with R, single features (both eras close): nearness to 1.5 ATR over the 21EMA +0.10 / +0.15, RSI(21) +0.08 /
+0.10, RSI(14) +0.09 / +0.13, ATRs over the 50-day +0.06 / +0.09 (undercuts / Lab). Further above the 9EMA −0.14 / −0.22 and further off
the 20-day high −0.10 / −0.17 sort *the wrong way round*. Stop width is the strongest sorter (−0.51 on the Top 30 lists, tighter is better),
already a known result (stop-width studies) and partly mechanical in R.

Combined score (six features, signs from the 2018–21 bands; the six were picked after seeing all years' fifths, so 2022–26 is not a clean
holdout):

| List | All | Top 1 | Top 2 | Top 3 | Bottom 1 | Top half / bottom half | 2018–21 top 1 vs all | 2022–26 top 1 vs all |
|---|---|---|---|---|---|---|---|---|
| Breaks | +0.15 | +0.34 | +0.26 | +0.20 | −0.26 | +0.24 / +0.06 | +0.44 vs +0.24 | +0.26 vs +0.08 |
| Top 30 undercuts | +0.32 | +0.70 | +0.59 | +0.43 | −0.12 | +0.46 / +0.20 | +0.55 vs +0.32 | +0.82 vs +0.33 |
| Lab U&R | +0.46 | +0.88 | +0.77 | +0.48 | −0.30 | +0.64 / +0.32 | +0.58 vs +0.38 | +1.13 vs +0.53 |

Account (Lab U&R, 10 slots, 0.5% risk, 20% position cap), a year and worst drop:

| Fill order | 2018–26 | 2018–21 | 2022–26 |
|---|---|---|---|
| Random (mean of shuffles) | 19.4%, −64.5% (10th–90th 11.0–27.5%) | 4.9%, −41.9% | 25.6%, −50.2% |
| Combined score | 32.0%, −57.0% | 11.0%, −44.2% | 48.3%, −43.1% |
| RSI(21) alone | 37.9%, −49.9% | 4.0%, −39.4% | 69.9%, −30.7% |
| 6 checks (known) | 41.7%, −56.4% | — | — |
| 21EMA nearest 1.5 ATR | 35.4%, −52.0% | — | — |
| Random, after the three U&R cuts | 38.4%, −52.7% | 26.4%, −35.2% | 55.7%, −41.0% |
| Random, half risk 0–5 sessions before earnings | 20.5%, −61.9% | — | — |

RSI(21) alone is a 2022–26 result (below random in 2018–21); the combined score and the cuts hold in both eras. These accounts all run
deep drawdowns because 10 slots × up to 20% positions is up to 2× gross; the earlier Top 30 account (`entry-proofs-2026-12.md`) showed the
same (−50%). Compare rows, not levels.

## The case for each finding (pitch)

**The 21EMA band (1–2 ATR best, under it and 2+ ATR over it dead).** Concept: a pullback buy works when the stock dips into strength that
is still intact. Under the 21EMA the trend's buyers have already lost the line; 2+ ATR over it, the "pullback" is a wiggle inside a vertical
run and the stop under the day's low sits far under where the trend actually is. 1–2 ATR is a stock that pulled back hard enough to shake
out late buyers while its 21-day trend is still steep. Why it should pay: it removes trades whose average R is zero or negative (−0.07R,
+0.07R) and costs nothing in total R (99–103% kept), and it sorts within the day (same-day −0.41R, −0.57R for the dropped), so it is not just
the market. Evals: two lists, both halves, 5–7 years positive in the best band, holds outside 2020/2025. Weak spot: the 2–3 ATR band has only
~260 trades per list.

**Stretched in its own ATRs over 5 sessions (his "ATR move in X sessions").** Concept: a 2–4 ATR run in a week means the U&R is the first
dip after a spurt, often the start of a pause, not the end of one. In percent the same idea fails because the names that move 20% a week are
the volatile leaders whose winners are huge; ATRs measure the run against the stock's own normal. Evals: −0.16R on Top 30 undercuts in both
halves; +0.13R on the Lab list (2018–21 −0.08R). Only 3–4% of trades, so it narrows a little; the same-day gap (−0.73R, −0.39R) says it is
stock-specific. Weak spot: small n per list.

**His stack rule.** Concept: buy dips only while both short averages are rising in order: the trend is short-term intact. On the Lab list it
nearly doubles R per trade (+0.56R vs +0.25R) in 8 of 9 years, same-day positive, and the 21EMA exit agrees (+0.30R vs +0.08R). On the Top 30
undercut list it adds nothing because that list already requires a rising 21EMA, and the 9EMA part alone splits the Lab list the same way
(`e9_up1`: +0.56R vs +0.25R). Our reading: the rising 9EMA is the live part of his rule. Weak spot: it drops a third of the trades and those
still made +0.25R, so it lowers total R by 18%; it pays only when slots are short.

**Room over the 50-day (2+ ATR).** Concept: the opposite of "overextended". On a Top RS name, being far above the 50-day is the strength
itself; a U&R within 2 ATR of it is a leader that has already given back most of its lead. It does most of the work in the stacked cut and
keeps 80–86% of total R with 55–58% of trades. Weak spot: in 2022–26 the dropped trades still made +0.40R / +0.55R; it is a 2018–21 cut more
than a 2022–26 one.

**Ranking the day.** Concept: on a crowded day the slots go to the names with the steadiest trend (RSI(21), 9–21 spread, 20-session
move, room over the 50-day), the cleanest pullback depth (nearest 1.5 ATR over the 21EMA) and the most money ($ volume). Why it should pay:
the top pick makes about twice the day's average and the bottom pick loses on every list; the account roughly doubles the random fill in
both eras. Weak spot: the six were chosen after looking at all years; a clean holdout is a 2027 live record.

**Earnings.** Concept: a report is a coin flip with a gap. The data agrees on the gap (average loss −1.49R / −1.82R vs about −1.0 / −1.2R) but
not on the coin: those trades' mean is mixed, and half risk changes the account by half a point a year. Not worth a rule on these lists; a
size note at most. The "fresh quarter" lift is the calendar, not the stock.

**Breakouts: liquidity and the 21EMA.** Half of the Top 30 breaks trade under $100M a day and make +0.00R; cutting them keeps 99% of the R.
Breaking out from under the 21EMA (prior close below it) makes −0.03R. Weak spot: 2022–26 is +0.13R vs +0.08R for the stacked cut; the
liquidity cut may lean on today's-names hindsight (big liquid names today were often the winners).

## What this study did not do (gaps)

- **Dated universe (rule 20) not run.** All three lists are today's names. Cuts compare kept and dropped trades inside the same list, so the
  bias hits both sides, but the $ volume cut in particular could lean on hindsight. Sprint NARROW-NET-DATED.
- **Earlier exits / smaller losses not tested.** The lists are frozen with their exits; cutting losers earlier needs a re-simulation (time
  stop, close under the 9EMA in the first sessions, breakeven after +1R). Sprint NARROW-NET-EXITS.
- **Ready → Focus → triggers on the app's own lists not replayed.** The ranking ran on each list's triggers per day, not on the app's nightly
  Ready/Focus history (it does not exist back to 2018).
- No shuffle tests (rule 15 footnote; the cuts were named up front, the score was not and says so).
- New features are in `scripts/narrow_net/build_features.py`, not yet in `scripts/feature_library.py`.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Not more than 27% in 3 months (dated) | breaks +0.46R vs +0.02R, undercuts +0.51R vs +0.06R ($5B), 20–22 of 24 years | picked on 2003–14, held on 2015–26 at every floor; total R 87–116% | Marker on each trigger row with the tested result; sprint NARROW-NET-CARD | 2026-12-29 (round 2 report) |
| Crowding: 6+ industry peers on the Top 30 (dated) | dropped trades −0.40 to −0.58R, kept +0.16 to +0.42R; total R up 10–32% | both eras, all floors, 16–19 of 21 years | Marker on the row and a crowded-group count on Picks; sprint NARROW-NET-CARD | 2026-12-29 |
| 3+ same-industry triggers that day (dated) | +0.25R vs +0.03R breaks ($5B) | both eras | Same marker as crowding; sprint NARROW-NET-CARD | 2026-12-29 |
| Breaks with RSI(21) over 65 at the prior close (dated) | +0.31R vs +0.03R ($5B), 20 of 24 years | both eras, all floors | Marker on break rows; sprint NARROW-NET-CARD | 2026-12-29 |
| The four together | 20–31% kept at +0.47 to +0.91R vs +0.11 to +0.36R; account $5B 2015–26 +13.2% vs −2.9% a year | both eras; still trails QQQ | Picks "Narrow" filter with the account result; sprint NARROW-NET-CARD | 2026-12-29 |
| Walk-forward ML ranker of the day's triggers | top pick +0.50 to +0.60R (2008–14) vs +0.09 to +0.17R | out of sample by year | Sort order for tonight's triggers; sprint NARROW-NET-RANK | 2026-12-29 |
| Slot accounts take more trades in chop | taken R −0.03 vs list +0.17R ($5B, 2008–14) | mechanism | Lab only | 2026-12-29 |
| Round 1 RSI and 21EMA claims on pullbacks reverse on stocks as they were | hot 3 months +0.08 vs +0.39R; under the 21EMA best band | dated, same years | Corrected in this doc; nowhere | 2026-12-29 |
| Leader 15% breaks and 52-week breakouts | no cut held out of sample | walk-forward failed | Nowhere | 2026-12-29 |
| U&R at a close 1–2 ATR over the 21EMA is the best band; under it or 2+ ATR over it, no edge | +0.68 / +0.81R vs 0–1 ATR +0.27 / +0.32R, 2–3 ATR +0.01 / +0.04R | passed: two lists, both halves, same-day, outside 2020/2025; not run: dated, shuffle | Results card plus a marker on each U&R row (band and its R); sprint NARROW-NET-CARD | 2026-12-29 (this thread's report) |
| Three U&R cuts (21EMA 0–2 ATR, 50-day 2+ ATR, 5-session move under 2 ATR) | Lab list +0.69R vs +0.46R; account 38.4% vs 21.0% a year, both eras | passed: both eras in the account, two lists; failed: no per-trade gap outside 2020/2025; not run: dated | Picks "Narrow" filter with the tested result; sprint NARROW-NET-CARD | 2026-12-29 |
| Owner's stack rule | Lab +0.56R vs +0.25R; Top 30 undercuts +0.35 vs +0.32R; breaks no change | passed on Lab (8/9 years, same-day, both exits); failed on Top 30 undercuts | Fact on the row ("9 ↑ over 21 ↑") with the Lab result; sprint NARROW-NET-CARD | 2026-12-29 |
| 2–4 ATR up in 5 sessions before a U&R | −0.16R vs +0.45R (Top 30), +0.13 vs +0.63R (Lab) | passed both halves on Top 30; small n | Marker on the row with the band result; sprint NARROW-NET-CARD | 2026-12-29 |
| RSI overbought (14 at 70+, 2 at 90+) on U&R | dropped trades did better: +0.81 / +0.92R | failed his hypothesis; carried by 2022–26 | Lab only | 2026-12-29 |
| RSI(14) 75+ at the prior close on breakouts | −0.55R (109) vs +0.15R | both halves; small n | Lab only (too few for a marker) | 2026-12-29 |
| Ranking a day's triggers by a six-part score | top 1 +0.70 / +0.88 / +0.34R vs all +0.32 / +0.46 / +0.15R; account 32% vs 19% | passed both eras; picked after seeing all years | Sort order for tonight's triggers on Picks, with the tested top-1 result; sprint NARROW-NET-RANK | 2026-12-29 |
| Earnings 0–2 sessions before entry | bigger losses (−1.49 / −1.82R avg loss), mean mixed; half risk: account 20.5% vs 21.0% | not a rule | Fact beside the existing earnings badge (avg loss into earnings); sprint NARROW-NET-CARD | 2026-12-29 |
| Breakouts under $100M a day | +0.00R vs +0.28R, total R 99% kept | both halves; not run: dated | Results card on the break rows; sprint NARROW-NET-DATED first | 2026-12-29 |
| "41+ sessions to the next report" | +0.62R vs +0.17R (undercuts) | failed same-day (calendar effect) | Nowhere | 2026-12-29 |

## Rerun

```
python3 -I scripts/narrow_net/build_features.py --bars /path/bars10y --earn /path/quarters.parquet --out /tmp/nn_trades.parquet
python3 -I scripts/narrow_net/cuts.py     --trades /tmp/nn_trades.parquet --out knowledge/narrow_net
python3 -I scripts/narrow_net/evaluate.py --trades /tmp/nn_trades.parquet --out knowledge/narrow_net --shuffles 30
python3 -I scripts/narrow_net/stack.py    --trades /tmp/nn_trades.parquet --out knowledge/narrow_net
# round 2
python3 -I scripts/narrow_net/library.py --bars /path/bars10y --trades /tmp/nn_trades.parquet --out /tmp/nn_lib.parquet --arrays /tmp/nn_bars.npz
PANEL=/path/early-leaders/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/dated_lists.py /tmp/dated_trades.parquet
python3 -I scripts/narrow_net/batch.py --dated /tmp/dated_trades.parquet --surv /tmp/nn_trades.parquet --lib /tmp/nn_lib.parquet --out knowledge/narrow_net/r2
python3 -I scripts/narrow_net/luck.py --dated /tmp/dated_trades.parquet --surv /tmp/nn_trades.parquet --lib /tmp/nn_lib.parquet --lists D_uar_5B,D_pdh_5B,D_rested_uar_5B,S_lab_uar,S_t30_und,S_t30_pdh --shuffles 4
python3 -I scripts/narrow_net/combos.py --dated /tmp/dated_trades.parquet --out knowledge/narrow_net/r2
python3 -I scripts/narrow_net/account2.py --dated /tmp/dated_trades.parquet --out knowledge/narrow_net/r2 --shuffles 8
# round 3
PANEL=/path/early-leaders/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/r3_features.py /tmp/dated_trades.parquet /tmp/r3_trades.parquet
python3 -I scripts/narrow_net/r3_eval.py --trades /tmp/r3_trades.parquet --out knowledge/narrow_net/r3 --shuffles 4
python3 -I scripts/narrow_net/r3_stack.py --trades /tmp/r3_trades.parquet --cuts knowledge/narrow_net/r3 --out knowledge/narrow_net/r3
python3 -I scripts/narrow_net/r3_account.py --trades /tmp/r3_trades.parquet --out knowledge/narrow_net/r3 --shuffles 8
# round 4
PANEL=/path/early-leaders/panel EARN=/path/quarters.parquet python3 -I scripts/narrow_net/r4_features.py /tmp/r3_trades.parquet /tmp/r4_trades.parquet
python3 -I scripts/narrow_net/r4_eval.py --trades /tmp/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 4
python3 -I scripts/narrow_net/r4_stress.py --trades /tmp/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 8
python3 -I scripts/narrow_net/r4_account.py --trades /tmp/r4_trades.parquet --out knowledge/narrow_net/r4 --shuffles 8
python3 -I scripts/narrow_net/r3_account.py --trades /tmp/r4_trades.parquet --out knowledge/narrow_net/r3 --shuffles 8   # round 3 accounts on the fixed clock
```
Round 2 needs numba, lightgbm and pyarrow; the dated panel (`wide_*.npz`, the quant-3 channel's early-leaders/panel) and the earnings
calendar. About 60 minutes on 4 cores. Copies of the built tables: the quant-4 channel's narrow-net folder.

Needs pandas, numpy, pyarrow. About 10 minutes on 4 cores. Ran by Claude (this thread, 2026-12-29), no subagents.
