# TimesFM rounds 1–4 — scripts and run order

Study doc: `knowledge/timesfm-2026-12.md` (findings, pitch, cold-replication
methodology, check figures). Small results: `knowledge/timesfm/`
(summary JSONs, `dose_tables.csv`, `dose_curves.png`, tonight-card example).
Big forecast/event caches are **not** in the repo (owner's frozen-data
question on PR #718 is still open); the VM scripts below regenerate them.

Model: TimesFM 3.0, checkpoint `google/timesfm-3.0-pytorch`.
Versions: `timesfm[torch]` (and round-3 `yfinance`) were pip-installed
unpinned on the VM and their exact versions were **not recorded**;
logged environment is torch 2.14.1+cu130, Python 3.13, Colab T4.
Pin and record versions on any rerun.
**Licence: the 3.0 weights are non-commercial / non-production only**
(2.5 is Apache-2.0). Research use here; any live place would need a
licence check, distillation into native features, or a managed route
(e.g. BigQuery `AI.FORECAST`, where commercial use is permitted through
Google Cloud). Nothing here is wired into the app, scans or alerts.

## Shape of every round

1. A `*_vm.py` script runs **on a Colab T4 VM only**: it fetches the public
   `research-data` bars10y cache on the VM (sha256 verified against
   `SHA256SUMS`, joined `bars10y.tar.gz` sha256
   `ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8`),
   installs `timesfm[torch]` on the
   VM, runs inference, writes small CSV/JSON outputs under `/content/`.
   No credentials go on the VM; no big data passes through anywhere else.
2. Outputs are downloaded, the session is stopped and verified gone
   (`colab ls` → no active sessions).
3. A local `analyze*.py` reads the downloaded tables and writes the summary
   (shuffle permutations use `np.random.default_rng(7)` in every round;
   stop exits fill at the stop price even on a gap through it —
   `exitp=stop` when the day's low ≤ stop, in the round-2/3 VM scripts).
   JSON. Local scripts take the data folder from `TIMESFM_DATA`
   (default: current directory).

## Run order

Round 1 (monthly origins, ranking / vol / breadth):

```
colab new --gpu T4 -s timesfm
colab upload -s timesfm scripts/timesfm/round1/probe_vm.py content/probe_vm.py
colab exec -s timesfm -f probe_vm.py --timeout 600        # fetch + sha256 + untar bars on VM
colab upload -s timesfm scripts/timesfm/round1/run_pilot_vm.py content/run_pilot_vm.py
colab exec -s timesfm -f run_pilot_vm.py --timeout 900
colab upload -s timesfm scripts/timesfm/round1/run_aggregate_vm.py content/run_aggregate_vm.py
colab exec -s timesfm -f run_aggregate_vm.py --timeout 900
# download results.csv.gz aggregate.csv canary.csv multivariate.csv run_meta.json
colab stop -s timesfm
TIMESFM_DATA=<download dir> python3 scripts/timesfm/round1/analyze.py   # run inside that dir
```

Check figures: 18,600 rows, 83 monthly origins, TF IC +0.0256,
vol QLIKE 0.5515. (`install_smoke_vm.py` was the install probe.)

Round 2 (event origins through entries, quantile reads, series forecasts):

```
colab new --gpu T4 -s timesfm2
colab upload -s timesfm2 scripts/timesfm/round2/run_round2_vm.py content/run_round2_vm.py
colab exec -s timesfm2 -f run_round2_vm.py --timeout 1400
colab upload -s timesfm2 scripts/timesfm/round2/run_features_vm.py content/run_features_vm.py
colab exec -s timesfm2 -f run_features_vm.py --timeout 1100
# download events.csv.gz monthly2.csv.gz groups.csv features_ev.csv.gz features_mo.csv.gz meta*.json
colab stop -s timesfm2
TIMESFM_DATA=<round1+2 dir> python3 scripts/timesfm/round2/reread_round1.py
TIMESFM_DATA=<round2 dir> python3 scripts/timesfm/round2/analyze_round2.py
TIMESFM_DATA=<round2 dir> python3 scripts/timesfm/round2/consistency.py
```

Check figures: 7,224 events, plain leader-break U&R +0.275R,
99,907 + 44,002 series, CU 599.80 → 599.28.
Note: the original `summary2.json` was truncated mid-write at
`greens_x_tf`; `knowledge/timesfm/summary_round2.json` is that file with
the incomplete tail removed and the object closed (48 keys). The
greens × TF numbers live in the study doc and `consistency_round2.json`.

Round 3 (wide fan: other setups, day-2/3, mid-trade, market panel,
counterfactuals, LOCO, sizing, tonight card):

```
colab new --gpu T4 -s timesfm3
colab upload -s timesfm3 scripts/timesfm/round3/run_round3_vm.py content/run_round3_vm.py
timeout 2400 colab exec -s timesfm3 -f run_round3_vm.py --timeout 2200
colab upload -s timesfm3 scripts/timesfm/round3/run_tonight_vm.py content/run_tonight_vm.py
timeout 900 colab exec -s timesfm3 -f run_tonight_vm.py --timeout 800
# download setups/forecasts/market_daily/surprise/tonight2/meta3/feature_defs
colab stop -s timesfm3   # verify: colab ls -> no active sessions
TIMESFM_DATA=<round3 dir> TIMESFM_GROUPS=<round2 groups.csv> \
  python3 scripts/timesfm/round3/analyze_round3.py
```

Check figures: 41,452 setups, 177,213 forecasts, 291 market features,
leader plain +0.275R, tonight candidates 275 on 2026-12-18.

## AGY

`agy/` holds the brainstorm/pitch prompts and outputs verbatim, per round.
Models and quota are logged in the study doc § AGY use. Prompts carry the
owner's rules 16/17/19 and the no-required-cutoffs instruction inside them.

Round 4 (repo-exact setups, mid-trade, 322-feature gate, early emergence,
embeddings; deep dive `knowledge/timesfm-round4-2026-12.md`):

```
colab new --gpu T4 -s timesfm4c
colab upload -s timesfm4c scripts/timesfm/round4/run_round4_vm.py content/run_round4_vm.py
colab exec -s timesfm4c -f run_round4_vm.py   # chain in round4/run4_chain.sh
# download summary/forecasts/setups/market/early/groups/surprise/tonight outputs
colab stop -s timesfm4c   # verify: colab ls -> no active sessions
python3 scripts/timesfm/round4/analyze_round4.py
python3 scripts/timesfm/round4/cpu_timing.py  # CPU nightly timing probe
```

Check figures: 57,364 setups, 190,673 forecasts, 322 market features,
20,687 early-pool rows, 9,317 group rows, tonight 300; leader15 +5R width
dose −3.758/−3.540/−3.363/−1.888/+0.218R. AGY prompts/outputs verbatim in
`scripts/timesfm/agy/round4-*` (brainstorm Neon XHigh, pitch Neon High;
quota after: 97% weekly / 99% 5-hour remaining).
