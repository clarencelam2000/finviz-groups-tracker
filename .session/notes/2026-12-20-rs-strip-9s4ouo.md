## 2026-12-20 — RS strip polish under price charts (RS-STRIP)

Status: PR #621 merged (review comment posted, 2 fixes). Follow-up PR: group-detail RS panel + scrub dot.

Landed (one shared renderer `rsPanelHtml`, so every chart surface — Lookup, card charts, chart flipper, group ETF — gets it):
- Strip 28 → 52 px (`RS_STRIP_PX`), line 1.5 px.
- Shading between RS line and its 21EMA, teal above / rose below, split at crossings (`rsEmaBands`).
- ▲/▼ at RS×21EMA crosses that held `RS_CROSS_HOLD` (3) sessions; newest always shown (`rsEmaCrossesHeld`).
- Caption "above/below its 21EMA Nd" (`rsEmaStreak`); tap read adds cross / streak for the day.
- Latest-value dot, faint dotted line at the line's high in view, 24px-tall bench button.
- Guide rs_line detail updated; tests `tests/test_pwa_rs_strip.py` (Node).

Next ideas (SPRINT RS-STRIP-NEXT): RS strip on group detail charts; scrub dot on the RS line; RS-line range pills tied to price range already (no change needed).
Cloud note: python Playwright needed `ln -s chromium_headless_shell-1243 chromium_headless_shell-1260` in /opt/pw-browsers.

Follow-up (same day): Themes group detail gets an RS line vs SPY panel (basket idx ÷ SPY bars from the worker, 21EMA shading + held crosses, read line); price chart scrub shows a dot on the RS line. Tests in test_pwa_group_detail.py.
