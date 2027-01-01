"""Pure helper of scripts/early_leaders_hold/defs_batch.py (EARLY-DEFS)."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "early_leaders_hold"))
from defs_batch import first_hit  # noqa: E402


def test_first_hit_is_the_first_session_counted_from_one():
    m = np.array([[False, True, True], [True, False, False], [False, False, False]])
    assert first_hit(m).tolist() == [2.0, 1.0, np.inf]
