## 2026-12-14 — PR 535 post-merge checks (LOOKUP-SETUP-LIVE)

**Status:** safe to close. Notes-only PR (this one) merged on the owner's say-so.

**Checked after PR #535 merged (merge 131e069b on default):**
- CI on the merge commit: Tests (incl. 4 Playwright shards), Deploy Cloudflare Workers (all 3; ticker-lookup new version uploaded, worker vitest 56 passed), PWA smoke on the live app (release 2026.12.14.4, all 10 tabs clear), Live Smoke Check ("0 problems"). One Live Smoke run was cancelled, superseded by the run after the worker deploy.
- `/bars?t=SPY` on the live worker: 252 daily bars 2025-12-12 → 2026-12-11. Yahoo answers Cloudflare egress, so BARS-NEGCACHE's precondition is met.
- Live app, phone width: Lookup NVDA → "This stock" card loaded; "Inside Semiconductors" showed 30% of 40 largest above 21EMA and the member list; tapping AVGO looked it up.

**How:** the cloud session's network blocks `*.workers.dev` and `clarencelam2000.github.io` (both open on 12-11), so both live checks ran in the project's cloud browser. Console messages aren't visible there.

**Next:** BARS-NEGCACHE (now worth doing per its own note), LOOKUP-THEMES (owner taste), PART-STUCK.
