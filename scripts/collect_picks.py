"""
collect_picks.py — daily Stage-2 stock-picks scraper.

Pipeline (Phase 2 of planning/stock-picks-from-leading-groups.md):
  1. select_groups(deltas_df) — pure, no Finviz: read the latest
     data/industries/deltas.csv → leaders / emerging / accel / rs_new_high
     groups (≤ DAILY_GROUP_CAP unique), each tagged with a grp_* metric snapshot.
  2. For each selected group (priority order), paginate the Finviz screener
     (v=151 wide net, &r= walk) until an empty/short page or PAGE_CAP, stopping
     entirely at GLOBAL_FETCH_CAP pages.
  3. Append one row per (stock × list_category) to the monthly picks history
     (data/picks/history/picks_YYYY-MM.csv, via scripts/picks_store.py)
     (dedup key (date, list_category, ticker); last-write-wins per date).
  4. Rewrite data/picks/picks_latest.csv (max-date slice → the PWA fetches this).
  5. Flip validated=true on groups that returned rows (G4).

Like collect.py, this MUST run on GitHub Actions (Azure IPs) — Cloudflare blocks
the headless scrape from Google Cloud IPs used in the cloud Claude env.

select_groups and the row-building / pagination helpers are pure and fully
unit-tested in tests/test_collect_picks.py (no Finviz access needed).

Required reading before editing: ADR-007 (selector policy) and ADR-008
(collection architecture) in knowledge/decisions/.
"""

import argparse
import csv
import math
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import picks_config as pc
import picks_store
from picks_config import (
    SELECTOR_VERSION,
    DAILY_GROUP_CAP,
    LEADER_SS_SLOTS,
    ROTATION_SLOTS,
    LEADER_MC_SLOTS,
    EMERGING_SLOTS,
    ACCEL_SLOTS,
    RS_NH_SLOTS,
    ALL_GREEN_SLOTS,
    ALL_GREEN_PERF_COLS,
    ANTIFLASH_PCTILE,
    EMERGING_REGIME_FLOOR,
    ACCEL_THRESHOLD,
    EMERGING_RS_FLOOR,
    ACCEL_RS_FLOOR,
    RS_NH_RS_FLOOR,
    PAGE_SIZE,
    PAGE_CAP,
    GLOBAL_FETCH_CAP,
    PAGE_DELAY_S,
    TOP_RS_CATEGORY,
)
from picks_metrics import METRICS_COLS, compute_metrics_row, compute_trailing_setup
from price_history import (ATRP_JSON_NAME, RMVP_JSON_NAME, TREND_JSON_NAME, fetch_price_reads, merge_rs_dvol,
                           radar_rs_by_ticker, template_streak_by_ticker, write_atrp_json, write_rmvp_json, write_trend_json)
# Inherit the pure scrape/url/parse helpers from the Phase-1 probe — no need to
# rewrite them. They are import-safe (Playwright is imported inside probe main()).
from probe_picks import (slugify_industry, _build_url, _parse_table, SCREENER_READY_SELECTOR,
                         SCREENER_READY_STATE, SCREENER_BASE)

BASE_DIR = Path(__file__).parent.parent
DELTAS_CSV = BASE_DIR / "data" / "industries" / "deltas.csv"
RADAR_JSON = BASE_DIR / "data" / "themes" / "radar_recent.json"  # top_rs source (v7)
SNAPSHOTS_CSV = BASE_DIR / "data" / "industries" / "snapshots.csv"

# Top-40% floor means percentile rank >= (1 - ANTIFLASH_PCTILE).
_PCTILE_CUTOFF = 1.0 - ANTIFLASH_PCTILE

# Ticker-corruption guard (added after the 2026-07-15 incident where a Finviz
# markup change made every scraped Ticker cell read as "<first-letter><real
# ticker>", e.g. "HSBC" -> "HHSBC"). A real day's ticker list naturally has a
# small rate of tickers whose first two letters coincide (AA, EE, MMM, ...);
# measured baseline across 10 real trading days (2026-06-25 .. 2026-07-14) was
# 1-4%. 25% gives wide headroom above that noise while still catching this
# corruption class (which hits ~100% of rows) long before it reaches CSV.
TICKER_DUP_RATE_MAX = 0.25

# Single-char-ticker guard (issue #252 — the 2026-07-16 corruption where every
# scraped Ticker read as a single avatar letter, which ticker_dup_rate() is blind
# to because a 1-char string has no duplicated PAIR). A real day carries a few
# genuine 1-char tickers (C, F, V, A, ...): measured baseline 2026-07-09..07-15
# was ~1.3-1.4%. 30% sits far above that noise and far below the ~100% a fully
# corrupted run shows, giving clean separation.
TICKER_SHORT_RATE_MAX = 0.30

# Header-drift guard (PICKS-2-HDR). build_pick_rows maps scraped cells by the
# config's 84 header labels (stock.get(col, "")) — if Finviz renames a label so
# it no longer matches screener_config.json, every affected column writes BLANK
# silently onto the irreplaceable capture. Policy is tiered, because aborting
# the whole day over one renamed column would trade bounded column loss for
# total loss of that day's list:
#   - "Ticker" missing, or > HEADER_MISSING_ABORT_FRAC of expected labels
#     missing → the parse itself is untrustworthy → abort BEFORE write (exit 1,
#     CI red, debug HTML uploads).
#   - any smaller drift → WRITE the partial capture (most columns intact),
#     print the missing labels loudly, then exit 1 AFTER the write so CI still
#     goes red and a human fixes screener_config.json before the next run.
# 0.10 of 84 labels ≈ 8 columns: enough headroom that a cosmetic single-label
# rename never nukes a day, low enough that a structural table change does.
HEADER_MISSING_ABORT_FRAC = 0.10


def _f(val):
    """Format a value for CSV: NaN/None → '' (mirrors compute_deltas._fmt)."""
    if val is None:
        return ""
    if isinstance(val, float) and math.isnan(val):
        return ""
    return val


# ---------------------------------------------------------------------------
# Group selection (pure — fully testable against deltas.csv)
# ---------------------------------------------------------------------------

def _grp_snapshot(row, basis, category_rank, pctile):
    """Build the 19 grp_* snapshot fields for one group×category selection."""
    sum_mid = row["rank_month"] + row["rank_quarter"] + row["rank_half"]
    return {
        "grp_rank_basis": basis,
        "grp_category_rank": category_rank,
        "grp_sum_mid_rank": sum_mid,
        "grp_rank_month": row["rank_month"],
        "grp_rank_quarter": row["rank_quarter"],
        "grp_rank_half": row["rank_half"],
        "grp_momentum_confirmed": row.get("momentum_confirmed"),
        "grp_momentum_score": row.get("momentum_score"),
        "grp_momentum_score_pctile": pctile,
        "grp_momentum_accel": row.get("momentum_accel"),
        "grp_momentum_weighted_mid": row.get("momentum_weighted_mid"),
        "grp_rank_agreement": row.get("rank_agreement"),
        "grp_regime_short_long": row.get("regime_short_long"),
        "grp_rs_score": row.get("rs_score"),
        "grp_rs_agreement": row.get("rs_agreement"),
        "grp_rs_confirmed": row.get("rs_confirmed"),
        "grp_rs_accel": row.get("rs_accel"),
        "grp_rs_new_high": row.get("rs_new_high"),
        "grp_rs_slope": row.get("rs_slope"),
    }


def select_groups(deltas_df: pd.DataFrame) -> list:
    """Select leading groups for the latest date in deltas_df.

    Returns a list of selection dicts, one per (group × list_category), each with:
      group, list_category, selector_version, priority, + 19 grp_* fields.

    A group qualifying in multiple buckets is tagged once per bucket it qualifies
    for within that bucket's natural top-N (attribution is preserved — you can see
    a group is e.g. both a leader and accelerating), but only the FIRST time a
    group is added does it consume one of the bucket's N slots. If a bucket's
    natural top-N contains fewer than N groups that are new-to-today's-selection,
    the bucket keeps walking its ranked candidate list past rank N — skipping
    already-selected groups without tagging them there — until it has added N new
    groups or exhausted its qualifying pool. This is what backfill means below:
    duplicate groups no longer shrink a bucket's effective new-group yield (v2,
    see ADR-007 amendment). Applies to emerging/accel/rs_new_high; leaders' own
    freshness-fill sub-bucket already excludes the core 11 by construction.

    Priority order (v4): rotation -> leaders -> emerging -> accel ->
    rs_new_high -> all_green. rotation (top ROTATION_SLOTS by
    regime_short_long, no floor) fills first and uses the same backfill helper.

    Buckets are filled in priority order; a 0-group bucket is normal (e.g.
    momentum_accel is NaN until 11 sessions exist) — fill from the next priority,
    total unique groups stays ≤ DAILY_GROUP_CAP, never error.

    NOTE on the all_green bucket (5th, lowest priority): it needs the raw
    perf_week/perf_month/perf_quarter/perf_half/perf_ytd columns, which live in
    snapshots.csv, NOT deltas.csv (deltas.csv only has ranks/deltas, never raw
    perf). Callers must merge those columns onto deltas_df before calling this
    function — main() does this from snapshots.csv; a deltas_df missing them
    makes all_green silently yield 0 groups rather than erroring (same
    graceful-degrade posture as every other bucket's NaN handling).

    Pure: no Finviz access. Replayable over any historical date in deltas.csv
    (+ snapshots.csv for all_green).
    """
    if deltas_df is None or len(deltas_df) == 0:
        return []

    latest = deltas_df[deltas_df["date"] == deltas_df["date"].max()].copy()
    if len(latest) == 0:
        return []

    # Cross-sectional momentum_score percentile (anti-flash floor). rank(pct=True)
    # gives 0..1; the top 40% are pctile >= 0.60. Invariant to formula rescaling.
    latest["_mpctile"] = latest["momentum_score"].rank(pct=True, ascending=True)
    pctile_by_group = dict(zip(latest["name"], latest["_mpctile"]))

    selections = []          # output rows (group × category)
    unique_groups = []       # ordered unique groups (counts toward the cap)

    def have_room_for_new() -> bool:
        return len(unique_groups) < DAILY_GROUP_CAP

    def add(name, category, basis, category_rank):
        """Add a tagged selection row. New groups consume a unique slot/cap."""
        is_new = name not in unique_groups
        if is_new and not have_room_for_new():
            return False
        if is_new:
            unique_groups.append(name)
        row = latest[latest["name"] == name].iloc[0]
        snap = _grp_snapshot(row, basis, category_rank, pctile_by_group.get(name))
        selections.append({
            "group": name,
            "list_category": category,
            "selector_version": SELECTOR_VERSION,
            "priority": len(selections) + 1,
            **snap,
        })
        return True

    def add_bucket_with_backfill(sorted_names, category, slots):
        """Tag a bucket's natural top-`slots` (attribution, dup or not), then
        backfill past rank `slots` — skipping already-selected groups — until
        `slots` NEW groups have been added or the candidate pool runs out."""
        new_count = 0
        for rank, name in enumerate(sorted_names, start=1):
            is_new = name not in unique_groups
            if rank <= slots:
                added = add(name, category, category, rank)
                if is_new and added:
                    new_count += 1
            else:
                if new_count >= slots:
                    break
                if not is_new:
                    continue
                if add(name, category, category, rank):
                    new_count += 1
                else:
                    break  # DAILY_GROUP_CAP hit — no point scanning for more new

    # ---- Priority 1: rotation (v4) — top ROTATION_SLOTS by regime_short_long,
    # no floor. Fills first so the evidence-backed bucket is never squeezed out
    # by the page budget; groups it takes are still tagged by leaders/emerging/
    # etc. when they rank there (overlap = conviction, ADR-007 attribution).
    rotation = latest.dropna(subset=["regime_short_long"]).sort_values(
        "regime_short_long", ascending=False
    )
    add_bucket_with_backfill(list(rotation["name"]), "rotation", ROTATION_SLOTS)

    # ---- Priority 2: leaders (LEADER_SS_SLOTS sustained_strength + LEADER_MC_SLOTS momentum_confirmed) ----
    latest["_sum_mid"] = (
        latest["rank_month"] + latest["rank_quarter"] + latest["rank_half"]
    )
    ss_ranked = latest.dropna(subset=["_sum_mid"]).sort_values("_sum_mid", ascending=True)
    core_names = list(ss_ranked["name"].head(LEADER_SS_SLOTS))
    for i, name in enumerate(core_names, start=1):
        add(name, "leaders", "sustained_strength", i)

    # Freshness fills: momentum_confirmed desc among groups NOT in the leaders core.
    fresh_pool = latest[~latest["name"].isin(core_names)].dropna(
        subset=["momentum_confirmed"]
    ).sort_values("momentum_confirmed", ascending=False)
    for i, name in enumerate(list(fresh_pool["name"].head(LEADER_MC_SLOTS)), start=1):
        add(name, "leaders", "freshness_fill", i)

    # ---- Priority 3: emerging ----
    emerging = latest[
        (latest["regime_short_long"] > EMERGING_REGIME_FLOOR)
        & (latest["rs_score"] > EMERGING_RS_FLOOR)
    ].sort_values("regime_short_long", ascending=False)
    add_bucket_with_backfill(list(emerging["name"]), "emerging", EMERGING_SLOTS)

    # ---- Priority 4: accel ----
    accel = latest[
        (latest["momentum_accel"] > ACCEL_THRESHOLD)
        & (latest["_mpctile"] >= _PCTILE_CUTOFF)
        & (latest["rs_score"] > ACCEL_RS_FLOOR)
    ].sort_values("momentum_accel", ascending=False)
    add_bucket_with_backfill(list(accel["name"]), "accel", ACCEL_SLOTS)

    # ---- Priority 5: rs_new_high ----
    rs_nh = latest[
        (latest["rs_new_high"] == 1)
        & (latest["rs_score"] >= RS_NH_RS_FLOOR)
        & (latest["_mpctile"] >= _PCTILE_CUTOFF)
    ].sort_values("rs_slope", ascending=False)
    add_bucket_with_backfill(list(rs_nh["name"]), "rs_new_high", RS_NH_SLOTS)

    # ---- Priority 6: all_green (perf positive on every ALL_GREEN_PERF_COLS
    # timeframe — a pure consistency screen, no rs/strength floor of its own).
    # Lowest priority: fills last, so a group also qualifying for a
    # higher-priority bucket is claimed there first (intentional — higher-
    # conviction buckets get first pick). Requires perf_* columns merged in by
    # the caller (see docstring); missing columns degrade to 0 groups, not an
    # error, same as every other bucket's NaN handling.
    if all(c in latest.columns for c in ALL_GREEN_PERF_COLS):
        green_mask = pd.Series(True, index=latest.index)
        for col in ALL_GREEN_PERF_COLS:
            green_mask &= latest[col] > 0
        all_green = latest[green_mask].sort_values("momentum_score", ascending=False)
    else:
        all_green = latest.iloc[0:0]
    add_bucket_with_backfill(list(all_green["name"]), "all_green", ALL_GREEN_SLOTS)

    return selections


def selection_summary(selections: list) -> dict:
    """Per-bucket counts for the run summary (empty buckets are expected, G2)."""
    counts = {"rotation": 0, "leaders": 0, "emerging": 0, "accel": 0, "rs_new_high": 0, "all_green": 0}
    for s in selections:
        counts[s["list_category"]] = counts.get(s["list_category"], 0) + 1
    unique = len({s["group"] for s in selections})
    return {"by_category": counts, "unique_groups": unique, "total_rows": len(selections)}


# ---------------------------------------------------------------------------
# The Picks list (selector v10, PICKS-FROM-LISTS; lists and cuts in picks_config)
# ---------------------------------------------------------------------------

def select_lists(radar: dict) -> dict:
    """PURE. {list_category: [tickers]} for every PICK_LISTS list with a name tonight, from the radar file. A block dated before
    the radar's last session is a list that didn't build: left out. Order inside a list = the radar's (Top 30: by RS)."""
    last = (radar.get("dates") or [None])[-1]

    def block(k):
        b = radar.get(k) or {}
        return b if last and b.get("date") == last else {}

    lh, cc = block("leader_health").get("items") or {}, block("character")
    lo, hi = pc.LIST_WON_SESSIONS
    out = {
        "top_rs": list(block("stack").get("names") or {}),
        "w30": list(cc.get("w30") or {}),
        "back200": [t for t, v in (block("fallen").get("items") or {}).items() if v.get("ma200")],
        "broke50": list(cc.get("broke") or {}),
        "early": [t for t, v in (block("emergence").get("items") or {}).items() if (v.get("p") or 0) >= pc.LIST_EARLY_POINTS],
        "won": [t for t, v in lh.items() if (v.get("won") or 0) >= pc.LIST_WON_HALF and (v.get("rs") or 0) >= pc.LIST_WON_RS
                and lo <= v["ses"] <= hi],
        "health3": [t for t, v in lh.items() if (v.get("sc") or 0) >= pc.LIST_HEALTH],
        "rested": [t for t, v in (block("rested").get("items") or {}).items() if v.get("st") != "running"],
        "reclaim": list(block("reclaims").get("items") or {}),
    }
    return {k: out[k] for k in pc.PICK_LISTS if out[k]}


def build_list_rows(date_str, collected_at, lists: dict, scraped_rows: list, finviz_cols, deltas_latest) -> list:
    """PURE. One picks row per (list, ticker) that came back. group = the stock's own industry, grp_* = that industry's deltas
    row (grp_rank_basis 'list', grp_category_rank = its place on the list)."""
    by_name = {r["name"]: r for r in deltas_latest.to_dict("records")} if deltas_latest is not None and len(deltas_latest) else {}
    stocks = {s["Ticker"]: s for s in scraped_rows if s.get("Ticker")}
    out = []
    for cat, tickers in lists.items():
        for k, t in enumerate(tickers, 1):
            s = stocks.get(t)
            if s is None:
                continue
            group = s.get("Industry", "") or ""
            sel = {"list_category": cat, "selector_version": SELECTOR_VERSION, "group": group}
            sel.update(_grp_snapshot(by_name[group], "list", k, None) if group in by_name
                       else {"grp_rank_basis": "list", "grp_category_rank": k})
            out.extend(build_pick_rows(date_str, collected_at, [sel], [s], finviz_cols))
    return out


def build_ticker_list_url(config: dict, tickers: list, offset: int = 1, block: str = "wide") -> str:
    """A screener block filtered to a ticker list with `t=` instead of an industry. offset = &r= (1-based).
    `held` = the same 84 columns with no base filters: a stock on a tested list stays whatever its size."""
    wide = config[block]
    url = (f"{SCREENER_BASE}?v={wide['v']}&t={','.join(tickers)}"
           f"&f={','.join(wide['base_filters'])}&ft={wide['ft']}&o={wide['sort']}"
           f"&c={','.join(str(c['id']) for c in wide['columns'])}&r={offset}")
    return url


# ---------------------------------------------------------------------------
# Pagination (pure — fetch_fn abstracts the network for testing)
# ---------------------------------------------------------------------------

def paginate_group(fetch_fn, ind_slug, page_cap=PAGE_CAP, max_pages=PAGE_CAP):
    """Walk &r= pages for one slug. fetch_fn(slug, offset) -> (header, rows).

    Stops at: an empty page, a short (< PAGE_SIZE) page, page_cap, or max_pages
    (the remaining global budget). Returns (header, all_rows, pages_used).
    A wrong slug returns HTTP 200 with an empty table → header == [] → 0 rows,
    surfaced by the caller as a suspect slug (G4: do NOT rely on HTTP status).
    """
    all_rows = []
    header = []
    offset = 1
    pages_used = 0
    limit = min(page_cap, max_pages)
    while pages_used < limit:
        hdrs, rows = fetch_fn(ind_slug, offset)
        pages_used += 1
        if pages_used == 1:
            header = hdrs
            if not hdrs:
                break  # wrong slug / 0 results (empty table, HTTP 200)
        if not rows:
            break
        all_rows.extend(rows)
        if len(rows) < PAGE_SIZE:
            break
        offset += PAGE_SIZE
    return header, all_rows, pages_used


# TOP_RS_STALE_WINDOW — how many of the latest picks dates (today included) `top_rs_days20` counts a
# ticker's Top RS appearances over. The PWA's "stale" check (TOP_RS_CHECK_STALE_DAYS, 17 of these 20)
# reads the count from data/picks/trend_latest.json (`top_rs_days20`). Derived JSON only; no CSV column.
TOP_RS_STALE_WINDOW = 20


def top_rs_days_in_window(rows, date_str, window=TOP_RS_STALE_WINDOW, category=TOP_RS_CATEGORY):
    """PURE. rows = iterable of (date, list_category, ticker) from the picks history (any order) →
    {ticker: n} for the tickers on the `category` list on `date_str`, where n = the number of the last
    `window` picks dates (the distinct dates <= date_str that exist in the history, `date_str` included)
    on which the ticker was on that list. Counts dates, not rows, so a ticker repeated in one date counts once."""
    rows = list(rows)
    dates = sorted({d for d, _c, _t in rows if d <= date_str} | {date_str})[-window:]
    keep = set(dates)
    seen = {}
    for d, c, t in rows:
        if c == category and d in keep and t:
            seen.setdefault(t, set()).add(d)
    return {t: len(seen[t]) for t in seen if date_str in seen[t]}


def top_rs_days_from_history(history_dir, date_str):
    """Reads the picks history (picks_store only) → top_rs_days_in_window. {} when unreadable."""
    try:
        df = picks_store.load_history_df(history_dir, usecols=["date", "list_category", "ticker"])
        rows = zip(df["date"].astype(str), df["list_category"].astype(str), df["ticker"].astype(str))
        return top_rs_days_in_window(rows, date_str)
    except Exception as exc:  # derived fact only: never fatal to the picks run
        print(f"  [warn] top_rs_days20 failed: {exc}")
        return {}


def load_radar(path=None) -> "dict | None":
    """The radar file (top_rs source), or None when missing/unreadable (bucket skipped)."""
    import json
    path = RADAR_JSON if path is None else path
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def scrape_selected_groups(fetch_fn, groups, global_cap=GLOBAL_FETCH_CAP,
                           delay_fn=None):
    """Scrape unique groups in priority order, stopping at global_cap pages.

    groups: ordered unique group names (priority order). Returns
    (results, pages_used, skipped) where results maps group -> (header, rows)
    and skipped lists groups not reached because the global cap was hit.
    """
    results = {}
    skipped = []
    pages_used = 0
    for g in groups:
        if pages_used >= global_cap:
            skipped.append(g)
            continue
        remaining = global_cap - pages_used
        header, rows, used = paginate_group(
            fetch_fn, slugify_industry(g), max_pages=remaining
        )
        pages_used += used
        results[g] = (header, rows)
        if delay_fn is not None:
            delay_fn()
    return results, pages_used, skipped


# ---------------------------------------------------------------------------
# Row building + CSV append (pure)
# ---------------------------------------------------------------------------

def build_pick_rows(date_str, collected_at, selections_for_group, scraped_rows, finviz_cols):
    """Expand one group's scraped stock rows × its category tags → picks rows.

    selections_for_group: the selection dicts whose group == this group (1 per
    category the group qualified in). Each scraped stock row produces one picks
    row per category tag, carrying that category's grp_* snapshot + computed metrics.

    collected_at: single run-wide UTC timestamp (see main()), stamped identically
    on every row this run produces.
    """
    out = []
    for stock in scraped_rows:
        ticker = stock.get("Ticker", "")
        if not ticker:
            continue
        finviz_part = {col: stock.get(col, "") for col in finviz_cols}
        # Compute Phase-3a backend metrics from the scraped Finviz columns.
        metrics = compute_metrics_row(stock)
        for sel in selections_for_group:
            row = {
                "date": date_str,
                "collected_at": collected_at,
                "list_category": sel["list_category"],
                "selector_version": sel["selector_version"],
                "group": sel["group"],
                "ticker": ticker,
            }
            row.update(finviz_part)
            for col in pc.PICKS_GRP_COLS:
                row[col] = _f(sel.get(col))
            for col in METRICS_COLS:
                row[col] = _f(metrics.get(col))
            out.append(row)
    return out


def build_run_rows(date_str, collected_at, ordered_groups, results, selections, finviz_cols):
    """Expand one run's scrape results into picks rows + validation bookkeeping.

    Pure (no Finviz, no I/O). Returns (all_new_rows, validated_groups,
    suspect_slugs):
      - all_new_rows: every (stock × category) picks row across all groups.
      - validated_groups: set of groups that returned >= 1 row (G4 flip set).
      - suspect_slugs: groups that scraped but returned 0 rows (wrong slug or
        block) — surfaced in the run summary.

    `validated_groups` empty after this means the whole scrape came back empty,
    which the caller treats as a failed/blocked run (see the empty-scrape guard
    in main()).
    """
    all_new_rows = []
    validated_groups = set()
    suspect_slugs = []
    for g in ordered_groups:
        if g not in results:
            continue
        _header, rows = results[g]
        if not rows:
            suspect_slugs.append(g)
            continue
        validated_groups.add(g)
        group_sels = [s for s in selections if s["group"] == g]
        all_new_rows.extend(build_pick_rows(date_str, collected_at, group_sels, rows, finviz_cols))
    return all_new_rows, validated_groups, suspect_slugs


def missing_header_labels(results, expected_cols):
    """Union of expected Finviz labels absent from every scraped group header.

    results: {group: (header, rows)} from scrape_selected_groups. Only groups
    that returned rows are considered (an empty header just means a wrong slug /
    empty table, which the suspect-slug path already surfaces). A label counts
    as missing only if NO group's header contains it — all groups share one
    &c= column list, so a label present anywhere proves the config still maps.
    Returns a sorted list; [] when nothing usable was scraped.
    """
    seen = set()
    any_rows = False
    for _g, (header, rows) in results.items():
        if rows:
            any_rows = True
            seen.update(header)
    if not any_rows:
        return []
    return sorted(set(expected_cols) - seen)


def header_check_action(missing, expected_n):
    """Tiered policy for header drift: 'ok' | 'warn' | 'abort' (pure).

    'abort': Ticker missing (rows would be unkeyed) or more than
    HEADER_MISSING_ABORT_FRAC of the expected labels missing — the parse is
    untrustworthy, do not write. 'warn': some labels missing but the capture is
    mostly intact — write it, but exit non-zero after so CI goes red.
    """
    if not missing:
        return "ok"
    if "Ticker" in missing or len(missing) > HEADER_MISSING_ABORT_FRAC * expected_n:
        return "abort"
    return "warn"


def ticker_dup_rate(rows):
    """Fraction of rows whose ticker's first two characters are identical.

    Pure/testable signature-detector for the 2026-07-15 corruption class (see
    TICKER_DUP_RATE_MAX above). Returns 0.0 for an empty list.
    """
    if not rows:
        return 0.0
    dup = sum(1 for r in rows if len(r.get("ticker", "")) >= 2 and r["ticker"][0] == r["ticker"][1])
    return dup / len(rows)


def single_char_ticker_rate(rows):
    """Fraction of rows whose ticker is a single character.

    Complements ticker_dup_rate() (issue #252): catches the 2026-07-16
    corruption class where the parser returned only the avatar's leading letter,
    which the pair-duplication check misses (len<2). Returns 0.0 for empty input.
    """
    if not rows:
        return 0.0
    short = sum(1 for r in rows if len(r.get("ticker", "")) == 1)
    return short / len(rows)


def _read_rows(csv_path):
    if not csv_path.exists():
        return []
    with open(csv_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def is_list_row(r: dict) -> bool:
    """PURE. A row of the Picks list (PICK_LISTS), not of the old industry buckets."""
    return r.get("list_category") in pc.PICK_LISTS


def write_picks(history_dir, latest_csv, new_rows, date_str, columns, mine=lambda r: True):
    """Add new_rows to the monthly picks history (evicting existing rows for date_str
    first; last-write-wins per (date, list_category, ticker)), then rewrite
    picks_latest.csv with the max-date slice. Returns (appended, latest_count).

    `mine` = which rows this run owns (PICKS-FROM-LISTS: the evening list run and the legacy bucket run each evict, and slice
    their latest file from, only their own list_category values).

    The whole history is still READ (compute_trailing_setup needs each ticker's last
    bars, which can sit in an earlier month), but only the month(s) that changed are
    REWRITTEN: date_str's month, plus the max date's month if that differs (a --date
    backfill into an older month). See scripts/picks_store.py (PICKS-CSV-SIZE, #455).
    """
    existing = picks_store.read_history_rows(history_dir)
    kept = [r for r in existing if r.get("date") != date_str or not mine(r)]

    # Dedup the new batch on the uniqueness key (last-write-wins within batch).
    by_key = {}
    for r in new_rows:
        by_key[(r["date"], r["list_category"], r["ticker"])] = r
    deduped = list(by_key.values())

    all_rows = kept + deduped

    # picks_latest.csv = max-date slice. Enrich the TRAILING_COLS on that slice from the
    # full log (B-2, issue #379) BEFORE writing either file — latest_rows are references
    # into all_rows, so populating them here fills both the history's max-date rows and
    # picks_latest.csv in one pass. Older rows keep "" (they're never read by the PWA).
    max_date = max((r["date"] for r in all_rows if mine(r)), default=date_str)
    latest_rows = [r for r in all_rows if r.get("date") == max_date and mine(r)]
    compute_trailing_setup(latest_rows, all_rows,
                           window=pc.TIGHT_RANGE_WINDOW,
                           spark_window=pc.SPARK_WINDOW,
                           spark_min=pc.SPARK_MIN_BARS)

    months = {picks_store.month_of(date_str), picks_store.month_of(max_date)}
    picks_store.write_history(history_dir, all_rows, columns, months=months)
    latest_csv.parent.mkdir(parents=True, exist_ok=True)
    _write_csv(latest_csv, latest_rows, columns)

    return len(deduped), len(latest_rows)


# ---------------------------------------------------------------------------
# Slug-map validated flag (G4)
# ---------------------------------------------------------------------------

def flip_validated(slugs_path, validated_groups):
    """Write back validated=true for groups that returned rows this run (G4)."""
    rows = _read_rows(slugs_path)
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    changed = False
    for r in rows:
        if r["industry_name"] in validated_groups and r.get("validated") != "true":
            r["validated"] = "true"
            changed = True
    if not changed:
        return
    with open(slugs_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


# ---------------------------------------------------------------------------
# Migration guard (Phase 3a — superset schema append)
# ---------------------------------------------------------------------------

def ensure_picks_csv(history_dir, latest_csv=None, mine=lambda r: True):
    """Bring every monthly history file's header up to the current picks schema.

    Pattern: analogue of ensure_deltas_csv() in compute_deltas.py. A month file whose
    header differs from `picks_columns()` is rewritten with the current header (missing
    columns written as ""), which is what the old single-file layout did implicitly on
    every daily rewrite. Rows also get the historical one-time backfills:
    (a) METRICS_COLS missing → recompute the 5 derived columns from the row's
        already-stored Finviz columns (Phase 3a).
    (b) collected_at missing → backfill with date + COLLECTED_AT_CRON_UTC, an
        approximation of the collect_picks.yml cron fire time (worker-cron
        `31 22 * * 1-5` UTC) rather than a blank; never used for new rows, which get
        the real per-run timestamp from main().
    (c) TRAILING_COLS missing on the newest month → compute them on the max-date slice
        (the only rows the PWA reads; older rows keep "").

    Only stale months are rewritten. Pure no-op when every header already matches
    (one header-line read per month).
    """
    files = picks_store.history_files(history_dir)
    if not files:
        return
    config = pc.load_config()
    columns = pc.picks_columns(config)
    stale = [f for f in files if picks_store.file_header(f) != columns]
    if not stale:
        return  # already migrated

    print(f"ensure_picks_csv: updating header of {len(stale)} month file(s): "
          f"{', '.join(f.name for f in stale)}")
    existing = picks_store.read_history_rows(history_dir)
    if not existing:
        return
    months = {f.stem[len(picks_store.HISTORY_FILE_PREFIX):] for f in stale}

    for r in existing:
        if any(c not in r for c in METRICS_COLS):
            m = compute_metrics_row(r)
            for col in METRICS_COLS:
                r[col] = _f(m[col])
        if "collected_at" not in r:
            r["collected_at"] = f"{r.get('date', '')}T{pc.COLLECTED_AT_CRON_UTC}Z"

    # TRAILING_COLS are trailing-window derived, populated only on the max-date slice the
    # PWA reads (older rows stay "" via _write_csv's r.get(col, "")). Compute after the
    # per-row backfills above so range_atr is present for the range_atr_spark series.
    max_date = max(r.get("date", "") for r in existing)
    latest_rows = [r for r in existing if r.get("date") == max_date]
    if latest_rows and any(c not in latest_rows[0] for c in pc.TRAILING_COLS):
        print(f"ensure_picks_csv: backfilling {pc.TRAILING_COLS} onto {max_date}")
        compute_trailing_setup(latest_rows, existing,
                               window=pc.TIGHT_RANGE_WINDOW,
                               spark_window=pc.SPARK_WINDOW,
                               spark_min=pc.SPARK_MIN_BARS)
        months.add(picks_store.month_of(max_date))

    picks_store.write_history(history_dir, existing, columns, months=months)

    # Rewrite latest_csv from the updated full log.
    if latest_csv is not None:
        top = max((r.get("date", "") for r in existing if mine(r)), default="")
        _write_csv(latest_csv, [r for r in existing if r.get("date") == top and mine(r)], columns)
    print("ensure_picks_csv: done.")


def _write_csv(path, rows, columns):
    """Write rows to path using columns as the header (extrasaction='ignore')."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({c: r.get(c, "") for c in columns})


# ---------------------------------------------------------------------------
# Run-timing guards (pure — PICKS-SESSION-GUARD, 2026-12-04 RCA)
# ---------------------------------------------------------------------------

# Earliest ET wall-clock time at which an auto-dated run may write picks for the
# trading date it is running ON. Before this, the session is not settled: Finviz
# shows intraday prices, and deltas.csv may already carry an intraday snapshot for
# today (collect.yml's late GitHub backstop, or the 15:50 ET pre-close collect), so
# the stale-read guard alone passes. Writing then stamps mid-session picks with
# today's date, which (a) shows a partial list in the app until the 17:00 ET run
# overwrites it and (b) makes collect_morning.py --session pre_close refuse to run
# (it needs picks dated strictly before today). That is exactly what happened on
# 2026-12-02: collect_picks.yml's 23:31 UTC GitHub schedule backstop fired ~19h late,
# at 13:21 ET. 16:30 ET leaves a margin past the 16:00 close; the Cloudflare-gated
# run fires at 17:00 ET or later. An explicit --date bypasses this guard (deliberate
# override). 3-places documented: here + README § Configurable parameters
# (Picks pipeline) + scripts/CLAUDE.md § Workflow & guards.
PICKS_EARLIEST_ET = (16, 30)


def session_not_settled(now_et: datetime, date_str: str) -> bool:
    """True if an auto-dated run at `now_et` would write unsettled picks for today.

    PURE. `date_str` is the trading date the run resolved (trading_date(now_et)).
    Only a run whose trading date IS today's ET calendar date can be mid-session;
    a pre-09:00 or weekend/holiday run resolves to an earlier date and is settled.
    """
    if date_str != now_et.strftime("%Y-%m-%d"):
        return False
    return (now_et.hour, now_et.minute) < PICKS_EARLIEST_ET


def picks_already_written(picks_latest_path, date_str: str) -> bool:
    """True if picks_latest.csv already holds rows for `date_str`.

    PURE apart from the read. Used only for the GitHub `schedule:` backstop
    (`--backstop`): the backstop exists to fill a day the Cloudflare-gated run
    missed, so when that day's picks are already written it must not re-scrape and
    overwrite them hours later (it used to, every night, and on 2026-12-03 its
    stale pinned checkout also hit a rebase conflict and failed red).
    """
    path = Path(picks_latest_path)
    if not path.exists():
        return False
    with open(path, newline="", encoding="utf-8") as f:
        return any(r.get("date") == date_str for r in csv.DictReader(f))


# ---------------------------------------------------------------------------
# Main (network path — runs on GitHub Actions only)
# ---------------------------------------------------------------------------

PLAY_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/125.0.0.0 Safari/537.36")


def page_delay():
    if PAGE_DELAY_S > 0:
        time.sleep(PAGE_DELAY_S)


@contextmanager
def screener():
    """A headless browser → fetch_url(url) giving (header, rows) of one screener page."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_context(user_agent=PLAY_UA, ignore_https_errors=True).new_page()

        def fetch_url(url):
            print(f"  GET {url}")
            page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            try:
                page.wait_for_selector(SCREENER_READY_SELECTOR, state=SCREENER_READY_STATE,
                                       timeout=30_000)
            except Exception as exc:
                print(f"  WARNING: table selector not found: {exc}")
            return _parse_table(page.content())

        yield fetch_url
        browser.close()


def guard_scrape(results, all_new_rows, finviz_cols):
    """The checks between a scrape and any write; exits 1 on an untrustworthy parse. Returns (header_action, missing)."""
    # Header-drift guard (PICKS-2-HDR): see missing_header_labels /
    # header_check_action + the HEADER_MISSING_ABORT_FRAC comment for the
    # tiered policy (abort pre-write vs write-then-fail-loud).
    missing = missing_header_labels(results, finviz_cols)
    header_action = header_check_action(missing, len(finviz_cols))
    if header_action == "abort":
        print(
            f"\nABORT: scraped header is missing {len(missing)}/{len(finviz_cols)} expected "
            f"Finviz labels — screener_config.json no longer matches the live screener "
            f"table; the parse is untrustworthy. NOT writing the picks history. "
            f"missing: {missing}"
        )
        sys.exit(1)

    # Ticker-corruption guard: catches a repeat of the 2026-07-15 incident (or
    # any future Finviz markup change with the same signature) BEFORE writing
    # — same "abort before write_picks" reasoning as the empty-scrape guard
    # above, since write_picks evicts the date's existing rows first.
    dup_rate = ticker_dup_rate(all_new_rows)
    if dup_rate > TICKER_DUP_RATE_MAX:
        sample = [r["ticker"] for r in all_new_rows[:10]]
        print(
            f"\nABORT: {dup_rate:.0%} of {len(all_new_rows)} scraped tickers have a "
            f"duplicated leading character (max allowed {TICKER_DUP_RATE_MAX:.0%}) — "
            f"likely a Finviz Ticker-cell markup change corrupting the parse. "
            f"NOT writing the picks history. sample: {sample}"
        )
        sys.exit(1)

    # Single-char-ticker guard (issue #252): complements the dup-rate guard
    # above by catching the class of corruption the pair-based check is blind
    # to (a 1-char ticker has no duplicated pair to detect).
    short_rate = single_char_ticker_rate(all_new_rows)
    if short_rate > TICKER_SHORT_RATE_MAX:
        sample = [r["ticker"] for r in all_new_rows[:10]]
        print(
            f"\nABORT: {short_rate:.0%} of {len(all_new_rows)} scraped tickers are a "
            f"single character (max allowed {TICKER_SHORT_RATE_MAX:.0%}) — likely a "
            f"Finviz Ticker-cell markup change corrupting the parse (issue #252). "
            f"NOT writing the picks history. sample: {sample}"
        )
        sys.exit(1)

    return header_action, missing


def exit_on_drift(header_action, missing, date_str):
    # Header-drift 'warn' tier: the capture above was written (bounded column
    # loss beats losing the whole day), but exit non-zero so CI goes red, the
    # debug-HTML artifact uploads, and the success-only healthcheck ping is
    # skipped — a human must reconcile screener_config.json with the live table.
    if header_action == "warn":
        print(
            f"\nFAIL (after write): scraped header is missing {len(missing)} expected "
            f"Finviz label(s): {missing} — those columns were written BLANK for "
            f"{date_str}. Update data/picks/screener_config.json to match the live "
            f"screener header."
        )
        sys.exit(1)


def write_rows(date_str, rows, columns, latest_csv, facts):
    """Yahoo reads for the rows, then the history + latest_csv. facts = also write the per-ticker files the app joins to the
    Picks list (ATRP, RMVP, trend); the legacy run must not, or it would replace the list's facts with its own."""
    # close_spark (R2 3-up burst rule, owner-approved 2026-12-02), and from the same single request per ticker the ATRP regime
    # read (ATRP-REGIME), the RMVP pivots (RMVP-PICKS) and the EMA / U&R facts (TREND-PICKS). Runs AFTER every abort guard and is
    # never fatal: a failed/stale fetch leaves "". See scripts/price_history.py.
    rmvp_reads, trend_reads, dvol_reads = {}, {}, {}
    sparks, atrp = fetch_price_reads(list(dict.fromkeys(r["ticker"] for r in rows)), date_str,
                                     rmvp=rmvp_reads, trend=trend_reads, dvol=dvol_reads)
    for r in rows:
        r["close_spark"] = sparks.get(r["ticker"], "")
    appended, latest_count = write_picks(pc.PICKS_HISTORY_DIR, latest_csv, rows, date_str, columns,
                                         mine=is_list_row if facts else lambda r: not is_list_row(r))
    print(f"  picks rows appended: {appended}  {latest_csv.name} rows: {latest_count}")
    if not facts:
        return
    n_atrp = write_atrp_json(latest_csv.parent / ATRP_JSON_NAME, date_str, atrp)
    n_rmvp = write_rmvp_json(latest_csv.parent / RMVP_JSON_NAME, date_str, rmvp_reads)
    # TOP-RS-CHIP-FACTS: RS rating (radar file) + 20-session $ volume; TOP-RS-TIEBREAKS: template streak (0 = not passing).
    radar = load_radar()
    rs_map, rs_date = radar_rs_by_ticker(radar)
    n_trend = write_trend_json(latest_csv.parent / TREND_JSON_NAME, date_str,
                               merge_rs_dvol(trend_reads, rs_map, dvol_reads,
                                             top_rs_days_from_history(pc.PICKS_HISTORY_DIR, date_str),
                                             template_streak_by_ticker(radar)),
                               rs_date=rs_date)
    print(f"  atrp / rmvp / trend tickers: {n_atrp} / {n_rmvp} / {n_trend}")


def run_lists(date_str, collected_at, latest_deltas, dry_run):
    """PICKS-FROM-LISTS (selector v10): tonight's Picks list. The radar must be this session's; an older one keeps last
    night's list (exit 1, so the step shows red) rather than dating yesterday's names today."""
    radar = load_radar() or {}
    last = (radar.get("dates") or [None])[-1]
    if last != date_str:
        print(f"ABORT: the radar's last session is {last}, not {date_str}: keeping the last Picks list.")
        sys.exit(1)
    lists = select_lists(radar)
    tickers = list(dict.fromkeys(t for names in lists.values() for t in names))
    print(f"=== Picks list for {date_str} (selector {SELECTOR_VERSION}): {len(tickers)} stocks ===")
    print("  " + ", ".join(f"{k} {len(v)}" for k, v in lists.items()))
    if "top_rs" not in lists:
        print("ABORT: the radar has no Top 30 by RS tonight: keeping the last Picks list.")
        sys.exit(1)
    if dry_run:
        return
    if len(tickers) > pc.LIST_PAGE_CAP * pc.PAGE_SIZE:
        print(f"::warning::Picks list: {len(tickers)} names, only the first {pc.LIST_PAGE_CAP * pc.PAGE_SIZE} are scraped")
        tickers = tickers[:pc.LIST_PAGE_CAP * pc.PAGE_SIZE]
    config = pc.load_config()
    finviz_cols, columns = pc.finviz_cols(config), pc.picks_columns(config)
    header, scraped = [], []
    with screener() as fetch_url:
        for i in range(0, len(tickers), pc.PAGE_SIZE):      # one page per request: the ticker list stays short
            h, got = fetch_url(build_ticker_list_url(config, tickers[i:i + pc.PAGE_SIZE], block="held"))
            header, scraped = h or header, scraped + got
            page_delay()
    rows = build_list_rows(date_str, collected_at, lists, scraped, finviz_cols, latest_deltas)
    back = {r["ticker"] for r in rows}
    lost = [t for t in tickers if t not in back]
    if len(back) < pc.LIST_MIN_SHARE * len(tickers):
        print(f"ABORT: {len(back)} of {len(tickers)} stocks came back, likely a Cloudflare block: keeping the last Picks list.")
        sys.exit(1)
    if lost:
        print(f"::warning::Picks list: no quote for {', '.join(lost)}")
    header_action, missing = guard_scrape({"lists": (header, scraped)}, rows, finviz_cols)
    write_rows(date_str, rows, columns, pc.PICKS_LATEST_CSV, facts=True)
    exit_on_drift(header_action, missing, date_str)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", help="Override trading date (YYYY-MM-DD); default = today's trading date")
    parser.add_argument("--dry-run", action="store_true",
                        help="Run select_groups and print the plan; no Finviz scrape")
    parser.add_argument("--lists", action="store_true",
                        help="The Picks list itself: tonight's Top 30 by RS + tested lists, from the radar file of the same "
                             "session (theme_breadth.yml, after the radar). Without it: the old industry buckets.")
    parser.add_argument("--backstop", action="store_true",
                        help="GitHub schedule backstop run: skip if this trading date's "
                             "picks are already written")
    args = parser.parse_args()

    # PICKS-CSV-SIZE (#455): a stray legacy single-file picks.csv (e.g. restored from an
    # old branch) is split into the monthly history first. Refuses loudly if both exist.
    moved = picks_store.migrate_legacy(pc.PICKS_CSV, pc.PICKS_HISTORY_DIR)
    if moved:
        print(f"picks_store: split legacy {pc.PICKS_CSV} into monthly files ({moved} rows)")
    # Header migration: bring any month file written under an older schema up to date.
    # Pure no-op when every month header already matches.
    ensure_picks_csv(pc.PICKS_HISTORY_DIR, pc.PICKS_LATEST_CSV, is_list_row)

    if not DELTAS_CSV.exists():
        print(f"FATAL: {DELTAS_CSV} not found — run collect.py + compute_deltas.py first")
        sys.exit(1)
    deltas = pd.read_csv(DELTAS_CSV)

    if not SNAPSHOTS_CSV.exists():
        print(f"FATAL: {SNAPSHOTS_CSV} not found — run collect.py first")
        sys.exit(1)
    snapshots = pd.read_csv(SNAPSHOTS_CSV)

    # trading_date is imported lazily (collect.py imports Playwright at module
    # top) so the pure-function path / tests don't require a browser install.
    import pytz
    from collect import trading_date
    eastern = pytz.timezone("US/Eastern")
    now_et = datetime.now(eastern)
    date_str = args.date or trading_date(now_et)

    # Single run-wide UTC timestamp, captured once and stamped on every row this
    # run produces (mirrors collect.py's collected_at pattern) — not per-page,
    # so a run's rows all agree even though the scrape itself takes minutes.
    collected_at = datetime.now(pytz.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Session-settled guard (PICKS-SESSION-GUARD): never write today's picks before
    # the close has settled, whoever fired the run (late GitHub cron, manual dispatch).
    if not args.date and session_not_settled(now_et, date_str):
        print(f"SKIP: {now_et:%H:%M} ET is before {PICKS_EARLIEST_ET[0]:02d}:"
              f"{PICKS_EARLIEST_ET[1]:02d} ET on trading date {date_str} — the session "
              f"isn't settled, and writing now would block today's pre-close status. "
              f"Skipping picks scrape.")
        sys.exit(0)

    # Backstop dedupe: a GitHub schedule fire only fills a day the gated run missed.
    if args.backstop and not args.date and picks_already_written(pc.PICKS_LEGACY_CSV, date_str):
        print(f"SKIP: picks for {date_str} are already written — backstop has nothing "
              f"to fill. Skipping picks scrape.")
        sys.exit(0)

    # Stale-read guard (D7/ADR-008): never select picks against yesterday's
    # rankings. If today's deltas aren't present, abort — cron drift, not a pick.
    max_delta_date = deltas["date"].max()
    if not args.date and max_delta_date != date_str:
        print(f"ABORT: deltas max date {max_delta_date} != trading date {date_str} "
              f"— today's group rankings not yet computed. Skipping picks scrape.")
        sys.exit(0)

    if args.lists:
        # A rerun on a later day (a late backstop) must not replace the evening's prices with premarket ones.
        if not args.date and now_et.strftime("%Y-%m-%d") != date_str and picks_already_written(pc.PICKS_LATEST_CSV, date_str):
            print(f"SKIP: the Picks list for {date_str} is already written.")
            return
        run_lists(date_str, collected_at, deltas[deltas["date"] == max_delta_date], args.dry_run)
        return

    # all_green needs raw perf_* columns, which live in snapshots.csv, not
    # deltas.csv — merge them onto the latest-date slice before selecting.
    latest_deltas = deltas[deltas["date"] == max_delta_date]
    latest_snaps = snapshots[snapshots["date"] == max_delta_date][["name"] + ALL_GREEN_PERF_COLS]
    selector_input = latest_deltas.merge(latest_snaps, on="name", how="left")

    selections = select_groups(selector_input)
    summary = selection_summary(selections)
    print(f"=== Picks selection for {date_str} (selector {SELECTOR_VERSION}) ===")
    print(f"  by category: {summary['by_category']}")
    print(f"  unique groups: {summary['unique_groups']}  total rows: {summary['total_rows']}")

    if not selections:
        print("No groups selected — nothing to scrape.")
        sys.exit(0)

    # Unique groups in priority order (first appearance order in selections).
    seen = set()
    ordered_groups = []
    for s in selections:
        if s["group"] not in seen:
            seen.add(s["group"])
            ordered_groups.append(s["group"])

    if args.dry_run:
        for g in ordered_groups:
            cats = [s["list_category"] for s in selections if s["group"] == g]
            print(f"  {g}: {cats}")
        return

    config = pc.load_config()
    finviz_cols = pc.finviz_cols(config)
    columns = pc.picks_columns(config)

    with screener() as fetch_url:
        results, pages_used, skipped = scrape_selected_groups(
            lambda slug, offset: fetch_url(_build_url(config, slug, offset=offset)),
            ordered_groups, global_cap=GLOBAL_FETCH_CAP, delay_fn=page_delay)

    # Build rows + validation bookkeeping.
    all_new_rows, validated_groups, suspect_slugs = build_run_rows(
        date_str, collected_at, ordered_groups, results, selections, finviz_cols
    )

    # Empty-scrape guard (D14 / PICKS-2): if NOT ONE selected group returned a
    # single row, the scrape did not really succeed — this is the exact signature
    # of a Cloudflare challenge (every page is HTTP 200 with an empty table, which
    # _parse_table returns as 0 rows, no exception). Selected groups are leaders
    # etc. that always contain member stocks, so an all-empty result is never a
    # genuine "no qualifying stocks" — it is a blocked/broken run.
    #
    # We MUST abort BEFORE write_picks here, because write_picks evicts the date's
    # existing rows before appending: writing an empty batch would silently wipe an
    # earlier same-day capture and revert picks_latest.csv to a prior date. The
    # daily list is irreplaceable (no backfill), so a blocked run must be a loud
    # no-op, not a destructive overwrite. exit(1) turns CI red and fires the
    # if:failure() debug-HTML upload in collect_picks.yml.
    if not validated_groups:
        print(
            f"\nABORT: scraped {len(ordered_groups)} group(s) over {pages_used} page(s) "
            f"but got 0 rows total — likely a Cloudflare block or broken slugs. "
            f"NOT writing the picks history (would wipe any existing {date_str} capture). "
            f"suspect slugs: {suspect_slugs}"
        )
        sys.exit(1)

    header_action, missing = guard_scrape(results, all_new_rows, finviz_cols)

    write_rows(date_str, all_new_rows, columns, pc.PICKS_LEGACY_CSV, facts=False)
    flip_validated(pc.SLUGS_PATH, validated_groups)

    print("\n=== Scrape summary ===")
    print(f"  pages fetched: {pages_used} (cap {GLOBAL_FETCH_CAP})")
    print(f"  groups scraped with rows: {len(validated_groups)}")
    if suspect_slugs:
        print(f"  WARNING suspect slugs (0 rows): {suspect_slugs}")
    if skipped:
        print(f"  groups skipped (global cap hit): {skipped}")

    exit_on_drift(header_action, missing, date_str)


if __name__ == "__main__":
    main()
