# Big-company VARS days as an account (VARS-BIGCAP-ACCOUNT, 2026-12-28)

Asked by the owner on 2026-12-28 after the follow-ups showed the VARS days gap grows with company size ("this seems like a HEADLINE … Pitch me, convince me … how to capture it"). This study turns the sort into accounts, trades and a luck test. Every list, slice, stop, exit and cutoff here is ours; the 0.5% risk cap and the prior-day-low and 0.1 ATR stops are his.

## The lede

**VARS days picks the right big leaders, and it shows up as money.** Among RS 90+ companies worth $5B+ on the day, the top third by VARS days against the bottom third:

- **As a full account** (2.5% a name, up to 40 names, 20% stop, rest in QQQ): 15.2% a year against 9.7% for the bottom third, 12.1% for the plain RS-ranked list, and 11.3% for random RS 90+ names (40 runs, median; 95th percentile 12.4%). None of the 40 random runs reached it.
- **Through his entries:** prior-day-high break with the prior-low stop +0.12R against −0.14R; undercut and rally +0.26R against −0.04R. The steps climb top → middle → bottom at $1B, $5B and $10B on every entry.
- **Against QQQ, as a small sleeve:** QQQ as the base and 2.5% slices into at most 8 names: **16.9% a year against QQQ 15.6% (2003–26), drawdown −54.5% against −53.4%, ahead in 16 of 24 years.** 97% of 270 nearby settings (cut, exit lines, number of names, floor) beat QQQ; the median setting by +1.2 points a year.

**The weak spot, stated once:** the lead over QQQ sits in 2003–14 and 2024–26. From 2015 to 2023 the sleeve trailed QQQ (2003–23: 15.1% against 15.0%). The lead over the other leaders (top third against bottom third, against plain RS, against random) holds in every window.

## The findings: concept, why it should make money, evals

### 1. Inside big leaders, VARS days separates the ones that keep going

**Concept.** A VARS day is a session where the stock's move in its own ATRs beat SPY's move in SPY's ATRs. Among companies already at RS 90+, a high count means the strength came from many ordinary days, not from three gaps.

**Why it should pay (our hypothesis).** A $5B+ company can't be bought in one go by the funds that move it. Steady buying leaves a trail of many above-normal days; news-driven moves leave a few big gaps and then nothing. RS can't tell the two apart; VARS days can. Steady accumulation is also noticed late ("frog in the pan": small daily gains draw less attention than one jump), so it keeps running.

**Evals** (`bigcap_accounts.csv`, 2.5% slices, 20% stop = 0.5% risk, out when RS < 80 or VARS days < 60, QQQ base, $5B+):

| Account, same rules | A year 2003–26 | Drawdown | 2003–14 | 2015–26 | Without 2020 |
|---|---|---|---|---|---|
| Top third by VARS days, up to 40 names | 15.2% | −60% | 14.6% | 15.8% | 13.8% |
| All RS 90+ by RS (control) | 12.1% | −64% | 12.8% | 11.5% | 9.5% |
| Bottom third (control) | 9.7% | −61% | 13.8% | 5.8% | 7.9% |
| Random RS 90+ names (40 runs, median / 95th percentile) | 11.3% / 12.4% | −64% | 9.6% | 13.2% | 9.3% |
| QQQ | 15.6% | −53% | 13.2% | 17.9% | 14.3% |

At $10B+ the same: 15.4% against 12.5% (RS), 9.9% (bottom third), 10.5% (random median; 95th percentile 11.7%). Held for a fixed 126 sessions instead (the follow-ups' own yardstick), the top third made 13.2% against 6.6% for the bottom third and 10.6% for RS order ($5B+).

### 2. Through his entries the ladder is clean

`bigcap_entries.csv`: every night a name is RS 90+ above the floor, its next-day setup, out on a close under the 50-day.

| $5B+ | Top third | Middle | Bottom | All RS 90+ |
|---|---|---|---|---|
| Prior-day-high break, prior-low stop | +0.12R (n 55,841, 18.9% win, 2.3% 10R+) | +0.01R | −0.14R | +0.01R |
| Undercut and rally, 0.1 ATR stop | +0.26R (n 21,072, 3.0% 10R+) | +0.02R | −0.04R | +0.09R |
| Break, 1 ATR stop | +0.17R | +0.04R | −0.08R | +0.06R |

$10B+: +0.11R / +0.03R / −0.18R on the break, +0.19R / +0.07R / −0.11R on the undercut. $1B+: +0.02R / −0.01R / −0.08R. So the gap widens with size, as the follow-ups found. Best or worst 3 trades out changes nothing. **Weak spot:** before 2015 the undercut ladder flips (bottom third +0.17R against top +0.15R, $5B+), and the break gap is small (+0.02R against −0.05R). Most of the R gap is 2015–26.

### 3. As a sleeve beside QQQ it adds about 1 to 2 points a year

**Concept.** QQQ is the bar he can always buy. The good trades were never competing with cash, they were competing with QQQ (the same lesson as QQQ-BASE-SIX in `r-to-account-2026-12.md`). So the account sits in QQQ and buys 2.5% slices of the best few big leaders.

**Evals** (`bigcap_accounts.csv`, rows starting SLEEVE; QQQ with dividends):

| 8 names at 2.5% (about 20% in stocks) | A year | Drawdown | vs QQQ | Years ahead | 2003–14 | 2015–26 | 2003–23 | Each trade vs QQQ over its hold |
|---|---|---|---|---|---|---|---|---|
| $5B+, top third by VARS days | 16.9% | −54.5% | +1.3 | 16/24 | 15.2% | 18.6% | 15.1% | +3.2% |
| $5B+, top third, no stop | 17.7% | −53.3% | +2.2 | 17/24 | 15.7% | 19.8% | 15.9% | +4.7% |
| $5B+, all RS 90+ by RS | 15.8% | −54.5% | +0.2 | 13/24 | 15.3% | 16.3% | 14.8% | +4.0% |
| $5B+, bottom third | 14.3% | −54.6% | −1.3 | 10/24 | 13.2% | 15.4% | 13.9% | −0.9% |
| $5B+, random RS 90+ (60 runs) | 15.8% (best 17.4%) | −56% | +0.2 | | 13.9% | 17.5% | 14.5% | |
| $10B+, top third by VARS days | 17.0% | −53.2% | +1.4 | 12/24 | 13.9% | 20.1% | 14.3% | +4.0% |
| QQQ | 15.6% | −53.4% | | | 13.2% | 17.9% | 15.0% | |

- **Neighbours** (`bigcap_sweep.csv`, 270 settings: top cut 50/67/80%, VARS exit 55/60/64, RS exit 70/80/85, 6 to 16 names, $5B/$10B): 97% beat QQQ, 79% beat it in both halves; median +1.2 points ($5B), +1.1 ($10B). VARS exit 60 and RS exit 85 were the best lines; 10 names the best count. Not one lucky cell.
- **Luck:** the 8-name sleeve beat 95% of 60 random runs at $5B+ (90% at $10B+). With only a fifth of the money in stocks, picks differ less, so this footnote is weaker than the full account's 0 of 40.
- **Bigger slices** (5% or 10% a name) made 16 to 18%, but with 20% stops that's 1 to 2% risk a trade, over his 0.5% cap, and positions grew to 30 to 43% of the account. Not offered.
- **Gap risk:** 1.7% of the sleeve's trades lost more than 0.55% of the account (worst −1.4%, single-day collapses like SKYD and ATOS in 2021). The largest position ever held was 11% ($5B+).
- **Biggest winners:** LITE (2025–26, +17% to +19% of the account), TSLA (2020–21), WDC, SE, APP.

### 4. VARS days as a trim rule on an RS-ranked list: mixed

Buying RS 90+ names by RS but only those with 60+ VARS days, and selling at under 60: 8 names 17.0% against 15.8% plain ($5B+), 16.8% against 16.1% ($10B+); 12 names 16.1% against 16.5% ($5B+), 17.0% against 15.1% ($10B+). In the full 40-name account it did nothing ($5B+ 12.6% either way). Use VARS days to pick, not as a trailing exit.

### 5. Exits that didn't work

On the same top third: selling on a close under the 50-day (8.8% a year, $5B+ full account) or when the name leaves the top third (9.5%) churned out of winners. Selling only on VARS days < 60 without the RS line made 13.9%. RS < 80 or VARS < 60 was best (15.2%).

## How to capture it (the process, ours)

1. Each night, RS 90+ names worth $5B+: sort by VARS days (Leaders tab, built in PR 743). The top third is the buy list; under 60 of 126 is a no.
2. Buy 2.5% slices of the top 8 to 12, a 20% stop under the entry (0.5% of the account at risk). The rest stays in QQQ.
3. Sell when RS drops under 80 or VARS days under 60, at the next open.
4. On your own setups, take the top third's breaks and undercuts first: they carried +0.12R and +0.26R against −0.14R and −0.04R for the bottom third.

What the app doesn't show yet: the $5B floor and the top-third mark among $5B+ names on the Leaders list, and the sleeve's own tested result. Sprint **VARS-SLEEVE**.

## What it doesn't prove

- Companies delisted before about late 2024 are missing from the panel (12% of the 2018 $5B+ list, `investigations/delisted-coverage-2026-12-28.md`). That is why the floors are $5B and $10B, where it matters least. The gap between thirds is a comparison inside the same names; the level against QQQ is the part the missing names could move.
- QQQ's switching costs (2 bp a side) and taxes on selling QQQ to fund trades aren't counted.
- The 2015–23 stretch trailed QQQ, when a few mega-caps carried QQQ.

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| Top third of VARS days among $5B+ RS 90+ names, as an account | 15.2% a year vs 12.1% plain RS, 9.7% bottom third, 11.3% random (95th percentile of 40: 12.4%) | Halves ✓ (14.6/15.8 vs 12.8/11.5), $10B ✓, random 0 of 40, without 2020 ✓; vs QQQ level (−0.4) | Leaders sort already live (PR 743); top-third mark at $5B+ on Leaders: sprint VARS-SLEEVE | Report 2026-12-28 |
| QQQ base + 2.5% slices into the top 8 | 16.9% vs QQQ 15.6%, drawdown −54.5% vs −53.4%, 16 of 24 years | 97% of 270 neighbours ahead, 79% both halves; random 95th percentile; 2015–23 behind QQQ ✗ | Lab account card and the $5B+ top-third mark: sprint VARS-SLEEVE | Report 2026-12-28 |
| Same thirds through his entries | Break +0.12R vs −0.14R; undercut +0.26R vs −0.04R ($5B+) | Steps at $1B/$5B/$10B ✓, trims ✓, without 2020 ✓; before 2015 small or flipped ✗ | Leaders mark tells which breaks to take first: sprint VARS-SLEEVE | Report 2026-12-28 |
| VARS days < 60 as a trim on an RS-ranked list | +1.2 and +0.7 points at 8 names; −0.4 to +1.9 at 12 | Mixed across sizes and floors ✗ | Lab only: pick with it, don't trail with it | Report 2026-12-28 |
| 50-day close or leaving the top third as the exit | 8.8% and 9.5% vs 15.2% | One account each | Nowhere (don't use) | Report 2026-12-28 |

## Rerun

Python 3.12+, numpy, pandas, pyarrow, numba. 4 cores, 15 GB. The dated panel as in `vars-rs-2026-12.md` § Rerun (kept copy: channel folder `early-leaders/panel/*.npz`, key `a`, to `$EL/wide_*.npy` with `wide_meta.pkl`).

```bash
export EL=/tmp/el VOUT=/tmp/vars OUT=/tmp/el/out
python3 -I scripts/early_leaders_hold/signals.py wide        # ~25 s
cd scripts/vars_rs
python3 -I build_outcomes.py                                 # ~15 s
python3 -I finalists.py                                      # ~30 s
python3 -I bigcap_account.py                                 # ~1.5 min -> bigcap_accounts.csv, bigcap_years.csv, bigcap_trades.csv
python3 -I bigcap_account.py sweep                           # ~1.5 min -> bigcap_sweep.csv
python3 -I bigcap_entries.py                                 # ~15 s   -> bigcap_entries.csv, bigcap_entries_years.csv
```

**Check figures:** `followups.py` reprints `RS 90+, $10B+ floor` +2.9 vs −3.0 (it did on this panel); `bigcap_account.py` prints `QQQ alone` CAGR 15.56; the $5B+ SLEEVE top third by VARS days, 8 names, prints 16.9 with drawdown −54.5.

**Definitions.** Floor: dated share count × split-adjusted close that day. Lead: liquid ($1B+, $20M+ a day, $5+) and RS 90+ (the app's formula ranked in that universe). VARS days: `variants.py` `days_126` × 126. Top third: rank among that night's lead names above the floor (as `followups.py`). List read at the close, bought at the next open. Account: `run()` in `bigcap_account.py`, daily, QQQ base with dividends, 15 bp a side on stocks, 2 bp on QQQ, stops intraday at 20% under the entry (filled at the open if it gaps under), exits at the next open, a name that stops trading sold at its last close. Entries: `build_outcomes.py` (prior-day-high break at max(open, prior high); undercut bought at the close; 0.02 ATR slippage a side; a day that touches both counts as stopped).

**Tables:** `knowledge/vars_rs/bigcap_*.csv` (trades gzipped). **Who ran what:** one Claude session (Opus 5.5) wrote and ran everything in one sitting; no separate reviewer. **Gaps:** no tax or QQQ switching model; no walk-forward pick of the floor (both floors shown instead); the sleeve with the washout switch in place of QQQ is not run (sprint VARS-SLEEVE).
