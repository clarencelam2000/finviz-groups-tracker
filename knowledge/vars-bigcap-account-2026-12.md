# Big-company VARS days as an account (VARS-BIGCAP-ACCOUNT, 2026-12-28)

Asked by the owner on 2026-12-28 after the follow-ups showed the VARS days gap grows with company size ("this seems like a HEADLINE … Pitch me, convince me … how to capture it"). This study turns the sort into accounts, trades and a luck test on the dated $1B+ panel with delisted names, 2003–26. Every list, slice, stop, exit and cutoff here is ours; the 0.5% risk cap and the prior-day-low and 0.1 ATR stops are his.

## The lede

**In today's market VARS days is a big edge among big leaders. Before 2024 it was a small one.**

Among RS 90+ companies worth $5B+ on the day, the top third by VARS days against the bottom third:

- **2024–26, as a full account** (2.5% a name, up to 40 names, 20% stop, rest in QQQ): **40.9% a year against 8.6%**, plain RS order 20.7%, QQQ 19.3%.
- **2024–26, through his entries:** prior-day-high break with the prior-low stop **+0.71R against −0.41R**; undercut and rally **+0.92R against −0.42R**. Each of 2024 and 2025 on its own; 2026 so far level.
- **2003–23:** the same account made 11.2% against 10.2% for the bottom third and 11.0% for plain RS order (QQQ 15.0%). Through entries no gap (break −0.05R against −0.04R; undercut +0.08R against +0.11R).
- **All 24 years:** 14.6% a year against 10.0% bottom third, 12.1% plain RS, 11.3% for random RS 90+ names. None of 40 random runs reached it, over 2003–26 or over 2003–23 alone.

**Beside QQQ:** QQQ as the base and 2.5% slices into the top 12 made 17.6% a year against QQQ's 15.6%, drawdown −54.6% against −53.4%. That lead is 2024–26 (37.8% against 19.3%); over 2003–23 it was level (15.0% against 15.0%).

## The findings: concept, why it should make money, evals

### 1. VARS days picks the big leaders that keep going, and since 2024 by a lot

**Concept.** A VARS day is a session where the stock's move in its own ATRs beat SPY's move in SPY's ATRs. Among companies already at RS 90+, a high count means the strength came from many ordinary days, not from three gaps.

**Why it should pay (our hypothesis).** A $5B+ company can't be bought in one go by the funds that move it. Steady buying leaves a trail of many above-normal days; news-driven moves leave a few big gaps and then nothing. RS can't tell the two apart; VARS days can. Steady accumulation is also noticed late ("frog in the pan": small daily gains draw less attention than one jump), so it keeps running.

**Why it might be stronger since 2024 (our hypotheses, not tested).** The 2024–26 market rewarded steady institutional buying of large caps (LITE, WDC, STX in the AI build-out) and punished gap-driven leaders that faded. A data reason pulls the same way: only from late 2024 does the panel keep every delisted company. Before then the companies that failed and left are missing (12% of the 2018 $5B+ list, `investigations/delisted-coverage-2026-12-28.md`), and gap-driven leaders are the likelier ones to fail, so the bottom third before 2024 may look better than it was. If so, the older years understate the gap. Sprint VARS-REGIME tests both.

**Evals** (`bigcap_accounts.csv`, 2.5% slices, 20% stop = 0.5% risk, out when RS < 80 or VARS days < 60, QQQ base, $5B+):

| Account, same rules | 2003–26 | Drawdown | 2003–14 | 2015–23 | 2024–26 | Without 2020 |
|---|---|---|---|---|---|---|
| Top third by VARS days, up to 40 names | 14.6% | −61% | 14.3% | 7.3% | 40.9% | 13.2% |
| All RS 90+ by RS (control) | 12.1% | −64% | 12.8% | 8.6% | 20.7% | 9.5% |
| Bottom third (control) | 10.0% | −61% | 14.0% | 5.2% | 8.6% | 8.2% |
| Random RS 90+ names (40 runs, median) | 11.3% | −64% | 9.6% | 5.4% | 37.9% | 9.3% |
| QQQ | 15.6% | −53% | 13.2% | 17.5% | 19.3% | 14.3% |

At $10B+: 15.2% against 12.5% (RS order), 10.5% (bottom third), 10.5% (random median); 2024–26 43.5% against 22.0% and 9.9%. Held for a fixed 126 sessions instead (the follow-ups' own yardstick), the top third made 13.8% against 6.6% for the bottom third ($5B+), and led it over 2003–23 too (10.8% against 7.0%).

So before 2024: a steady but small lead over the bottom third and random names, level with plain RS order, well behind QQQ. Since 2024: a large lead over everything.

### 2. Through his entries

`bigcap_entries.csv`: every night a name is RS 90+ above the floor, its next-day setup, out on a close under the 50-day.

| $5B+ | Top third | Middle | Bottom | 2003–23 top / bottom | 2024–26 top / bottom |
|---|---|---|---|---|---|
| Prior-day-high break, prior-low stop | +0.12R (n 58,909, 2.3% 10R+) | +0.02R | −0.12R | −0.05R / −0.04R | +0.71R / −0.41R |
| Undercut and rally, 0.1 ATR stop | +0.26R (n 22,183, 3.0% 10R+) | +0.03R | −0.02R | +0.08R / +0.11R | +0.92R / −0.42R |
| Break, 1 ATR stop | +0.17R | +0.05R | −0.07R | −0.01R / −0.00R | +0.77R / −0.28R |

$10B+ the same shape: break +0.10R / +0.02R / −0.16R over all years, +0.58R / −0.55R in 2024–26. By year (break, $5B+, top against bottom third): 2024 +0.66R / −0.16R, 2025 +1.82R / −0.67R, 2026 −0.34R / −0.39R. So in R it's 2024 and 2025.

### 3. As a sleeve beside QQQ

**Concept.** QQQ is the bar he can always buy, so the account sits in QQQ and buys 2.5% slices of the best few big leaders (the same idea as QQQ-BASE-SIX in `r-to-account-2026-12.md`).

`bigcap_accounts.csv`, rows starting SLEEVE; QQQ with dividends, 15.6% a year, −53.4%:

| $5B+, 2.5% slices | A year | Drawdown | 2003–14 | 2015–23 | 2024–26 | Each trade vs QQQ |
|---|---|---|---|---|---|---|
| Top third by VARS days, 12 names | 17.6% | −54.6% | 15.4% | 14.5% | 37.8% | +3.2% |
| Top third by VARS days, 8 names | 16.5% | −54.9% | 15.0% | 14.3% | 30.0% | +2.2% |
| Top third ordered by RS, 8 names | 16.5% | −54.5% | 14.1% | 14.3% | 34.2% | +3.8% |
| All RS 90+ by RS, 8 names (control) | 15.8% | −54.5% | 15.3% | 14.3% | 22.5% | +4.0% |
| Bottom third, 8 names (control) | 14.4% | −54.9% | 13.7% | 14.4% | 17.2% | −0.7% |
| Random RS 90+, 8 names (60 runs, median) | 15.8% | −56.0% | 13.9% | 15.1% | 25.1% | |

- **The cut does the work, not the order inside it:** the top third ordered by RS made the same as ordered by VARS days.
- **Luck:** the 12-name sleeve beat all 60 random runs ($5B+); the 8-name sleeve beat 83%. Over 2003–23 alone: 85% and 62%.
- **Neighbours** (`bigcap_sweep.csv`, 270 settings: top cut 50/67/80%, VARS exit 55/60/64, RS exit 70/80/85, 6 to 16 names, $5B/$10B): 97% beat QQQ over 2003–26, but only 43% over 2003–23 (median 14.9% against 15.0%). Every setting shares 2024–26, so the sweep shows the settings don't matter much, not that the timing holds.
- **Bigger slices** (5% or 10% a name) made 15.2% to 18.8% overall but less before 2024 (9.0% to 12.9%), and positions grew to 29 to 45% of the account. Only 5% with a 10% stop stays inside his 0.5% cap. Not offered.
- **Gap risk:** 1.2% of the 12-name sleeve's trades lost more than 0.55% of the account (worst −1.2%). The largest position ever held was 12%.
- **Biggest winners:** LITE (2025–26), TSLA (2020–21), WDC, SE, APP.

### 4. VARS days as a trim rule on an RS-ranked list: mixed

Buying RS 90+ names by RS but only those with 60+ VARS days, and selling under 60: 8 names 17.0% against 15.8% plain ($5B+), 16.8% against 16.1% ($10B+); 12 names 16.1% against 16.5% ($5B+), 17.0% against 15.1% ($10B+). Use VARS days to pick, not as a trailing exit.

### 5. Exits that didn't work

On the same top third, full account: selling on a close under the 50-day (7.9% a year) or when the name leaves the top third (9.1%) churned out of winners, against 14.6% for RS < 80 or VARS days < 60.

## How to capture it (the process, ours)

1. Each night, RS 90+ names worth $5B+: sort by VARS days (Leaders tab, PR 743). The top third is the buy list; under 60 of 126 is a no.
2. On his setups, take the top third's breaks and undercuts first (+0.71R and +0.92R in 2024–26, against −0.41R and −0.42R for the bottom third).
3. As money: 2.5% slices of the top 8 to 12, a 20% stop under the entry (0.5% risk), the rest in QQQ; sell when RS drops under 80 or VARS days under 60.
4. **Know when it stops:** the nightly VARS log (`data/themes/vars_days.csv`, sprint VARS-DAYS-LIVE) can score the top against the bottom third forward. When that gap closes, the 2024–26 regime is over.

What the app doesn't show yet: the $5B floor, the top-third mark among $5B+ names, and this result by era (sprint **VARS-SLEEVE**). What turns the edge on is untested (sprint **VARS-REGIME**).

## What it doesn't prove

- The R edge and the lead over QQQ are 2024–26. Before that, the lead over the bottom third and random names is small in accounts and absent in R.
- Companies delisted before about late 2024 are missing (see § 1). The level against QQQ and the older gap could both move.
- Data faults inherited from the panel (found in review): a few companies appear twice (SKYD and PSKY), some share counts jump for a month (ATOS), which can put a small company over a floor for a while, and share counts are back-filled up to 260 sessions where a company had none yet. QQQ switching costs past 2 bp and taxes aren't counted.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Top third of VARS days among $5B+ RS 90+ names, as an account | 2024–26 40.9% a year vs 8.6% bottom third, 20.7% plain RS; 2003–26 14.6% vs 10.0%, 12.1% | $10B ✓, random 0 of 40 ✓ (2003–23 too), without 2020 ✓; 2003–23 small (11.2% vs 10.2%, RS 11.0%) ✗ | Leaders sort live (PR 743); $5B floor and top-third mark: sprint VARS-SLEEVE | Report 2026-12-28 |
| Same thirds through his entries | 2024–26 break +0.71R vs −0.41R, undercut +0.92R vs −0.42R ($5B+) | Steps at $1B/$5B/$10B ✓, 2024 and 2025 each ✓; 2003–23 no gap ✗ | Leaders mark says which breaks to take first: sprint VARS-SLEEVE | Report 2026-12-28 |
| QQQ base + 2.5% slices into the top 8–12 | 17.6% vs QQQ 15.6% (12 names), drawdown −54.6% vs −53.4% | Random 60 of 60 ✓, neighbours 97% ahead ✓; 2003–23 level with QQQ ✗ | Lab account card with eras: sprint VARS-SLEEVE | Report 2026-12-28 |
| What turns the edge on | 2024–26 vs 2003–23 above | Not run | Sprint VARS-REGIME | Report 2026-12-28 |
| VARS days < 60 as a trim on an RS-ranked list | −0.4 to +1.9 points by size and floor | Mixed ✗ | Lab only: pick with it, don't trail with it | Report 2026-12-28 |
| 50-day close or leaving the top third as the exit | 7.9% and 9.1% vs 14.6% | One account each | Nowhere | Report 2026-12-28 |

## Rerun

Python 3.12+, numpy, pandas, pyarrow, numba. 4 cores, 15 GB. The dated panel as in `vars-rs-2026-12.md` § Rerun (kept copy: channel folder `early-leaders/panel/*.npz`, key `a`, to `$EL/wide_*.npy` with `wide_meta.pkl`).

```bash
export EL=/tmp/el VOUT=/tmp/vars OUT=/tmp/el/out
python3 -I scripts/early_leaders_hold/signals.py wide        # ~25 s
cd scripts/vars_rs
python3 -I build_outcomes.py                                 # ~15 s
python3 -I finalists.py                                      # ~30 s
python3 -I bigcap_account.py                                 # ~1.5 min -> bigcap_accounts.csv, bigcap_years.csv, bigcap_trades.csv (gzipped in the repo)
python3 -I bigcap_account.py sweep                           # ~1.5 min -> bigcap_sweep.csv
python3 -I bigcap_entries.py                                 # ~15 s   -> bigcap_entries.csv, bigcap_entries_years.csv
```

**Check figures:** `followups.py` reprints `RS 90+, $10B+ floor` +2.9 vs −3.0; `bigcap_account.py` prints `QQQ alone` CAGR 15.56; the $5B+ SLEEVE top third by VARS days, 12 names, prints 17.6 with drawdown −54.6.

**Definitions.** Floor: dated share count × split-adjusted close that day. Lead: liquid ($1B+, $20M+ a day, $5+) and RS 90+ (the app's formula ranked in that universe). VARS days: `variants.py` `days_126` × 126. Top third: percentile rank among that night's lead names above the floor, any number of names (as `followups.py`). List read at the close, bought at the next open. Account: `run()` in `scripts/vars_rs/account_engine.py` (tested in `tests/test_vars_bigcap_account.py`), daily, QQQ base with dividends, 15 bp a side on stocks, 2 bp on QQQ, stops intraday at 20% under the entry (filled at the open if it gaps under), exits at the next open, a name that stops trading sold at its last close; with no slices it reproduces QQQ exactly. Entries: `build_outcomes.py` (prior-day-high break at max(open, prior high); undercut bought at the close; 0.02 ATR slippage a side; a day that touches both counts as stopped).

**Tables:** `knowledge/vars_rs/bigcap_*.csv`. **Who ran what:** one Claude session (Opus 5.5) wrote and ran everything; a fresh Claude agent reviewed the engine, the scripts and about 45 figures. Its findings are in: the 2024–26 split (it changed the headline), the top-third rank without a 20-name minimum, the account column in the trades file, a stop fill at a missing open, and several wording fixes. **Gaps:** no tax or QQQ switching model; no walk-forward pick of the floor (both floors shown); the sleeve with the washout switch in place of QQQ is not run (VARS-SLEEVE); what turns the edge on (VARS-REGIME).
