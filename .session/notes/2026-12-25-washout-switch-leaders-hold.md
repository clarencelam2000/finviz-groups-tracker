## 2026-12-25 — The washout switch on the app (WASHOUT-SWITCH)

**Status:** PR open, owner tier (`docs/index.html`); safe to close once merged. Sits on the early-leaders study (EARLY-BASKET).

**Landed**
- `scripts/washout.py` in the nightly radar: washed out when 35% or fewer stocks were over their 200-day within 126 sessions, on while QQQ is over its 200-day; near misses are shown and never turn it on.
- Billboard sign, state line on Today's early-leaders card with how far each half is, a pop-up with every washout since 2003, names in a top-40% industry marked ▲ and listed first.
- `scripts/early_leaders_hold/switch_card.py` writes the figures the app shows (`knowledge/washout_switch/tested.json`).

**Next:** WASHOUT-PUSH (a push the night it turns on) needs the owner's yes. EARLY-CARD-FIX and DATED-UNIVERSE-RERUN are in their own PR.
