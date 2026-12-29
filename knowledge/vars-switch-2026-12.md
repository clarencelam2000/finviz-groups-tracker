# The big-company VARS switch: on, fading, off (VARS-SWITCH, 2026-12-29)

Owner, 2026-12-29: *"Build it and also champion it and pitch me and historical alpha and how to capture and ensure the app has all of it"*, and of
the edge fading since mid-2026: *"that stuff deserves more attention and deep dive? Discuss? Track it? And can it be a top finder or market condition
datapoint?"*. Every rule, line and cut below is **ours**. Builds on `knowledge/vars-bigcap-account-2026-12.md` (the sleeve) and
`knowledge/vars-regime-2026-12.md` (what switches it on). Script `scripts/vars_rs/switch_state.py` (after `regime.py`); tables
`knowledge/vars_rs/switch_*.csv`. Nightly app read: `scripts/vars_switch.py`.

## The read

- **Universe:** $5B+ RS 90+ names that pass VARS days' gates ($5+, $20M+ a day), split each night into thirds by VARS days (top third = the mark).
- **Mega-cap lead (`mega`):** cap-weighted minus equal-weighted 126-session return of liquid $1B+ names, weights = caps when the window began, placed
  against its own weekly history (percentile of earlier values; the app uses the 2003–26 weekly rows, `data/themes/vars_switch_history.csv`).
- **Fast record (`fast`, the study's `trail63`):** the 13 lists formed 66 to 126 sessions ago (one every 5 sessions), top third minus bottom third on
  their next 63 sessions, averaged, in points. Every one of those 63-session results is over by tonight, so nothing looks ahead.
- **State:** on = mega not in its low third **and** fast above 0; fading = one of them; off = neither. Read at a close, used from the next session.

The nightly code was checked on the study panel at six dates (2020–2026, `switch_parity.csv`, `scripts/vars_rs/switch_checks.py`): mega
within 0.5 points and fast within 2 points of the study's values (the app holds share counts fixed and measures close to close).

## What each state did (2003–26, `switch_entries.csv`, `switch_sleeve.csv`)

| State | Sessions | Top minus bottom third, next 126 sessions | Before 2024 | 2024–26 | Top third's breaks since 2024 (top / bottom) |
|---|---|---|---|---|---|
| On | 48% | **+5.0 pts** | +1.4 | **+19.6** | **+0.71R / −0.48R** |
| Fading | 31% | +2.7 | +2.3 | +12.7 | +0.76R / −0.08R |
| Off | 8% | −1.6 | −1.6 | (none) | before 2024: −0.37R / −0.30R |

(The remaining 13% of sessions are 2003–05, before both reads had three years of history.) Undercuts line up the same way (on, since 2024:
+0.99R top vs −0.51R bottom).

**The sleeve gated by the switch** (12 names × 2.5%, 20% stop, out on RS < 80 or VARS days < 60, idle money in QQQ): always 17.6% a year,
on only 17.7%, on or fading 17.4%, half the names when fading 17.2%; QQQ 15.6%. Drawdowns all about −54% (QQQ −53%). **The switch picks
which leaders, it doesn't time the market:** when off, the top third and the bottom third both did about as badly, so selling the top third
for QQQ changed little.

## How robust: fifths and years (`switch_fifths.csv`, `switch_years.csv`)

Owner, 2026-12-29: *"Can we correlate or monotonical testing or quintile testing ... with how much our switch being on or how strong affect
performance of our found edge?"* and *"I'm not sure that mega caps only outperformed in these three years"*.

- **Mega-cap lead is a floor, not a dial.** Weekly top-minus-bottom gap over 126 sessions by fifth of mega's own-past percentile, 2003–26:
  −2.4, +4.2, +3.5, +4.4, +4.5 points; rank correlation 0.07. Before 2024: −2.4, +3.4, +2.0, +1.1, +1.9 (0.03). 2024–26: +10.6 to +22.7 in
  fifths 2–5, no week in fifth 1. By its raw value the fifths climb (0.1 to 7.4) but that mostly sorts eras (2024–26 sits high); inside
  2003–14 or 2015–23 neither cut climbs. The low third in the state rule is what carries it.
- **Mega caps led in more than 2024–26:** mega's yearly mean was positive in 10 of 24 years (2008, 2015, 2017–20, 2022–25). The gap was
  small or negative in several of them (2019 −1.0, 2020 −3.7, 2016 −1.2 points). Year level, mega vs the gap: 0.29 over 2003–26, −0.01
  before 2024. So mega-cap leadership was necessary in 2024–26 but never enough on its own.
- **The R steps** (`regime_entries.csv`) hold: by mega's third the top-minus-bottom break gap rises in both eras (−0.24 / −0.01 / +0.03R
  before 2024). They are small before 2024.

## Is the fade a market read? (`switch_market.csv`, `switch_dial.csv`, `switch_fade_events.csv`, `switch_tops.csv`)

- **QQQ after each state:** on +6.4% over the next 126 sessions, fading +11.5%, off +8.9%, all weeks +8.4%. Fell 10%+ within 126 sessions:
  30% / 23% / 22% / 26%. **No state forecasts QQQ.**
- **His setups after each state** (every break and undercut of RS 90+ $1B+ names, not just the top third): on −0.08R / −0.01R, fading +0.09R /
  +0.18R, off −0.25R / −0.18R. Off looked bad, but by year it is 2021 (11,528 of 25,193 off-state breaks) and 2009–11; off breaks made money in 5 of the
  13 years with any (`switch_off_years.csv`). **Not a market-condition sign yet.**
- **The fast record as a dial:** in its top two fifths of its past, QQQ fell 10%+ within 126 sessions in 32–34% of weeks against 16–26% in the other
  three, and made 5.9–7.6% against 9.0–11.6%. A hot fast record = narrow, crowded leadership; a little more risk, not a timing line.
- **Fade events** (fast falls to 0 or under after reaching +10 within 26 weeks): 2003-09, 2006-01, 2011-02, 2012-05, 2020-12 and **2026-10-02**.
  After the five with 126 sessions done, QQQ made **−1.0%** on average against +8.4% for all weeks, QQQ was lower 126 sessions later in 3 of 5, and 2 of 5
  fell 10%+ within 126 sessions (40% vs 26% for all weeks). The newest one: the fast record had peaked at +23.7; QQQ topped two sessions later (Oct 6) and fell 19.9% by Nov 20.
- **QQQ falls of 15%+ since 2004 (10):** at the high, the fast record was at 0 or under in 5 (2006, 2011, 2015, 2020, 2026) and positive in 5
  (2004, 2007, 2018, 2021, 2025). The 2008 and 2022 bear markets started with the switch on.

**Verdict (ours):** as a top finder, promising but far too rare to trust: 5 finished events, QQQ lower six months later in 3. It is a **watch line**, tracked as sprint
`VARS-FADE-WATCH`: the nightly log (`data/themes/vars_switch.csv`) records every fade from now on, and the test reruns when there are more events
or on a longer panel. As a market-condition read for his setups it doesn't hold up by year.

## Right now (the panel's last close, 2026-12-24)

**Fading.** Mega-cap lead +3.0 points, 82nd percentile of its past (it turned positive the week of Dec 21; `switch_now.json`); fast record −0.2 points
(the lists of June to September 2026 have not paid). The fast record sits near 0 and the nightly read can be up to 2 points off the study's, so the state can flip on small moves; the app says "near the line" then. The path: fade event Oct 2; off Nov 13–20 (mega in its low third too); since Nov 30 it
flips between on and fading as the fast record sits near 0.

## How to capture it

1. **While on:** hold leaders from the $5B+ top third and let the bottom third go; add 2.5% slices (0.5% risk at a 20% stop), up to 12 names; out
   when RS drops under 80 or VARS days under 60. Idle money stays in QQQ.
2. **While fading:** keep the holds, add fewer. Fading still had a positive gap (+2.7 points, +12.7 since 2024).
3. **While off:** the sort has no edge; fall back to plain RS and QQQ.
4. **Watch the fade:** a fast record that falls from +10 or more to 0 came before a lower QQQ six months later in 3 of 5 cases; treat it as a reason to check stops,
   not a sell signal.

## In the app (radar schema 14)

Themes → Leaders → Stocks: the switch line, the `$5B+ top third` sort (that third only, most VARS days first) and the ▲ mark on every row;
Lookup's VARS days card: the stock's third and the line; Today: the line under the Billboard; Morning, Positions, Watchlist, Picks: the ▲ mark
in the tested-lists line; Leaders' screen: the `$5B+ top third` list (saved scans and evening alerts); Lab: `vars-switch`. Numbers:
`VARS_SWITCH_HISTORY` in `docs/index.html` (checked against these tables by `tests/test_vars_switch.py`).

## Where each finding goes

| Finding (plain words) | Result vs its baseline | Floors and checks: passed / failed / not run | Where it goes | Told the owner |
|---|---|---|---|---|
| On / fading / off sorts the big-company VARS gap | Top minus bottom third over 126 sessions on +5.0 pts (+19.6 since 2024), fading +2.7, off −1.6 | Read with data up to the close ✓; steps the same way before 2024 (+1.4 / +2.3 / −1.6) only weakly ✗; nightly code within 0.5 / 2 pts of the study ✓ | Built: switch line on Leaders, Lookup, Today; Lab `vars-switch` | Report 2026-12-29 |
| $5B+ top third by VARS days | Breaks since 2024 when on +0.71R vs −0.48R bottom third; before 2024 about level | Both entries ✓; 2003–23 ✗ | Built: Leaders sort and ▲ mark, Lookup third, screen list | Report 2026-12-29 |
| The switch as a sleeve gate | 17.7% on only vs 17.6% always (QQQ 15.6%) | Changes little ✗ | Facts in the study | Report 2026-12-29 |
| The fade as a top finder | 5 finished fade events, QQQ −1.0% vs +8.4%, lower in 3 of 5, 2 of 5 fell 10%+ | Too few events ✗ | Sprint VARS-FADE-WATCH | Report 2026-12-29 |
| The off state as a market read for all RS 90+ setups | −0.25R breaks, −0.18R undercuts | Positive in 5 of 13 years ✗ | Sprint VARS-FADE-WATCH | Report 2026-12-29 |
| The fast record's top fifths as a risk read | QQQ fell 10%+ in 32–34% of weeks vs 16–26% | Not monotonic (fifth 4 worst) ✗ | Sprint VARS-FADE-WATCH | Report 2026-12-29 |

## Not yet tested (tracked)

- `VARS-FADE-WATCH`: fade events on more data; the fast record at 21 and 126 sessions; a fade read for the bottom third.
- `VARS-SLEEVE-RULES`: ATR stops, his 0.2–0.5% risk scaled by the state, trimming winners (asked 2026-12-29: "Are these tracked?").
- Data faults carried from the account study: duplicate names (SKYD and PSKY), share-count jumps, share counts back-filled up to 260 sessions.
