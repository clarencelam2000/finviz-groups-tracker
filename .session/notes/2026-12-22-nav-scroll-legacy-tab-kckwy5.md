## 2026-12-22 — Back keeps your place, landscape tab bar, Legacy tab (NAV-SCROLL, LANDSCAPE-NAV, LEGACY-TAB)

Status: PR open; owner said merge after checks and review.
- Owner report (iPhone app): Leaders → DELL → Back lost the scroll and the header; Forward did nothing; sideways the tabs floated mid-page. Ask: Movers / Momentum / Strength / vs Mkt under one Legacy tab after Lab.
- Scroll cause (reproduced in Chromium and WebKitGTK, 2720 → 0): the browser's scroll restore and render() both scrolled on Back, to different places. Now `scrollRestoration = 'manual'` plus a position per history entry. It hit every tab, not only Leaders.
- Forward and the vanished header did NOT reproduce off the phone: Forward worked in both engines before the fix. Best reading: iOS drew the page at one offset and hit-tested at another because of the double scroll. Needs the owner's phone to confirm (SPRINT NAV-FWD-IOS).
- Landscape cause: the tab bar's sticky top was measured once at load; the header is shorter sideways. Header + tab bar are now one sticky block, `updateTabBarPosition` is gone. Side insets added for the camera cut-out.
- Legacy: tab ids and links unchanged; browser tests click `#legacy-tab` first.
- Handy: `apt-get install webkit2gtk-driver xvfb`, then MiniBrowser through WebKitWebDriver (W3C protocol) gives a WebKit engine in a cloud session. It is not iOS: no notch, no installed-app mode.
Next: owner checks Back / Forward on the phone.
- Review caught that `scripts/smoke_live.py` (after-merge check) also clicks the four old tabs; it opens Legacy first now. Moving a tab means checking both smoke scripts.
