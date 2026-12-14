"""ai_brief.py — inputs and checks for the AI "Today's brief" card (AI-BRIEF, 2026-12-14).

The other AI tasks in generate_ai.py read only the sector/industry CSVs. This module
builds the input for one more call that also sees what the owner trades from:

  - the market tape (SPY/QQQ facts + the same Trending/Choppy/Drifting/Quiet read the
    Today tab shows — `tape_series()` is a port of `computeTapeSeries()` in
    docs/index.html, parity-tested in tests/test_ai_brief.py),
  - participation (% of the largest stocks in all industries above their 21EMA / 10SMA,
    member-weighted like `computeParticipationTotals()`),
  - group leadership in the app's words (Rotation = top N by short-vs-long strength,
    Leaders = best combined 1mo/3mo/6mo rank),
  - the Picks list and the Focus ranking (`replay_picks.replay(date, "focus")`, the
    same server-side Focus replay collect_morning.py uses).

It also holds the two output checks used by generate_ai.py:
  - `unmatched_figures(text, source)`: every number in the model's text must appear in
    its input (at the precision the model printed it). Cheap anti-hallucination check,
    applied to every AI field and shown in the app as "N figures checked".
  - `advice_phrases(text)`: the app shows facts, not advice (root CLAUDE.md, owner
    directive 2026-12-05); the brief is retried once if it slips into advice.

Pure except the `load_*` helpers, which only read committed repo files.
"""

from __future__ import annotations

import json
import math
import re
from datetime import date as _date
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).parent.parent
DATA_DIR = BASE_DIR / "data"
BENCH_CSV = DATA_DIR / "benchmark" / "snapshots.csv"
BREADTH_JSON = DATA_DIR / "themes" / "breadth_recent.json"
PICKS_LATEST = DATA_DIR / "picks" / "picks_latest.csv"
TAXONOMY_JSON = DATA_DIR / "finviz_sector_industry_map.json"

# ---------------------------------------------------------------------------
# Constants (3-places rule: in-code + README § Configurable parameters + scripts/CLAUDE.md)
# ---------------------------------------------------------------------------

# Tape read — MUST mirror the PWA's TAPE_WINDOW / TAPE_DIRECTIONAL_MIN / TAPE_WIDE_MIN /
# TAPE_MAX_SPAN_DAYS (docs/index.html) so the brief never names a different tape state
# than the Today tab. tests/test_ai_brief.py checks both the constants and the output.
TAPE_WINDOW = 10
TAPE_DIRECTIONAL_MIN = 0.30
TAPE_WIDE_MIN = 1.0
TAPE_MAX_SPAN_DAYS = 20
# Index rows in the brief input. Mirrors the PWA's TAPE_INDEX_TICKERS (IWM left out:
# owner "not my process").
BRIEF_INDEX_TICKERS = ("SPY", "QQQ")
# Participation change lookback, sessions. Mirrors the PWA's TAPE_PART_CHANGE_SESSIONS.
BRIEF_PART_CHANGE_SESSIONS = 5
# How many Rotation groups to list. Mirrors collect_picks ROTATION_SLOTS (14) so the list
# is the same set the Rotation picks bucket takes.
BRIEF_ROTATION_N = 14
# How many sustained leaders (best rank_month+rank_quarter+rank_half) to list.
BRIEF_LEADERS_N = 6
# Focus names listed in full, and the deeper pool scanned for earnings/extension facts.
BRIEF_FOCUS_TOP_N = 10
BRIEF_FOCUS_SCAN_N = 25
# Facts the brief may surface about Focus names (owner's own rules, R1/R4 in
# knowledge/swing-style-rulings.md): earnings within N calendar days, extension above
# the 50MA in ATR. Display facts only; nothing is filtered or scored here.
BRIEF_EARNINGS_DAYS = 10
BRIEF_EXTENDED_ATR = 3.0

TAPE_LABELS = {
    "trending": "Trending (big moves, one direction)",
    "choppy": "Choppy (big swings, no progress)",
    "drifting": "Drifting (slow grind, small candles)",
    "quiet": "Quiet (tight, narrow, going nowhere)",
}


def _num(v):
    try:
        f = float(str(v).replace("%", "").replace(",", ""))
    except (TypeError, ValueError):
        return None
    return None if math.isnan(f) else f


def _pct_tail(v):
    """'781.62-9.77%' or '-9.77%' -> -9.77 (Finviz quote-page text)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    m = re.search(r"(-?\d+(?:\.\d+)?)%\s*$", str(v))
    return float(m.group(1)) if m else None


def _fmt_pct(v, digits=1, signed=True):
    if v is None:
        return "n/a"
    return f"{v:+.{digits}f}%" if signed else f"{v:.{digits}f}%"


# ---------------------------------------------------------------------------
# Market tape
# ---------------------------------------------------------------------------

def _day_diff(a: str, b: str) -> int:
    return (_date.fromisoformat(b) - _date.fromisoformat(a)).days


def tape_series(rows: list, win: int = TAPE_WINDOW) -> list:
    """Port of computeTapeSeries() (docs/index.html). rows = [{date, perf_day}] ascending.
    One read per session from the win-th on; each read's median uses only gap-free
    windows up to and including it."""
    if not rows or len(rows) < win:
        return []
    normals: list = []
    out = []
    for i in range(win - 1, len(rows)):
        w = rows[i - win + 1:i + 1]
        moves = [float(r["perf_day"]) for r in w]
        path = sum(abs(m) for m in moves)
        g = 1.0
        for m in moves:
            g *= 1 + m / 100
        net = (g - 1) * 100
        span = _day_diff(w[0]["date"], w[-1]["date"])
        gap = span > TAPE_MAX_SPAN_DAYS
        if not gap:
            j = len(normals)
            while j > 0 and normals[j - 1] > path:
                j -= 1
            normals.insert(j, path)
        n = len(normals)
        median = None
        if n:
            median = normals[(n - 1) // 2] if n % 2 else (normals[n // 2 - 1] + normals[n // 2]) / 2
        direction = abs(net) / path if path > 0 else None
        rng = path / median if median else None
        quad = None
        if not gap and direction is not None and rng is not None:
            d, wide = direction >= TAPE_DIRECTIONAL_MIN, rng >= TAPE_WIDE_MIN
            quad = ("trending" if d else "choppy") if wide else ("drifting" if d else "quiet")
        out.append({"date": w[-1]["date"], "net": net, "path": path, "direction": direction,
                    "range": rng, "quad": quad, "gap": gap})
    return out


def tape_streak(series: list):
    """(n sessions the latest state has held, previous state, its length)."""
    if not series:
        return None
    last = len(series) - 1
    q = series[last]["quad"]
    i = last
    while i > 0 and series[i - 1]["quad"] == q:
        i -= 1
    prev = prev_n = None
    if i > 0:
        prev = series[i - 1]["quad"]
        k = i - 1
        while k > 0 and series[k - 1]["quad"] == prev:
            k -= 1
        prev_n = i - k
    return {"n": last - i + 1, "prev": prev, "prev_n": prev_n}


def load_bench(data_dir: Path = None) -> pd.DataFrame:
    path = (data_dir / "benchmark" / "snapshots.csv") if data_dir else BENCH_CSV
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str)


def serialize_tape(bench: pd.DataFrame, as_of: str = None) -> str:
    """MARKET TAPE block: the Today-tab tape state + SPY/QQQ facts."""
    if bench is None or bench.empty:
        return "MARKET TAPE:\n  No benchmark data."
    b = bench.copy()
    if as_of:
        b = b[b["date"] <= as_of]
    lines = ["MARKET TAPE (SPY, last 10 sessions; same read as the app's Today tab):"]
    spy = (b[b["ticker"] == "SPY"].drop_duplicates("date", keep="last")
           .sort_values("date"))
    spy_rows = [{"date": r["date"], "perf_day": _num(r["perf_day"])}
                for _, r in spy.iterrows() if _num(r["perf_day"]) is not None]
    series = tape_series(spy_rows)
    if series:
        cur = series[-1]
        if cur["quad"]:
            arrow = ""
            if cur["quad"] in ("trending", "drifting"):
                arrow = " up" if cur["net"] > 0 else " down"
            label = TAPE_LABELS[cur["quad"]]
            name, desc = label.split(" (", 1)
            lines.append(f"  State: {name}{arrow} ({desc}.")
            st = tape_streak(series)
            held = f"  Held {st['n']} session{'s' if st['n'] != 1 else ''}"
            if st["prev"]:
                held += f" (before that: {TAPE_LABELS[st['prev']].split(' (')[0]} for {st['prev_n']})"
            lines.append(held + ".")
        else:
            lines.append("  State: not called (sessions missing from the benchmark history).")
        lines.append(f"  SPY over the 10 sessions: {_fmt_pct(cur['net'])}.")
    for t in BRIEF_INDEX_TICKERS:
        rows = b[b["ticker"] == t].sort_values("date")
        if rows.empty:
            continue
        r = rows.iloc[-1]
        parts = [f"day {_fmt_pct(_num(r.get('perf_day')))}",
                 f"week {_fmt_pct(_num(r.get('perf_week')))}",
                 f"month {_fmt_pct(_num(r.get('perf_month')))}"]
        mas = []
        for col, lab in (("sma20", "20MA"), ("sma50", "50MA"), ("sma200", "200MA")):
            v = _pct_tail(r.get(col))
            if v is not None:
                mas.append(f"{abs(v):.1f}% {'above' if v >= 0 else 'below'} its {lab}")
        line = f"  {t} ({r['date']}): " + ", ".join(parts)
        if mas:
            line += "; price " + ", ".join(mas)
        hi = _pct_tail(r.get("dist_52w_high"))
        if hi is not None:
            line += f"; {abs(hi):.1f}% below its 52-week high" if hi < 0 else "; at its 52-week high"
        lines.append(line + ".")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Participation
# ---------------------------------------------------------------------------

def load_breadth(data_dir: Path = None) -> dict:
    path = (data_dir / "themes" / "breadth_recent.json") if data_dir else BREADTH_JSON
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def participation_totals(data: dict) -> dict:
    """Port of computeParticipationTotals(): member-weighted % above 21EMA / 10SMA per date."""
    dates = (data or {}).get("dates") or []
    baskets = list(((data or {}).get("baskets") or {}).values())
    p21, p10 = [], []
    for i in range(len(dates)):
        w21 = s21 = w10 = s10 = 0.0
        for bk in baskets:
            n = bk.get("n") or 0
            b21, b10 = bk.get("b21") or [], bk.get("b10") or []
            a = b21[i] if i < len(b21) else None
            c = b10[i] if i < len(b10) else None
            if a is not None:
                s21 += a * n
                w21 += n
            if c is not None:
                s10 += c * n
                w10 += n
        p21.append(s21 / w21 if w21 else None)
        p10.append(s10 / w10 if w10 else None)
    return {"dates": dates, "p21": p21, "p10": p10}


def serialize_participation(data: dict, as_of: str = None) -> str:
    t = participation_totals(data)
    idx = [i for i, d in enumerate(t["dates"]) if (as_of is None or d <= as_of)
           and t["p21"][i] is not None]
    if not idx:
        return "PARTICIPATION:\n  No participation data."
    i = idx[-1]
    line = (f"  {t['dates'][i]}: {t['p21'][i]:.0f}% above their 21EMA, "
            f"{t['p10'][i]:.0f}% above their 10SMA")
    if len(idx) > BRIEF_PART_CHANGE_SESSIONS:
        j = idx[-1 - BRIEF_PART_CHANGE_SESSIONS]
        line += f" ({BRIEF_PART_CHANGE_SESSIONS} sessions earlier: {t['p21'][j]:.0f}% above the 21EMA)"
    return ("PARTICIPATION (largest stocks in every industry, member-weighted):\n" + line + ".")


# ---------------------------------------------------------------------------
# Group leadership
# ---------------------------------------------------------------------------

def load_sector_map(data_dir: Path = None) -> dict:
    """industry -> sector from the committed taxonomy (empty dict if missing)."""
    path = (data_dir / "finviz_sector_industry_map.json") if data_dir else TAXONOMY_JSON
    try:
        sectors = json.loads(path.read_text(encoding="utf-8"))["sectors"]
    except (OSError, json.JSONDecodeError, KeyError):
        return {}
    return {ind: sec for sec, inds in sectors.items() for ind in inds}


def _group_line(r, snap_perf: dict, n: int, sector_map: dict, pick_counts: dict) -> str:
    name = r["name"]
    sec = sector_map.get(name)
    perf = snap_perf.get(name, {})
    bits = []
    if perf.get("perf_week") is not None:
        bits.append(f"1wk {_fmt_pct(perf['perf_week'])}")
    if perf.get("perf_month") is not None:
        bits.append(f"1mo {_fmt_pct(perf['perf_month'])}")
    rm = _num(r.get("rank_month"))
    if rm is not None:
        bits.append(f"1mo rank {int(rm)} of {n}")
    pc = pick_counts.get(name)
    if pc:
        tot, foc = pc
        bits.append(f"{tot} pick{'s' if tot != 1 else ''} ({foc} Focus)" if foc else
                    f"{tot} pick{'s' if tot != 1 else ''}")
    head = f"{name} ({sec})" if sec else name
    return f"{head}: " + ", ".join(bits)


def serialize_leadership(snap_df: pd.DataFrame, delta_df: pd.DataFrame,
                         sector_map: dict = None, pick_counts: dict = None) -> str:
    """GROUP LEADERSHIP block for industries: Rotation top N and sustained leaders."""
    if delta_df is None or delta_df.empty:
        return "GROUP LEADERSHIP:\n  No industry data."
    sector_map = sector_map or {}
    pick_counts = pick_counts or {}
    d = delta_df.copy()
    n = len(d)
    snap_perf = {}
    if snap_df is not None and not snap_df.empty:
        for _, s in snap_df.iterrows():
            snap_perf[s["name"]] = {c: _num(s.get(c)) for c in ("perf_week", "perf_month")}
    lines = [f"GROUP LEADERSHIP ({n} industries):"]
    def _col(c):
        return pd.to_numeric(d[c], errors="coerce") if c in d.columns else pd.Series(float("nan"), index=d.index)

    reg = _col("regime_short_long")
    if reg.notna().any():
        top = d.assign(_r=reg).dropna(subset=["_r"]).sort_values("_r", ascending=False)
        lines.append(f"  Rotation (top {BRIEF_ROTATION_N} by recent strength vs their own "
                     f"longer record; the Rotation picks bucket):")
        for k, (_, r) in enumerate(top.head(BRIEF_ROTATION_N).iterrows(), 1):
            lines.append(f"    {k}. " + _group_line(r, snap_perf, n, sector_map, pick_counts))
    mid = _col("rank_month") + _col("rank_quarter") + _col("rank_half")
    if mid.notna().any():
        lead = d.assign(_m=mid).dropna(subset=["_m"]).sort_values("_m")
        lines.append(f"  Sustained leaders (best combined 1mo + 3mo + 6mo rank):")
        for k, (_, r) in enumerate(lead.head(BRIEF_LEADERS_N).iterrows(), 1):
            lines.append(f"    {k}. " + _group_line(r, snap_perf, n, sector_map, pick_counts))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Picks + Focus
# ---------------------------------------------------------------------------

def load_picks(data_dir: Path = None) -> pd.DataFrame:
    path = (data_dir / "picks" / "picks_latest.csv") if data_dir else PICKS_LATEST
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str)


def load_focus(picks_date: str, as_of: str = None) -> pd.DataFrame:
    """Focus view for picks_date via replay_picks (same as collect_morning). Empty on error."""
    try:
        import replay_picks  # noqa: PLC0415 — scripts/ on sys.path when run as a script
        f = replay_picks.replay(picks_date, "focus", as_of=as_of)
    except Exception as e:  # noqa: BLE001 — the brief degrades, the run goes on
        print(f"  [brief] Focus replay failed ({e}); brief lists picks without Focus.")
        return pd.DataFrame()
    if f is None or f.empty or "focus_score" not in f.columns:
        return pd.DataFrame()
    f = f.sort_values("focus_score", ascending=False)
    return f.drop_duplicates("ticker", keep="first").reset_index(drop=True)


def earnings_days(value, as_of: _date):
    """Finviz 'Dec 18/a' -> calendar days from as_of (None if unknown or past)."""
    try:
        import replay_picks  # noqa: PLC0415
        d = replay_picks.parse_earnings_days_until(value, as_of)
    except Exception:  # noqa: BLE001
        return None
    return d if d is not None and d >= 0 else None


def pick_counts_by_group(picks: pd.DataFrame, focus: pd.DataFrame) -> dict:
    """group -> (unique tickers in the picks list, of which Focus candidates)."""
    if picks is None or picks.empty or "group" not in picks.columns:
        return {}
    focus_set = set(focus["ticker"]) if focus is not None and not focus.empty else set()
    out = {}
    for g, rows in picks.groupby("group"):
        t = set(rows["ticker"])
        out[g] = (len(t), len(t & focus_set))
    return out


def serialize_picks(picks: pd.DataFrame, focus: pd.DataFrame, snapshot_date: str,
                    as_of: _date) -> str:
    if picks is None or picks.empty:
        return "PICKS:\n  No picks list available."
    pdate = str(picks["date"].iloc[0])
    names = picks["ticker"].nunique()
    groups = picks["group"].nunique() if "group" in picks.columns else 0
    head = f"PICKS (list dated {pdate}: {names} stocks from {groups} industry groups"
    nf = 0 if focus is None or focus.empty else len(focus)
    head += f"; {nf} are Focus candidates)" if nf else ")"
    lines = [head + ":"]
    if pdate != snapshot_date:
        lines.append(f"  NOTE: this list is from {pdate}; the {snapshot_date} list is built "
                     f"after this note. Say the picks are from {pdate}.")
    if focus is None or focus.empty:
        return "\n".join(lines)
    # replay() returns only ticker/group/bucket/ext/score; take the quote fields from the
    # picks rows (one per ticker).
    extra = [c for c in ("Earnings", "52W High") if c in picks.columns and c not in focus.columns]
    if extra:
        focus = focus.merge(picks.drop_duplicates("ticker")[["ticker"] + extra],
                            on="ticker", how="left")
    top = focus.head(BRIEF_FOCUS_SCAN_N)
    by_group = top.groupby("group")["ticker"].apply(list)
    crowd = sorted(by_group.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    crowd = [(g, t) for g, t in crowd if len(t) >= 2][:5]
    if crowd:
        lines.append(f"  Industries with 2+ names in the top {BRIEF_FOCUS_SCAN_N} Focus: " +
                     "; ".join(f"{g} {len(t)} ({', '.join(t)})" for g, t in crowd) + ".")
    lines.append(f"  Top {BRIEF_FOCUS_TOP_N} Focus names (Focus score 0-100):")
    for k, (_, r) in enumerate(focus.head(BRIEF_FOCUS_TOP_N).iterrows(), 1):
        bits = [f"{r['group']}", f"score {round(float(r['focus_score']) * 100)}"]
        ext = _num(r.get("atr_ext_50"))
        if ext is not None:
            bits.append(f"{ext:.1f} ATR above the 50MA")
        hi = _pct_tail(r.get("52W High"))
        if hi is not None:
            bits.append(f"{abs(hi):.0f}% below its 52-week high" if hi < 0 else "at its 52-week high")
        ed = earnings_days(r.get("Earnings"), as_of)
        if ed is not None and ed <= BRIEF_EARNINGS_DAYS:
            bits.append(f"earnings in {ed} day{'s' if ed != 1 else ''}")
        lines.append(f"    {k}. {r['ticker']}: " + ", ".join(bits))
    earn, ext = [], []
    for _, r in top.iterrows():
        ed = earnings_days(r.get("Earnings"), as_of)
        if ed is not None and ed <= BRIEF_EARNINGS_DAYS:
            earn.append(f"{r['ticker']} ({ed}d)")
        e = _num(r.get("atr_ext_50"))
        if e is not None and e > BRIEF_EXTENDED_ATR:
            ext.append(f"{r['ticker']} ({e:.1f})")
    lines.append(f"  Earnings within {BRIEF_EARNINGS_DAYS} days among the top "
                 f"{BRIEF_FOCUS_SCAN_N} Focus: " + (", ".join(earn) if earn else "none") + ".")
    lines.append(f"  More than {BRIEF_EXTENDED_ATR:.0f} ATR above the 50MA among the top "
                 f"{BRIEF_FOCUS_SCAN_N} Focus: " + (", ".join(ext) if ext else "none") + ".")
    return "\n".join(lines)


def build_brief_inputs(snap_df: pd.DataFrame, delta_df: pd.DataFrame, date_str: str,
                       bench=None, breadth=None, picks=None, focus=None,
                       sector_map=None, data_dir: Path = None) -> str:
    """All four blocks. Loaders run only for arguments left as None (tests pass data in);
    data_dir overrides the repo data/ folder for those loaders."""
    bench = load_bench(data_dir) if bench is None else bench
    breadth = load_breadth(data_dir) if breadth is None else breadth
    picks = load_picks(data_dir) if picks is None else picks
    sector_map = load_sector_map(data_dir) if sector_map is None else sector_map
    if focus is None:
        focus = (load_focus(str(picks["date"].iloc[0]), as_of=date_str)
                 if picks is not None and not picks.empty else pd.DataFrame())
    as_of = _date.fromisoformat(date_str)
    counts = pick_counts_by_group(picks, focus)
    return "\n\n".join([
        serialize_tape(bench, as_of=date_str),
        serialize_participation(breadth, as_of=date_str),
        serialize_leadership(snap_df, delta_df, sector_map, counts),
        serialize_picks(picks, focus, date_str, as_of),
    ])


# ---------------------------------------------------------------------------
# Output checks
# ---------------------------------------------------------------------------

# A number not glued to a letter/underscore on the left (skips "20MA"'s 20? no — "20MA"
# has the letters on the RIGHT, so 20 is still read; that's fine, 20 is in every input
# that says 20MA). Unicode minus is normalised.
_NUM_RE = re.compile(r"(?<![A-Za-z0-9_.])[-+−]?\d+(?:,\d{3})*(?:\.\d+)?")
# Numbers that are names, not data: "S&P 500".
_NAME_NUMBERS = re.compile(r"S&P\s*500", re.IGNORECASE)


def figures(text: str) -> list:
    """Every number token in text, as printed (sign dropped, commas removed)."""
    t = _NAME_NUMBERS.sub(" ", text or "")
    out = []
    for m in _NUM_RE.finditer(t):
        out.append(m.group(0).replace("−", "-").replace(",", "").lstrip("+-"))
    return out


def unmatched_figures(text: str, source: str) -> list:
    """Figures in text that no number in source rounds to, at the precision printed.
    '0.72' matches a source 0.717; '72' matches 72.4; '0.467' with no 0.467 in the source
    does not. Sign is ignored (the model says 'down 3.2%' for -3.2)."""
    pool = []
    for s in figures(source):
        try:
            pool.append(abs(float(s)))
        except ValueError:
            pass
    pool_set = set(pool)
    bad = []
    for s in figures(text):
        try:
            v = abs(float(s))
        except ValueError:
            continue
        if v in pool_set:
            continue
        dec = len(s.split(".")[1]) if "." in s else 0
        tol = 0.5 * 10 ** (-dec) + 1e-9
        if not any(abs(p - v) <= tol for p in pool):
            bad.append(s)
    return bad


def figure_check(text: str, source: str) -> dict:
    """{'figures': n, 'unmatched': [...]} — stored per AI field, shown as a chip."""
    return {"figures": len(figures(text)), "unmatched": unmatched_figures(text, source)}


# Advice the app must not give (root CLAUDE.md § The app shows facts, not advice).
_ADVICE_RE = re.compile(
    r"\b(buy(?:ing)?|sell(?:ing)?|consider(?:ing)?|avoid(?:ing)?|should|recommend\w*|"
    r"size (?:down|up)|sizing|position size|trim(?:ming)?|take profits?|add(?:ing)? to|"
    r"wait for|reduce exposure|be cautious|caution|stay (?:away|out)|stops?|"
    r"entr(?:y|ies)|chas(?:e|ing))\b",
    re.IGNORECASE,
)


def advice_phrases(text: str) -> list:
    return sorted({m.group(0).lower() for m in _ADVICE_RE.finditer(text or "")})


BRIEF_SECTIONS = ("Tape", "Participation", "Leadership", "Picks", "Watch")


def brief_problems(text: str, source: str) -> list:
    """Problems the retry prompt names; [] when the brief is fine."""
    probs = []
    bullets = [ln for ln in (text or "").splitlines() if ln.strip().startswith(("-", "*"))]
    if len(bullets) != len(BRIEF_SECTIONS):
        probs.append(f"write exactly {len(BRIEF_SECTIONS)} bullets, one per label "
                     f"({', '.join(BRIEF_SECTIONS)}); you wrote {len(bullets)}")
    for lab in BRIEF_SECTIONS:
        if not re.search(rf"\*\*{lab}:?\*\*", text or ""):
            probs.append(f"a bullet must start with **{lab}:**")
    bad = unmatched_figures(text, source)
    if bad:
        probs.append("these numbers are not in the data, remove or correct them: " + ", ".join(bad))
    adv = advice_phrases(text)
    if adv:
        probs.append("state facts only, no trading advice; remove: " + ", ".join(adv))
    return probs
