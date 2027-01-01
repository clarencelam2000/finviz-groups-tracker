# worker-positions — WS5 trade-lifecycle store (Claude orientation)

> Loads only when you touch `worker-positions/**`. Full detail: `worker-positions/README.md`,
> `planning/trade-lifecycle-engine.md`, `knowledge/decisions/ADR-012-trade-lifecycle-engine.md`.
> Owner-intent source of truth: `knowledge/cron-lifecycle-ideation-and-alignment.md` §6/§10-11.

## What this worker is

A private, D1-backed store for the swing-trade lifecycle: **positions** (spine + append-only
`position_events`) and the **held-tickers quote feed** (`ticker_quotes`). Auth has two paths behind
the single seam `src/auth.js`: the owner HMAC **bearer** (`authenticate`) for interactive routes, and
a least-privilege **service token** (`authenticateService`, `POSITIONS_INGEST_TOKEN`) for the
GitHub-Actions held feed. See README § Auth — the Cloudflare-Access-vs-bearer decision is settled.

## Phase status (ADR-012 §10)

1. ✅ D1 schema + ticker-generic "I took it" write path (`src/positions.js`, `/positions`). The
   create path takes an optional `entry_date` (§ 8a manual/backdated entry) — `opened_at` always
   stays the real creation time regardless.
2. ✅ Held-tickers feed → `ticker_quotes` (`src/quotes.js`, `/held-tickers`, `/ingest/quotes`;
   GH-Actions `scripts/collect_held.py` + `worker-cron` `held` job at 17:30 ET).
3. ✅ **`advance()` daily engine** — **3a (pure engine) = `src/advance.js`**; **3b-i (wiring) =
   `src/sweep.js` + `POST /advance`**; **3b-ii (owner transition routes + `autoConfirm`) =
   `src/transitions.js`**, all done (see below).
4. 🟡 **Push notifications (WS5-4b) — Tier-1 ticker-named exit push done (PR-1, issue #348).**
   `migrations/0005_push_subscriptions.sql` + `src/push.js` + `POST /push/subscribe` / `POST
   /push/unsubscribe` + a two-tier `sweep.js` dispatch (collect intents during the advance loop,
   dispatch once post-commit). The push now carries an RFC 8291 `aes128gcm`-encrypted payload
   naming the ticker + exit reason. Tier-2 decaying-cadence reminders and earnings-approach push are
   still deferred fast-follows. See § below.
5. 🟡 **Personal watchlist (WS5 §8b, issue #319) — P1 (this worker) done.** `migrations/0003_watchlist.sql`
   + `src/watchlist.js` + the `/watchlist*` routes + `heldTickers()` union. P2 (`pick_status.py`
   reclaim state + `collect_morning.py` union) and P3 (PWA) are separate, not-yet-started phases —
   see `planning/watchlist-build-brief-8b.md`.
6. ✅ **Pre-close advisory (WS5-8, PR-1a) — backend done.** `migrations/0004_preclose_advisory.sql` +
   `src/preclose.js` + `POST /positions/preclose-advisory` (service token) + `GET
   /positions/preclose` (Bearer). PWA read (PR-1b) is separate, not-yet-started.

## The engine: `src/advance.js` (phase 3a)

`advance(pos, bar, cfg) → { position, events, stale? }` is a **pure** function — no D1, no network,
no clock. That purity is load-bearing: it's what makes the design §9 test suite and the future
rule-variant replay (design §12) possible. **Do not add I/O or a global-config lookup inside it.**

Three things to internalize before editing the engine:

- **SMA columns are %-distance, not levels.** Finviz's `SMA20/50/200` are the percent distance of
  price from the MA (see migration 0002). `advance()` needs LEVELS and gets them already-recovered:
  `normalizeBar()` does `level = close / (1 + pct/100)` in exactly one place. The engine body never
  touches the %-distance. If you add an MA rule, take the level off `bar`, don't re-derive.
- **Exit-before-advance, first match returns.** Exit checks (stop-hit/gap, close-below-50MA,
  severe-breakdown, two-close-below-20MA) run first and `signalExit()` returns immediately → the
  bar that signals an exit never also emits a trim/stop-move (a test pins this). An exit moves the
  position to **`closing`** (modeled price as *expected* fill), **never straight to `closed`** — the
  user confirms the real fill (`confirmExit`) or reverts (`stillHolding`). This exit symmetry with
  entry is the owner decision that the honest R/expectancy record depends on.
- **`effectiveConfig(pos)` = globals + `pos.meta.config` overrides** (design §14). `advance()` reads
  tunables from the passed-in cfg, so a per-position rule ("exit this one below its 30MA") is a data
  change, not an engine rewrite. Every position's overrides are empty today, so effective == globals.

Invariants (property-tested): `profit_floor` is the **only** monotonic quantity (ratchets to entry at
+3R, never decreases); `current_stop >= profit_floor` **always**; `remaining_qty` is non-increasing and stays > 0 (trims take a
fraction of the *remainder*). Trims are idempotent + catch-up-correct via the `highest_trim_atr`
ledger; same-date re-runs are no-ops via the `last_advanced_date` guard.

**ENGINE-RULES (owner 2026-12-23, #670), the rules every position runs on, held ones included:** no moving average is ever a resting stop. The stop is `ruleStop(pos, cfg)` = max(first stop, profit floor) and is applied BEFORE the stop check, so a stop the old trail had raised goes back by itself; `stillHolding()`/`reopen()` write it too (`RESUME_COLS` in `transitions.js`, the only transitions that touch `current_stop`). Exits: stop touched; close below the 50MA; 3-ATR day. (Two closes in a row below the 20MA was a fourth until TWO-CLOSE-RULE the same day: `TWO_CLOSE_EXIT` is 999 = off, no count, no `caution` event; 2 still works per position.) First high at `+BREAKEVEN_R` (3): floor to entry + one `trim_suggested` event (`ADVISE_TRIM_PCT` 0.15 of `initial_qty`, advice only). `WIDEN_TRAIL_BASIS: true` / `PRE_WIDEN_TRAIL: "20ma"` still work as per-position overrides (= the old trail).

**`PRE_WIDEN_TRAIL` (ENGINE-20SMA-TAIL, owner 2026-12-17):** `"none"` (default since ENGINE-RULES) or `"20ma"` (trail the 20SMA). Until then `"none"` was used only per position via `meta.config`, with `TWO_CLOSE_EXIT: 999` (an `isNum` value, never reached), as the PWA's Top RS preset (`TOP_RS_ENGINE_PRESET` in `docs/index.html`). `meta.config` passes through `validateCreatePayload` untouched. Parity fixture cases carry a `config` field.

**`EXIT_SWITCH_R` (TOP-RS-EXIT-SWITCH, owner 2026-12-18):** `null` (default, off) or k. advance() keeps `peak_r` (max intraday-high R, new column `positions.peak_r`, migration `0008_peak_r.sql`; updated after the stop-hit check so a stopped-out bar never counts, always on, NULL until first advance; `sweep.js persistAdvance` writes it, transitions never do). With k set the close-below hard exit uses the 20SMA until `peak_r >= k` (the bar's own high counts, same-bar flip), then the 50SMA, replacing `HARD_EXIT_BASIS`. The PWA's `TOP_RS_SWITCH_PRESET` (k = 5, no trail/breakeven/trims) reproduces `knowledge/picks-sources/r5_exit20.py` `switch_exit`. Migration must be applied to prod D1 before deploying the worker (the sweep UPDATE now names `peak_r`).

Config constants (`ENGINE_CONFIG`) are triple-documented: in-code comments here, the README §
Configurable parameters › Engine constants table, and this file. To change a default, edit
`ENGINE_CONFIG` — nothing reads the raw values directly.

**Python port parity (REPO-GUARDS-2).** `scripts/analyze_r_expectancy.py` `_manage_engine` is a
hand port of `advance()` used by the R-multiple studies. `test/parity/gen_engine_parity.mjs` folds
`advance()` over 240 seeded bar paths (every exit reason + trims) into
`tests/fixtures/engine_parity.json`; `test/engine_parity.test.js` pins advance.js to it and
`tests/test_engine_parity.py` pins the Python port (plus `ENGINE_*` vs `ENGINE_CONFIG`). If you
change advance() on purpose: `node test/parity/gen_engine_parity.mjs`, then port the change into
`_manage_engine` until pytest passes. Never hand-edit the fixture.

## The wiring: `src/sweep.js` (phase 3b-i)

`sweep()` is the engine's only caller. It is a **catch-up fold**: per position, load every
`ticker_quotes` bar with `trade_date > max(last_advanced_date, entry_date, openedAtEtDate)` and fold
`advance()` over them in order. That one mechanism gives same-day idempotency, missed-day self-heal,
and backfill over bars captured before the engine had a caller.

Four things to internalize before editing the wiring:

- **Three rules live here, not in the design doc** (lead decisions, 2026-08-13/15, not yet
  owner-ratified). (1) A position is **never advanced on its own entry-day bar** — the bound is
  strictly `>` `entry_date`, because that day's `low` is largely pre-purchase and would fire a false
  `stop_hit` on the day of entry. (2) A position is **never advanced on bars that predate its own
  creation** — the bound is also strictly `>` `opened_at`'s ET trading date, closing a gap the §8a
  backdated `entry_date` feature opened: `ticker_quotes` is global/un-scoped-by-position, so a
  backdate onto a ticker with pre-existing bars (from a prior or concurrent position) would otherwise
  make the very next sweep fold `advance()` over real history in one shot — a genuine replay, not
  just a label, breaking the §8a design promise. A no-op for non-backdated positions (`entry_date ==
  opened_at`'s ET date already). (3) **Persistence is gated on `last_advanced_date` moving**, not on
  "were there events" — a stale bar emits a `note` without stamping the date, so it never leaves the
  query window; the weaker gate re-appends that note on every sweep, forever. All three are pinned
  by tests; don't "simplify" any of them away.
- **`meta` is a JSON string in D1, an object to the engine.** `loadAdvanceablePositions()` parses it
  at the load boundary. Skip that and `effectiveConfig()` silently sees no overrides and
  `meta.widen_enabled=false` stops working — a bug with no exception to catch it.
- **Idempotency is enforced in SQL, not just by the caller.** `persistAdvance()` emits ONE
  `db.batch` (a single transaction): guarded `INSERT … SELECT … WHERE EXISTS` event rows **first**,
  then the compare-and-set `UPDATE`. The order is load-bearing — update-first would invalidate the
  guard and silently drop every event in the same batch. `IS`, not `=`, because the expected value
  is NULL on a position's first advance.
- **The UPDATE is deliberately narrow.** It never writes `meta`, `exit_price`, `closed_at`, or
  `confirmation_status` — those belong to the user-driven transitions. Widening that column list is
  how a sweep would come to clobber a field the user owns.

`POST /advance` is dual-auth on one route: the service token (the held-feed job) gets **counts
only**; the owner bearer additionally gets per-position `results`. Trigger is
`scripts/collect_held.py` immediately after a successful `/ingest/quotes` — dependency-gated, no new
cron trigger, no new secret.

## The owner transitions: `src/transitions.js` (phase 3b-ii)

**POS-UNDO (2026-12-19):** `POST /positions/:id/void` (`applyTransition` action `void`, `VOID_WINDOW_MINUTES` 15 in `src/transitions.js`): `open` + `last_advanced_date` null + `opened_at` ≤ 15 min old, else 409. Sets `state='voided'` and appends a `voided` event; no delete, no migration (`state` has no CHECK). `'voided'` is in no state list (`ALL_STATES`, `LIVE_STATES`, `HELD_STATES`, `ADVANCEABLE_STATES`), and the no-filter `listPositions` query adds `p.state != 'voided'`; every other positions query uses an explicit `IN`/`=` list. No sweep race (checked 2026-12-19 review): the sweep only advances on bars after the later of `entry_date` and the ET date of `opened_at` (`barWindowStart`), so a row inside its 15-minute window has no bar to advance on; and `advance()` always moves `open` → `managing`, so the void's compare-and-set on `state='open'` would lose cleanly if one ever did.

**POS-CLOSE-UNDO (2026-12-19):** `POST /positions/:id/unconfirm` (`applyTransition` action `unconfirm`, `UNCONFIRM_WINDOW_MINUTES` 15): `closed` + `confirmation_status='confirmed'` + `closed_at` ≤ 15 min old, else 409. Writes `state='closing'`, `exit_price`/`closed_at` null, `confirmation_status='unconfirmed'` (TRANSITION_COLS only) and an `unconfirmed` event `{prior_exit_price, closed_at}`. `confirmExit()` never clears `expected_exit_price`/`exit_signal_date`/`exit_reason`, so the row is back exactly as it was before the confirm and the sweep's `autoConfirm` resumes counting from `exit_signal_date`. An auto-confirmed close (`'auto'`) can't be undone here, nor a close with an `exit_corrected` event since `closed_at` (`correctExit` marks any close 'confirmed'); `reopen` / `correct-exit` remain for that.

The four owner-bearer routes `confirm-exit` / `still-holding` / `correct-exit` / `reopen` (at
`POST /positions/<trade_id>/<action>`, matched by an anchored regex in `index.js` so they never
shadow the exact `/positions` collection routes) over the already-pure functions in `advance.js`,
plus `autoConfirm()` folded into the sweep. Ordered after 3b-i on purpose: `autoConfirm` without a
confirm route would silently auto-close every exit at `EXIT_AUTOCONFIRM_SESSIONS`.

Three things to internalize before editing the transitions:

- **`persistTransition` is the MIRROR of `persistAdvance`.** It writes exactly the columns the
  sweep's UPDATE refuses to (`state`, the exit-signal fields, `exit_price`, `closed_at`,
  `confirmation_status`, `caution_flag`) and none of the engine columns. That disjointness is the
  whole safety story — neither write path clobbers the other's fields. Same load-bearing batch
  order (guarded event INSERTs first, CAS UPDATE last), but the CAS version column is **`state`**,
  not `last_advanced_date`: a transition is valid only from a known pre-state, so guarding on it
  makes a double-submit a no-op. `state` is NOT NULL, so it's `state = ?` (plain `=`), unlike
  persistAdvance's nullable `last_advanced_date IS ?`.
- **The pure fns return `trade_date` as a SIBLING of `events`, not stamped per-event** (unlike the
  fold in `advanceThroughBars`). `position_events.trade_date` is NOT NULL, so the wiring stamps
  each event with the transition's `trade_date` before persisting — in `applyTransition` and in the
  sweep's auto-confirm block. Miss that and the batch throws a NOT NULL constraint.
- **`autoConfirm`'s session clock is the GLOBAL calendar.** `sessionsSince(distinctTradeDates(db),
  exit_signal_date)` counts distinct `trade_date`s in `ticker_quotes` (union across all held
  tickers) strictly after the signal — global, not the position's own ticker, so a one-symbol feed
  gap can't understate how long a position has been parked. The price is the one frozen at signal
  (`expected_exit_price`), labeled `confirmation_status='auto'`. Global-vs-per-ticker is a lead
  interpretation of the design's "natural session calendar" — flagged for owner ratification
  (SPRINT WS5-3b-OWNER), non-blocking.

The PWA client that calls these routes (confirmation strip, editable Confirm-fill) is phase-4 work;
3b-ii ships the routes + tests only. Tracked: SPRINT WS5-3b-ii.

**`ack-stop` (WS5-7) is an event-only owner action, not a fifth transition.** `POST
/positions/<trade_id>/ack-stop` (`src/transitions.js::ackStop`) records that the owner raised their
broker's resting stop to match the position's current `current_stop`. It does **not** go through
`applyTransition`/`persistTransition` — it writes NO `positions` column at all, only appending a
`stop_ack` event to `position_events`. That makes it disjoint from both existing write paths by
construction (not just by convention like `TRANSITION_COLS` vs. the sweep's UPDATE list): there is no
column list to keep out of sync because there is no column write. `stop_ack` is a new
`position_events.event_type` — no migration needed, since `event_type` has no CHECK constraint (see
migration 0001). `GET /positions` (`src/positions.js::listPositions`) surfaces the latest ack as
`stop_ack_value`, computed from the full per-trade event history (not the capped inline `events`
display slice), so it stays correct even if the display cap hides the ack event itself. `story`
(`tradeStory()`, CHART-TRADE-STORY) is built from the same full history for the PWA's chart.

- **`listPositions()` (`src/positions.js`) surfaces three session-calendar fields** (PR after
  WS5-7's `stop_ack_value`, backing the WS5-4a confirmation countdown and WS5-5 closed-history
  aging): `auto_confirm_sessions` (== `effectiveConfig(pos).EXIT_AUTOCONFIRM_SESSIONS` — the global
  default, layered with the position's own `meta.config` override when set, same as `autoConfirm`
  itself reads — every row),
  `sessions_in_closing` (`closing` only), `sessions_since_close` (`closed` only, anchored on
  `closed_at`'s ET date, not `exit_signal_date` — a position can sit in `closing` for several
  sessions before it settles). All three reuse `sweep.js`'s `distinctTradeDates`/`sessionsSince` —
  the same global session clock `autoConfirm` itself uses — loaded ONCE per `listPositions()` call,
  never re-implemented. `GET /positions?closed_within_sessions=N` filters returned `closed` rows on
  `sessions_since_close` (a positive-integer 4th `opts` arg on `listPositions`); no SQL-side row cap
  was added (see the in-code comment above `listPositions` for why a per-state SQL LIMIT doesn't fit
  the shared query shape cleanly) — the session filter is the actual payload bound.

## The watchlist: `src/watchlist.js` (WS5 §8b, P1)

A **private, user-scoped** membership+level+TTL store for tickers the owner is tracking ahead of
taking a position — an arbitrary ticker, not necessarily a pick. A watch item carries **no stop, no
size, ever**: that's the load-bearing distinction from a position (design brief § 1). It carries a
ticker and an OPTIONAL "carry your own" level of interest (`above`/`below` a price, or
`reclaim_20ma`/`reclaim_50ma`); the system read (breakout vs prior high) is computed separately by
`scripts/pick_status.py` and always runs regardless of whether a level is set — that engine lives in
Python (P2, not yet built) and is unioned into `scripts/collect_morning.py`'s scrape universe via
`GET /watchlist-tickers`, never re-implemented here.

- **Privacy posture is the mirror image of `ticker_quotes`.** Migration 0002's `ticker_quotes` is
  deliberately user-less (public market data); migration 0003's `watchlist` is deliberately
  user-scoped (private membership/level/TTL). Only an ANONYMOUS status row for the ticker — no
  level, no size — is meant to ride the public morning store (P2, `collect_morning.py`), built from
  `GET /watchlist-tickers`'s response, which **omits `level_value`** on purpose: the your-level read
  is computed client-side in the PWA off the owner's own `GET /watchlist` (which DOES include
  `level_value`), so the private price target never has to leave this worker's owner-bearer surface.
- **Two constants, both TTL/lifecycle, not scoring.** `WATCHLIST_TTL_SESSIONS = 20` (trading
  mornings a watch entry survives; `sessions_remaining`'s starting/renew value) and
  `WATCHLIST_PURGE_DAYS = 14` (calendar days an `expired` row lingers before purge). Both live in
  `src/watchlist.js` with in-code comments; see README § Configurable parameters › Watchlist
  constants for the public-facing table.
- **Tick idempotency is a dedicated table, not KV.** `watchlist_tick_log(tick_date TEXT PRIMARY
  KEY)` + `INSERT OR IGNORE` — this worker has no KV binding (unlike `worker-cron`'s dispatch-guard
  pattern), so the guard lives in D1 instead, co-located with the data it protects.
  `tickWatchlist(db, {date, now})` resolves `date` from `now` via `etDateStr()` when omitted, tries
  the guarded insert first, and returns `{ticked:false, decremented:0, expired:0, purged:0,
  skipped_no_history:0}` immediately if that date was already ticked — a same-day retry (a double
  GitHub Actions dispatch, the `collect.yml`/`collect_picks.yml`-style GitHub cron backstop) is a
  true no-op, never a double decrement. **`tickWatchlist()` also skips the decrement for active rows
  whose ticker has no `ticker_quotes` bar yet** (`WS-POSITIONS-TTL-BURN`) — a brand-new watch ticker
  in the "awaiting_first_read" state (no bar, so no real classification could have happened) is left
  at full TTL rather than burning a morning over a weekend/holiday gap before its first EOD read; the
  count of such skipped rows is returned as `skipped_no_history`.
- **UPSERT-on-add is the intended renew UX**, not a bug to guard against: `addWatch()` upserts on
  `(user_id, ticker)` — re-adding an already-watched ticker resets `sessions_remaining` to
  `WATCHLIST_TTL_SESSIONS`, clears `expired_at`/`status`, and updates the level, while `created_at`
  survives untouched (not referenced in the `ON CONFLICT … DO UPDATE`). This is the opposite
  uniqueness stance from `positions.js::insertPosition`, which deliberately allows duplicate
  `(user_id, ticker)` rows (independent lots, § 3a) — a watch item has no lot/qty concept to make a
  second row meaningful.
- **`normalizeBar()` reuse, not re-derivation.** `listWatch()` and `watchlistTickerRefs()` both join
  each ticker to its latest `ticker_quotes` bar and run it through `src/advance.js`'s
  `normalizeBar()` to recover `prior_high`/`prior_low`/`atr`/`sma20`/`sma50` from Finviz's
  %-distance SMA columns — the exact math `advance()` itself depends on (module header there). A
  freshly-added ticker with no bar yet gets all-null refs — the "adding, first check tomorrow AM"
  state the build brief describes; expected, not an error.
- **Auth split mirrors `/held-tickers` + `/ingest/quotes` exactly.** `GET /watchlist-tickers` and
  `POST /watchlist/tick` sit ABOVE the owner-auth gate in `src/index.js`, guarded by
  `authenticateService()`; `POST/GET /watchlist` and `PATCH/DELETE /watchlist/:id` sit BELOW it,
  guarded by `authenticate()`. Same reasoning as the held feed (`src/auth.js`'s comment): the
  service token can read/tick the watchlist's market-data-adjacent surface but can never see or
  touch a specific owner's private rows, and the owner bearer can't satisfy the service check.
- **`heldTickers()` (`src/quotes.js`) now unions in the active watchlist.** The held-tickers feed
  job scrapes `positions(open/managing/closing) ∪ watchlist(active)` — a watch item rides the SAME
  EOD 17:30 ET held-feed run as open positions so it accumulates the prior-day High/Low/ATR/MAs a
  brand-new watch has no history for. `watchlistTickers(db)` (user-less, same rationale as
  `heldTickers` itself) is the seam; do not inline a second `SELECT DISTINCT ticker FROM watchlist`
  elsewhere — always route through it so the "active" definition never drifts.
- **Soft-remove is a third terminal status, `removed` (migration 0007, morning-subtabs-watchlist
  work).** `PATCH /watchlist/:id {remove:true}` sets `status='removed'` + `removed_at` instead of
  the hard `DELETE` — the row survives so the PWA can render it in a collapsed "Recently removed"
  bin (mirroring the existing "Expired" bin) with its TradingView chart still reachable, while
  `watchlistTickers()`'s `status = 'active'` filter (used by both `heldTickers()`'s union and the
  public `/watchlist-tickers` feed) excludes it identically to `expired` — no separate filter
  needed, remove-then-stop-scraping falls out of the existing status check for free. `{restore:true}`
  undoes it (back to `active`, fresh TTL, same as `renew`). `removed` rows are purged by
  `tickWatchlist()` after `WATCHLIST_PURGE_DAYS`, symmetric with the `expired` purge (keyed off
  `removed_at` instead of `expired_at`). The hard `DELETE` route still exists and is now used ONLY
  for graduation cleanup (`watchGraduate` deletes the watch row right after `POST /positions`
  succeeds) — a graduated ticker becoming a real position isn't "removed," it should just vanish
  from the watchlist entirely, no bin.
- **Lists live in `meta`, not columns (WATCH-TIERS, 2026-12-20).** `meta` (unused JSON column since
  0003) holds `{tier, note, added_date}`; no migration. `validateWatchMeta` / `mergeAddMeta` /
  `ttlForTier` in `src/watchlist.js`; `addWatch` and `patchWatch` read the old meta first and write
  the merged JSON. Renew/restore and a list change use `ttlForTier(tier)` (`WATCH_TIER_TTL`, Later
  21), so a Later name isn't cut back to 10 by a renew. `tickWatchlist` is unchanged (it decrements
  whatever count the row has). Constants: README § Watchlist constants.
- **Migration 0003 is applied out-of-band**, exactly like 0001/0002 — `wrangler deploy` does not run
  it. `test/helpers/d1.js`'s `MIGRATIONS` array runs it for real in tests (real SQLite, real schema),
  plus `_seedWatchlist()`/`_watchlist()` test-only conveniences mirroring `_seedQuote()`/`_quotes()`.

## The watch-add seed: `src/seed.js` (WS-POSITIONS-SEED)

When a ticker is added via `POST /watchlist`, `seedTickerBar(db, ticker, env)` best-effort-fetches
its newest completed daily bar from FMP's `stable/historical-price-eod/full` (flat descending-date
array — verified live) and writes it to `ticker_quotes` as `source='fmp_seed'`. Purpose: a brand-new
watch ticker resolves to a real `prior_high`/`prior_low` on its **next** status read (10:05 or 15:30
ET) instead of sitting "awaiting first read" until the 17:30 held feed creates its first bar.
Realistic ceiling: saves one trading morning; the read job was never the limiter, the bar's absence
was. Design + groundwork: `planning/watchlist-status-honesty-and-seeding.md`.

Four things to internalize before editing:

- **It must never break the add.** Every failure mode (no `FMP_API_KEY`, timeout, 429/5xx, bad JSON,
  empty data, DB error) returns `{seeded:false, reason}` — `seedTickerBar` never throws, and the
  `index.js` call site wraps it in its own try/catch on top. A seed failure is structurally unable to
  fail or alter the `POST /watchlist` response.
- **The call site must never `await` the seed promise.** `index.js` hands it to `ctx.waitUntil()`
  instead, so the response returns as soon as the watch row is written — an `await` here would make
  every add pay up to `FMP_TIMEOUT_MS` (5s) of added latency for a fetch whose result the caller
  doesn't need. `handleRequest(request, env, ctx)` threads `ctx` down from the `fetch` handler for
  this reason; a test harness calling `handleRequest` without a third arg still works (the seed
  promise just runs undetached, same as any other environment lacking `waitUntil`).
- **`INSERT OR IGNORE`, never `ON CONFLICT DO UPDATE`.** The opposite uniqueness stance from
  `ingestQuotes()` (which upserts, last-write-wins per source): a seed must never clobber a real
  Finviz bar or a prior seed for the same `(ticker, trade_date)`. An existing row of either kind is
  already the better outcome. That's why the writer is dedicated, not a reuse of `ingestQuotes()`.
- **OHLC-only scope.** Writes `open/high/low/close/volume/change_pct/prev_close` + `source` +
  `collected_at`; leaves `atr`/`days_to_earnings`/`raw` at their column defaults. This sidesteps the
  SMA %-distance-vs-level trap entirely (no MA is ever written) and is not a new case downstream — a
  partial-Finviz-scrape bar already has this shape, and every consumer gates on `isNum`.
- **It cannot corrupt a real position's advance — by construction, not by the `source` column.** A
  seed's `trade_date` is the newest *completed* session, always `<=` any future position's entry
  floor, and `sweep.js`'s `loadBarsAfter()` reads strictly `> floor`. So a seed never folds into an
  advance regardless of `source`. The column is provenance/debuggability + insurance against a future
  same-day-seed variant, not a correctness dependency (`test/seed.test.js` pins the exclusion).

`FMP_TIMEOUT_MS = 5000` (in-code comment in `seed.js`) mirrors `worker/src/index.js`'s FMP timeout —
internal, no user-facing effect, so not in the README config table (per the repo's constant-doc rule).

## The pre-close advisory: `src/preclose.js` (WS5-8)

A 15:40 ET GitHub-Actions job scrapes near-final bars and calls `POST /positions/preclose-advisory`
(service token). `computePreCloseAdvisory(db, {quotes, trade_date, now})` runs the SAME pure
`advance(pos, bar, cfg)` the 17:30 sweep uses, but calls it **in memory only** — the returned
`position` is discarded, never persisted — against each `open`/`managing` position's currently
persisted state. It writes to exactly ONE new table, `preclose_advisory` (one row per `(user_id,
trade_date)`, upserted so a self-healing re-dispatch is last-write-wins).

**The disjointness invariant is the whole point.** This module NEVER calls `ingestQuotes()` or
`persistAdvance()` and never stamps `positions.last_advanced_date` — a write to `ticker_quotes` or
that column at 15:40 would make the 17:30 settled sweep's `loadBarsAfter()` window already-consumed,
i.e. the real sweep becomes a no-op for that day. `test/preclose.test.js`'s disjointness test asserts
`positions`/`ticker_quotes` are byte-identical before and after a compute — that is the test that
would catch this exact bug, treat it as load-bearing if you touch this file.

**It mirrors the sweep's entry-day window guard** (lead review, PR-1a). It only *flags* a position
whose `barWindowStart(pos) < trade_date` — the same exclusive floor `sweep()` uses — so a position
entered today (or backdated, or already advanced today) is counted toward the receipt's book size but
never evaluated. Without this a 15:40 bar's largely-pre-purchase entry-day `low` would fire a FALSE
`stop_hit` in the advisory that the 17:30 sweep then never confirms (the sweep excludes the entry-day
bar), so the advisory would contradict the settled engine. `test/preclose.test.js` #9 pins it.

An exit surfaces as advance.js's single `exit_signal` event (`event_type: "exit_signal"`, the reason
in `payload.reason` — NOT a reason-named `event_type`); `PRECLOSE_SEVERITY` maps that reason to
`"act"` (stop_hit/gap_down_below_stop — real intraday) or `"close"` (every close-decided exit, and any
unmapped reason). Both push (`isPushedItem` in `push.js`), as does a `category:"trim"` line; `"unchecked"`
lines (no quote / no MAs) and `"day1"` facts stay in the app.
`readPreCloseAdvisory(db, user_id, trade_date)` is `GET /positions/preclose`'s (Bearer) read path —
null-safe empty shape when nothing has run yet today, never a 404.

**Spec deviation, worth knowing if you touch the ingest route:** `validateIngestBatch()`'s output
puts `trade_date` at the BATCH level, not per-row — each validated `rows[i]` has no `trade_date`
field (`ingestQuotes()` only stamps it on at INSERT time). `computePreCloseAdvisory` stamps the
batch's `trade_date` onto each row before calling `normalizeBar()` (which requires `row.trade_date`
to stay a pure function of the row — see advance.js's own comment on that). Don't be surprised the
`quotes` param here isn't literally `ticker_quotes`-row-shaped on its own.

## The push dispatch: `src/push.js` (WS5-4b)

Ported VERBATIM from the sibling `distil` worker's proven `src/cron/webpush.ts` (VAPID JWT signer +
`sendPush`) and adapted from its `src/store/push.ts` (subscription store). **v1 is Tier-1
exit-signal push, now with an RFC 8291 `aes128gcm` payload (PR-1, issue #348)** — RFC 8292 VAPID
auth plus ephemeral ECDH + HKDF-SHA256 + AES-128-GCM single-record encryption
(`encryptAes128Gcm()`), producing a ticker-named notification instead of a generic one. A future
Tier-2/decaying-cadence and earnings-approach push is still a separate PR — the payload-encryption
constraint that used to block it here is lifted (this file now does encryption), but the Tier-2
cadence/scheduling logic itself is out of scope for this file and hasn't been added.

Four things to internalize before editing this file:

- **`sendPush(sub, vapid, payload = null)` takes the full subscription object, not just the
  endpoint** — encryption needs `sub.p256dh`/`sub.auth`. `payload === null` is EXACTLY the old
  data-less request (`Content-Length: 0`, no `Content-Encoding`); a string payload is encrypted via
  `encryptAes128Gcm()` against `sub`'s keys and sent as `Content-Encoding: aes128gcm`,
  `Content-Type: application/octet-stream`. `dispatchExitPushes()`'s inner loop calls
  `sendPushFn(sub, vapid, payload)` — if you add a new call site, pass the subscription object, not
  `sub.endpoint`.
- **The HKDF `info` byte layouts are exact-bytes-or-it-silently-fails.** `"WebPush: info\0" ||
  ua_public(65B) || as_public(65B)` for `PRK_key`; `"Content-Encoding: aes128gcm\0"` for the CEK;
  `"Content-Encoding: nonce\0"` for the nonce — each a distinct HKDF-Expand call keyed off the SAME
  `PRK_key`/per-message salt. Get a byte wrong here and encryption doesn't throw, it just produces
  garbage the push service (or a client) can't decrypt — there's no compile-time or runtime check
  that would catch a subtly-wrong `info` string. `test/push.test.js`'s self-round-trip decrypt test
  is what actually verifies this; treat it as load-bearing if you touch `encryptAes128Gcm()`.

- **`dispatchExitPushes()` is the seam `sweep.js` calls, and it NEVER throws.** Every failure mode
  — no `vapid` config, zero subscriptions for a user, a `sendPushFn` throw, a non-ok/non-gone
  response — is caught and counted (`sent`/`pruned`/`skipped`), never rethrown. `sweep.js`'s call
  site wraps the call in its own try/catch on top of that, so a push failure is structurally unable
  to fail the sweep, block a D1 write, or surface as an error to `/advance`'s caller.
- **The `push_sent` idempotency marker is written ONLY after a real successful send** — never
  pre-emptively, never on a failure. That's what makes a transient send failure self-healing (the
  next sweep retries) while a genuine duplicate dispatch for the same `(trade_id, trade_date)` is
  a true no-op. It's disjoint from both `persistAdvance` and `persistTransition` by construction:
  it's a plain `INSERT` into `position_events` with no matching `positions` column write at all —
  same shape as `stop_ack` (WS5-7), and like `stop_ack`, no migration is needed since `event_type`
  has no CHECK constraint.
- **Dispatch runs strictly AFTER both `sweep()` loops finish, not inside `persistAdvance`'s batch.**
  `sweep.js` collects `exitIntents` during the advance loop (gated on `applied === true &&
  !dry_run`, so a lost CAS race or a dry run never queues a push) and calls
  `dispatchExitPushes(db, {...})` once, after the auto-confirm pass, right before building the
  return value. This is the "outside the transaction, post-commit, best-effort" rule — push must
  never be able to observe (or worse, block on) a still-open D1 batch.
- **`readVapidConfig(env)` is the single missing-secret guard.** It returns `null` unless all three
  of `VAPID_PUBLIC_KEY`/`VAPID_PRIVATE_KEY`/`VAPID_SUBJECT` are set; every caller (`index.js`'s
  `/advance` route) passes its result through unconditionally, and `sweep()`/`dispatchExitPushes()`
  no-op cleanly on `null` — there is no second "is push configured" branch to keep in sync.
- **Earnings-approach push (POS-EARNINGS-PUSH, 2026-12-19).** `dispatchEarningsPushes()` in `src/push.js`, called in `sweep.js` right after `dispatchExitPushes()` in its own try/catch (failure never fails the sweep or exit pushes; its `sent` adds to `pushed`). It reads `positions.days_to_earnings` (state open/managing/closing) and ages it with `earningsDaysFrom()`: stored value minus the calendar days since `last_advanced_date` (or the ET date of `opened_at` before the first advance); it sends when that is 0..`EARNINGS_PUSH_DAYS` 3, and uses it in the text and `earnings_date`. Without the ageing, a held name whose bars stopped (or a `closing` row, never advanced) re-sent the same reminder every 8 days after the report (fixed 2026-12-19). Known limit: `advance()` keeps the old value when a bar has no earnings date while `last_advanced_date` moves on, so the ageing then counts from too late a date and can read a day or more high; fixing it needs the value's own date stored (not done). That column is refreshed by `advance()` from each `ticker_quotes` bar (typed column, else Finviz raw "Earnings" via `parseEarningsToDays`) and persisted by `persistAdvance`, so it is as fresh as the last advance (a `closing` position keeps its last value). Dedupe: marker event `earnings_notified` `{days, earnings_date}` written only after a real send; a position with one in the last `EARNINGS_PUSH_DEDUPE_DAYS` (7) calendar days is skipped. No migration. Payload from `buildEarningsPushPayload` (facts only).

## Level alerts: `src/levels.js` (LIVE-CROSS-PUSH, 2026-12-30)

This worker's only cron (`wrangler.toml` `[triggers]`, every 5 minutes; `levelRun()` keeps to 9:35 AM–4:00 PM ET). It reads active Focus watches and any watch with a level, prices them through the
ticker-lookup worker (`LOOKUP` service binding, `GET /ext`), and sends one combined push a run. Rules: a level counts only when the last close was on the other side and the price is past it now (a spike that comes and goes between two runs is missed); the stored bar must be the previous session's
(`prevSession`, `NYSE_HOLIDAYS` = a copy of `market_calendar.py`, extend both) with a close matching the quote's previous close (`LEVEL_BASIS_TOL`, a split); each kind (`high`, `low`, `level:type:price`) alerts once a day, noted in the watch's `meta.alerts` (`json_set`, no migration) after a push went out.
A stock added today has no stored bar until the evening, so it alerts from the next session. Not advice: it names the price crossed and the price now. Reads and writes nothing in `positions`.

## The gap trade around the open: `src/gapPush.js` (GAP-NEAR-PUSH, 2026-12-30)

Same cron as the level alerts. `gapRun()` acts on two ticks only: 9:20 ET (names trading over their prior high) and 9:35 ET (names that opened over it). Names = `last_syms` of every alerting saved scan made only of
`GAP_SCAN_KEYS`, stored for the previous session by `scripts/scan_alerts.js`, so the trade's rules are not copied here and outside the zone the list is empty. Prior high, low and close = the nightly `radar_waves.json` `stack`
(must be the same evening). A close that doesn't match the quote's previous close (`LEVEL_BASIS_TOL`) drops the name. No state: one tick, one push; a failed tick isn't repeated but sends "check failed" (`buildGapFailPayload`: no list from last evening, no levels, no usable price), and a double fire replaces itself (same tag). A bell
switched on today has no stored names until that evening's run. Reads and writes nothing in `positions`; writes nothing at all except pruning dead subscriptions.

## One of yours turned on: `src/signalPush.js` (SIGNAL-NEAR-ALERT, 2026-12-31)

`POST /signals/night` (service token) takes every stock in the market that is new on a tested edge tonight, worked out by the app's own code (`scripts/signals_night.py`, last steps of `theme_breadth.yml`).
`signalRun()` matches it with `HELD_STATES` positions and active watches and sends one push per user: edge, entry, stop, the odds it had the evening before, the Nasdaq's distance from its high. Private names stay here: the answer
carries no match count, because the caller's log is public. "Already sent" = `$.sig {date, sent}` in the row's `meta` (`json_set`, no migration), written after a push went out, so the job's second run the same evening sends only
what the first didn't. Last evening's list is ignored from 9:30 ET (`SIGNAL_STALE_MIN`). The only thing it writes in `positions` is that `meta` key.
How it differs: scans = the owner's saved scans over the whole market; levels = a price crossed during the day; gapPush = the gap trade at the open; push.js = exits, trims, earnings.

## Alerts page and the market push: `src/alerts.js`, `src/marketPush.js` (ALERTS-PAGE / MARKET-PUSH, 2026-12-31)

`GET /push/status` = when each kind last went out; `POST /push/test` = a real push to the asking device. `marketRun()` runs in `POST /signals/night`
before `signalRun()` (neither may stop the other): the Nasdaq's second close in or out of its 4-15% zone, or its close back over a falling 50-day. The words come
from `scripts/signals_night.py` `market_switch()`, with the app's own numbers. Its marker and the gap pushes' are `position_events` rows under `trade_id` `MARKET_ID`
("market", not a trade). **Tags:** one per stock for exits and per evening for scans; a shared tag made a second exit replace the first on the lock screen.
`PUT /scans/:id` takes `seen {date, syms}` = what the app shows when the alert goes on, stored as the baseline, so the first evening can already push.
A new kind of push: add it to `alertStatus()` and to `alertsHtml()` in the PWA.

## Saved scans and scan alerts: `src/scans.js` (SCAN-ALERTS, 2026-12-17)

Table `saved_scans` (migration 0009, owner yes 2026-12-17). The PWA keeps saved Leaders scans on the
device; it copies a scan here (`PUT /scans/:id`) when the owner turns its bell on or off, and
tombstones it on delete. The nightly evaluator (`scripts/scan_alerts.js`, step in
`theme_breadth.yml`) runs the PWA's own screen code on the fresh radar file and posts each alerting
scan's matches to `POST /scans/results`. `applyScanResults` diffs against `last_syms`, stores by
compare-and-set on `last_date` (a rerun on the same radar date is a no-op), treats the first night or
a changed `scr_key` as a baseline (no push), and sends ONE combined push per user (tag
`finviz-scans-<date>`). The push text is built here from the stored name and tickers only. Names missing
from a day's radar file arrive as `carry` and stay in `last_syms`, so they don't come back "new".
`putScan` resets the baseline when the screen changes, a deleted scan comes back, or the bell goes
from off to on. **Known gap:** match sets are stored before the push goes out, so a night where no
push reaches a device (no VAPID keys, no subscription, every send failing) uses up that night's new
names; `last_push_date` records the nights a push did go out.
Constants: README § Scan alert constants.

## Owner's real sales (TRADE-FILLS, 2026-12-23, #670)

`partial_exit` is the engine's trim RULE firing, not a sale, and a close has no fill date. The owner's own
record is an `owner_sales` ledger event (`src/sales.js`): `POST /positions/:id/sales` `{trims:[{date,price,qty}],
exit_date?, rev}`, and an optional `exit_date` on `confirm-exit`. No migration and no `positions` column;
`advance()` and the sweep never read it. Newest event carrying a key wins; `trims: []` = "sold nothing
early", `null` = not recorded (sending `null` clears it). `rev` = id of the record edited (409 if a newer one exists). `exit_date` counts
only when its event is at or after `closed_at`, so a reopen drops it. GET rows carry `sales: {trims, exit_date, rev}`.

## Owner's broker stop (TRADE-STOPS, 2026-12-23, #670)

`POST /positions/:id/stop` `{price, seen}` (open/managing only) appends an `owner_stop` event `{value, app}`; no
migration, `current_stop` stays the engine's and still drives exits. A price equal to the current app stop is written
as `stop_ack` ("same as the app's"). `seen` = the app's stop on the owner's screen: if the sweep moved it since, the
move stays to do, and `ack-stop` with a stale `seen` answers 409. The newer of the two events (by id) is in force:
`brokerStops()` in `positions.js` → `broker: {at, date, fresh, stops}` on GET rows and in both responses.

## Tests

`npm test` (vitest, no network). `test/advance.test.js` is the engine's spec-lock — every design-§9
rule has a fixture, plus randomized property tests for the invariants above. `test/sweep.test.js`
covers the wiring. Any engine or wiring change must land its test in the same commit.

`test/helpers/d1.js` shims the D1 surface over **Node 22's built-in `node:sqlite`** and applies the
**real migration files** — so the tests run actual SQL and break on schema drift. Two gotchas:
`node:sqlite` must be reached via `createRequire`, because the pinned vite doesn't know the builtin
and tries to resolve it as a package named `sqlite`; and the worker-positions CI jobs pin
`node-version: '22'` for this reason while `worker`/`worker-cron` stay on 20.
