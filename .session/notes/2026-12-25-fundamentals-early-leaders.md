## 2026-12-25 — Do company numbers find leaders before price does? (FUND-EARLY)

- Owner: "I'll let you make the best choices?" (2026-12-25); fundamentals + 13F was one of two unlimited-resource ideas he wanted.
- Study: `knowledge/leader-fundamentals-2026-12.md`; scripts `scripts/leader_greens/fundamentals/`; tables
  `knowledge/leader_greens/fundamentals/`; ledger rows 276–280; findings-index, alpha-register, SPRINT FUND-EARLY.
- Result: sales up 25%+ two quarters running with a flat share count doubled more often than the rest in 2011–17, 2018–21 and 2022–26
  (quiet names 4.6% vs 1.8% overall). Average return leads from 2018 only and never clearly beats QQQ. Best buy: next prior-day-high
  break in an industry ranked 0.7–0.9, carried by 2024–25 and a few tickers.
- Three reviewers found no look-ahead. A late test on names worth $1B+ on the date (panel from PR 727) cut the first headline
  (+2.5 points at 126 sessions on today's names → +0.3), so the doc leads with the dated numbers.
- SEC: data.sec.gov answers without a contact, www.sec.gov needs one in SEC_CONTACT_EMAIL. Never commit it.
- Big inputs are in the quant-3 channel folder `/mnt/project-files/fundamentals/`, not in this public repo.
- GROWTH-LIST and DILUTION-FLAG built in one PR (Today → Sales growers, Lookup, Picks): `scripts/sec_growth.py` asks data.sec.gov nightly
  and re-reads only companies with a newer quarter (no email needed; GitHub's runners reach it). `scripts/growth_list.py` makes the list
  and the append-only logs. Adding tickers: `--refresh-companies` by hand with your own SEC_CONTACT_EMAIL.
- Two reviews moved the numbers. First: the +0.71R trade isn't the quiet names'. Second: the RS 90+ lead sits only in strong industries,
  the later 105-day read made new shares look worse (+0.05R) than the filing day does (+0.17R), and the diluted count flags companies that
  only turned profitable. So `filed.py` reruns every rule on the filing day with the job's own reader and basic shares; the app shows that.
- Lesson: before a number goes on a card, rerun it on exactly the names the card lists, read the way the app reads them.
- Next: DILUTION-UNR (the new-shares split on U&R entries), then BACKLOG-LEAD.
