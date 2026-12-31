# Product Intro Copy

> Canonical source for the onboarding intro content shown in the **"Start Here"** section
> of the hub and in the first-run carousel. The `WELCOME` constant in `docs/index.html`
> is kept **verbatim-synced** with this file — edit body/desc strings here, then update
> `WELCOME` to match exactly. See `CLAUDE.md` § Code quality for the sync rule.
>
> `tests/test_pwa_intro.py::test_welcome_body_strings_in_product_intro_copy` enforces
> the sync automatically: every `body` and `desc` string in `WELCOME` must appear
> verbatim in this file (same mechanism as `moaty-metrics.md` ↔ `GUIDE`).

---

## O'Neil / IBD citation (Slide 2 source)

> "37% of a stock's price movement is directly tied to the performance of the industry
> group the stock is in. Another 12% is due to strength in its overall sector. Therefore,
> about half of a stock's move is due to the strength of its respective group."

Source: William O'Neil, *How to Make Money in Stocks* / Investor's Business Daily (IBD).
Chosen because it is swing-trading-relevant by origin (O'Neil's CANSLIM methodology),
which matches the user's framing. Referenced in Slide 2 as: *"37% from the group, 12%
from the sector (William O'Neil / IBD)".*

---

## Slide 1 — Welcome

See where the market's money is actually moving — every sector and industry group, ranked daily, with history to show what's rising before it's obvious.

---

## Slide 2 — Why groups matter

About half of any stock's price move comes from its industry group and sector — 37% from the group, 12% from the sector (William O'Neil / IBD). The highest-leverage question isn't whether the company is good — it's whether its group is strong.

---

## Slide 3 — What's different from Finviz

Finviz shows today's snapshot — who's winning right now. We keep the history and track how the rankings change over time, so you can spot capital rotating into a group before the headline numbers move. That derived layer — momentum, rotation, and relative strength vs the S&P 500 — is what you won't find on Finviz.

---

## Slide 4 — Your shortlist: Focus picks

Every screener hands you a wall of tickers. Focus takes the strongest names inside the strongest groups and scores them on group strength, stop tightness, and setup quality — so you open the app to a short, ranked list, not a research project. High signal, low noise, ready to act on.

Added 2026-07-03: Picks/Focus has become the product's flagship surface (group selection → screener scrape → ATR/risk metrics → Focus scoring → Ariel-match badges), and deserves its own beat in the tour rather than one bullet buried in the tabs list below. Placed right before the tabs tour so the "why this matters" narrative (Slides 1–3) lands on a concrete payoff before the reference list.

---

## Slide 5 — One stock, everything we know

Type a ticker in Lookup, or tap ◎ on any chart. One card shows every tested edge the stock is on, with its price and stop, the ones it's close to and what's missing, and why the rest don't fit. It works the other way too: search an edge by name and get tonight's stocks. It covers the 2,300 or so stocks on the nightly lists, not ETFs.

Added 2026-12-31 (EVERY-SIGNAL) with the live card to try (`demo: 'everything'`). `INTRO_KEY` was not bumped: people who know the app get the pitch from the update banner and Catch me up.

---

## Slide 6 — Your tabs

Movers, Momentum, Strength and vs Mkt share the Legacy tab, last in the row.

| Tab | Description |
|-----|-------------|
| Today | Every group ranked by current strength. |
| Themes | Inside each group: how many of its stocks are bursting, surging on volume or trending, and what share is above its averages. |
| AI | A plain-English daily rotation briefing. |
| Lookup | Type any ticker for everything on it: tested edges, prices, ranks, industry and themes. |
| Picks | The Top 30 by RS plus the night's tested lists, with a Focus ranking. |
| Morning | How the open treated yesterday's picks and your watchlist, read at 10:05 and 3:30 ET. |
| Positions | Your logged trades: stop, risk and P&L, updated each evening. Sign-in required. |
| Lab | Backtest findings on 10 years of daily bars. Research only: past results, not advice. |
| Movers | Biggest rank climbers and fallers. |
| Momentum | Broad strength scores and the Rotation view. |
| Strength | Proven, sustained leaders. |
| vs Mkt | Which groups are actually beating the S&P 500 — not just their peers. |

Themes added 2026-12-14 (THEME-RADAR-TAB): Radar and Participation moved off Strength into their own tab.

Morning and Positions added 2026-12-14 (HUB-READ): both tabs shipped in Aug 2026 but the tour still said 8 tabs.

vs Mkt added 2026-07-03: the tab shipped 2026-06-21 but was never added to the tour, so new users had no way to discover RS scoring, NH badges, or the ↑ cross rotation trigger short of stumbling onto the tab themselves.

---

## Slide 7 — You're set

Tap the ⓘ icon anytime to open the Guide (what every number means) or replay this intro.
