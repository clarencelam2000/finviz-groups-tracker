# research-data: frozen inputs for the research studies

This branch holds the raw inputs our studies were run on, so a study can be rerun byte for byte after the chat
folder that made it is gone. It has no history in common with the app branch; nothing here is served or deployed.
Made 2026-12-24 (FINDINGS-AUDIT, knowledge/findings-index.md on the default branch). Research only.

Fetch without checking it out:

    git fetch origin research-data:refs/remotes/origin/research-data   # this refspec also works in a single-branch clone
    git archive origin/research-data bars10y | tar x -C /tmp          # or: git show origin/research-data:<path> > file

| Path | What it is | Used by |
|---|---|---|
| `bars10y/bars10y.tar.gz.part-00..02` | The 10-year Yahoo daily chart cache (2,308 symbols: radar industry + theme members as of 2026-12-20, plus SPY, QQQ, IWM; 2016-12 to 2026-12-18; Yahoo chart JSON, one file per ticker). Split in 45 MB parts for GitHub's file limit. Copied from the quant channel's `stockbee/cache/bars10y.tar.gz`. | Every 10-year study: setup ledger, stockbee, rested leg, divergence, entries/exits, reclaim, leader tops, leader greens, SPY-linked, rank-volume, ... |
| `timesfm/round1/` | TimesFM round-1 frozen raw results (2026-12-27 audit): `results.csv.gz` (18,600 name-origins), `canary.csv`, `aggregate.csv`, `multivariate.csv`, scripts, spec, summary, AGY outputs and logs — 23 files, 7,802,943 bytes, sha256 in `timesfm/round1/SHA256SUMS`. Persistence over tidiness: full tables, nothing kept small. | `knowledge/timesfm-round1-2026-12.md` (PR #738), `scripts/timesfm/round1/` |
| `timesfm/round2/` | TimesFM round-2 frozen raw results (2026-12-27 audit): `events.csv.gz` (7,224 leader-break entries), `monthly2.csv.gz`, `groups.csv`, `features_ev/mo.csv.gz`, scripts, summary/consistency/reread JSONs (summary2 truncated as written, preserved), AGY prompts+outputs verbatim and logs — 27 files, 13,523,645 bytes, plus deep dive, sha256 in `timesfm/round2/SHA256SUMS`. Persistence over tidiness: full tables, nothing kept small. | `knowledge/timesfm-round2-2026-12.md` (PR #738), `scripts/timesfm/round2/` |
| `timesfm/round3/` | TimesFM round-3 frozen raw results (2026-12-27 audit): `setups_with_forecasts.csv.gz` (41,452 setup entries), `forecasts.csv.gz` (177,213 forecasts), `market_daily.csv.gz` (291-feature panel), `surprise.csv.gz`, tonight card, scripts, summary/feature-defs JSONs, AGY prompts+outputs verbatim and logs — 26 files, 56,527,859 bytes, plus deep dive, sha256 in `timesfm/round3/SHA256SUMS`. Persistence over tidiness: full tables, nothing kept small. | `knowledge/timesfm-round3-2026-12.md` (PR #738), `scripts/timesfm/round3/` |
| `timesfm/round4/` | TimesFM round-4 frozen raw results (2026-12-27 persistence audit completion): `setups_with_forecasts4.csv.gz` (split `part-00/01` for blob-API limit, cat to reconstruct), `forecasts4.csv.gz`, `market_daily4.csv.gz` (322-feature panel), embeddings, groups, early pool, surprise, tonight card, scripts, summary/feature-defs JSONs, AGY prompts+outputs verbatim, deep dive and logs — 47 files, 116,034,381 bytes, sha256 in `timesfm/round4/SHA256SUMS`. Persistence over tidiness: full tables, nothing kept small. | `knowledge/timesfm-round4-2026-12.md` (PR #738), `scripts/timesfm/round4/` |
| `bottom_timer/data/*.pkl` | Bottom-timer inputs: `yahoo_adj.pkl` (37 Yahoo series 1990 to 2026-12-18, pandas MultiIndex field x ticker), `yahoo_raw.pkl`, `spy_unadj.pkl`, `setup_events.pkl` (30,248 ETF U&R setups for the switch test). | `scripts/bottom_timer/`, `knowledge/bottom-timer-2026-12.md` |
| `bottom_timer/screenshots/` | The owner's three X-post screenshots the marker dates were read from. | same |

Join and check the bar cache:

    cat bars10y.tar.gz.part-* > bars10y.tar.gz
    sha256sum bars10y.tar.gz      # ec1899815b86f5d5cc82d15ee8c449d50d30692cbdc25cd5e3c851319ff684e8
    tar xzf bars10y.tar.gz -C /tmp    # -> /tmp/bars10y/<TICKER>.json (and an empty bars_video/)

The pickles are pandas pickles written by our own scripts; load them only from this branch (a pickle runs code on load).

Add a new frozen input here when a study's only copy of its input would otherwise live in a chat folder, with a row
in this table and its sha256.
