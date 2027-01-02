# Rules audit of the four 2027-01 channel studies (2027-01-02)

**Why this exists.** The four studies below ran in a side channel (Google AI Pro) on 2027-01-01 without reading this repo's study
rules first. On 2027-01-02 the owner asked whether they were detailed enough to replicate, with every assumption, eval and
criterion written, and then:

> *"All of this is table stakes … I've also requested before for all our studies to be detailed enough and able to be replicated
> and assumptions and evals and criteria documented … I think my repo also has study rules and guidelines as well - did we check
> those? Please ensure to check those and follow all repo rules in future."*

No, they were not checked before the studies ran. This file checks each study against every rule that applies, reruns what the
rules would have run, and lists what is still short. The quote is his; everything else is ours.

Studies: **VOL** `vol-forecast-2027-01.md` (next-month volatility: our own model, TimesFM, ATR), **SAME-BET** and **EARN**
`entry-risk-2027-01.md` (findings 2 and 1), **BOTTOM** `bottom-confirm-2027-01.md`. Rules read in full: `alpha-study-working-agreement.md`
(rules 1–23, the h=1 entry, the setup ledger, the accepted concerns), `eval-metrics-harness.md` (§ 1–7), `owner-question-patterns.md`
(1–28), root `CLAUDE.md` § Communication style, `OPS.md` § 2 review step, `.github/PULL_REQUEST_TEMPLATE.md`,
`.claude/rules/branch-commit-discipline.md` (research row).

## What changed when the studies were reread the way the rules ask

The harness's main read for every one of these study types is managed R on the list the owner trades (rules 8, 10, 14; harness § 4).
None of the four had it. `scripts/rules_audit/top30_rereads.py` adds it on the saved Top 30 trades
(`knowledge/entries_exits/top30_trades.csv.gz`: 32,740 trades, 2018-02 to 2026-12, prior-day-high breaks, U&Rs of the prior low and
21EMA U&Rs, app exits `r_eng_no2c`; every input read at the prior close). Output `knowledge/rules_audit/top30_rereads.json`.

| Study | Before (channel read) | On his Top 30 trades, app exits | What it means |
|---|---|---|---|
| EARN | 5.37% vs 0.96% of breakouts lose 1.5R+ on a gap through the stop (broad panel, loss side only) | Report due within 15 days (filed after the entry day): **+0.11R vs +0.23R** a trade (4,211 vs 21,980); 1.5R+ losses **5.9% vs 3.2%**; win rate 13.5% vs 14.0%, average win +7.42R vs +7.51R | The report costs through the gap, not through fewer or smaller winners. 2018–21 −0.14R vs +0.21R; **2022–26 +0.27R vs +0.25R**. Report-due trades did worse in 6 of 9 years |
| SAME-BET | Same-group names lose together 75–79% vs 53–57% (lift 1.38–1.41 older Picks, 1.19 current) on a 1-ATR close loss, entry at the close | Same-group trades **stop out together 80% vs 73%** (lift 1.09, range 1.05–1.13, above 1 in 9 of 9 years). They also **win together: 2R+ 24% vs 17%** (lift 1.45, 1.60 / 1.40 by half, above 1 in 7 of 9 years) | On his list most trades stop anyway, so shared losses add little. Shared winners are the bigger effect |
| BOTTOM | Bounce off the index low in ATR gives the odds the low holds (33% under 1 ATR, 89% at 4+) | The bounce doesn't lift the list on average: 1–4 ATR **−0.05 to +0.26R vs +0.26R** on other days. 4+ ATR +0.63R but only since 2022 (−0.03 / +0.95). **U&Rs within 1 ATR of a fresh Nasdaq 100 low: −0.43R vs +0.31R** for all Top 30 U&Rs (643 trades, −0.41 / −0.45 by half, 2 of 9 years positive) | The ladder is a fact about the index, not an entry edge on his list. Its bad end holds: right after a fresh low, U&Rs lose |
| VOL | 60-day ATR% is the best next-month vol forecast (IC 0.720, 2024–26); our model 0.705–0.714; TimesFM band 0.629 (0.641 in 2024–26, 147 stocks) | Fifths of 60-day ATR% (cut on the prior year's trades): the highest fifth **+0.76R** vs −0.16 to +0.20R for the other four, ahead in both halves (+0.92 / +0.59R), positive 6 of 9 years; but the lowest fifth was almost level with it in 2022–26 (+0.56R), so the shape is a U, not a climb. TimesFM's band beat 20-day vol every year 2018–26 (rank IC 0.56–0.71 vs 0.47–0.66) | Vol forecasts rank future vol well every year. As a feature on his list, the most volatile fifth paid most, but not in steps, and survivorship flatters exactly those names (next section): Lab only until the dated panel |

**The 0.2-ATR stop floor in EARN** (rule 7 says never floor): it dropped 9 of 397,957 triggered setups, because the stop already sits
0.1 ATR under the setup day's low. No result moves; the floor is noted, not rerun.

## The audit

"Met", "Partly" or "No", then what is fixed now. "Now" means fixed in this PR; "Sprint" names the task that will.

| Rule | VOL | SAME-BET | EARN | BOTTOM |
|---|---|---|---|---|
| 1 Don't wait for more data | Met | **No**: parked the badge with "recheck once v10 has 40+ dates". Now: reread on 2018–26 Top 30 trades (2,124 days) | Met | Met |
| 4 No publication vocabulary as a headline or veto | Partly: Newey–West t in the headline. Now: footnote | **No**: a 95% range's lower bound was the pass bar. Now: footnote | Partly: "pass bars". Now: results first | **No**: false-discovery cut and lift ranges decided which signs passed. Now: results first, the cut a footnote |
| 6 Every trigger is its own trade | Met | Met (the question is shared risk, not dedupe) | Met | Met |
| 7 No caps or stop floors; tight stops are real; tail wording | Met | Met | **Partly**: 0.2-ATR floor (9 trades, no effect). Now: stop-width table on his trades | **No**: review wrote "top 5% of trades make 85% of R" as a caution and called early-entry R "a stop-width effect". Now: reworded; the stop-width shape is kept as data |
| 8 Entries measured as managed trades in R, more than one market | n/a (forecast) | **No**: close-to-close loss event. Now: Top 30 managed R | **No**: loss side only. Now: full trade on Top 30 | Partly: index trades in R, not his list. Now: Top 30 |
| 9 Tune openly; halves are checks | Met | Met | Met | Partly: the locked years read as a veto on combined scores. Now: one line |
| 10 Lists through entries | n/a | **No**: "buy every name at the close". Now: through his entries | Met (mechanical break) | n/a |
| 11 Full shape (win %, avg win and loss, 10R+, holds, exit mix) | n/a | No. Now: on Top 30 | **No**. Now: EV notes by kind, days to the report, stop width, tape, years | Partly: win / avg win / loss for index trades. Now: Top 30 EV notes. Exit mix and hold not in the saved trades (gap) |
| 13 Rerunnable from the repo (code, Rerun block + check figure, definitions, variants, who ran what, gaps) | **No**: code only in the channel folder. Now: `scripts/vol_forecast/`, doc with Rerun block | Partly: no "who ran what". Now | Partly: no "who ran what". Now | Partly: no "who ran what"; Rerun block lacked a check figure per round. Now |
| 14 Harness metrics by study type (§ 4) | **No**: no by-year IC, no bucket read on managed R. Now: IC by year and halves, ATR% quintiles on Top 30 | No. Now: EV notes | No. Now: pillar 1 by bucket | **No**: main read is trades in vs out of the gate on his list. Now. MAE and summed-R drawdown under the gate: not run (Sprint BOTTOM-ODDS) |
| 15 "Where each finding goes" table; baseline beside every rate; by stretch for a market sign | **No** (no repo doc). Now | Met. Now: new rows | Met. Now: new rows | Partly: no by-stretch read. Now |
| 16 / 24 No "no edge" unless every family is flat | **No**: "TimesFM has no direction edge" from IC alone. Now: reworded; the dated TimesFM study (`timesfm-dated-2026-12.md`) is the fuller read | Met | Met | **No**: "214 signs add nothing" judged on held-20 odds only. Now: reworded to "add nothing to the odds the low holds"; signs on his trades not run (Sprint BOTTOM-ODDS) |
| 17 Judge by R size, steps, eras, trader sense; surface in the same PR; register row | No register row. Now: findings-index only (no edge to register) | Register: none needed before. Now: winners-together goes to the findings index, not yet actionable | Register row, sprint EARN-LANDMINE; **not in the app**. Now: register row updated with the Top 30 result | Register row, sprint BOTTOM-ODDS; **not in the app**. Now: fresh-low U&R row added |
| 18 Nothing only in a chat folder; inputs fetchable or hashed | **No**. Now: scripts and results in the repo; frozen inputs hashed in `vol-forecast-2027-01.md` | Met (PR 796) | Met (PR 796) | Met (PR 797) |
| 19 Pitch every finding: concept, why it should pay, evals | Partly. Now: case for each finding | Partly. Now | Partly. Now | Partly. Now |
| 20 Dated history at $1B / $5B / $10B floors | **No** | **No** | **No** | **No** (breadth panel too) | 
| 21 Inputs known before the fill | Met | Met (close entry) | Met (setup-day inputs, next-day fill) | Met; the Top 30 gate reads the prior close |
| 22 Surface check table; dossier for a run of rounds | **No**. Now: table | Met | Met | Table met; **no dossier** for two rounds and a review. Now: `dossiers/market-bottoms.md` |
| 23 SIGNALS row | n/a (nothing live) | n/a | n/a until EARN-LANDMINE ships | n/a until BOTTOM-ODDS ships |
| Setup ledger row for every tested entry × exit × market | n/a | n/a (a shared-risk read, not a setup; results in the study) | No. Now (rows 319–322) | **No** (round 2 tested exits A, B, B2). Now (rows 323–326) |
| Feature library: run all features, add three (pattern 17) | No | No | **No** | No |
| Patterns 5 (by year, tape), 6 (dose), 8 (siblings), 17 (winners vs losers), 18 (EV notes) | 5 now; 6 n/a; 8 no | 5 now; 6 cuts 0.4–0.6; 17 now (winners together) | 5 now (years, QQQ tape); 6 met (days to report); 18 now | 5 partly (eras; tape not run); 6 met; 8 met (sectors, world) |
| PR template + reviewer runs the question patterns | — | PR 796: Met | PR 796: Met | PR 797: reviewer ran, patterns list not recorded. Now |

**Still short after this PR:**
- **Rule 20, dated history.** All four ran on today's listed companies. Survivorship most flatters the high-vol end of VOL's quintiles and the
  Top 30 trades themselves (`timesfm-dated-2026-12.md`: names on today's lists +0.59R vs +0.32R on the same dated trades). Added to sprint
  DATED-PANEL-ALL. **Run 2027-01-02 for the three Top 30 reads** (`dated-rereads-2027-01.md`). The fresh-low U&R cut is partial at $1B+, where
  the plan judges it (a 0.297R gap against a 0.3R bar), and holds at $5B+ and $10B+ on the app's list rule. Same-bet winners hold
  (1.68×; 1.77× at $5B+). The report-week loss rate holds (2.2×), and so does the one-third size. Still to run: VOL's quintiles and the bottom study's breadth panel.
- **Feature library.** The report-due flag, days to the report, a stock's trailing gap share and the index bounce are not yet library
  features (sprint FEATURE-LIB-2027-01).
- **Nothing is in the app yet** (rule 17). EARN-LANDMINE and BOTTOM-ODDS stay the tasks; both are owner-tier app work.
- **Lost own-model predictions (VOL).** The trained model's forecasts lived on the Colab VM and were lost; its 0.705–0.714 can be rebuilt
  only by retraining (about 7 minutes on a T4, a GPU run that waits for the owner's read of a plan, per the channel's rule).

## The replication test (2027-01-02)

A fresh Claude reviewer rebuilt one number per study from the write-ups alone, writing its own code before opening ours.

| Study | Number | From the doc alone | What was missing (now written) |
|---|---|---|---|
| VOL | TimesFM band IC 0.6288 | Matched exactly | The ETF list (15, not 14: 147 stocks, not 148); the target's ddof. The by-year figures had scored XLRE as a stock (regex fixed; years 0.56–0.71, was 0.57–0.71) |
| EARN | 53,253 entries at 5.37% | 52,601 at 5.49% | The setup grid (every 5th bar per ticker from bar 260 to n − 12, tickers under 400 bars skipped), Wilder ATR, the 0.2-ATR floor, and that the pooled table starts 2009-01-13, not 2010. With them: exact |
| SAME-BET | won-2R+ lift 1.47 | 1.39 | Log returns, beta with missing days as 0 and no intercept, 55 of 60 returns, missing correlation as 0, pooling over pairs, and which trade a stock keeps when it has two that day (the script's choice was unstable: 1.44–1.49). Rule now fixed (pdh, then uar, then u21): **1.45** |
| BOTTOM | ladder 2–3 ATR 70% on 411 lows; Top 30 fresh-low U&R −0.43R on 643 | 410 lows at 70.2% until the period went by the low's date, then exact; the U&R result exact | That the period goes by the low's date, the bucket edges, one row per low per bucket, and that the rows start 1986–92 |

It also caught the audit table's "TimesFM band 0.686" (that was TimesFM on absolute returns, 2024+; the band is 0.629, 0.641 in 2024+).

## The second review (PR 797, 2027-01-02) and what it changed

A fresh-context reviewer of this round reran the script (byte-identical JSON) and found three real issues, all fixed and rerun:
1. **Reports filed on the entry day were counted as "due".** 452 of them; the report was out at the fill, so its gap was behind the
   trade (those trades made +0.40R). Now kept apart; the report-due cost is 0.12R a trade (+0.11R vs +0.23R), not 0.09R.
2. **The by-stretch count for the fresh-low U&R came from all entries.** For U&Rs alone: 13 of 71 stretches beat the U&R list's
   +0.31R, the mean of stretch means −0.29R (stronger than the figure first quoted).
3. **The ATR% fifths were cut with the same year's trades** (mild look-ahead). Now cut on the prior year's; the result changed
   (above, VOL row).
Also fixed: stop-width wording (these are averages a trade, not losses), the ledger's same-bet line, row 326's halves, the rank-IC
minimum (30 stocks) and Newey–West lag (6) to match the doc, the beta's ddof.

**Question patterns it found unanswered** (one line each, ours; these go with the studies' sprint tasks): 1, why the report-week cost
vanished after 2022 (a guess is in the study, not tested); 5, best-5-months share and a tape split for the bottoms gate; 7 and 8, the
fresh-low U&R on other entries and on the S&P 500 and Russell 2000 gates; 12, stop size and hold of the fresh-low U&Rs (the saved
trades have no hold or exit reason); 16, 2020 and 2026 not explained; 17, no winners-vs-losers or feature-library run; 19, no Lab
(`lab.json`) entries; 20, the fresh-low rule's thresholds a notch either side (only the 1–2 ATR bucket, −0.02R, is shown); 26, no
tonight's names; 27, the surface check answered from the docs, not the live screens.

## Who ran what

- Studies and this audit: Claude (Opus 5.5), one thread session in the Google AI Pro channel, 2027-01-01 to 02.
- Plan reviews: Antigravity CLI on the owner's AI Pro plan (the model calls itself Gemini Neon), three rounds on plan v2; transcripts in
  the channel folder `studies/plan_review/`.
- Reviewers: fresh-context Claude subagents on PR 796, PR 797 round 1 and round 2 (comments on the PRs), and a replication reviewer on the
  four study docs (2027-01-02, this PR; table above). The main loop reran each number they questioned.

## Rerun

```bash
PYTHONPATH=scripts python3 scripts/rules_audit/top30_rereads.py   # ~30 s; inputs in its docstring
```
Check: `knowledge/rules_audit/top30_rereads.json` → `A_earnings_top30.all.due.mean` 0.1096, `C_same_bet_top30["won|0.5"].lift` 1.449.
