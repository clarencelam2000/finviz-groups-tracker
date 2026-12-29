# Where every nightly read can be seen (SURFACE-AUDIT, 2026-12-28)

Owner: *"add tracking to audit and see if we are missing other stuff like VARS was missed here from screener, not championed elsewhere, etc"*. Built by reading which screens call each read's code in
`docs/index.html`. `tests/test_surface_map.py` fails when the radar file gains a field or list with no row here. Results behind the lists: `alpha-register.md`.

**What it found:** the Leaders screener reads only each stock's own facts. None of the eight nightly lists below could be filtered, saved as a scan or alerted on (SCREEN-TESTED-LISTS), and only the rested leg
is marked on every screen with the stocks you hold, watch or check in the morning (LIST-MARKS).

## Nightly lists (blocks of `data/themes/radar_recent.json`)

"Screen" = filter in Themes → Leaders, which also means saved scans and their evening alerts. ✅ there, ➖ not needed, ⬜ gap.

| List | Screen | Today | Lookup | Picks row | Morning | Watchlist | Positions | Task |
|---|---|---|---|---|---|---|---|---|
| `vars` steady or a few big days | ⬜ (sort only) | ➖ not an entry | ✅ | ⬜ | ⬜ | ⬜ | ⬜ | SCREEN-TESTED-LISTS, LIST-MARKS |
| `leader_health` leader in a 15% pullback | ⬜ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ✅ own card | SCREEN-TESTED-LISTS, LIST-MARKS |
| `emergence` early leaders | ⬜ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ | SCREEN-TESTED-LISTS, LIST-MARKS |
| `fallen` ex-leader comebacks | ⬜ | ✅ | ✅ | ✅ | ⬜ | ⬜ | ⬜ | SCREEN-TESTED-LISTS, LIST-MARKS |
| `rested` rested leg | ⬜ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | SCREEN-TESTED-LISTS |
| `reclaims` off-list reclaims, #1 in industry, moves on its own | ⬜ | ✅ | ✅ #1 only | ✅ | ✅ #1 and own | ✅ #1 and own | ⬜ | SCREEN-TESTED-LISTS, LIST-MARKS |
| `stack` #1 in industry × RS top 10 × moves with SPY | ⬜ | ✅ | ✅ | ✅ | ✅ | ✅ | ⬜ | SCREEN-TESTED-LISTS, LIST-MARKS |
| `group_slope` industry 200-day trend rank | ⬜ (industries aren't a stock filter yet) | ➖ a group read | ⬜ | ⬜ | ➖ | ➖ | ➖ | EARLY-GROUP-SORT |

Not in the radar file: sales growers and the new-shares flag (`growth_list.json`, `growth_facts.json`) are on Today, Lookup and Picks but not in the screen (SCREEN-TESTED-LISTS), nor on Morning, Watchlist or
Positions for the new-shares flag (LIST-MARKS).

## Each stock's own facts (`name_fields`)

| Field | Screen | Elsewhere | Task |
|---|---|---|---|
| `rs` `tt` `tts` `ttm` `h52` `nh` `dv` | ✅ | Picks, Lookup, Today counts | |
| `rsl` RS line off its high | ✅ | Picks, Morning, Watchlist, Positions, Lookup | |
| `r3` `r10` `vr` `burst` `bonde` `surge` `list` | ✅ | Themes → Radar | |
| `c` `atr` `e9` `e21` `s10` `s50` `s200` | ✅ as distance from each average | charts | |
| `adr` `dh` `ins` `nr7` `stk` | ✅ | Leaders columns | |
| `m40` `m40r` | ✅ | Picks chip, no result shown | M40-RESULT |
| `x21` above the 21EMA | ➖ the 21EMA distance filter covers it | Themes counts | |

## Reads only the chart makes

| Read | Beyond the chart | Task |
|---|---|---|
| Character change | nowhere yet | CC-SCREEN, CC-VIEWS |
| Found and kept VWAPs | nowhere yet | AVWAP-FINDER-MORE |
| MA tag / undercut, gap zones, RMVP | Picks chips from the evening run | |
| RS line crossing its own 21EMA | nowhere yet | CC-RS |
| RSI divergence, most-volume days, Fibonacci | ➖ read on the chart | |
