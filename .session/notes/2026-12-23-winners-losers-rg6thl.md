## 2026-12-23 — Winners vs losers, shared feature list, reclaim card

Status: study merged (#699); card PR open.

- Owner: yes to the off-list reclaim card; asked for winners vs losers and a long-running feature list; then back to charts.
- `scripts/feature_library.py` (165 features) + `analyze_feature_split.py` (fifths, luck over all features, blind test, `--log`) + `analyze_market_link.py` (fresh-trade checks). Page: `knowledge/feature-library.md`.
- Found: #1 RS stock of its industry beats the rest on the Top 30 (+0.91 vs −0.17R on 21EMA U&Rs), also against the same day's others; not among a day's off-list reclaims. SPY correlation works on the Top 30 only.
- Traps: Yahoo's split-adjusted price is hindsight (older docs noted); too few shuffles can't pass anything.
- RECLAIM-CARD: `theme_radar.reclaims` → Today card + Picks chip. The study's list differed from the app's (alphabetical ties, a session late), so it was rebuilt with `--app-list` before quoting numbers.
- Next: NOISE-LINE-FAIR, then charts.

- RECLAIM-CARD merged (#701). NOISE-LINE-FAIR done: `recheck_rule_search.py`. First version slid results along the calendar and passed far too many rules; stocks repeat day after day, so flip whole stocks instead. Next: WIDE-MOVER-CHECK, then charts.
