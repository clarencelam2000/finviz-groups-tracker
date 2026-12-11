# ATRP sensitivity study: reproduction scripts (2026-12-04)

Throwaway research scripts behind `knowledge/atrp-sensitivity-2026-12.md` and the comparison
page `planning/mocks/atrp-sensitivity-2026-12.html`. Not part of the pipeline; no tests.
Run from the repo root, with `$C` any scratch directory:

```bash
C=/tmp/atrp; mkdir -p $C/yc
python3 knowledge/investigations/atrp-sensitivity/fetch.py $C          # ~1 min: 2y Yahoo daily bars per picks ticker + SPY
python3 knowledge/investigations/atrp-sensitivity/build.py $C $PWD     # per-pick features → $C/events.pkl
python3 knowledge/investigations/atrp-sensitivity/score.py $C 10       # A–H tables at a 10-session hold (use 5 for 5)
python3 knowledge/investigations/atrp-sensitivity/score2.py $C 10      # I: is the streak just "extended"? + random-flag band
python3 knowledge/investigations/atrp-sensitivity/score3.py $C 10      # J: vs Focus's existing atr_ext_50
python3 knowledge/investigations/atrp-sensitivity/score_run20.py $C 10   # ATRP-RUN20: top-20% 20d-return runners, quintiles, chop/trend, tail (use 5 for 5)
```

Metric: each pick's forward log return minus the mean of all picks on the same date, shown as
%. Reported per event, per ticker, and per date (one number per date: the fair read).
