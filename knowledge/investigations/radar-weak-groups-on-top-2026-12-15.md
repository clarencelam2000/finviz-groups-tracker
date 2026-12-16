# Why weak Semis / Life Insurance sat at the top of Themes → Radar (RADAR-ORDER, 2026-12-15)

Owner report: "semiconductors are shown so high at the top when they've been v weak; same with
insurance life in the other tab." Checked on the live app and `radar_recent.json` (12/14 close).

## Cause

The Radar list sorted by **today's raw count** of names for the chosen read (⚡ burst, ◆ volume
surge, ★ 15%), ties broken by ◆ then A–Z. On 12/14 no industry had a burst day (3+ names); the
top of every count sort was 1–2 names, so the order was mostly noise, and big 40-stock baskets
win noise.

| Group | Where it sat | Count that put it there | 1W / 1M / 3M (mean idx, schema 2) | Lagging |
|---|---|---|---|---|
| Semiconductors | ⚡ #2 (default view) | 2 bursting (AVGO, LSCC) | −0.8 / −12.6 / −16.6% | 32 of 38 |
| Insurance - Life | ◆ #2 (Oliver Kell pick) | 2 "volume on an up day" (LNC, BHF) | −9.2 / −14.5 / −16.8% | 14 of 14 |

"The other tab" is read as the Oliver Kell trader pill (◆ sort): Insurance - Life is #2 there and
#14 in All. Not confirmed with the owner.

## Change (display only, no pipeline or CSV change)

`radarOrder()` in `docs/index.html`:
- Each row shows its basket's 1M return (`basketReturn(b, RADAR_RET_SESSIONS=21)`).
- On ⚡ ◆ ★ Leading %, a group that **fails both** relative strength (1M under the median group's)
  **and** absolute trend (more than `RADAR_WEAK_LAG_SHARE` 50% of stocks Lagging) sorts after every
  other group, under a divider line. This is the owner's own rule in
  `knowledge/swing-style-rulings.md` ("prune a name/group only if it fails both relative RS and
  absolute trend"; "demote, don't veto"). Failing one alone does not demote.
- Ties: groups with `RADAR_SORT_MIN_NAMES` (8)+ stocks first, then the better 1M. Leading % and
  the new 1M sort also put groups under 8 stocks last (Medical Distribution 4 of 4 = 100% was near
  the top).
- New "1M" sort (pure 1M order, no demotion).

On the schema-4 file built locally the same evening (median idx), 57 of 136 industries are "weak";
Semis (1M −14.4%) and Life Insurance (−13.7%) land below the line on both sorts. 1M values differ
from the table above because schema 3+ compounds the median member's move, not the mean.

## Open: ◆ volume surge counts stocks in downtrends

`theme_radar.name_flags` `surge` = volume ≥ 2× the 50-day average **and** close above the prior
close. On 12/14, 11 of the 29 ◆ stocks were below their 21 EMA and on the Lagging list, 9 were
down over 3 sessions: BHF was −18.5% in 3 days and 23% below its 21 EMA, counted on a small tick up.
That is a heavy-volume bounce, not Kell's "heavy volume across stocks moving up". Not changed:
`surge5` is the one radar read the study found worked (`knowledge/theme-radar-study-2026-12.md`),
so changing its definition needs a rerun of `scripts/analyze_theme_radar.py` and the owner's yes.
Tracked as RADAR-SURGE-TREND in `.session/SPRINT.md`.

## Checked, no change needed

- **Ranks** (schema-4 file): Semiconductors theme #35 of 40 on 1M (▼30 in 5 sessions). Correct.
  Cybersecurity #1 at +27% 1M on 6 stocks is real: all six (CHKP, FFIV, QLYS, RPD, SAIL, TENB) rose
  3–18% on 12/03.
- **Leaders** (template 8/8, Most): Biotech 19/39, Entertainment 17/25 lead; no Semis near the top.
