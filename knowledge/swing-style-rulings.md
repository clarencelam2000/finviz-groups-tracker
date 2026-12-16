# Owner's swing-trading rulings — what the app follows

> **Status:** living record. Started 2026-12-02 from a spec the owner brought over from another AI
> assistant ("Muse"), then checked line-by-line against this repo's code and the owner's own
> answers in this session. Only entries marked **Ruled** are owner decisions. Muse's spec is
> context, not authority — the owner said it may be wrong in places, and three places were (see
> § Corrections).
>
> **Before proposing any ranking/scoring/signal change, read § Do-not-build.** Re-proposing one
> of those wastes a round with the owner.

## Core principles (Ruled — owner's stated style)

- **Swing trader, long only.** Typical hold ~2 weeks; open to longer.
- **Leaders in leading groups, bought at a defined setup, not chased.**
- **Risk is measured in ATRs, not %.** Two separate ATR reads, never mixed:
  *extended* = distance from a moving average in ATR(14); *burst* = multi-day net move in ATR(14).
- **Demote, don't veto.** Ranking penalties push a name down; they don't hide it. The only hard
  exclusions are the app's existing gates (>4 ATR extension, liquidity floor, volatility floor,
  below the 50MA for Focus).
- **Group strength is context and a ranking input, never a blanket filter.**
- **Market regime is a guardrail, not a gate** — display first, never mechanically block a name.
- **Fundamentals and technicals are separate.** Never let a technical score imply fundamental
  quality, or grade a fundamentally-picked name with a technical ruler.

## The ranking rules, mapped to the app

| Rule | Owner's definition | In the app | Status |
|---|---|---|---|
| **R1** extension | No entry above 3–4 ATR from the 50MA | `ATR_EXT_ACTIONABLE = 4.0` hard Focus cutoff; penalty ramps 0→50% from 2.5× to 4× | Already built, matches |
| **R2** 3-up burst | 3 consecutive higher closes **and** `(close[t] − close[t−3]) / ATR(14) > 2` → demote | Focus haircut 0% at 2 ATR → **50% at 4 ATR** (`BURST_*` in `docs/index.html`); amber "3-up +X ATR" row chip | **Built 2026-12-02.** Max/ramp owner-set 2026-12-02 |
| **R3** low-of-day chase | `(price − low of day) / ATR > line` → demote | Morning tab, Focus sort: names above `ATR_FROM_LOD_CLEAN` sort below every clean name in their status bucket | **Built 2026-12-02.** Line owner-set to **0.6** (stricter than Muse's 0.8); color band moved to match |
| **R4** earnings | Earnings within 10 calendar days → flag + demote | Earnings penalty ramps in from 10 days, 70% max within 3 days | Already built, matches |
| **R5** below 50SMA | Close below the 50SMA → demote | **Stricter than the rule:** Focus excludes any name at/below its 50MA (`isFocusEligible`, `ext <= 0`) | Already covered; no change |

### R2 detail — the limits the owner set

- **Plain 3-up gets no penalty.** Muse's study (Oct 8 2026, 14 names, 8,496 events): plain 3 up
  closes = noise (−1 ATR stop-out 43.2% vs 41.8% baseline). 3-up **plus** >2 ATR burst =
  48.1% vs 40.9% (+7.2pp), consistent in 13/14 names. Regression tests guard the plain-3-up case
  (`tests/test_replay_picks.py`, `tests/test_pwa_burst.py`).
- The streak is a gate; **the ATR magnitude drives the size of the cut.**
- **Do not build:** a 1.5 ATR variant, a tiered mild/strong version, or "3-down = up-rank"
  (raised once, never tested or ruled).
- **Data:** closes come from Yahoo's public chart endpoint into `picks.csv` column `close_spark`
  (`scripts/price_history.py`). If the fetch fails, the cell is blank and no cut applies.

### Why not a 5-day shortcut for R2 (measured 2026-12-02)

The owner asked whether Finviz's Perf Week (5-day % change, already in every row) could stand in
for the 3-day burst, avoiding the Yahoo fetch. Tested on a year of Yahoo daily bars for 80 of that
day's picks (17,721 ticker-days; the rule fired on 3.0% of them):

| 5-day shortcut | Catches of real hits | Its flags that are real hits |
|---|---|---|
| > 2 ATR | 71% | 22% |
| > 2.5 ATR | 54% | 30% |
| > 3 ATR and up today | 35% | 43% |
| > 3.5 ATR and up today | 20% | 50% |

No setting is both: loose flags mostly the wrong names, tight misses most real bursts. A 5-day
window can contain a dip and recovery and dilutes a sharp 3-day push. Owner chose Yahoo.
Also: `picks.csv`'s own history covers only ~33% of a day's tickers 3 sessions back (names enter
and leave the screens), so it can't supply the closes either.

## Other rulings and measurements

- **RSI 40–70 badge — dropped (2026-12-02).** The owner's band is 40–70 (not Muse's 55–70), but
  95.3% of 17,180 Focus-eligible picks rows already sit inside it (4.7% above 70, 0% below 40);
  the extension rules already do the filtering. No badge, no score component.
- **Group RS:** a ranking input, not the sort key. Don't over-tighten RS cutoffs (past ~85 destroyed
  edge in every test via concentration); sweet spots, when they exist, ~65–80. Prune a name/group
  only if it fails **both** relative RS **and** absolute trend.
- **Market gauge (Cox "Is it safe for new buying?")** — display-first, "reduce new buying when red,"
  never a gate or sizing formula. Defensive features are judged on pain metrics (MAE, stop-out
  rate, drawdown avoided), never on average forward return. *Not built in this app.*

- **MA tag includes undercuts — Ruled 2026-12-16.** An undercut-and-reclaim counts as a tag:
  the chart's tag allows the day's Low under the 21EMA/50MA if it closes back above (owner merged
  PR #564 as is after seeing 2.5–3× more markers). Upper bound kept (gap-up above MA + 0.25 ATR
  is not a tag). `scripts/ma_tags.py` `rule="app"`; `knowledge/rmvp-tune-study-2026-12.md`.

## Do-not-build list

- **IWM/SPY regime ratio** as a process input — owner: "it's not my process" (Sep 24 2026).
- **Industry-RS as a blanket entry filter** — signal-level edge flipped negative at portfolio level.
- **Emerging-groups delay-and-buy basket** (enter top decile of `regime_short_long`, wait ~3 days,
  buy, hold 10d) — point-in-time re-run Dec 1 2026: +1.15% → **−1.70%**, all cells negative.
  The tracker/dashboard is fine; the trade rule is dead.
- **AVWAP as an entry signal** — placebo-matched nulls.
- **Requiring QQQ "on," waiting a day after a trigger, avoiding post-drawdown entries** — all
  tested, all rejected.
- **Any fixed "top picks" list carried across days.** Rankings rebuild fresh each day.
- **RSI 40–70 badge** — see above.
- **5-day Perf Week stand-in for R2** — see above.

## Open questions (not ruled — don't decide them silently)

- **Muse's intraday triggers** (prev-day-high break, 30-min pivot, opening-range high, MA
  undercut-and-reclaim on 5-min bars, 6/20 cross, VWAP reclaim) — not portable: the app has no
  5-minute bars. Revisit only if intraday data is added.
- **Power Trend / range-contraction (RMVP) levels** — charting context in Muse's toolkit, never
  backtested. Not built.

## Corrections to Muse's spec (verified against code 2026-12-02)

1. Its Focus formula omits the **overhead-supply penalty** (up to 20%, 8%→30% below the 52-week
   high, `OVERHEAD_PENALTY_*`).
2. It treats R5 as unbuilt; Focus already **excludes** names below the 50MA.
3. It lists the LoD bands as ≤0.8 clean / >1.0 chasing and proposed aligning R3 at 0.8; the owner
   then set the line at 0.6.

## Measurement discipline (owner's standard for any backtest of these rules)

Test the trade, not the pattern: claim verbatim → a transactable entry (next open, never the
signal close) → primary metric is the stop's fate (first-touch race ±1 ATR, order preserved) →
cutoffs fixed before the run, swept after → report per-name consistency, not just pooled. A
signal-level edge is not a portfolio edge until ranking, concentration and sizing are checked.
See also `knowledge/alpha-study-working-agreement.md`.
