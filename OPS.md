# OPS.md: how changes get checked, merged and watched

The runbook for getting a change from a branch to production without the owner having to
read code. It covers which PRs need the owner, the checks every PR runs, what happens after
a merge, and what to do when a check fails. Task ID: **CI-GATES** (`.session/SPRINT.md`).

Any agent opening a PR in this repo follows this file. `CLAUDE.md` and `AGENTS.md` point here.

---

## 1. Merge tiers: what needs the owner

Every PR gets one tier, worked out by `scripts/merge_tier.py` from the files and lines it
changes. The highest tier of any file wins, and a file no rule covers is **owner** (deny by
default). The `merge-tier` CI job runs the **base branch's** copy of the script (so a PR can't relabel
itself), labels the PR `tier:auto`, `tier:watched` or `tier:owner`
and keeps one sticky comment (marker `<!-- merge-tier -->`) listing each file's reason.

| Tier | Meaning | Examples |
|------|---------|----------|
| **auto** | Can't change what the owner sees or trades on. Nothing merges by itself today (§ 4). | Session notes, SPRINT, planning, knowledge notes, offline analysis scripts, tests that add coverage, fix-tagged release notes, display-only PWA edits outside the Focus/status code |
| **watched** | Ships to the live app or the ticker-lookup worker, where the after-merge live check (§ 3) can see it break. | Most `docs/` PWA changes, `worker/` |
| **owner** | Changes what gets picked, ranked, flagged, scheduled, stored or spent, or the rules and checks the AI itself works under. Waits for the owner's merge. | Selection, Focus scoring, 10:05/3:30 status rules, any constant in `docs/CLAUDE.md`'s threshold table, a new feature or improvement release, `data/` and CSV schema, `worker-positions/` (D1), `worker-cron/`, scrapers, `generate_ai.py` (spends money), `CLAUDE.md`, `AGENTS.md`, this file, `.claude/`, `.github/`, requirements, the merge-check scripts themselves |

Line-level rules inside a file (see `merge_tier.py` for the exact logic):
- `docs/index.html`: owner if a changed line sits inside one of `SENSITIVE_JS_FUNCS` or touches a
  constant from the threshold table in `docs/CLAUDE.md` (read from the base commit; multi-line
  constants like `SIGNAL_WEIGHTS` count over their whole body). Functions the scoring ones call
  are found automatically, and nested helpers don't hide the outer function.
- `docs/releases.json`: owner if it adds a release tagged anything but `fix`.
- `tests/`: owner if a test file is deleted, tests or asserts are removed, or a skip is added
  (a skip for a missing tool, `shutil.which` or `importorskip` of streamlit/playwright, is allowed).
- `*/CLAUDE.md`: owner if a removed line carries rule wording, or an added line writes a new rule
  (never, must, always, do not).
- `tests/fixtures/`: owner (fixtures hold expected values).

To change what a tier covers, edit `PATH_RULES` / `SENSITIVE_JS_FUNCS` in `scripts/merge_tier.py`
and its tests. That edit is itself owner tier.

In practice nearly everything is owner tier: 220 of 232 merged PRs from Dec 11 2026 to Jan 1 2027 (§ 4),
because most work puts something new on screen or changes scoring.

---

## 2. Checks every PR runs (`.github/workflows/tests.yml`)

| Job | What it checks | Typical failure and fix |
|-----|----------------|------------------------|
| `test` | `pytest` on everything except browser tests (browser tests, any file with a line starting `from playwright`, are skipped by grep, so no manual list), `eval_ai` regression, and `scripts/validate_data.py --base HEAD^1` (the base the PR merge commit was built on) | A real regression: fix the code. A data-check error: see § 5 |
| `lint` | `ruff` (`ruff.toml`: syntax errors and undefined names only, for now) and `scripts/check_static.py` (`node --check` on the PWA's inline script and `docs/sw.js`, JSON parse of `releases.json` and `manifest.json`) | A broken JS edit in `docs/index.html` is caught here before Pages serves it |
| `playwright-changes` → `playwright-shard` (4 machines) → `playwright-test` | Every Playwright test, on ubuntu-22.04 (playwright 1.44 can't install deps on newer images), split over 4 shards (~3 min; files dealt by measured time from `tests/browser_test_times.json`). The whole run shares one Chromium (`tests/pw_shared.py`, each test still gets its own browser context; `PW_SHARED_BROWSER=0` turns it off) (CI-FAST, 2026-12-12). Runs on every merge to the default branch and on PRs touching `docs/`, `dashboard/`, a browser test, `tests/fixtures/`, `tests/conftest.py`, `scripts/delta_config.py`, `requirements*.txt` or `tests.yml`; otherwise skipped and `playwright-test` passes in seconds. Includes `tests/test_pwa_focus_parity.py`: the app's Focus list for the fixture day in `tests/fixtures/focus_parity/` (2026-12-10) must match `scripts/replay_picks.py` | Parity failure: the JS and Python Focus rules drifted. Fix whichever side changed, never loosen the test |
| `worker-test`, `worker-cron-test`, `worker-positions-test` | Each worker's own test suite, then `wrangler deploy --dry-run` (a broken `wrangler.toml` fails here, not after the merge: WORKER-DRY-RUN) | |
| `pr-guards` | `scripts/check_pr_guards.py`: an app change also updates `docs/releases.json` and `docs/sw.js`; no ground-truth CSV header change without the `schema-approved` label | Add the missing release files, or the `no-release` label when nothing is user-facing |
| `merge-tier` | Labels and comments the tier (§ 1). PRs only | Never fails on a tier; fails only on a script error |

**Before merging, whoever merges checks that these are green:** `test`, `lint`, `pr-guards`, `playwright-test`,
`worker-test`, `worker-cron-test`, `worker-positions-test`. GitHub does **not** enforce this, so sessions
merge with the command below, never with a bare API call, and only when the owner has said to. In GitHub's settings, the branch rule
("Dec 2026 CI") only blocks deleting or force-pushing the default branch. Don't add "Require status checks to
pass" or "Require branches to be up to date": § 4 says why. An out-of-date branch is fine to merge unless it
has conflicts (§ 3b), or another PR that touched the same files landed after its last check run; then sync first.

```bash
python3 scripts/dev/merge_green.py 792                       # would it merge? changes nothing
python3 scripts/dev/merge_green.py 792 --merge               # waits for running checks, then merges
python3 scripts/dev/merge_green.py 792 --merge --owner-yes   # owner tier, once the owner said yes
```
It refuses on a failed or missing check, a conflict, a draft, owner tier without the flag, or a code or data file that
default has changed too since the branch last synced (MERGE-GREEN-CHECK).

### Failure emails: keep them for real breaks

GitHub emails the owner for every failed run started from his account, and Claude sessions
push as him. So:
- Feature branches run once per commit (`pull_request` only; push runs only on the default
  branch), and a newer commit on the same PR cancels the older run still in progress.
- Before pushing a new or changed browser test, run it in the session first (harness in
  `knowledge/investigations/playwright-cloud-session-testing.md`). Don't use CI as the place to
  find out whether it works: each red push is an email (Dec 7: 8 in about 30 minutes on PR 475).
- Don't add a temporary trigger that points an after-merge workflow at a feature branch.
  Use `workflow_dispatch` with the branch as the ref instead.

### The description (every PR)

The first section pitches the change to the owner (his words, 2026-12-29: "Pitch me, convince me … Don’t bury the lede"): template sections "The pitch" and "Alpha found, and how to trade it".
The reviewer below also checks it: is the best thing first, does each finding have a recipe and a baseline, is anything from the commits or the study missing?
It also runs the **surface check** (working agreement rule 22, owner 2026-12-30: "Is it evident? Does it help my decisions?") by opening the app's screens, not by reading the PR: would he meet the finding on Today, with names and prices, and on the stock itself?

### Review step (every PR, free)

After opening a PR, the session that opened it starts a **fresh-context reviewer subagent**
(the `code-review` skill or a general agent) on the PR diff, with the PR's goal and this file.
It looks for correctness bugs and for anything that should have raised the tier. Post its
findings as one PR comment (footer per the GitHub rules), fix what is real, and say in the
comment what was fixed and what was judged not a bug. An owner-tier PR is not "ready for the
owner" until this comment exists. For research, selection or pipeline PRs, the reviewer also
runs `knowledge/owner-question-patterns.md` (the owner's recurring follow-ups) and lists any
pattern the PR doesn't answer.

A GitHub Action reviewer that runs without a session needs a paid API key. That is the owner's
call and is not set up (SPRINT **CI-REVIEW-BOT**).

---

## 3. After a merge

| Workflow | When | What it does |
|----------|------|--------------|
| `smoke_live.yml` | Push to the default branch (merges and human pushes; not notes-only) and after **Deploy Cloudflare Workers** | `scripts/smoke_live.py`: waits up to 10 min for Pages to serve the merged `docs/index.html` byte-for-byte, opens the live app in Chromium, requires Picks rows and no page errors, and checks `/health` on all three workers plus the cron worker's `/last` |
| `validate_data.yml` | After every data job (Daily Snapshot, Daily Picks Scrape, Morning Status, Pre-close Status, Generate AI Analysis, Industry Breadth), plus weekday `schedule:` runs at ~12:00 and ~22:30 ET | Freshness (FRESHNESS): `scripts/check_freshness.py` flags any store one session (bar archive: one week) older than its `READY_BY` time allows; opens one **"Stale data YYYY-MM-DD"** issue per ET day and comments on it only when the set of stale stores changes (exit 1); if the check itself breaks (crash, unreadable `bars` ref, exit 2) it opens **"Freshness check failed YYYY-MM-DD"** instead. Never fails the run. Shape: `scripts/validate_data.py --base <commit the data job started from>` on the committed data (default-branch runs only): headers, unique keys, no weekend/holiday dates, rows per date, deltas present for each snapshot date, newest-date group names all in `data/finviz_sector_industry_map.json` (#265; fix by re-running `seed_taxonomy.py`), ranges, `picks_latest` = newest slice of history, JSON parses |
| `pwa_smoke.yml` | `docs/` pushes to the default branch, weekday evenings, and `docs/` PRs (on the PR's own copy) | `scripts/dev/pwa_smoke.js`: opens every tab and reports page errors, NaN text, overflow, failed requests and (at a 320px width, SMOKE-NARROW) text cut off the screen |
| `deploy-workers.yml` | Push touching `worker*/` | Tests then `wrangler deploy`. A failed deploy opens **"Worker deploy failed YYYY-MM-DD"** naming the worker, and the next run where all three deploy closes it (DEPLOY-FAIL-ALERT). The live check can't see this: the old worker still answers |

**After a merge, say it's merged at once, then run `merge_green.py <number> --watch` in the background** (MERGE-AFTER-RUNS). It waits for the runs on the merge commit: **Tests**, plus
whatever else the merge starts (`smoke_live.yml`, `pwa_smoke.yml`, the worker deploy and its live check). Nobody waits on it: speak up only if it fails. Exit 3 means the
PR is merged and a run failed: fix it now (§ 5), and say so. Exit 2 means not everything was checked; run the
same command again. The live check passing says nothing about the tests: on 2027-01-01 the Tests run after a
merge went red on that night's data and was found only by the next PR.

Data jobs push with the Actions token, which never triggers push workflows, so the data check
runs as a `workflow_run` follow-up instead. It does not run inside `collect.yml`, because the
picks gate in `worker-cron` waits for that workflow to succeed, and a data-check failure must
never stop the day's picks.

On failure `smoke_live.yml` and `validate_data.yml` open (or comment on) one issue per day (`pwa_smoke.yml` only shows a red run): **"Live check failed
YYYY-MM-DD"** or **"Data check failed YYYY-MM-DD"**, with the error lines and the run link.

---

## 3b. A PR shows "This branch has conflicts"

Run, on the PR branch, with a clean tree:

```bash
python3 scripts/dev/merge_drivers.py sync
```

It merges the default branch in with the repo's merge drivers (MERGE-DRIVERS): What's New
entries in `docs/releases.json`, the `docs/sw.js` CACHE bump and added markdown rows/lines
(SPRINT, CLAUDE.md, README tables) merge without a hand. When two PRs bumped CACHE to the same
number (a clean merge that ships no bump) it sets CACHE / `current` above default's and commits
that. Then it runs `tests/test_guide_releases.py` and `check_pr_guards.py`. It stops on a file
that still needs a hand (both sides rewrote the same lines; usually `docs/index.html`): fix,
`git add`, `git commit --no-edit`, run it again, push. A `WARNING` about bullets or entries per
date means merge or trim the What's New copy before pushing. GitHub's web "Update branch" button
does not use the drivers. Why and the numbers: `knowledge/investigations/merge-conflicts-2026-12-16.md`.

---

## 4. Auto-merge: off, and why (checked 2027-01-01)

Off by the owner's decision (2027-01-01): **Allow auto-merge** is unticked and no workflow merges anything. Tier labels are information only.

**Don't turn on required status checks or "up to date" on the default branch.** The data jobs push straight to
it. Required checks blocked those pushes on 2026-12-12 (GH013) and the owner removed the rule the same day; on
this personal repo GitHub Actions can't be given a bypass. Separately, those jobs commit 11 to 13 times on a
weekday, so an "up to date" rule would mark open PRs stale all day and rerun their checks.

What 232 merged PRs with a tier label showed (Dec 11 2026 to Jan 1 2027):

| Question | Answer |
|---|---|
| How many could have merged themselves? | 12 (11 auto, 1 watched). The other 220 were owner tier |
| How long did the 11 auto ones wait? | Median 5 minutes; one waited over 8 hours |
| Merged with a check red or unfinished | 8 (4 red: #533, #535, #595, #600; 4 unfinished: #526, #529, #628, #762) |
| Merged while another PR had landed since their last sync | 20. None of the 19 red runs on default traced to two PRs colliding |
| What the red runs were | 17 browser-test failures, 6 of them one flaky test (`test_confirm_exit_edited_fill_sent_as_exit_price`), and 2 lint failures merged red |

Revisit if the auto + watched share passes about a third. It would then need data jobs that push with an
identity the rule lets through, and a merge that still triggers `deploy-workers.yml` and `smoke_live.yml`
(a merge made with the Actions token triggers neither),
and the `merge-tier` job on `pull_request_target` so a PR can't label itself auto. 

---

## 5. When a check fails

1. **Read the run log** (the issue links it). Decide: real break, or a flaky/external cause
   (CDN down, Finviz/Yahoo outage, GitHub incident).
2. **Live check failed**
   - Pages not serving the merged file after 10 min: usually a slow Pages build. Re-run the
     workflow once; if still stale, check the Pages build in Actions.
   - Page errors / no Picks rows: open a fix PR at once. If the cause is a just-merged `docs/`
     change and the fix isn't obvious, revert that merge with a PR (owner merges it).
   - A worker `/health` failing: check its last deploy run; `npx wrangler rollback` in that
     worker's folder restores the previous version (production action: tell the owner).
3. **Worker deploy failed**: the old version keeps running, so nothing is down, but the merged code isn't live. Read
   the run log, fix it in a PR; that merge deploys again and closes the issue.
4. **Data check failed**
   - Find the job that wrote the bad rows (issue run link → triggering workflow). Fix the
     writer first, then repair the data in a separate PR. Repairs to ground-truth CSVs are
     owner tier and follow `.claude/rules/data-pipeline.md`.
   - Known holes are listed in `KNOWN_DELTA_GAPS` in `scripts/validate_data.py` (12 November
     dates, SPRINT **BENCH-QUOTE-FIX-4**). Remove an entry once that date is backfilled. Never
     add an entry just to make a check pass without a SPRINT item explaining the hole.
5. **PR check failed**: fix on the branch. Never skip, delete or loosen a test to go green; the
   tier script turns that into owner tier anyway.
6. **Stale data** (FRESHNESS): the issue names each store and how many sessions behind it is.
   Find the job that writes it (`STORES` in `scripts/check_freshness.py` names the file) and
   check its last run and the cron worker's `/last`. Usually a failed or never-dispatched
   job: rerun it (manual `workflow_dispatch`). If a store is behind on purpose (a job paused,
   a store retired), change its entry in `STORES` in a PR instead of leaving the alert open.
   **"Freshness check failed"** means the checker broke, not the data: read the traceback or
   `CHECK FAILED` line in the run log and fix `scripts/check_freshness.py` (or the `bars` fetch).
7. Close the alert issue with one line on the cause and the fix.

---

## 6. Keeping this current

- Add a CI job to `tests.yml` → add it to § 2 (`tests/test_repo_guards.py` fails if it's missing).
- Change a GitHub setting or branch rule → update § 2 and § 4 in the same session. Read the live rule with
  `gh api repos/{owner}/{repo}/rulesets/{id}`, not from notes.
- Add a data store → add it to `validate_data.run()` and its test, and to `STORES` in
  `scripts/check_freshness.py` with a `READY_BY` time.
- Add a worker → add it to `WORKERS` in `scripts/smoke_live.py`.
- Add a sensitive JS function or a threshold constant → `SENSITIVE_JS_FUNCS` in
  `merge_tier.py`, or the threshold table in `docs/CLAUDE.md` (read automatically).
- Change any of the above → update this file in the same PR.
