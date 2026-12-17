"""Causal RMVP levels for research: what `rmvp.rmvp_levels(h[:t+1], l[:t+1], c[:t+1])` shows on
every bar t, without re-running the whole spec on every prefix (RMVP-TUNE, 2026-12-15).

`rmvp.rmvp_levels` is the locked spec and stays the reference. This module precomputes the
parts that only look backwards (ADR, gauge, tight bars, raw runs, event bars) once per series,
then rebuilds the merged runs and levels for each bar from the last `RAW_RUN_LOOKBACK` raw
runs. Freeze indexes are cached per coil. `tests/test_rmvp_causal.py` checks it equals the
reference on real bars at every bar, with the locked parameters and with changed ones.

Parameters: a dict with the keys of `LOCKED` (the owner's locked values from rmvp.py). The
study (`scripts/analyze_rmvp_params.py`) sweeps them; nothing in the app reads this module.
"""
from __future__ import annotations

import bisect
import math

import numpy as np

import rmvp

LOCKED = {
    "gauge_bars": rmvp.RMVP_GAUGE_BARS, "adr_len": rmvp.RMVP_ADR_LEN, "tight": rmvp.RMVP_TIGHT,
    "bar_max": rmvp.RMVP_BAR_MAX, "min_bars": rmvp.RMVP_MIN_BARS, "max_bars": rmvp.RMVP_MAX_BARS,
    "gap_merge": rmvp.RMVP_GAP_MERGE, "event_pct": rmvp.RMVP_EVENT_PCT,
    "up_freeze": rmvp.RMVP_UP_FREEZE, "down_freeze": rmvp.RMVP_DOWN_FREEZE,
    "merge_pct": rmvp.RMVP_MERGE_PCT, "merge_window": rmvp.RMVP_MERGE_WINDOW,
    "max_levels": rmvp.RMVP_MAX_LEVELS, "width_k": rmvp.RMVP_WIDTH_K,
}

# Raw runs looked at per bar. Only the 2 most recent merged levels are shown, plus merge
# partners whose run ends within merge_window bars, so a few dozen raw runs is plenty; the
# parity test fails if this is ever too small for the fixtures.
RAW_RUN_LOOKBACK = 40


def _rolling_mean(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        cs = np.cumsum(np.insert(x, 0, 0.0))
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def _rolling_max(x: np.ndarray, n: int) -> np.ndarray:
    from numpy.lib.stride_tricks import sliding_window_view
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = sliding_window_view(x, n).max(axis=1)
    return out


def _rolling_min(x: np.ndarray, n: int) -> np.ndarray:
    from numpy.lib.stride_tricks import sliding_window_view
    out = np.full(len(x), np.nan)
    if len(x) >= n:
        out[n - 1:] = sliding_window_view(x, n).min(axis=1)
    return out


class CausalRMVP:
    """levels(t) == rmvp.rmvp_levels on bars 0..t (price, coil_low, run_start, run_end,
    span_start, freeze, live), most recent run first."""

    def __init__(self, h, l, c, params: dict | None = None):
        p = {**LOCKED, **(params or {})}
        self.p = p
        self.h, self.l, self.c = (np.asarray(x, dtype=float) for x in (h, l, c))
        h, l, c = self.h, self.l, self.c
        n = len(c)
        rng = h - l
        a = self._adr(rng, p["adr_len"])  # same slice-mean arithmetic as rmvp.adr
        self.a = a
        gb = p["gauge_bars"]
        hh, ll = _rolling_max(h, gb), _rolling_min(l, gb)
        with np.errstate(invalid="ignore", divide="ignore"):
            g = np.where(np.isfinite(a) & (a > 0) & np.isfinite(hh), (hh - ll) / a, np.inf)
            self.tight = (g < p["tight"]) & np.isfinite(a) & (a > 0) & (rng < p["bar_max"] * a)
            chg = np.zeros(n)
            chg[1:] = np.where(c[:-1] != 0, np.abs(c[1:] / c[:-1] - 1), 0.0)
            wide = np.isfinite(a) & (a > 0) & (rng >= p["bar_max"] * a)
        self.event = (chg > p["event_pct"]) | wide
        self.event_cs = np.concatenate([[0], np.cumsum(self.event)])
        self.tight_cs = np.concatenate([[0], np.cumsum(self.tight)])
        runs, s = [], None
        for i in range(n):
            if self.tight[i] and s is None:
                s = i
            elif not self.tight[i] and s is not None:
                runs.append((s, i - 1))
                s = None
        if s is not None:
            runs.append((s, n - 1))
        self.runs = runs
        self.run_starts = [r[0] for r in runs]
        self._freeze = {}

    @staticmethod
    def _adr(rng, n):
        # Exact same arithmetic as rmvp.adr (slice mean), vectorised by window view.
        from numpy.lib.stride_tricks import sliding_window_view
        out = np.full(len(rng), np.nan)
        if len(rng) >= n:
            out[n - 1:] = sliding_window_view(rng, n).mean(axis=1)
        return out

    def _freeze_at(self, e: int, price: float, low: float):
        key = (e, price, low)
        if key not in self._freeze:
            c, a, p = self.c, self.a, self.p
            seg_c, seg_a = c[e + 1:], a[e + 1:]
            ok = np.isfinite(seg_a) & (seg_a > 0)
            hit = ok & ((seg_c > price + p["up_freeze"] * seg_a) | (seg_c < low - p["down_freeze"] * seg_a))
            idx = np.flatnonzero(hit)
            self._freeze[key] = int(e + 1 + idx[0]) if len(idx) else None
        return self._freeze[key]

    def levels(self, t: int) -> list[dict]:
        p, h, l, a = self.p, self.h, self.l, self.a
        k = bisect.bisect_right(self.run_starts, t)
        if k == 0:
            return []
        raw = [(rs, min(re, t)) for rs, re in self.runs[max(0, k - RAW_RUN_LOOKBACK):k]]
        merged: list[list[int]] = []
        for rs, re in raw:
            if merged and rs - merged[-1][1] - 1 <= p["gap_merge"] \
                    and self.event_cs[rs] - self.event_cs[merged[-1][1] + 1] == 0:
                merged[-1][1] = re
            else:
                merged.append([rs, re])
        cands = []
        for rs, re in merged:
            if self.tight_cs[re + 1] - self.tight_cs[rs] < p["min_bars"]:
                continue
            rs = max(rs, re - p["max_bars"] + 1)
            if self.tight_cs[re + 1] - self.tight_cs[rs] < p["min_bars"]:
                continue
            sp = max(rs - p["gauge_bars"] + 1, 0)
            ae = a[re]
            if not (np.isfinite(ae) and ae > 0):
                continue
            width = (h[sp:re + 1].max() - l[sp:re + 1].min()) / ae
            if width > p["width_k"] * math.sqrt(re - sp + 1):
                continue
            tights = np.flatnonzero(self.tight[rs:re + 1]) + rs
            price, low = float(h[tights].max()), float(l[tights].min())
            fz = self._freeze_at(re, price, low)
            cands.append({"price": price, "coil_low": low, "span_start": sp, "run_start": rs,
                          "run_end": re, "freeze": fz if fz is not None and fz <= t else None,
                          "n_tight": int(len(tights))})
        cands.sort(key=lambda x: -x["price"])
        out: list[dict] = []
        for x in cands:
            hit = next((m for m in out
                        if abs(x["price"] - m["price"]) / m["price"] * 100 <= p["merge_pct"]
                        and abs(x["run_end"] - m["run_end"]) <= p["merge_window"]), None)
            if hit is None:
                out.append(dict(x))
            else:
                hit["coil_low"] = min(hit["coil_low"], x["coil_low"])
                if x["freeze"] is not None and (hit["freeze"] is None or x["freeze"] < hit["freeze"]):
                    hit["freeze"] = x["freeze"]
        out.sort(key=lambda x: -x["run_end"])
        if p["max_levels"] is not None:
            out = out[:p["max_levels"]]
        for m in out:
            m["live"] = m["freeze"] is None
        return out


def reference_levels(h, l, c, t: int, params: dict | None = None) -> list[dict]:
    """rmvp.rmvp_levels on bars 0..t with module constants temporarily set to `params`.
    Test helper only (slow)."""
    p = {**LOCKED, **(params or {})}
    names = {"gauge_bars": "RMVP_GAUGE_BARS", "adr_len": "RMVP_ADR_LEN", "tight": "RMVP_TIGHT",
             "bar_max": "RMVP_BAR_MAX", "min_bars": "RMVP_MIN_BARS", "max_bars": "RMVP_MAX_BARS",
             "gap_merge": "RMVP_GAP_MERGE", "event_pct": "RMVP_EVENT_PCT",
             "up_freeze": "RMVP_UP_FREEZE", "down_freeze": "RMVP_DOWN_FREEZE",
             "merge_pct": "RMVP_MERGE_PCT", "merge_window": "RMVP_MERGE_WINDOW",
             "width_k": "RMVP_WIDTH_K"}
    saved = {v: getattr(rmvp, v) for v in names.values()}
    try:
        for k, v in names.items():
            setattr(rmvp, v, p[k])
        # adr()/gauge() take their window as a default argument bound at import, so only the
        # locked gauge_bars/adr_len can be checked against the reference.
        return rmvp.rmvp_levels(h[:t + 1], l[:t + 1], c[:t + 1], max_levels=p["max_levels"])
    finally:
        for v, val in saved.items():
            setattr(rmvp, v, val)
