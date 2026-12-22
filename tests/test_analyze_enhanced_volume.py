"""Tests for the pure reads in scripts/analyze_enhanced_volume.py (ENHANCED-VOLUME)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_enhanced_volume as ev  # noqa: E402


def _bars(n=300, vol=1_000_000):
    idx = pd.date_range("2020-01-01", periods=n, freq="B").strftime("%Y-%m-%d")
    c = np.linspace(10, 20, n)
    return pd.DataFrame({"open": c, "high": c + 0.5, "low": c - 0.5, "close": c, "volume": np.full(n, vol)}, index=idx)


def test_heavy_strong_close_is_lime_and_weak_close_is_not():
    df = _bars()
    df.iloc[-2, df.columns.get_loc("volume")] = 3_000_000   # heavy, strong close -> lime
    df.iloc[-2, df.columns.get_loc("close")] = df["high"].iloc[-2] - 0.1
    df.iloc[-1, df.columns.get_loc("volume")] = 3_000_000
    df.iloc[-1, df.columns.get_loc("close")] = df["low"].iloc[-1] + 0.1   # weak close
    X = ev.volume_features(df)
    assert bool(X["lime"].iloc[-2]) and not bool(X["hi_weak"].iloc[-2])
    assert bool(X["hi_weak"].iloc[-1]) and not bool(X["lime"].iloc[-1])
    assert abs(X["rv"].iloc[-2] - 3.0) < 1e-9   # the day itself is left out of its average


def test_light_volume_and_hv1():
    df = _bars()
    df["volume"] = np.random.default_rng(1).integers(800_000, 1_200_000, len(df))   # no ties at the max
    df.iloc[-1, df.columns.get_loc("volume")] = 400_000
    df.iloc[-5, df.columns.get_loc("volume")] = 5_000_000
    X = ev.volume_features(df)
    assert bool(X["orange"].iloc[-1])
    assert bool(X["hv1"].iloc[-5]) and bool(X["hv1_up"].iloc[-5])
    assert bool(X["hv1up_5"].iloc[-1]) and not bool(X["hv1up_5"].iloc[-10])
    assert not X["hv1"].iloc[:ev.HV1_SESSIONS - 1].any()   # needs a full year of history


def test_up_down_volume_ratio():
    df = _bars(120)
    X = ev.volume_features(df)
    assert np.isnan(X["ud"].iloc[-1])   # every day up: no down volume -> no ratio
    df["close"] = df["close"].to_numpy() * np.where(np.arange(120) % 2, 1.01, 0.99)
    X = ev.volume_features(df)
    assert 0.5 < X["ud"].iloc[-1] < 2.0


def test_close_entry_buys_the_breakout_close_with_its_low_as_stop():
    df = _bars(120)
    j = 100
    js = np.array([j, j])
    out = ev.close_entry(df, js, np.array(["pdh", "uar_pdl"]))
    a = ev.atr(df["high"], df["low"], df["close"]).iloc[j - 1]
    assert abs(out["rc_stop_atr"].iloc[0] - (df["close"].iloc[j] - df["low"].iloc[j]) / a) < 1e-9
    assert np.isfinite(out["rc_sma50"].iloc[0]) and out["rc_sma50"].iloc[0] > 0   # steady uptrend: no stop, no MA break
    assert np.isnan(out["rc_sma50"].iloc[1])   # U&R rows are left alone


def test_attach_reads_the_session_before_the_entry(tmp_path):
    df = _bars(300)
    df["volume"] = np.random.default_rng(2).integers(800_000, 1_200_000, len(df))
    df.index.name = "date"
    df.to_csv(tmp_path / "XYZ.csv.gz")
    d = df.index[250]
    T = pd.DataFrame({"sym": ["XYZ"], "setup": ["pdh"], "date": [d], "stop_atr": [1.0], "r_sma50": [0.0],
                      "r_ema21": [0.0], "top20": [True]})
    D = ev.attach(T, tmp_path)
    X = ev.volume_features(df)
    assert abs(D["p_rv"].iloc[0] - X["rv"].iloc[249]) < 1e-12
    assert abs(D["e_rv"].iloc[0] - X["rv"].iloc[250]) < 1e-12
