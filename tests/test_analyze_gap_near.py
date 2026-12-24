"""Pure helpers of scripts/analyze_gap_near.py."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analyze_gap_near as gn  # noqa: E402
import drendel_gaps as dg  # noqa: E402

# bar 1 gaps up over bar 0's close (zone 10 to 12); bar 3's low stops 0.3 above the zone
C = np.array([10.0, 13.0, 14.0, 13.5])
L = np.array([9.0, 12.0, 13.0, 12.3])
H = np.array([10.5, 13.5, 14.5, 14.2])


def test_distance_and_width():
    gaps = dg.gap_zones(H, L, C)
    assert math.isclose(gn.dist_above(gaps, L, C, 2.0, 3), 0.15)
    assert gn.kind_at(gaps, H, L, C, 2.0, 3, 0.25) == gn.NEAR
    assert gn.kind_at(gaps, H, L, C, 2.0, 3, 0.1) == 0


def test_width_is_restored():
    gn.kind_at([], H, L, C, 2.0, 3, 0.5)
    assert dg.GAP_NEAR_ATR == 0.25


def test_no_gap_below_is_nan():
    assert math.isnan(gn.dist_above([], L, C, 2.0, 3))
