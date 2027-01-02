# Where every nightly read can be seen (SURFACE-AUDIT, 2026-12-28)

Owner: *"add tracking to audit and see if we are missing other stuff like VARS was missed here from screener, not championed elsewhere, etc"*. Built by reading which screens call each read's code in
`docs/index.html`. `tests/test_surface_map.py` fails when the radar's code gains a field or list with no row here. Results behind the lists: `alpha-register.md`.

**What it found:** the Leaders screener read only each stock's own facts: none of the eight nightly lists could be filtered, saved as a scan or alerted on (fixed the same day, SCREEN-TESTED-LISTS). Only the rested leg
was marked on every screen with the stocks you hold, watch or check in the morning (fixed the same day too, LIST-MARKS).

**Since 2026-12-31 every row also has one place by stock and one by name:** ◎ Everything (Lookup, and on every chart) and the edge's own page (search), both from `SIGNALS`; `tests/test_signals.py` fails when a list, edge or switch isn't in it.

## Nightly lists (blocks of `data/themes/radar_recent.json`)

"Screen" = filter in Themes → Leaders, which also means saved scans and their evening alerts. ✅ there, ➖ not needed, ⬜ gap.

| List | Screen | Today | Lookup | Picks row | Morning | Watchlist | Positions | Task |
|---|---|---|---|---|---|---|---|---|
| `character` broke a resisting 50-day | ✅ | ✅ Live edges | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `character` `w30`: back over the 30-week | ✅ | ✅ Live edges | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `character` now support / now resistance | ✅ (50-day: step 2 of the two-step row, with its result) | ➖ no result at RS 60+ | ✅ chart | ✅ | ✅ | ✅ | ✅ | CC-VIEWS |
| `vars` steady or a few big days | ✅ | ➖ not an entry | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `ndx_low` Nasdaq 100 within 1 ATR of a fresh pullback low (draft, U&R-FRESH-LOW) | ➖ a market state, not a list | ✅ line under the Billboard | ✅ sheet (SIGNALS `freshlow`) | ✅ chip on Top RS U&R rows | ✅ chip on U&R reclaims | ➖ | ➖ | |
| `vars_switch` big-company edge on / fading / off, $5B+ top third (VARS-SWITCH) | ✅ ($5B+ top third list; Leaders sort, ▲ mark, switch line) | ✅ switch line under the Billboard | ✅ VARS days card | ✅ | ✅ | ✅ | ✅ | |
| `leader_health` leader in a 15% pullback | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ own card | |
| `emergence` early leaders | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `fallen` ex-leader comebacks | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `rested` rested leg | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `reclaims` off-list reclaims (its #1 and on-its-own marks come from `stack`) | ✅ | ✅ | ✅ a line on the chart | ✅ its own section | ✅ | ✅ | ✅ | |
| `stack` #1 in industry × RS top 10 × moves with SPY | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | |
| `group_slope` industry 200-day trend rank | ⬜ (industries aren't a stock filter yet) | ➖ a group read | ✅ in Everything, with its take-off | ⬜ | ➖ | ➖ | ➖ | EARLY-GROUP-SORT |

Picks is built from these lists since 2026-12-29 (one section each; Nearest under 200-day and the Top 30 marks stay filters). Picks and Morning filter by the same tested lists as the Leaders screen, plus market cap and VARS days (2026-12-29); Morning → Tested entries shows every Live edges stock against the 10:05 and 3:30 prices.

Not in the radar file: sales growers and the new-shares flag (`growth_list.json`, `growth_facts.json`) are on Today, Lookup, Picks and, since 2026-12-31, in the screen and its alerts (SCREEN-GROWTH). The new-shares flag is also
on Morning, Watchlist and Positions.

## Each stock's own facts (`name_fields`)

| Field | Screen | Elsewhere | Task |
|---|---|---|---|
| `rs` `tt` `tts` `h52` `nh` `dv` | ✅ | Leaders columns, Picks, Lookup, Positions, Today counts | |
| `ttm` which template checks pass | ➖ the score filter covers it | Lookup and Leaders say which checks are missed | |
| `rsl` RS line off its high | ✅ | Picks, Morning, Watchlist, Positions, Lookup | |
| `r3` `r10` `vr` `burst` `bonde` `surge` `list` | ✅ | Themes → Radar | |
| `c` `atr` `e9` `e21` `s10` `s50` `s200` | ✅ as distance from each average | charts, Positions | |
| `adr` | ✅ | nowhere | |
| `dh` `ins` `nr7` `stk` | ✅ | Picks filters | |
| `m40r` rank by close ÷ 40-day average | ✅ | Picks chip, no result shown | M40-RESULT |
| `m40` the ratio itself | ➖ its rank is used | nowhere | |
| `mc` market cap ($M) | ✅ filter and sort | Lookup shows its own | |
| `vd` VARS days, every stock | ✅ filter and sort | Lookup | VARS-DAYS-BANDS |
| `x21` above the 21EMA | ➖ the 21EMA distance filter covers it | Themes counts | |

## Reads only the chart makes

| Read | Beyond the chart | Task |
|---|---|---|
| Character change | screen (Leaders, Picks, Morning), Lookup card, list line; the 50-day break is a Live edge | CC-VIEWS (Positions alert, counts per industry) |
| Found and kept VWAPs | nowhere yet | AVWAP-FINDER-MORE |
| MA tag / undercut, gap zones, RMVP | Picks chips from the evening run; RMVP also on Morning rows and open Picks | |
| RS line crossing its own 21EMA | nowhere yet | CC-RS |
| Quick tests (ten triggers, 1 or 5 years) | nowhere yet | QUICK-TESTS-MORE |
| RSI divergence, most-volume days, Fibonacci | ➖ read on the chart | |
