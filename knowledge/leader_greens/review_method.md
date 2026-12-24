# Method review: PR 711 (LEADER-GREENS, 2026-12-24)

Outside method critique of `knowledge/leader-greens-2026-12.md`, `knowledge/leader_greens/opt2..opt5_REPORT.md`,
`BRIEF_COMMON.md`, `scripts/leader_greens/` and the data in `/mnt/project-files/leader-greens/`. Read-only on the repo.
Numbers marked **(re-computed)** were computed for this review from the study's own saved event files (commands at the end).
Severity: **blocker** (a headline claim is wrong) / **changes a headline number** / **wording or rule gap** / **fine**.

---

## Blockers

### B1. The "Surprise" about the repo's published U&R figures is wrong

Main doc lines 41–46 (and opt5 headline 4, Surprise 1): "the daily-bar U&R fill used in many studies overstates R about
2x … Earlier studies' absolute U&R R may be about double the real figure", plus the SPRINT item / issue 710 to recheck the
Lab, rested leg and ledger U&R R "with the p fill".

The repo's published U&R studies **do not use that fill.** They buy at the close (a fill and stop both known at the
close) or walk intraday bars:

| Study | Evidence | Fill |
|---|---|---|
| Lab (`lab_trades.py`) | lines 13–14 docstring; line 304 `en, sp = c[j], l[j]` | bought at the close, stop the day's low |
| Radar stages (`analyze_radar_stages.py setup_triggers`) | lines 112–116 `out[name] = (idx, c[idx], l[idx])` | close, day's low |
| R-expectancy daily (`analyze_r_expectancy.py entry_uar_daily`) | lines 496–502: "buy AT THE CLOSE … Filling at the level instead would only count reclaims that held, which is hindsight" | close |
| R-expectancy 30m / 5m | lines 505–519 (30-minute bar close, low so far); 535–558 (5-minute cross at the level, low so far, `order_risk` worst-case variants) | intraday |
| Entries/exits (`analyze_entries_exits.py`) | lines 12, 230–238 `add(name, j, c[j], stop[j] …)` | close |
| MA-CROSS (`analyze_ma_cross.py`) | lines 8–21: hourly walk, every day that crossed, held or not | intraday |
| Setup ledger | `knowledge/setup-ledger.md` lines 29–30: "entry bought at the trigger day's close, stop = that day's low" | close |

The hindsight fill was already caught once and removed (`knowledge/r-expectancy-2026-12.md` lines 245–249: +0.77R at the
level vs −0.21R at the close). The only places it lives are this study's own shared `E1` (`build_opt1.py:198–199`) and the
quant-2 leader-tops study, which is not in the repo. Option 5's own table shows the close-bought U&R is the *lower*
number (+0.17R vs +0.97R hourly on Top 30), so the repo's close-bought U&R figures, if anything, sit under what a level
fill makes.

**Fix (exact):** replace the Surprise paragraph's last two sentences with: "This hindsight fill is the shared `E1` of this
study (and of the quant-2 tops study). The repo's published U&R figures (Lab, ledger, radar stages, R-expectancy,
entries/exits) buy at the close or walk intraday bars, so they are not affected." Drop the SPRINT row "recheck published
U&R R with the p fill" from the Where-each-finding-goes table and retitle issue 710 to "check the leader-tops (quant-2)
study and LEADER-GREENS option 3 for the E1 fill" (or close it). If the owner was told the 2x claim in chat, correct it
in chat (rule 15: a PR body doesn't count).

### B2. The "hourly walk (closest to real)" contradicts the repo's own hourly study of the same entry, and is the kind fill for about half its trades

Opt5 says the U&R of the prior low filled on hourly bars makes **+0.97R** vs **+0.17R** bought at the close on the
same list (main doc headline 6: "the edge comes from where the entry fills"). The repo's MA-CROSS study walked hourly bars
over the same 2024–26 window and found the prior-low cross **+0.17R (best-case fills +0.30R) vs +0.23R at the close**,
"+0.29R vs +0.31R" at 0.02 ATR slippage (`knowledge/reclaim-study-2026-12.md` lines 32, 42), i.e. the cross ≈ the close.
The PR neither cites nor reconciles it.

Two fill choices in `opt5/hourly_fill.py walk()` explain part of the gap and are both kind:
- An hourly bar that undercuts **and closes back above** is filled at the level with that bar's low as the stop
  (lines 41–45). The bar can't show whether its low came after the cross. MA-CROSS calls exactly this the "best-case"
  fill and found it is 57–61% of crosses (`reclaim-study-2026-12.md` lines 35–37).
- A later bar that **opens above** the level is filled at the level, not at its open (lines 47–52; the fill price is
  `r.fill`, the level). `bars-entry-study-2026-12.md` line 30 fixed the same bug in its v3.
- A same-day stop-out is scored exactly −1.0R (`hourly_fill.py` line 103), ignoring slippage and a gap below the stop.
Differences that also matter: the 0.1 ATR stop buffer (opt5) vs the bare low so far (MA-CROSS), the list (Top 30 by RS
vs the `now` list with the base rule and gates), entry slippage (0.02 vs 0.05 ATR), exits.

**Fix:** before headline 6, the Surprise and opt5 headline 1–3 stand, rerun `hourly_fill.py` with (a) in-bar crosses
bought at that hour's close, (b) later bars filled at max(open, level), (c) same-day stops at min(stop, next bar open)
less slippage, and report the three-way table (kind / as-is / strict) next to MA-CROSS's numbers on the overlapping
tickers and dates. Until then call +0.97R "hourly, kind fill on in-bar crosses".

---

## Changes a headline number

### H1. The "stop ≤ 0.5 ATR" filter sorts trades with the day's full low, which is not known at the fill

On daily bars the stop width is `fill − (day's low − 0.1 ATR)` (`lg_core.stop_price`, `st_01atr_daylow`), and the
simulator starts at the next bar (`sim2`, loop `range(i + 1, …)`), so the entry day can never stop out. A trade that
reclaimed the level, fell to a deeper low later that day (a real stop-out) and closed back above is moved by the daily
sort from the tight bin into the wide bin and survives. That inflates the tight bin and deflates the wide one, which is
the very contrast headline 2 reports.

On the same 2024–26 Top 30 days (`opt5/hourly_fill_events.csv`) **(re-computed)**:

| Entry | daily "p", daily width ≤ 0.5 | hourly, width at the fill ≤ 0.5 | daily ≤ / > 0.5 | hourly ≤ / > 0.5 |
|---|---|---|---|---|
| U&R prior low | +1.54R (n 4,814) | **+1.17R** (n 5,277) | +1.54 / −0.17 | +1.17 / +0.25 |
| U&R 21EMA | +1.76R (1,327) | **+1.05R** (1,459) | +1.76 / −0.35 | +1.05 / −0.13 |
| PDH break | +2.14R (1,486) | **+1.44R** (1,966) | +2.14 / +0.08 | +1.44 / +0.07 |

The "p" fill matches hourly within 0.2R **only unfiltered** (+0.79 vs +0.97); filtered by width it overstates by
+0.37 to +0.70R (24–49%), because its pessimistic part (touch days that never rallied, which have wide stops) is removed by
the filter while its optimistic part (no same-day stop) stays. Same-day stop rate inside hourly width ≤ 0.5: 27% (U&R).
The stop-width effect is real on honest fills (U&R +1.17 vs +0.25R) but about half the daily contrast.

Affected: main headline 2 (+1.26R vs −0.23R; **+1.63R n 1,346**, 9/9 years), option 1 stop-width table (+2.40R for
0.1–0.25), opt5 headline 3 (+1.32R, PDH +1.92R) and every filtered portfolio row (+95% / +115% CAGR, account R 0.41),
ledger rows 236 and 237.

**Fix:** lead with the hourly-filtered figures where they exist; for 2018–26 daily reads report the filtered "pS" (strict
same-day stop) figure beside "p" as the bracket (opt5 already has pS: U&R +0.33R unfiltered, portfolio +64%), and add
one line: "width read from the day's full low; on 2024–26 hourly fills the filtered figure was 24–49% lower". Rerun the
portfolio sims with the hourly width / same-day stop for 2024–26 at least.

### H2. Option 3's entry lift is a fill artefact; on the honest entry it is about zero

Option 3's member trades are E1 (U&R, filled at the prior low on days that closed above it: 122,871 of 184,497) and E3
(50SMA U&R, filled at the 50SMA on the same rule); only E2 (close-bought 21EMA reclaim) is honest
(`opt3_REPORT.md` line 61; line 223 admits the level fill). Reproducing the report's same-date matched difference with
its own method (`analyze_trades.matched_diff`, inside = age < 63, outside = age ≥ 126) gives +0.307R and +0.621R, matching
the report. Per entry **(re-computed)**, thrust C 40→80 in 10:

| Entry | same-date gap, owner stop | 1 ATR stop | prior-low stop | first 5 sessions |
|---|---|---|---|---|
| E1 (hindsight fill) | +0.36R | +0.10 | n/a | +0.66R |
| E3 (hindsight fill) | +0.25R | +0.07 | n/a | −0.12R |
| **E2 (honest, close)** | **+0.06R** (6,573 trades, 1,452 dates) | **−0.01** | **+0.01** | **−0.07R** (238) |

So main headline 4 ("+0.31R same-date gap, +0.62R in the first 5 sessions") and opt3 headline 3 do not survive on an
honest fill. The group-level path result (new index high in 63 sessions 60% vs 36%) and the 200-day-slope rank IC are
fill-free and stand.

**Fix:** rerun `opt3/build_trades.py` with option 1's E5 "p" fill and E6 PDH in place of E1/E3; until then headline 4 says
"group-level: not flat (path, IC); member entries: +0.06R on the close-bought 21EMA reclaim (≈ flat); the U&R figures used
a hindsight fill". Coverage table, option 3 family 2: "not flat" → "≈ flat on the honest entry".

### H3. Split-adjusted price is used as a feature and as a filter (hindsight the repo already documents)

`knowledge/feature-library.md` § Traps and `winners-losers-2026-12.md` line 66: Yahoo divides old prices by later splits, so
later winners look cheap. This study uses it twice:
- **Features:** `lg_features.py:141` `price_log` and the library's `lib_price`. In option 2's scan
  (`opt2/feature_scan.csv`) `price_log` has AUC **0.33** for the 2x model-book label (0.67 inverted: as strong as raw RS,
  0.66) and `lib_price` is in the top 8 gain importances of the `lbl_big` model (`opt2/results.json`, importance_big). So
  the AUC 0.83, precision@20 12.0%, the "fired early in 91%" examples and the flag-vs-control entry gaps (+0.51 vs +0.29R
  PDH) all lean partly on knowing which names will split. In option 1 the effect is small (AUC 0.47 for nh120).
- **Filter:** `lg_core.py:24,71` `liq = DV50 ≥ $20M & C ≥ $5` on adjusted closes. Re-computed from the panel: NVDA's
  adjusted close is under $5 on 63% of 2017–19 sessions, SMCI on 100% (real prices were far above). The filter drops
  future splitters, i.e. future winners, from early years. Dollar volume is split-invariant and is fine.

**Fix:** drop `price_log`, `lib_price` and any other price-level feature from every option's feature lists, apply the $5
floor to unadjusted prices (or drop it: the $20M dollar-volume floor does the work), rerun option 2's walk-forward and
flags, and option 1/4's walk-forwards. Report the before/after AUC.

### H4. The walk-forward purge in the shared `analyze_events.walk_forward` is a no-op

`scripts/leader_greens/analyze_events.py:97–99`:
`tr &= df["year"] < Y - 1 + 1` is the same as the line above (`year < Y`). Training events from late Y−1 keep labels that
are decided inside the test year (nh120, final250, rs90_at63, leg2x_250: up to 250 sessions). That leaks the test
year's tape into training. Option 2's own walk-forward does it right (`opt2/analyze_opt2.py:156`
`df.t < t_start - horizon`). Affected: option 1's ranking line (AUC 0.56–0.80, lift 1.36x / 2.3x, the +0.97R vs +0.34R
quintile read), any option that called `analyze_events` (opt5 `feat/`, opt4 if used).

**Fix:** pass the label horizon and use `tr &= df["t"] + H < first_t_of_year_Y`; rerun option 1's `an15b` and report
the change. Expect a small drop; the four-flag result does not use the model and is not affected.

### H5. The universe is today's larger companies, not just "names that survived"

The doc says "today's members only; names that died are missing" (line 51). The industry lists are the **40 largest
names by today's market cap with ≥ $1B today** in each Finviz industry (`scripts/theme_breadth.py` lines 9–12), plus
today's theme lists. That selects on later success, not only on survival: an ex-leader that fell 70% and stayed down is
likely out of today's top 40 or under $1B, while one that came back is in. This biases most where the outcome is "became
or became again a big name": option 4 (47.6% vs 36.1%; "deeper falls came back as leaders MORE often, 57.7% / 60.6%",
which is the pattern this selection produces), option 2 (emergence base rates, precision), the model-book counts, and
option 5's absolute CAGRs. Flag-vs-control comparisons inside one option are biased less, but option 4's ex-leader vs
never-leader comparison is not symmetric (deep fallers are the ones most likely to drop out).

**Fix:** reword the survivorship line once: "today's 40 largest names per industry ($1B+) and today's theme lists:
selected on later size, so rates of becoming or returning to leadership lean high, most for deep fallers". Check: rerun
option 4's headline on theme-only members (no cap filter) and split it by today's cap rank within industry (1–10 vs
31–40); if the comeback rate falls with rank, say by how much.

### H6. Option 2's report still leads with the hindsight fill; "fires early in 91%" has no baseline

- `opt2_REPORT.md` headline 1 leads with E1 (+1.66R vs +1.26R) and headline 4 with "+2.44R first U&R after the RS-90 day"
  (same E1-type fill); the main doc re-read them, but the committed report wasn't changed.
  **Fix:** in opt2_REPORT put PDH (+0.51 vs +0.29R) and the close (+0.18 vs −0.06R) first; mark every E1 figure "hindsight fill".
- "Fired before the first RS ≥ 90 day in 91% of 57 2x runs" (`analyze_opt2.py` ~501–533): the episodes are a named list
  plus the 25 `lbl_big` names with the largest MFE, i.e. picked by outcome, and the flag is a weekly top 10%. Without the
  rate for names that did not go on (how often any liquid RS 60–89 name is flagged at least once in a 64-session window),
  91% has no baseline (rule 15: "show the baseline beside every rate"). **Fix:** add that rate and precision.

### H7. Option 4's "best tuned cell" is the best of 7,794 with no shuffle rank

+2.10R (n 546) is the maximum of a 7,794-cell grid. Rule 15: "When several cuts were tried, rank each cut against its
own shuffles and let the best rank count (`luck(fair=True)` in `scripts/analyze_reclaim_watch.py`)." Halves both positive
helps; the luck share is still missing. The PDH entry also uses the full day's low as the stop with no same-day stop
(see H1; hourly PDH unfiltered was +0.68 vs +0.77R daily, so modest here). **Fix:** run `luck(fair=True)` over the grid,
report the share next to +2.10R, and keep the prior-day-low-stop figure (+0.68R) beside it.

---

## Wording and rule gaps

**W1. The owner's stop is "0.1 ATR under the day's low so far at the entry"; the daily code uses the day's full low.**
The repo's live implementation of that stop is the low *up to the entry* (`scripts/bars_scoreboard.py` lines 28, 68,
454: `lod - STOP_BUFFER_ATR * atr`, "low of E up to the entry"). `lg_core.stop_price("st_01atr_daylow")` uses `L[i]`,
the whole day's low, which for an intraday fill includes lows after the fill (H1). The repo doesn't cite where the owner
gave the 0.1 ATR rule. **Fix:** everywhere it reads "owner: 0.1 ATR under the entry day's low", write "owner: 0.1 ATR
under the day's low at entry (source: <date/message>); daily bars use the whole day's low as a stand-in (ours,
optimistic for intraday fills)". Same in `lg_core.STOPS`.

**W2. Rule 16: "nothing extra" claims made on part of the families.** Opt5 Surprise 3 and main headline 6 ("the edge
comes from where the entry fills … not from the pattern"; "buying the close on a pattern buys nothing extra") rest on
families 2–4, while family 1 is not flat for at least one pattern (20-day breakout: new high within 60 sessions 85% vs
66% for any close; RS ≥ 90 at +63 77% vs 74%, opt5 coverage table). Opt2 Surprise ("it predicts the RS formula, not
returns") rests on one IC at one horizon; opt3 headline 5 ("no predictor ranks the eventual biggest winner") on rank IC
only. **Fix:** "no extra managed R over buying any close (families 2–4); path differs (family 1)"; "no rank IC with
126-session excess"; "no rank IC with fwd-126 return".

**W3. Headline 1 says the four flags split resumers from final tops "on every family".** The coverage table's own
family 4 says excess vs QQQ is "mostly flat-negative", and the dose curve isn't monotone on R (E5 by 0/1/2 flags: +0.27
/ +0.35 / +0.28R) or on the 2x leg (9% / 8%) (rule 15 checklist). **Fix:** "on path, leadership and ranking, and on R from
3 flags up; excess vs QQQ is about flat".

**W4. Rule 7 wording (owner, 2026-12-23).** `opt4_REPORT.md` headline 2: "Through entries it pays, but only via the
tail … the top 5 trades carry ~90–140% of the total R". The owner asked to stop framing long tails as an issue and keep
best-3/5 rows out of headlines. **Fix:** "Through entries it pays: win 17–21%, … 10R+ x%, the biggest trades LITE 2025,
FCX 2020 …"; move the top-5 share into a table.

**W5. Rule 15 floors and the table.** The Where-each-finding-goes table (main doc lines 219–229) lists checks passed but
is silent on the floors: drop the top 1 and top 3 trades, and the noise line ("not run is allowed, silence isn't"). It
counts "both depths" as a check, but the 10% and 15% events are mostly the same pullbacks (every 15% break passed 10%),
so it is not an independent check. It lacks rows for the bad-side findings that would change when he trades (buying the
break ≈ 0R; buying the close of the first RS ≥ 90 day ≈ 0R; late group milestones −0.18 / −0.40R). "Owner told
2026-12-24" on every row should be checked against the chat. **Fix:** add a "floors" cell per row (run or "not run"), a
row per bad-side finding, and say "10% depth overlaps 15%".

**W6. Stop-width table.** Option 1 gives four bins with R and n (10R+ for one); rule 7 asks for the six bins (0–0.05 /
0.05–0.1 / 0.1–0.25 / 0.25–0.5 / 0.5–1 / 1+) with full EV notes each, and examples with R and the move in ATR. **Fix:** add
win %, avg win, avg loss, 10R+, median per bin (the two lowest bins are empty for the owner stop: say so) and two examples.

**W7. Rule 13 (rerunnable from the repo alone).** (a) The committed scripts import from
`/mnt/project-files/leader-greens/code` (`sys.path.insert` in `build_opt1.py:13`, `analyze_events.py:16`,
`addon_opt1_fills.py:14`, `build_model_book.py:16`, `opt5/hourly_fill.py`), so they run only in this session's folder;
make the paths relative to `scripts/leader_greens/`. (b) The four green-flag thresholds come from the quant-2 tops study,
which is not in the repo, so "untuned" can't be checked; and they were chosen on the same panel and years (to predict
final tops on the same 15% breaks), so the green split is the tops result read the other way, not an out-of-sample
confirmation. Say that in one line and commit or link the tops study. (c) `opt5_REPORT.md` says the feature
walk-forward, points score and hill climb "were still running"; `opt5/feat/results.json` now exists: add the results or
drop the line. (d) "Who ran what" should give the subagents' effort level if set and what the main loop re-ran.

**W8. Rule 16 framing sentence.** Main doc lines 11–13: "So every option was measured on eight metric families … and no
'no edge' claim is made unless every family is flat" follows his quote and reads as his rule. The families and item 8
are ours (`eval-metrics-harness.md` § 7: "ours, not the owner's words; item 8 applied on his yes"). **Fix:** "So (our
metric kit, harness § 7; item 8 applied on his yes, 2026-12-24) every option was measured …".

**W9. Small.** Main doc line 110 "RSI 50 (0.60)" reads as a typo (RSI 14 above 50?). "First honest U&R" (headline 1):
"honest" means the daily "p" stand-in calibrated on Top 30 2024–26 days, not option 1's deeper, more volatile pullbacks;
say "calibrated daily fill". Portfolio sims risk exactly 0.5% (the owner's ceiling: "less than 0.5% … at most"); say
"at the owner's ceiling".

---

## Fine (checked, no change)

- Option 1's path, leadership and distribution results for the flag count (new high 72% vs 37%, final top 14% vs 44%,
  RS ≥ 90 at +63 58% vs 7%) don't depend on any fill and stand, as do both halves. Its R comparisons (flag vs no flag) use
  one fill for both sides and survive in direction; only the levels move (H1).
- E1 is clearly marked "overstated" in the option 1 entry table; the main doc's option 2 numbers use the PDH break and the
  close (PDH daily vs hourly unfiltered +0.77 vs +0.68R: close).
- Censored labels are NaN, not 0 (`build_opt1.py:153`; option 4 fixed it mid-run).
- Option 2's own walk-forward purges by horizon (`analyze_opt2.py:156`).
- Re-triggers aren't deduped (rule 6); tuning is reported openly, with halves and years as checks (rule 9); lists are
  tested through entries (rule 10); exits, holds and trade endings are reported (rule 11); every option has a coverage
  table and no "no edge" verdict (rule 16), apart from W2.
- Close-bought entries (option 4's trigger close, option 5's close rows, option 1's E0/E2) are honest fills.

## Which headline numbers rest on which fill

| Headline | Fill | Status |
|---|---|---|
| 1. 4 flags vs 0: path / leadership rates | none | stands |
| 1. E5 +0.96R vs +0.27R | daily "p", full-day-low stop | level ~ok (calibrated unfiltered); gap stands |
| 2. ≤ 0.5 ATR +1.26R vs −0.23R; 3+ flags +1.63R n 1,346 | "p" + width from the full-day low | overstated (H1): hourly analog +1.17 vs +0.25R |
| 3. Option 2 PDH +0.51 vs +0.29R, close +0.18 vs −0.06R | PDH / close | fill ok; price-level feature leak (H3) |
| 3. AUC 0.83, 91% early | — | H3, H6 |
| 4. Option 3 +0.31R / +0.62R | mostly E1 / E3 (hindsight) | does not survive: E2 +0.06 / −0.07R (H2) |
| 5. Option 4 +0.45R 200SMA reclaim | close | fill ok; universe bias (H5) |
| 5. Option 4 best cell +2.10R | PDH, full-day-low stop | multiple testing (H7) |
| 6. Option 5 hourly +0.97R, PDH +0.68R | hourly, kind in-bar fill | contradicts MA-CROSS (B2) |
| 6. Option 5 2018–26 ≤ 0.5 ATR +1.32R / +1.92R, CAGR +95% / +115% | "p" + full-day-low width | overstated (H1) |
| Surprise: repo U&R ~2x too high | — | wrong (B1) |

## Commands used for the re-computed figures

```
# H1 (in /mnt/project-files/leader-greens/opt5)
python3 -I -c "import pandas as pd; d=pd.read_csv('hourly_fill_events.csv'); x=d[d.entry=='URPDLp']; \
 print(x.R_st_01atr_daylow_x_s50[x.stopatr_st_01atr_daylow<=0.5].mean(), x.hR_st_01atr_daylow_x_s50[x.h_stop_atr<=0.5].mean())"
# H2 (in /mnt/project-files/leader-greens/opt3): matched_diff as in analyze_trades.py, per entry, age_C_thrust_40_80_10 < 63 vs >= 126
# H3: opt2/feature_scan.csv rows price_log / lib_price; opt2/results.json importance_big; panel/c.parquet NVDA, SMCI 2017-19 < 5
```
