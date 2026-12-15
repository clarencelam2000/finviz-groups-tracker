## 2026-12-12 — CI-FAST-PIPELINE-CHROMIUM

**Status:** PR open; safe to close after merge.
- #517 merged (shard Chromium install 6–11 s, no apt on any shard). #508 closed: owner set the ruleset (6 required checks; "up to date" left off on purpose, data bots push several times a day).
- Same launch-check-then-apt step now in the 8 data workflows (collect, collect_held, collect_held_preclose, collect_morning, collect_picks, collect_preclose_status, probe_picks, theme_breadth) and `smoke_live.yml`. Same runner (ubuntu-22.04) and Playwright pin (1.44.0) as the proven shards; on a failed launch it falls back to the old apt install, so worst case is the old speed.
- **Check:** next 10:05 morning run and tonight's EOD/picks logs: `Install dependencies` shorter, no `::warning::Chromium launch failed`.
- Still open: CI-FAST-WAITS.
