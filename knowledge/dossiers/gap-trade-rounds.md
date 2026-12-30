---
title: How the gap trade went from a wrong label to a list with an order
added: 2026-12-30
topic: entries
lab: gap-checks
lead: The app used to say "gapped through, don't chase". Five rounds of testing later we know which evenings and which stocks paid. Here is what each round did, what broke, and what it changed on your screen.
---

## The whole story in one table

| Round | The question | Answer | What it changed |
|---|---|---|---|
| 1 | Is "gapped through, don't chase" true? | **No.** Opens over the prior high made +0.25R | The label went. Picks live shows live prices |
| 2 | Does it hold on companies as they were? | **Half of it.** +0.12R over all opens, +0.22R near the 50-day | Only names near the 50-day led the page |
| 3 | What separates the winners? | **Three checks from the evening before.** +0.67R with all three, −0.16R with none | Names grouped by checks met, and a Billboard sign |
| 5 | Do the same reads sort every other tested entry? | **The zone does.** +0.64R in it, +0.24R out, 26 of 27 | Each list on Live edges shows its result in tonight's market |

The trade never changed. A Top 30 by RS stock opens over yesterday's high. Bought at the open, stop at yesterday's low, out at the first close under the 50-day. What changed is how well we know **which ones** and **when**.

```chart
{"type":"bar","title":"R a trade by checks met, 2018–26","labels":["None","1 of 3","2 of 3","All 3"],"values":[-0.16,-0.12,0.24,0.67],"unit":"R"}
```

## Round 1: the label was wrong

You asked for the old Picks read to be fixed and said "don't chase" was a blanket statement you didn't like. So the first job was to test the sentence itself.

- **What we used:** 20,822 breaks of the prior high from the Top 30 since 2018. 6,456 of them opened over it.
- **What came out:** +0.25R a trade, and money made at every gap size, +0.18R to +0.40R.
- **What we couldn't say:** whether gaps beat breaks during the day. On 20% of those breaks the same day also touched the stop, and daily bars don't say which came first. That left a range of +0.14R to +0.33R.

**What you got:** the label gone, and one line a stock at live prices instead of two reads a day. Then a push when a Focus stock goes over its high or wins back its low, and a live record for the trade.

**The weak spot we knew about:** the list was built from companies that still trade today. Stocks that fell apart were missing.

## Round 2: the number got cut in half, and that found the better trade

You asked for the dated check. We rebuilt the Top 30 for every evening from companies as they were, with many that later died back in. Some delisted before mid-2024 are still missing.

- **All opens over the high fell from +0.25R to +0.12R.**
- **"At every gap size" fell too.** Gaps over 1 ATR made −0.07R in 2018–26. In 2008–17 the bigger ones did better.
- **Distance from the 50-day turned out to matter.** Up to 2 ATR above it: +0.22R in 2018–26 and +0.26R in 2008–17. Further above: +0.05R and −0.01R. Near beat far in 16 of 19 years.

Today's companies had hidden this. Stretched stocks that later sank were missing, so stretched looked fine.

```chart
{"type":"bar","title":"Near the 50-day against further above","labels":["2018–26","2008–17"],"values":[0.22,0.26],"series2":[0.05,-0.01],"labels2":["Up to 2 ATR above","2 to 4 ATR above"],"unit":"R"}
```

We also tested the words on Picks live, such as "over its high" and "back over". None beat another in both periods, so they stay plain descriptions.

**The weak spot:** 2020 was most of it. Without that year, near made +0.06R in 2018–26.

## Round 3: your questions, then a period nobody had looked at

You asked what separates the winners: the market, the ETF, the industry, the averages. That became about 240 reads on every trade. Three survived, and all three are known the evening before:

1. **Nasdaq:** QQQ closed 4–15% below its 52-week closing high.
2. **Near:** the stock closed no more than 2 ATR above its 50-day.
3. **ETF:** the ETF it moves with most closed no more than 7% above that ETF's own 50-day.

Looking at 240 things always turns up something, even in noise. So we wrote the three rules down **first** and only then opened 2002–07, which nobody had read. The review afterwards corrected how one check was measured and split the results by zone; the three rules stayed.

| Checks met | 2018–26 | 2008–17 | 2002–07, read last |
|---|---|---|---|
| None | −0.16R | −0.43R | −0.27R |
| 1 | −0.12R | −0.11R | −0.02R |
| 2 | +0.24R | +0.28R | +0.20R |
| **All 3** | **+0.67R** | **+0.44R** | **+0.50R** |

The steps came out in the same order in all three. Two or three checks beat none or one in 23 of 25 years.

**The Nasdaq check does most of the work.** Take it away and a stock with both of its own checks drops from +0.67R to +0.01R. That is why Picks live says whether tonight is in the zone.

## Round 4: the averages, and MRNA's wide stop

You asked two things. Had we tested the indexes against every major average, their directions and their order? Only partly. And did ATR and stop width matter, seeing MRNA's wide bar on the list? We hadn't checked that inside the earlier rounds.

**The turn is where the money was.** That is the Nasdaq back over a 50-day average that still falls. This trade made +1.02R on those evenings and +0.02R on all the others since 2018. In 2008–17 it was +0.36R against +0.08R, in 2002–07 +0.83R against +0.09R. One trade in ten, and 55% of all the R in 25 years.

**A full downtrend lost:** −0.23R, −0.65R and −0.28R. In 2002–17 the leaders that gapped up there were well under that open a month later. **A full uptrend paid nothing:** +0.01R, −0.14R and −0.08R.

**Calm stocks beat wild ones.** Calm means a usual day of 4% of the price or less. With the Nasdaq in its zone, a calm stock with two checks beat a wild one with all three, in every period: +0.95R against +0.59R since 2018.

**MRNA's stop was not the problem.** At 0.99 ATR it was in the best band. MRNA itself moves 7.8% a day, and that is the weaker group. So the list on Today changed its order: calm names first.

## How your hunches did

| You wondered | What 25 years said |
|---|---|
| In downtrends gap ups get sold | **Yes.** QQQ 20%+ below its high: −0.38R |
| Funds sell gap ups when the averages point down | **Yes, by the averages too.** Full downtrend: −0.23R, −0.65R, −0.28R |
| A wide stop or a wide bar matters | **By % of price, yes; by ATRs, no.** Only bars over 2 ATR hurt, and those are rare |
| In uptrends they're fine | **No.** QQQ with its averages stacked: −0.01R |
| Coming out of a correction they're stronger | **Yes, in two of three periods.** +0.75R against +0.34R on a first dip; without 2020, +0.54R and +0.30R |
| The ETF matters | **Yes.** ETF 7%+ above its 50-day: −0.19R |
| Peers gapping too should help | **No help.** +0.10R |

One idea runs through all of it: **early beats extended.** That held for the Nasdaq, the group, the ETF and the stock.

## Round 5: does it work on everything else?

The zone and the calm reads came from one trade. So we took them to the nine other lists on Live edges: undercuts, breaks, early leaders, pullbacks, reclaims.

- **The zone carried over.** With the Nasdaq 4–15% below its high those lists made +0.64R, +0.20R and +0.60R in the three periods. On other evenings: +0.24R, +0.04R and +0.04R. It led 26 of 27 times.
- **It fixed a line in the app.** Live edges used to say "QQQ is under its 200-day" and quote a poor number. Under the 200-day *and* in the zone the lists made +0.38R, +0.32R and +0.51R. Outside the zone they lost.
- **Calm carried over halfway:** to the lists made from the Top 30, not to pullbacks and early leaders.
- **The turn did not.** It led since 2018 and did nothing in 2008–17. It stays with the gap trade.

## What 10 trades look like

With all three checks met: about 2 winners averaging +6.0R, held around 50 sessions, and 8 losers around −1R. The longest losing run was 47 trades.

Four of the big ones: FTAI on Oct 30, 2023 (+94.7R), VST on Oct 31, 2023 (+84.6R), DAVE on May 2, 2025 (+24.6R), CIEN on Nov 24, 2025 (+20.2R).

## What we got wrong on the way

- **Round 1's headline was too high**, because of the missing companies. Round 2 fixed it in the app.
- **Two versions of ATR.** The study used one and the nightly job another, so all three checks first read +0.73R. The review caught it. The number is +0.67R.
- **"2 of 3" hid two different things.** With the Nasdaq in its zone it made +0.56R, outside it +0.01R. The app now shows them apart.

## What still isn't settled

- Even two or three checks lost in 8 of 25 years: 2002, 2006, 2008, 2011, 2015, 2018, 2021 and 2022.
- From July to October 2026 every group lost about 1R a trade, all three checks included.
- 2020 helps. Without it, all three checks made +0.43R.
- The exact edges of the 4–15% zone are soft. "Not a bear market" is the firm part.
- The nightly log started on Dec 29, 2026, so the live record is only beginning.

## What the rounds taught us about testing

1. **A blanket sentence is a claim. Test it.** The label sat on the screen untested.
2. **An honest cut beats a flattering average.** Halving the number is what showed the 50-day effect.
3. **Keep one period unread.** It is the closest thing to trading the rule for six years before you own it.
4. **Your questions found it.** The market, ETF and correction reads all came from your message.
5. **Every round ended on a screen.** A result you can't see at 9:30 doesn't help you.

Full studies: [round 1](../gap-through-2026-12.md), [round 2](../live-labels-2026-12.md), [round 3](../gap-filters-2026-12.md), [round 4](../gap-trend-width-2026-12.md), [round 5](../turn-edges-2026-12.md).
