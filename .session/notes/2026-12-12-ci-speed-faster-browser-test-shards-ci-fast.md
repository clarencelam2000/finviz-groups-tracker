## 2026-12-12 — CI speed: faster browser-test shards (CI-FAST)

**Status:** PR open; safe to close once CI is green and it merges.

**Measured first (CI, last 40 PR runs):** PRs that skip browser tests already finish in ~1 min.
PRs touching `docs/`/dashboard take ~3.5–4 min, almost all of it the 4 browser shards
(~45 s pip install + 125–150 s tests each).

**Landed (one PR):**
- `tests/pw_shared.py` + `tests/conftest.py`: one Chromium for the whole pytest run; every
  `browser.new_page()`/`new_context()` is a fresh context, closed on `browser.close()` or at the
  end of the `with sync_playwright()` block. No test file edited. Local browser suite 524 s → 452 s,
  same results. `PW_SHARED_BROWSER=0` turns it off. Test: `tests/test_pw_shared.py`.
- `tests.yml`: shards install `requirements-test.txt` + dev only; the shard holding
  `tests/test_functional_playwright.py` (Streamlit) also installs streamlit/plotly/pyarrow at the
  `requirements.txt` pins. Files dealt by measured time (`tests/browser_test_times.json`,
  fallback 2.5 s per test). `--durations=15` in the shard log for the next tuning pass.

**Not done, tracked:** CI-FAST-WAITS (285 fixed sleeps ≈ 2 min of suite; needs per-wait conditions).
Auto-merge for the auto tier still waits on the owner (OPS.md § 4).

**Next:** compare the PR's shard times with the ~200 s baseline; if a shard shows a missing
import, add that package to `requirements-test.txt`.
