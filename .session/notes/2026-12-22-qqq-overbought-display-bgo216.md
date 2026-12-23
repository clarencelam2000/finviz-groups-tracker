## 2026-12-22 — QQQ overbought read on Today and Picks (TWIN-DISPLAY)

Status: PR open, owner tier (changes `docs/index.html`), waits on his merge. Safe to close once he has it.

What landed (one PR):
- Data: `scripts/market_state.py` adds `qqq_overbought` to DERIVED `data/picks/market_state.json` (`rsi_wilder`, `overbought_read`, `OB_*` constants: RSI(14) > 70, no close 8% under the 252-session closing high for > 120 sessions). Parity: same RSI as the study (max diff 0.0); `overbought_read` on prefixes of 10y QQQ matched `analyze_overheat_twin_sweep.twin_mask` on 486 sampled sessions, 0 mismatches. Live Dec 21: off (RSI 56.2, 10.75% under the high). The committed market_state.json won't carry the key until the next evening picks run.
- PWA: Today `#today-billboard` (`billboardHtml`; one light line when nothing is posted, owner "fine if the billboard is empty or light"), tap pop-up in the peek sheet (`qqqObPopupHtml`: RSI curve, Top N line, what the test doesn't show, Lab `market-breadth`), Picks `#picks-billboard` banner while on (owner "Banner only"). Constants `QQQ_OB_TESTED` (study figures, update on rerun), `BILLBOARD_TAGS`, `QQQ_OB_TITLE`. App never says "twin". No skip/size words.
- Guide `billboard` (synced to `knowledge/moaty-metrics.md`), release entry merged into the Dec 22 Market breadth entry (date already had 4 entries), sw.js CACHE v231, docs/CLAUDE.md + README rows, study § 4c App display: tags + built line, SPRINT TWIN-DISPLAY row.
- Tests: `tests/test_pwa_billboard.py` (Node, 10: contract tests over every sign + the QQQ sign), `tests/test_market_state.py` (+4).
- 2026-12-23 (his ask: is the billboard easy to extend, and clear when to add to it?): refactored to a sign registry (`BILLBOARD_SIGNS`, documented contract, generic renderer, `billboardCtx`/`billboardEnsure` for new data), contract tests that cover every sign, `docs/CLAUDE.md` § Billboard signs (when + how + removal), rule 15 level 4 "When a finding goes on the board", pointer in the eval harness. Added tag `top_warning` (already in rule 15's list, missing from the code).

Decisions we made (not his): only tags with a post show as chips; off state shows the read's facts in one grey line; "Since an 8% drop" hidden in the off line when 0; no What's New picture (the only real state today is off; a stubbed "on" shot dated Dec 21 would mislead).

Next: after merge, check the live Today line after the evening picks run writes `qqq_overbought`. Later, only on his word: VIX/VIX3M (#637), PIT-MEMBERS-EPIC (#636), BILLBOARD signs beyond this one, CHIP-MEANING (#647), TOP-DETECTOR (#646).
