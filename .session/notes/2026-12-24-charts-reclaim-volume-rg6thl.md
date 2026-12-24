## 2026-12-24 — Charts: coming-back line on every chart, volume vs average

- Status: merged (#703) and live. #702 (rule recheck) merged before it.
- **RECLAIM-LINE:** `reclaimChart` in `docs/index.html`. Any daily / 1D / 5D chart of a stock on Today's "coming back" card draws the price to close
  over, or the tested stop. Not on W, replays, past trades, or trades you hold. The price goes once the next session has closed.
- **CHART-VOL:** `pcVolume`. Read says "1.8× avg", thin 20-day line, two solid bars for the most volume on an up and a down day.
- The chart read's reserved height ignored the range buttons beside it, so the plot could still jump; fixed in `pcReadHold`.
- Owner on shuffle tests: only when many rules were searched (working agreement rule 15).
- The radar file has no `reclaims` block until its first run after #701 (evening of Dec 24): check the card and a chart then.
- **REVISIT-LIST:** leads with the luck test off, in the recheck study; $1B+ a day on Top 30 21EMA undercuts is first.
- Next: CHART-DAILY-WEEKLY and CHART-COMPARE wait for the owner's yes.
