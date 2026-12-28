# Calm sales growers as a list, as trades and as an account (FUND-CALM-GROWERS, 2026-12-28)

The Dec 28 follow-up found that in the calmest stocks, clean sales growth added doubles with almost no extra big falls. The owner: "this also sounds like alpha without much negative effect / added beta." This study tests it as a list, through his entries, and as an account, 2011–26, on companies as they were (dated $1B+ panel with delisted names). Every cut, list, slice and exit is ours; the stops marked OWNER are his.

## The lede

**Among calm stocks, clean sales growth is a strong quality sort: it picks the calm names that go somewhere.** It doesn't beat QQQ on its own.

- **List** (every week, the calmest two-fifths of $1B+ names with sales data): over the next year, clean growers trailed QQQ by 2.5%, the other calm names by 9.2%. Against names of the same week, volatility and RS band the gap is **+4.6 points, ahead in 13 of 15 years**. Doubled within a year 3.3% against 0.8% (four times as often). Fell 40% by the year's end 3.0% against 2.1%, so a little more downside, not none.
- **Account:** a monthly basket of calm clean growers made 14.3% a year against 11.1% for the other calm names (QQQ 18.3%). As 2.5% slices beside QQQ it made 18.4% against QQQ's 18.3%; the same sleeve of calm non-growers made 15.7%. Both sleeves fell less than QQQ (−29.8% and −29.9% against −35.1%): that comes from holding calm stocks beside QQQ, not from the growth.
- **Trades:** undercut and rally +0.12R against +0.01R for the other calm names; prior-day-high break +0.02R against −0.08R. Most of the trade gap is 2011–17.

So "alpha without much added beta" holds as a sort: inside calm names, clean growth picks the ones that go somewhere, with only a little more downside. As a way to beat QQQ, it doesn't: in the sleeve the stocks did about as well as QQQ over their holds (−0.3% a trade).

## The findings: concept, why it should make money, evals

### 1. Clean growth in calm names: a re-rating nobody has priced

**Concept.** Clean growth: sales up 25%+ on the year in each of the last two quarters, with shares up less than 10% (growth not paid for by new stock). Calm: the lowest two volatility fifths that week.

**Why it should pay (our hypothesis).** A calm stock is one nobody is fighting over. When its sales start growing fast, the price hasn't caught up because the crowd that chases fast growers looks at wild charts, not quiet ones. The re-rating comes later and from steady buying, which is the same footprint VARS days picks up in big leaders. In wild names the growth is already in the price and the story cuts both ways, which is why clean growth there widens both tails.

**Evals** (`calm_list.csv`, weekly rows 2011–26, every liquid $1B+ name with SEC data):

| Volatility fifth | Clean growers (rows) | Next year vs QQQ: clean / rest | Matched gap | Doubled: clean / rest | Fell 40% by year end | Worst close in 126 sessions (median) |
|---|---|---|---|---|---|---|
| 1 (calmest) | 2,528 | −4.2% / −9.6% | +2.8 | 1.9% / 0.3% | 2.0% / 1.4% | −7.6% / −6.9% |
| 2 | 5,030 | −1.7% / −8.8% | +5.5 | 4.0% / 1.3% | 3.5% / 2.9% | −9.7% / −8.7% |
| 3 | 8,630 | −4.0% / −8.4% | +2.5 | 4.6% / 2.8% | 6.7% / 4.5% | −13.3% / −10.8% |
| 4 | 15,027 | −5.9% / −6.8% | 0.0 | 7.6% / 6.3% | 10.7% / 7.6% | −16.4% / −13.1% |
| 5 (wildest) | 22,126 | −5.4% / −2.2% | +1.8 | 13.4% / 14.4% | 19.4% / 15.0% | −22.2% / −18.5% |

The gap is biggest in fifth 2 and fades as stocks get wilder, while the extra downside grows (40% falls +0.1 to +0.4 points matched in fifths 1–2, +2.1 to +2.8 in 4–5). At $10B+, fifth 2: clean growers were level with QQQ over the next year (+0.3%) against −8.7% for the rest. 2011–17 and 2018–26 both point the same way (calm: −0.9% vs −4.5%; −2.9% vs −11.6%). Examples of calm clean growers that doubled within a year, first week flagged (`calm_examples.csv`): MELI and NVDA (2020), CEG, VST, NRG and FIX (2023), AXON and IDCC (2024), MTSI (2025).

### 2. As an account: same return as QQQ, smaller drop

`calm_accounts.csv`, 2011-06 to 2026, QQQ 18.3% a year, −35.1%:

| Account | A year | Drawdown | vs QQQ | Years ahead |
|---|---|---|---|---|
| QQQ base + 2.5% slices, 12 calm clean growers by sales growth, 20% stop | 18.4% | −29.8% | +0.1 | 9/16 |
| the same, 20 names | 19.0% | −29.4% | +0.7 | 9/16 |
| the same, calm names without clean growth, by RS (control) | 15.7% | −29.9% | −2.7 | 4/16 |
| the same, wild clean growers, held 21+ sessions (control) | 14.4% | −38.8% | −3.9 | 4/16 |
| Monthly basket, calm clean growers | 14.3% | −42.2% | −4.0 | 5/16 |
| Monthly basket, calm names without clean growth | 11.1% | −39.1% | −7.2 | 3/16 |
| Monthly basket, all clean growers | 13.0% | −43.2% | −5.3 | 7/16 |

- The sleeve holds names a median 20 sessions: a name leaves when it stops being calm or its next quarter isn't clean. Holding at least 21 or 63 sessions changed little (18.0%, 18.1%).
- Within calm names, clean growth adds 2.75 points a year in the sleeve and 3.2 in the basket. That's the sort working. Part of the sleeve gap is that the growers' list is shorter, so more money stays in QQQ (18% in stocks against 30%).

### 3. Through his entries

`calm_trades.csv` (every next-day setup while the name is on the list, out under the 50-day):

| Entry | Calm clean growers | Other calm names | Years positive |
|---|---|---|---|
| Undercut and rally, 0.1 ATR stop (OWNER) | +0.12R (n 8,043, 26.8% win, 2.0% 10R+) | +0.01R | 12/16 vs 10/16 |
| Prior-day-high break, prior-low stop (OWNER) | +0.02R (n 19,617) | −0.08R | 10/16 vs 6/16 |
| Break, 1 ATR stop | +0.08R | −0.02R | 10/16 vs 9/16 |

2011–17 against 2018–26: undercut +0.45R / +0.05R, break +0.29R / −0.03R. The quiet subset (RS 40–89, no RS 90 in 63 sessions) did worse on entries (break −0.15R): quiet calm growers are a list to own, not to trade off a break.

## How to capture it (ours)

- **As a sort:** in Today → Sales growers (GROWTH-LIST, live since PR 731), the calm ones (volatility fifths 1–2) are the ones that doubled four times as often as their calm peers. A calm mark on that list would say which. Sprint **CALM-GROWERS-MARK**.
- **As a sleeve beside QQQ:** 2.5% slices, 12 to 20 names, out when the name stops being calm or the next quarter isn't clean. Same return as QQQ with a smaller drawdown since 2011, though calm non-growers give the same smaller drawdown; the growers add the return.
- **As trades:** undercuts of calm clean growers first (+0.12R), not breaks.

## What it doesn't prove

- Sales are read 105 days after each calendar quarter ends (SEC frames), later than the real filing nearly always; the filing-day read in `filed.py` would be earlier.
- Companies delisted before late 2024 are missing; calm names are larger and less often delisted, but the level against QQQ could move.
- 2011–26 only (SEC data), 16 years, one big calm-grower year (2020, 17.7% doubled).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Clean growth among calm names (fifths 1–2) | Next year −2.5% vs −9.2% for other calm names (matched +4.6), doubled 3.3% vs 0.8%, fell 40% 3.0% vs 2.1% | 13 of 15 years ✓, both eras ✓, $5B and $10B ✓; slightly more 40% falls ✗ | Calm mark on Today → Sales growers: sprint CALM-GROWERS-MARK | Report 2026-12-28 |
| QQQ base + calm clean grower slices | 18.4% vs QQQ 18.3%, drawdown −29.8% vs −35.1% | Calm non-growers 15.7% ✓; 9 of 16 years; not beyond QQQ ✗; the smaller drawdown is the calm sleeve's, not the growth's ✗; no luck test | Lab account card: sprint CALM-GROWERS-MARK | Report 2026-12-28 |
| Calm clean growers through his entries | Undercut +0.12R vs +0.01R; break +0.02R vs −0.08R | 12 of 16 years on undercuts ✓; mostly 2011–17 ✗ | Lab only until rechecked on the filing-day read | Report 2026-12-28 |
| Quiet calm growers on breaks | −0.15R vs −0.10R for other quiet calm names | One list | Nowhere: a list to own, not to break | Report 2026-12-28 |

## Rerun

After the VARS study's outcome arrays (`knowledge/vars-bigcap-account-2026-12.md` § Rerun, up to `build_outcomes.py`) and the fundamentals panel (`dated.py`, see `knowledge/leader-fundamentals-2026-12.md`):

```bash
export EL=/tmp/el VOUT=/tmp/vars FUND=/mnt/project-files/fundamentals    # FUND holds dated_panel.parquet
python3 -I scripts/leader_greens/fundamentals/calm_growers.py           # ~20 s -> calm_list.csv, calm_years.csv, calm_examples.csv, calm_trades.csv, calm_accounts.csv
```

**Check figures:** `calm_list.csv` row `all names, calm (1-2)`: 7,558 clean rows, x252 −2.5 vs −9.2, matched gap +4.6; `calm_accounts.csv` first sleeve 18.4% a year, drawdown −29.8%.

**Definitions** are in the script's docstring. The account engine is `run()` in `scripts/vars_rs/bigcap_account.py` (QQQ base, dividends in, 15 bp a side, 2 bp on QQQ, 20% stop, next-open exits). **Tables:** `knowledge/leader_greens/fundamentals/calm_*.csv`. **Who ran what:** one Claude session (Opus 5.5); a fresh Claude agent reviewed the script and the figures. Its fixes are in: the drawdown credit, the control rows' labels, the basket now trades on last night's list. **Gaps:** the filing-day read and a $5B-floor sleeve were not run (sprint CALM-GROWERS-MARK).
