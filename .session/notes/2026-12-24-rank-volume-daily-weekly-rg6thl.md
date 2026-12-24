## 2026-12-24 — Industry rank, dollar volume, weekly facts; then daily and weekly charts together

- **Status:** #707 merged (study, Picks mark); linked charts in the next pull request.
- **Landed:** `scripts/analyze_rank_volume.py`, weekly family in the feature library, Lab section, "RS top 10" on the #1 in industry chip (`reclaims.first_top`; shows after the next evening radar run).
- **Trap:** in the entries x exits trade tables `r_eng` still has the dropped two-close rule; the live rules are `r_eng_no2c`. #704 quoted the wrong one ($1B+ +0.60R, live rules +0.90R).
- **Linked charts:** + Weekly / + Daily in full screen (`pcCtx*` in `docs/index.html`), its own `.pc-ctx-plot` so the main chart's touch handlers never see it.
- **Trap 2:** the trade tables' `now` leaves out names over 4 ATR from the 50-day: rank list places on `app_list()`, not on the trades.
- **Next:** CHART-LINKED-FLIP, BIG-VOLUME-BREAKOUT, REVISIT-LIST ideas 2-5.
