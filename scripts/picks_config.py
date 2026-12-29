"""
picks_config.py — single source of truth for the stock-picks pipeline schema
and selector constants.

Imported by `collect_picks.py`, the picks tests, and (later) `eval_picks.py`.
Mirrors the `delta_config.py` pattern: schema + tunable constants live here so a
change is made in exactly one place and every consumer derives from it.

ALL constants below are configurable parameters and are triple-documented per
house rules (in-code here, README § Configurable parameters, CLAUDE.md § Picks
pipeline). If you add or change one, update all three AND bump SELECTOR_VERSION
+ prepend a `data/picks/selector_versions.json` entry if it affects selection
(see ADR-007 § selector_version scheme).
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
PICKS_DIR = BASE_DIR / "data" / "picks"
CONFIG_PATH = PICKS_DIR / "screener_config.json"
# Picks history (PICKS-CSV-SIZE, issue #455): one CSV per month under PICKS_HISTORY_DIR,
# e.g. data/picks/history/picks_2026-12.csv. Read/write it only via scripts/picks_store.py.
# PICKS_CSV is the LEGACY single-file path (split and deleted 2026-12-06); kept only so
# collect_picks.main() can auto-migrate a stray copy via picks_store.migrate_legacy().
PICKS_HISTORY_DIR = PICKS_DIR / "history"
PICKS_CSV = PICKS_DIR / "picks.csv"
PICKS_LATEST_CSV = PICKS_DIR / "picks_latest.csv"          # the Picks list (PICK_LISTS rows), read by everything downstream
PICKS_LEGACY_CSV = PICKS_DIR / "picks_legacy_latest.csv"   # the old industry buckets (LEGACY_BUCKETS rows), read by the Legacy tab only
SLUGS_PATH = PICKS_DIR / "finviz_industry_slugs.csv"
SELECTOR_VERSIONS_PATH = PICKS_DIR / "selector_versions.json"
GOLDEN_HEADER_PATH = BASE_DIR / "tests" / "fixtures" / "probe_header_84col.txt"

# ---------------------------------------------------------------------------
# Selector version (ADR-007)
# ---------------------------------------------------------------------------

# SELECTOR_VERSION — monotonic, immutable-once-published string stamped onto
# every picks.csv row. AWS-task-definition-revision style: integers behind a "v"
# prefix, never reused. Bump (v1 -> v2 -> ...) on ANY change to selection logic
# OR to any constant below that feeds selection, AND prepend a matching entry to
# data/picks/selector_versions.json (enforced by tests).
# CAVEAT (ADR-007): the registry captures *constants*, not arbitrary code. If the
# ranking math in select_groups() changes without a version bump, the stamp lies.
# Mitigation is this bump rule + code review, not a technical lock.
#
# v1 -> v2 (2026-07-02, ADR-007 amendment): a group already selected by a
# higher-priority bucket no longer consumes one of a lower-priority bucket's N
# slots just by ranking in that bucket's natural top-N — it is still tagged
# there (attribution preserved), but the bucket backfills past rank N with the
# next NEW candidate so its N slots still yield N distinct groups when the
# qualifying pool is deep enough. See select_groups()'s add_bucket_with_backfill.
#
# v2 -> v3 (2026-08-24, owner request): leaders' core grew 8 -> 11 (more of the
# stable/sustained-strength picks). New 5th bucket, all_green (cap 4, lowest
# priority — fills last, backfills past rank 4 like the other dedup buckets):
# a group qualifies if perf_week/perf_month/perf_quarter/perf_half/perf_ytd are
# ALL positive (see ALL_GREEN_PERF_COLS), sorted by momentum_score desc. Because
# all_green is lowest priority, groups it would have picked can get claimed by
# a higher bucket first (emerging/accel/rs_new_high) — this is intentional
# (higher-conviction buckets get first pick), not a bug. DAILY_GROUP_CAP raised
# 20 -> 27 to cover the new bucket's worst-case max (11+2+4+3+3+4 = 27 unique
# groups/day if every bucket fills completely); GLOBAL_FETCH_CAP was NOT raised
# to match (owner decision) — a fully-packed day (27 groups x up to 2 pages) can
# need up to 54 pages, 4 over the 50-page ceiling, silently skipping the tail of
# the lowest-priority bucket reached that day. Not an error, just worth knowing.
#
# v3 -> v4 (2026-12-02, owner sign-off on SPRINT EMRG-14): new top-priority
# "rotation" bucket = the top ROTATION_SLOTS (10) groups by regime_short_long,
# no other floor. Evidence: scripts/analyze_signals.py --compare over 99 dates
# (2026-12-02 run) — top10_regime +1.34pp excess vs the average group at 10
# sessions (68% of days) while leaders/accel/rs_new_high/emerging were all
# negative. Trigger case: Advertising Agencies, #1 by 1-month perf for 18
# sessions, never picked, because every v3 bucket requires the 6-12 month
# record to agree. The 10 slots are funded from the three worst buckets so
# DAILY_GROUP_CAP (27) and the page budget are unchanged: leaders core
# 11 -> 6, leaders freshness 2 -> 1, accel 3 -> 1, rs_new_high 3 -> 1.
# Emerging (4) and all_green (4) unchanged. New worst-case sum:
# 10+6+1+4+1+1+4 = 27.
#
# v4 -> v5 (2026-12-02, SPRINT EMRG-17, owner delegated the call): rotation
# 10 -> 13, emerging 4 -> 1. Under v4 emerging sorts on the same
# regime_short_long, so its natural top picks were already rotation and its 4
# slots backfilled regime ranks ~11-14 behind an rs_score floor. Measured
# (99 dates, 10 sessions, excess vs the average group, tape split at the median
# SPY efficiency ratio): v4 emerging's new groups -0.55 all / -1.03 chop / -0.08
# trend; the same slots spent on regime ranks 11-14 ~+0.43 / -0.34 / +0.97;
# full selection with rotation 14 + emerging 0 beat v4 in both tapes (-0.05 vs
# -0.15 chop, +0.14 vs -0.06 trend). Emerging kept at 1, not 0, for the same
# reason accel/rs_new_high were kept at 1 in v4: its tags keep flowing for
# evaluation. DAILY_GROUP_CAP unchanged: 13+6+1+1+1+1+4 = 27.
# v6 (2026-12-06, owner sign-off): rs_new_high 1 -> 0, rotation 13 -> 14.
# rs_new_high was negative vs the day's average group at 10 sessions in all
# four analyze_signals.py --compare runs (-1.36, -1.39, -1.39, -1.25), never
# positive. The column and the PWA chip are unchanged; only the bucket stops
# selecting. DAILY_GROUP_CAP unchanged: 14+6+1+1+1+0+4 = 27.
# v7 (2026-12-16, PICKS-SOURCES): adds the stock-level top_rs bucket below. The
# group buckets are unchanged; top_rs adds up to TOP_RS_SLOTS tickers picked by
# stock RS rating from the radar file, whatever their group. 10-year study:
# knowledge/picks-sources-study-2026-12.md.
# v8 (2026-12-17, TOP-RS-FILL): top_rs asks for TOP_RS_REQUEST candidates and keeps the
# TOP_RS_SLOTS best-ranked that pass the screener's $2B floor (v7 filled 17 of 20).
# v9 (2026-12-17, TOP-RS-30): TOP_RS_SLOTS 30 (was 20), TOP_RS_REQUEST 45, TOP_RS_PAGE_CAP 3.
SELECTOR_VERSION = "v10"

# ---------------------------------------------------------------------------
# Daily cap + per-bucket slot split (ADR-007, VP-locked 2026-06-24/25)
# ---------------------------------------------------------------------------

# DAILY_GROUP_CAP — max UNIQUE groups scraped per day (conviction over breadth;
# also bounds ToS exposure). A group qualifying in multiple buckets counts once
# toward this cap but still gets one tagged row per bucket in picks.csv.
# Raised 20 -> 27 (2026-08-24) alongside LEADER_SS_SLOTS 8->11 and the new
# all_green bucket (4 slots) — 27 is the exact worst-case sum of every bucket's
# slots (11+2+4+3+3+4), so a fully-packed day fills every bucket to its promised
# size with no truncation. See GLOBAL_FETCH_CAP below for the page-budget tradeoff
# this implies (owner chose not to raise it to match).
# v4 (2026-12-02): unchanged at 27 — the new rotation bucket's 10 slots were
# taken from leaders/accel/rs_new_high, so the worst-case sum is still exactly
# 27 (10+6+1+4+1+1+4).
DAILY_GROUP_CAP = 27

# Leaders bucket is split into a stable core + a responsive freshness fill.
# LEADER_SS_SLOTS — core slots ranked by sustained_strength (sum of
#   rank_month+rank_quarter+rank_half, lower = stronger mid-timeframe leader).
#   Raised 8 -> 11 (2026-08-24, owner request) to capture more sustained-strength
#   groups in the stable core rather than relying on the smaller freshness/other
#   buckets to surface them.
# LEADER_MC_SLOTS — freshness slots ranked by momentum_confirmed desc among
#   groups NOT already in the core (catches fresh movers the stable core misses).
#   v4 (2026-12-02): core 11 -> 6, freshness 2 -> 1, to fund the rotation
#   bucket. Leaders scored -1.38pp vs the average group at 10 sessions over
#   99 dates (analyze_signals.py --compare), the most slots for the worst result.
LEADER_SS_SLOTS = 6
LEADER_MC_SLOTS = 1

# ROTATION_SLOTS — v4 (2026-12-02), PRIORITY 1; 10 -> 13 in v5 (EMRG-17) (fills first, before leaders).
# The top N groups by regime_short_long desc (short-horizon percentile minus
# long-horizon percentile; positive = strengthening vs its own longer trend).
# No floor of any kind — deliberately the single-variable rule that won the
# 2026-12-02 analyze_signals.py --compare (top10_regime). It is the only bucket
# that can pick a group turning up from a bad 6-12 month record, since every
# other bucket needs the long timeframes (rank_half, rs_score, perf_half/ytd,
# momentum agreement) to agree. Valid range 0..DAILY_GROUP_CAP; 0 disables the
# bucket. Raising it means lowering another bucket's slots or raising
# DAILY_GROUP_CAP (which costs page budget, see GLOBAL_FETCH_CAP).
ROTATION_SLOTS = 14  # 13 -> 14 in v6 (rs_new_high's slot)

# Smaller, earlier/riskier buckets get small allocations (ADR-007 table).
# v4 (2026-12-02): accel 3 -> 1 and rs_new_high 3 -> 1 to fund the rotation
# bucket (both negative vs the average group at 10 sessions over 99 dates).
# Kept at 1 rather than 0 so their tags keep flowing for future evaluation.
# v5 (2026-12-02, EMRG-17): emerging 4 -> 1, its slots moved to rotation
# (emerging backfilled regime ranks ~11-14 and lost to plain top-N by regime).
EMERGING_SLOTS = 1
ACCEL_SLOTS = 1
RS_NH_SLOTS = 0  # 1 -> 0 in v6: never positive in 4 runs; 0 disables the bucket

# ALL_GREEN_SLOTS — 5th bucket (2026-08-24, owner request), lowest priority
# (fills last, after rs_new_high). A group qualifies if it is positive across
# ALL of ALL_GREEN_PERF_COLS below (raw perf, not vs. SPY) — a pure consistency
# screen, no strength/rs floor of its own. Ranked by momentum_score desc: since
# the gate itself already guarantees consistency (positive on all 5 timeframes),
# ranking by raw strength (momentum_score) differentiates within that consistent
# set better than a strength x agreement blend (momentum_confirmed) would, which
# would re-apply a consistency discount the gate has already enforced.
ALL_GREEN_SLOTS = 4

# ALL_GREEN_PERF_COLS — the raw perf_* columns (from snapshots.csv, NOT
# deltas.csv — deltas.csv has no raw perf_* columns, only ranks/deltas) that
# must ALL be > 0 for a group to qualify for the all_green bucket. Matches the
# "Wk / Mo / Qtr / ½yr / YTD all positive" definition used to spec this bucket.
# select_groups() requires these columns to already be present on its input
# DataFrame — main() merges them in from snapshots.csv before calling it.
ALL_GREEN_PERF_COLS = ["perf_week", "perf_month", "perf_quarter", "perf_half", "perf_ytd"]

# ---------------------------------------------------------------------------
# Selector gate thresholds (ADR-007)
# ---------------------------------------------------------------------------

# ANTIFLASH_PCTILE — the anti-flash floor for accel/rs_new_high, expressed as a
# cross-sectional percentile by momentum_score (NOT an absolute cutoff — invariant
# to PERF_RANK_METRICS rescaling). 0.40 = a group must be in today's top 40% by
# momentum_score to qualify. Conservative start; may loosen toward 0.50 after 30+
# days if buckets chronically yield too few groups.
ANTIFLASH_PCTILE = 0.40

# EMERGING_REGIME_FLOOR — emerging primary gate on regime_short_long (mirrors the
# PWA REGIME_THRESHOLD = 0.15; kept as the selector's own named constant so the
# selector is config-free and self-describing per ADR-007).
EMERGING_REGIME_FLOOR = 0.15

# ACCEL_THRESHOLD — accel primary gate on momentum_accel (mirrors the PWA
# ACCEL_STRONG = 0.08).
ACCEL_THRESHOLD = 0.08

# rs_score floors per bucket (anti-flash absolute-strength gate vs SPY). NaN when
# benchmark/snapshots.csv lacks the date → bucket yields 0 groups (correct).
EMERGING_RS_FLOOR = 0.5   # emerging: must already be net-positive vs SPY
ACCEL_RS_FLOOR = 0.5      # accel: reject bottom-of-pack dead-cat flashes
RS_NH_RS_FLOOR = 0.6      # rs_new_high: IBD "true leadership", not a low-base pop

# ---------------------------------------------------------------------------
# Stock-level bucket: top_rs (selector v7, PICKS-SOURCES 2026-12-16)
# ---------------------------------------------------------------------------
# Every other bucket picks GROUPS and scrapes their members, so a leader in an
# unselected industry never reached Picks (2026-12-15: 209 of 248 stocks passing
# the trend template with RS >= 80 were not in Picks). top_rs picks STOCKS: the
# TOP_RS_SLOTS highest RS ratings in the theme radar file (data/themes/
# radar_recent.json, field `rs`, 1-99 vs the radar's ~2,300 $1B+ names), after a
# pre-filter on what that file carries. They are scraped by ticker through the
# same `wide` screener block (same 84 columns, same cap/volume/52w-high base
# filters), so every downstream read (Focus, chips, levels) works unchanged.
# The row's `group` is the stock's own Finviz industry and its grp_* fields are
# that industry's deltas row, so Focus still weighs group strength (demote, not veto).
#
# Since v10 the names come straight from the radar's own Top 30 (theme_radar.stack, same cuts as below) the same evening;
# these constants are the shared definition theme_radar's tests hold it to.
#
# TOP_RS_SLOTS — tickers requested per day. In the 10-year study's lagged replica
#   (50SMA exit, R per trade) top 20 scored +0.25R and top 30 +0.18R, vs -0.04R for
#   the whole gated universe and -0.04R for a random 20. 0 disables the
#   bucket. The screener's base filters drop some (sub-$2B, > 20% off high), so
#   ~10-15 rows land on a typical day. 20 tickers = 1-2 screener pages.
#   v9 (2026-12-17, TOP-RS-30): 30. Round 4 (knowledge/rs-lab-round4-2026-12.md § 3), one position
#   per stock, "both" market: top 20 +0.48R, top 30 +0.46R, top 50 +0.38R; the checklist's 6/6 set
#   grows 240 -> 273 positions at the same R. Ranks past ~30 add almost no RS >= 98 names.
TOP_RS_SLOTS = 30
# TOP_RS_MIN_DOLLAR_VOL_M — pre-filter: radar `dv` (20-day average $ volume, $M/day)
#   at least this. Same floor as the study's trade universe.
TOP_RS_MIN_DOLLAR_VOL_M = 15.0
# TOP_RS_NEAR_HIGH_PCT — pre-filter: radar `h52` (% below the 52-week CLOSING high)
#   no deeper than this. Mirrors the wide block's ta_highlow52w_a20h (which Finviz
#   applies again on intraday highs at scrape time).
TOP_RS_NEAR_HIGH_PCT = 20.0
# TOP_RS_SMA50_BIT — pre-filter: close above its 50-day SMA, read from the radar's
#   trend-template bitmask `ttm` (bit i = criterion i+1 of theme_radar.trend_template;
#   criterion 5 = close > SMA50 -> bit 4 -> 16). Focus excludes names under the 50MA
#   anyway, so this keeps slots for names Focus can show.
TOP_RS_SMA50_BIT = 1 << 4
# PICK_LISTS — the nightly Picks list since selector v10 (PICKS-FROM-LISTS, owner yes 2026-12-29): the Top 30 by RS plus that
#   night's tested lists, all read from the same evening's radar file by collect_picks.select_lists. Key = list_category, value =
#   its label. Mirrored by the PWA's PICK_LISTS (test-enforced); each list's rule = the PWA's SCREEN_TESTED switch of that name.
PICK_LISTS = {
    "top_rs": "Top 30 by RS",
    "w30": "Back over the 30-week",
    "back200": "Crossed 200-day",
    "broke50": "Broke a resisting 50-day",
    "early": "Early leader",
    "won": "Won back half",
    "health3": "Leader health +3",
    "rested": "Rested leg",
    "reclaim": "Off-list reclaim",
}
# LEGACY_BUCKETS — the industry-group buckets. Still collected each night (a missed night can't be refetched) into the history
#   and PICKS_LEGACY_CSV, and shown in Legacy > Old picks; nothing downstream reads them.
LEGACY_BUCKETS = ("rotation", "leaders", "emerging", "accel", "rs_new_high", "all_green")
STOCK_LEVEL_BUCKETS = tuple(PICK_LISTS)


def is_unhooked_row(list_category, selector_version) -> bool:
    """An old-bucket row collected since v10: kept in the history, not part of that day's Picks list."""
    try:
        return list_category in LEGACY_BUCKETS and int(str(selector_version).lstrip("v")) >= 10
    except ValueError:
        return False


TOP_RS_CATEGORY = "top_rs"
# Cuts of the lists whose radar block holds more than the list (= the PWA's: early leader points, LH_WON_*, health score).
LIST_EARLY_POINTS = 5
LIST_WON_HALF, LIST_WON_RS, LIST_WON_SESSIONS = 0.5, 70, (20, 119)
LIST_HEALTH = 3
# LIST_PAGE_CAP — screener pages the list scrape may use (20 rows a page; ~100 names on 2026-12-28 = 5-6 pages). Names past
#   the budget are dropped from the end of PICK_LISTS order, with a warning.
LIST_PAGE_CAP = 15
# LIST_MIN_SHARE — under this share of the names coming back, the run keeps the last list (a blocked scrape).
LIST_MIN_SHARE = 0.8

# ---------------------------------------------------------------------------
# Scrape guardrails (ADR-008 / D11)
# ---------------------------------------------------------------------------

# PAGE_SIZE — rows Finviz returns per screener page (v=151). Used to walk &r=.
PAGE_SIZE = 20

# PAGE_CAP — per-group hard page cap. At 20 rows/page, 2 pages = 40 names.
# Lowered from 15 -> 2 (2026-07-02): historical picks.csv data showed only
# Biotechnology (a structurally oversized Finviz industry, ~100 names/day)
# ever exceeded 40 names — every other group observed stays under 35. The
# wide screener sorts -marketcap desc (screener_config.json), so capping at
# 2 pages keeps the biggest/most-liquid names in an oversized group and drops
# the long tail, trading a few small/mid-cap names for scrape-budget headroom.
PAGE_CAP = 2

# GLOBAL_FETCH_CAP — hard global daily page cap (VP-set 2026-06-25). The job
# scrapes in priority order (leaders first) and STOPS at this many pages, so the
# worst case is bounded regardless of how many names each group has. Revisit once
# live data shows real daily page demand.
GLOBAL_FETCH_CAP = 50

# PAGE_DELAY_S — polite inter-fetch delay (seconds). Set PICKS_PAGE_DELAY=0 in env
# to skip during debugging.
import os as _os
PAGE_DELAY_S = float(_os.environ.get("PICKS_PAGE_DELAY", "3"))

# COLLECTED_AT_CRON_UTC — the collect_picks.yml Cloudflare cron fire time
# (`31 22 * * 1-5` in worker-cron/wrangler.toml), UTC HH:MM:SS. Used only by
# ensure_picks_csv()'s one-time collected_at backfill migration to approximate
# a historical run timestamp for rows scraped before the column existed — the
# real per-run collected_at (main()) always overrides this for new rows.
# Keep in sync with worker-cron/wrangler.toml if that cron ever changes; a
# stale value here only affects the cosmetic backfilled timestamp on old rows.
COLLECTED_AT_CRON_UTC = "22:31:00"

# ---------------------------------------------------------------------------
# picks.csv schema
# ---------------------------------------------------------------------------

# Leading identity columns (lowercase `ticker` is the dedup-key copy of the
# Finviz "Ticker" column; both are kept intentionally — the leading column is the
# stable join key, the 84-col block is the verbatim scrape).
#
# collected_at — ISO 8601 UTC run timestamp, same value for every row in a run
# (mirrors snapshots.csv's collected_at). NOT part of the uniqueness key
# (date, list_category, ticker) — a same-day re-run just carries the newer
# timestamp forward via write_picks()'s last-write-wins batch dedup. Added
# Phase 3e; pre-existing rows are backfilled by ensure_picks_csv() with an
# approximation of the collect_picks.yml cron fire time (see that function's
# docstring), not left blank, since the cron schedule is a known constant.
PICKS_LEAD_COLS = ["date", "collected_at", "list_category", "selector_version", "group", "ticker"]

# grp_* group-metric snapshot columns (19) — frozen at selection time so Phase-4
# attribution never re-derives from deltas.csv (ADR-007/008 § grp_* spec).
# Renaming/removing any of these is effectively one-way once data flows; ADDING
# one later is a two-way-door superset migration. Order is sticky.
PICKS_GRP_COLS = [
    "grp_rank_basis",            # sustained_strength | freshness_fill | <category>
    "grp_category_rank",         # within-bucket rank among qualifying candidates
    "grp_sum_mid_rank",          # rank_month + rank_quarter + rank_half
    "grp_rank_month",
    "grp_rank_quarter",
    "grp_rank_half",
    "grp_momentum_confirmed",
    "grp_momentum_score",
    "grp_momentum_score_pctile",  # computed cross-sectionally; the anti-flash floor value
    "grp_momentum_accel",
    "grp_momentum_weighted_mid",  # rejected-alt, stored for Phase-4 head-to-head
    "grp_rank_agreement",         # rejected-alt, stored for Phase-4 head-to-head
    "grp_regime_short_long",
    "grp_rs_score",
    "grp_rs_agreement",
    "grp_rs_confirmed",           # rejected leaders metric, stored for Phase-4
    "grp_rs_accel",
    "grp_rs_new_high",
    "grp_rs_slope",
]

# METRICS_COLS — 5 backend-derived columns appended AFTER grp_* (Phase 3a, ADR-008).
# Deterministic transforms of already-stored Finviz columns; computed at write time in
# collect_picks.py. No selector_version bump needed. Adding one later is a two-way-door
# superset migration (ensure_picks_csv pattern). Renaming/removing is one-way once data flows.
# NOTE (2026-09-02): these all need either a cross-row or a multi-day comparison that a single
# client row can't do (stage2 excepted — it's grandfathered). A NEW pure single-row transform of
# already-stored Finviz columns (e.g. a config-dependent MA-bunching flag) does NOT belong here —
# compute it client-side at render/analysis time, per `.claude/rules/data-pipeline.md`
# § Schema changes to ground-truth CSVs (Pre-Power of 3 was moved out for exactly this reason).
# Triple-documented: here, README § Configurable parameters, CLAUDE.md § Picks pipeline.
METRICS_COLS = [
    "atr_ext_50",      # (price − sma50_price) / ATR; ATR multiples from 50MA (CEO "rubber-band")
    "risk_20ma_pct",   # (price − sma20_price) / price; fraction at risk to 20MA stop
    "risk_50ma_pct",   # (price − sma50_price) / price; fraction at risk to 50MA stop
    "range_atr",       # (High − Low) / ATR; day-tightness proxy (C1)
    "stage2",          # 1 if price>50MA AND 50MA>200MA; 0 otherwise; NaN if SMAs absent
]

# TRAILING_COLS — 3 compression-spine columns (Effort B / issue #379, B-2) derived from a
# ticker's TRAILING available bars, NOT a per-row transform like METRICS_COLS. Computed at
# write time (collect_picks.compute_trailing_setup) over the full picks.csv log and populated
# only on the max-date (picks_latest) rows the PWA actually reads — older rows carry "" by
# design. picks.csv history is gappy per-ticker, so these are the last N AVAILABLE daily bars,
# not N guaranteed-consecutive trading days; the PWA labels the tight-range read honestly
# ("tightest range, last 7 bars"), never "NR7" (owner decision 2026-08-31, doc §5.7/§10.4).
# Facts→flags / judgments→shown-values (doc §4.0): tight_range_7 is a FACT (which bar is
# narrowest), the two *_spark series are SHOWN values, no invented threshold anywhere.
# Adding one later is a two-way-door superset migration (ensure_picks_csv pattern).
# Triple-documented: here, README § Configurable parameters, CLAUDE.md § Picks pipeline.
TRAILING_COLS = [
    "tight_range_7",    # 1 if today's High−Low is the narrowest over the last TIGHT_RANGE_WINDOW
                        #   available bars (incl. today); 0 if not; "" if fewer bars exist
    "range_atr_spark",  # pipe-joined last ≤SPARK_WINDOW range_atr values, oldest→newest (sparkline)
    "atr_spark",        # pipe-joined last ≤SPARK_WINDOW ATR values, oldest→newest (sparkline)
    "relvol_spark",     # pipe-joined last ≤SPARK_WINDOW Rel Volume values, oldest→newest (B-3,
                        #   issue #379): the volume dry-up surface — a SHOWN trend, never a
                        #   threshold (doc §4.0, §5.2). Owner-named as the strongest/cheapest VCP
                        #   sub-signal; the trader reads whether volume is drying up as the range
                        #   tightens. Same trailing-window/graceful-degrade rules as the two above.
]

# TIGHT_RANGE_WINDOW — number of trailing AVAILABLE daily bars (incl. today) the tight-range
# fact is evaluated over. Owner: "last 7 bars." A window, not a threshold (doc §4.0) — it
# selects which bars to compare, it does not gate a continuous quantity into a verdict.
TIGHT_RANGE_WINDOW = 7
# SPARK_WINDOW — max points in the range_atr / ATR sparklines (oldest→newest, trailing).
SPARK_WINDOW = 10
# SPARK_MIN_BARS — minimum available bars before a sparkline is emitted at all; below this the
# series column is "" (per-name graceful degradation, doc §3). A too-short line reads as noise.
SPARK_MIN_BARS = 3
# PRICE_HISTORY_COLS — raw daily-close history fetched from Yahoo per ticker at write time
# (scripts/price_history.py), NOT derived from picks.csv (whose per-ticker history is too gappy:
# ~33% of a day's tickers have a row 3 sessions back). Owner-approved schema addition
# 2026-12-02 for the locked 3-up burst rule (R2, knowledge/swing-style-rulings.md).
# Stores observed closes only; the burst thresholds are applied client-side (docs/index.html
# BURST_* constants) so retuning them never needs a re-migration. Populated on each run's new
# rows and kept on them afterwards (raw observed data, unlike TRAILING_COLS which are
# max-date-only); rows written before 2026-12-02 stay "". "" also means "fetch failed/stale"
# → the PWA applies no burst penalty. Triple-documented: here, README § Configurable
# parameters, scripts/CLAUDE.md § Picks pipeline.
PRICE_HISTORY_COLS = [
    "close_spark",  # pipe-joined last ≤CLOSE_SPARK_BARS (6) daily closes, oldest→newest,
                    #   ending on the row's date; "" if Yahoo failed or had no bar for that date
]

# NOTE: POWER_OF_3_ATR_MULT lives in the PWA (docs/index.html), NOT here. The Pre-Power of 3
# MA-bunching chip is a pure single-row function of already-stored Price/ATR/SMA20/SMA50 and is
# config-dependent, so it's computed client-side at render time — never persisted to picks.csv.
# See `.claude/rules/data-pipeline.md` § Schema changes to ground-truth CSVs.


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text())


def finviz_cols(config: dict = None) -> list:
    """Ordered 84 Finviz column labels (from screener_config.json `wide.columns`)."""
    config = config or load_config()
    return [c["label"] for c in config["wide"]["columns"]]


def picks_columns(config: dict = None) -> list:
    """Full ordered picks.csv header: lead (6) + Finviz (84) + grp_* (19) + metrics (5)
    + trailing (4) + price history (1) = 119."""
    return (PICKS_LEAD_COLS + finviz_cols(config) + PICKS_GRP_COLS + METRICS_COLS
            + TRAILING_COLS + PRICE_HISTORY_COLS)
