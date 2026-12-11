# Theme / industry breadth in the app: build proposal (THEME-BREADTH)

Status: proposal, waiting on owner decisions (2026-12-10). Research:
`knowledge/theme-breadth-overheat-2026-12.md`, code + snapshots in `knowledge/theme-breadth/`.

## What the research supports showing

| Fact | Evidence | Show? |
|---|---|---|
| % of a basket above 10 SMA / 21 EMA, with history | Plain measurement | Yes, as a fact |
| "Overheated" (both ≥ 85%) | Didn't mark tops outside cyber 2026 | No label |
| Basket thrust (≤30% → ≥70% above 21 EMA in 10 sessions) | Coin flip vs the basket's own average day | Not on its own |
| Broad thrust episode (≥25% of industries thrusting in 5 sessions) | 10 since 2025-01; the two post-crash Aprils were big | As a dated event (fact) |
| Which baskets thrust early in an episode | Beat the rest in 6–9 of 9 episodes on every distinct basket set | As a list (fact) |
| Early thrusters still ≥60% a week later | Positive in all 36 setting combinations | As each basket's current breadth (fact) |

## Basket sources

| Source | Names | Distinct? | Refresh |
|---|---|---|---|
| Finviz industries (members via screener `f=ind_<x>`, ≥ $1B, top 40) | 15–40 | Yes, by construction | Weekly screener pull |
| Finviz themes (41) | 20–88 | No: mega-caps in up to 21 themes. Must drop names in ≥4 themes | Weekly |
| Finviz sub-themes (268) | mostly 5–14 | Mostly; small baskets are noisy | Weekly |
| Owner's own ticker lists | any | Owner's call | Manual |

Verified 2026-12-10: the screener's industry filter works and combines with cap filters, e.g.
`f=ind_semiconductors` = 67 names, `f=ind_semiconductors,cap_midover` ($2B+) = 40. 148 industry
values are embedded in the page's filter JSON. This replaces the stale fasiha map as a member source.

## Pipeline sketch

- `scripts/theme_breadth.py`, run in `collect.yml` after `compute_deltas.py` (EOD only, completed
  bars; drop Yahoo's partial same-day bar).
- Weekly membership refresh (Finviz screener, plain HTTP) to `data/themes/members.json`.
- Daily: Yahoo daily bars for the union of members (~1,500 tickers; batch with pauses) →
  `data/themes/breadth.csv` (`date, basket_type, basket, pct_above_10sma, pct_above_21ema, n`).
  New ground-truth CSV: needs owner approval per `.claude/rules/data-pipeline.md` (multi-name,
  trailing computation, so it can't be client-side).
- Thrust / episode / early flags computed client-side from breadth.csv + constants (config-dependent,
  so never persisted).
- One-time backfill of 2 years.

## PWA sketch

- Breadth card: baskets sorted by % above 21 EMA, two numbers + 3-month sparkline, tap for the
  TSF-style two-line chart.
- When an episode is active: "Broad thrust confirmed Dec 1 (18 of 55 industries). Thrust first:
  …" with each one's breadth now. Facts only, no buy/sell words.

## Decisions for the owner

1. Which baskets first: industries, Finviz themes (de-duplicated), sub-themes, own lists.
2. Whether the episode line and the early-thrusters list count as facts the app may show
   (they are rule-based events, not advice, but they are new flags).
3. Approval of the new `data/themes/breadth.csv`.
