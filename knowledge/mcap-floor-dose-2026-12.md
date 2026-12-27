# Market-cap floor dose curve on companies as they were (2026-12-27)

**Raising the floor splits the two edge families. Top-30 regime/stack edges (QQQ pullback, best box,
moves-on-its-own) hold and get cleaner at $5B–$10B, while off-list reclaims fade and quiet rested stays
negative outside 2020 at every gate; early leaders genuinely live in $1–5B names, collapsing 65–83% in
count at $5B/$10B. There is no single sweet-spot floor, and raising it does not fix the pre-mid-2024
delisting omission in the price file.** The method and verdicts here are ours; the floor choice is the owner's.

Owner question (2026-12-27): PR #737's dated universe is $1B+ that evening, and companies that delisted
before ~Oct 2024 are missing from defeatbeta/Yahoo. Would bumping the floor to $5B or $10B fix the
survivorship worry, or is the edge a small-cap phenomenon? Agreed test: same study code, only the dated
gate changes — $1B / $2B / $5B / $10B — and read the dose curve with counts. No cutoff is imposed here.

## Universe and control

Strict gates: a company is in only on evenings its dated market cap (quarterly shares × that day's price)
clears the floor. PR #737's $20M/day stand-in for a missing share count is dropped for the dose curve (it
would leak small names into $5B/$10B); at $1B it adds a median 6 names a day and 8 checklist trades.

| Gate | Median names a day 2018–26 | 2018 | 2026 | Ever members 2018–26 |
|---|---|---|---|---|
| $1B | 2,262 | 1,810 | 2,416 | 3,375 |
| $2B | 1,830 | 1,461 | 2,019 | 3,040 |
| $5B | 1,206 | 949 | 1,386 | 2,245 |
| $10B | 825 | 645 | 950 | 1,554 |

Control: $1B with the stand-in reproduces PR #737's checklist exactly (5–6 checks +0.41R, 3,892 trades,
11% won, without 2020 −0.03R; account 0.7% a year vs QQQ 17.6%). Strict $1B is +0.43R (3,884). Lab and
rested ran on a float32 panel on this host; at $1B that moves QQQ pullback breaks +0.41R (5,474) to
+0.40R (5,478) and best box undercuts not at all (+1.45R, 403 vs 402).

## Dose curve (2018–26, R a trade, trades)

| Edge | $1B | $2B | $5B | $10B |
|---|---|---|---|---|
| Checklist 5–6 of 6 | +0.43 (3,884) | +0.46 (3,988) | +0.59 (3,814) | +0.56 (3,337) |
| Checklist 6 of 6 | +1.21 (878) | +1.29 (983) | +1.26 (889) | +1.32 (737) |
| Checklist 4 or fewer | −0.07 (6,996) | −0.13 (6,927) | −0.05 (6,732) | −0.11 (6,761) |
| QQQ pullback breaks | +0.40 (5,478) | +0.46 (5,555) | +0.51 (5,909) | +0.66 (5,867) |
| QQQ pullback undercuts | +0.56 (2,176) | +0.68 (2,199) | +0.67 (2,225) | +0.89 (2,058) |
| Best box undercuts | +1.45 (403) | +1.66 (475) | +1.61 (681) | +1.83 (790) |
| Best box breaks | +0.56 (722) | +0.66 (878) | +0.66 (1,298) | +0.86 (1,579) |
| Quiet rested, QQQ up | +1.33 (303) | +1.68 (269) | +2.38 (193) | +3.24 (116) |
| Early leaders, day-low stop | +0.85 (7,998) | +0.79 (6,091) | +0.61 (2,837) | +1.16 (1,373) |
| Early leaders, prior-low stop | +0.37 (7,997) | +0.38 (6,091) | +0.18 (2,837) | +0.64 (1,373) |
| Reclaim off the list | +0.12 (10,531) | +0.10 (10,600) | +0.05 (10,570) | +0.02 (10,053) |
| QQQ overbought breaks | −0.60 (535) | −0.55 (540) | −0.43 (535) | −0.70 (541) |
| Moves on its own, breaks | −0.26 (3,303) | −0.30 (3,150) | −0.42 (2,749) | −0.44 (2,526) |
| 40% leaders linked, breaks | +0.37 (4,247) | +0.38 (5,390) | +0.25 (7,692) | +0.36 (9,207) |

Win rates where the harness reports them: checklist 5–6 11% → 12% → 13% → 13%; quiet rested 11% → 11% →
14% → 17%; early leaders (day-low) 17% → 17% → 15% → 16%. Full payoff shape (average win/loss, 10R+ share,
without-2020, without-best-3) is in `dated_universe/mcap_dose.json`; the flat table is `mcap_dose.csv`.

Early leaders here is the `early_leaders_hold` frozen-cut harness (`signals.py` + `entries_wide.py`,
2020-01-01 entries, alias-deduplicated), not PR #737's walk-forward refit (+0.72R, 7,736). Same code at
every gate is what the dose curve needs; the level is not comparable to the app card.

## Reading it

- **Top-30 edges do not decay.** The list is always 30 names, so trade counts hold while composition
  shifts to larger companies — selectivity loosens from the top 1.3% of the universe to the top 3.6%.
  QQQ pullback and best box are strongest at $10B, not $5B. Checklist 5–6 peaks at $5B (+0.59R, without
  2020 +0.08R; all-6 without 2020 +0.19/+0.31/+0.26/+0.33R across gates), but as an account it still
  trails QQQ badly at every gate (only-5–6: 4.1% / 5.3% / 7.7% / 4.3% a year vs 17.6%), and the sized
  account beats flat sizing in only 43% of paths at $5B (82% at $1B).
- **Quiet rested's climb is denominator shrinkage.** Total R is flat-to-down (402 → 451 → 459 → 376R)
  while trades fall 303 → 116 around the same 2020 names. Outside 2020 it loses at every gate
  (−0.48 / −0.36 / −0.26 / −0.75R), worst at $10B. A higher floor does not rescue it.
- **Early leaders live in $1–5B.** Inside the fixed $1B pool, by signal-evening size: $1–2B +1.26R
  (1,171), $2–5B +0.81R (2,932), $5–10B +0.36R (1,655), $10B+ +1.05R (2,240, mostly 2025). The $5B dip
  and $10B rebound in the gate curve are one knife-edge: CIEN in June 2025 flips on a 1-point RS
  boundary (`fresh < 90`: max RS 89 at $2B, 90 at $5B, 89 at $10B), worth ~+675R at $10B — 42% of that
  gate's total. Without it $10B is +0.67R day-low and +0.08R prior-low. The flag count collapse
  (7,998 → 2,837 → 1,373) is the real signal: peers/volatility/RS cuts starve as the pool shrinks
  (`peers >= 3` halves, 31% → 15% of rows).
- **Within-$1B bands agree for the Top-30 family.** Checklist 5–6 by entry-evening size: $1–2B +0.03R
  (674), $2–5B −0.13R (1,020), $5–10B +0.73R (681, without 2020 +0.56R), $10B+ +0.86R (1,509, without
  2020 −0.16R). Quiet rested is negative below $5B and outside 2020 in every band. So the sub-$5B names
  on the Top-30 list are drag, not edge — but the $10B+ checklist level is itself 2020-carried.
- **What fades:** off-list reclaims (+0.12R → +0.02R), 40%-linked breaks dip at $5B (+0.25R), QQQ
  overbought weakens at $5B (−0.43R). Not every edge improves with size.

## Confounds, stated

Fixed-size Top 30 (counts don't fall; large caps correlate more with SPY, mechanically doubling best-box
and linked counts). Nominal floors drift: $10B in 2018 is a much tighter gate than $10B in 2026 (645 vs
950 names), so high gates weight later years. Industry shrinkage: industries with 5+ members fall
126 → 93, dropping 2.5% → 7.5% of names from group reads. The checklist rewrites itself as the pool
shrinks: the dollar-volume check passes 26% → 69% of trades while RS ≥ 98 collapses 57% → 26% (top 2% of
825 names is ~16 stocks, so half the Top 30 cannot pass it) and ADR ≥ 3% falls 95% → 68%. Early-leader
alias dedup leaves ≤20 ghost flag rows at $1B (0 at $10B) where entries read unstitched columns; headline
R does not move. 2008–17 was not run at $2B/$5B/$10B — no out-of-sample check yet.

## Survivorship, honestly

A higher floor reduces exposure to small-cap failures, which is where missing delistings bite hardest, but
it does not remove the omission: companies that delisted before ~Oct 2024 are absent at every size
(`knowledge/early_leaders_hold/sec_missing_by_year.csv`: 27% of 2018 and 20% of 2020–21 $1B+ SEC filers
missing, mostly M&A). Missing rates at $5B/$10B separately were not measured — stated as a gap. The dose
curve answers "does the edge live in small names", not "is the panel complete".

## Where each finding goes

| Finding | Result vs its baseline | Floors and checks | Where it goes | Told the owner |
|---|---|---|---|---|
| Top-30 edges at $5B/$10B gates | QQQ pullback breaks +0.40R → +0.51R → +0.66R; best box undercuts +1.45R → +1.61R → +1.83R; checklist 5–6 peaks $5B +0.59R | control exact ✓, without 2020 mixed, 2008–17 not run, account still trails QQQ | Doc only; floor choice is the owner's | report 2026-12-27 |
| Early leaders by size | $1–2B +1.26R, $2–5B +0.81R, $5–10B +0.36R inside $1B pool; flags 7,998 → 1,373 at $10B | CIEN 2025 RS flip drives $10B rebound; count collapse is the signal | Doc only; keep leaders at $1B/$2B unless owner rules | report 2026-12-27 |
| Quiet rested by gate | +1.33R → +3.24R headline, negative outside 2020 at every gate | total R flat, n shrinks; denominator effect | Doc only | report 2026-12-27 |
| Off-list reclaims fade with size | +0.12R at $1B → +0.02R at $10B | counts hold ~10.5k | Doc only | report 2026-12-27 |

## Rerun

Panel: rebuild per `dated-universe-rerun-2026-12.md` (defeatbeta HF parquet → `build_wide_panel.py` →
`patch_ended.py` with `OUT` set). Per gate (`MCAP_GATE` in dollars, `MCAP_STRICT=1`):
`scripts/dated_universe/checklist.py` (`CHECKLIST_OUT` per gate), `run_lab.py dated pub` then
`app_numbers.py` (`PANEL_F32=1`, `BUILD_SERIAL=1` on small hosts), triage via `run_script.py dated pub
analyze_rested_leg_features.py`, early leaders via `scripts/early_leaders_hold/signals.py`
(`ALIAS_DEDUP=1`) + `entries_wide.py`. Summary: `EL=<panel> python3 scripts/dated_universe/mcap_dose.py
<out-root>` writes `knowledge/dated_universe/mcap_dose.json` + `.csv`. Quiet rested is rebuilt from
triage trades in `mcap_dose.py` (the feature build OOMs at $1B/$2B on a 6GB host); the rebuild matches
the study's own trades exactly at $5B/$10B and PR #737 at $1B. AGY (gemini-4-neon-xhigh) reviewed plan
and results; its must-fixes (strict gates, alias dedup, CIEN flip, confounds) are in.
