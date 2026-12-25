#!/bin/sh
# run_all.sh - the whole fundamentals study in order (FUND-EARLY, 2026-12-25). Set SEC_CONTACT_EMAIL to YOUR OWN contact email first
# (SEC asks automated clients for one; never commit it), LG_ROOT to the leader-greens folder and FUND_ROOT to an output folder.
# Downloads ~25 min and ~6 GB of scratch; the rest ~25 min on 4 cores.   sh run_all.sh [fetch]   (without "fetch": only the analysis)
set -e
cd "$(dirname "$0")"
P="python3 -I"
if [ "$1" = "fetch" ]; then $P fetch_sec.py; $P fetch_ownership.py; $P fetch_splits.py; $P build_13f.py; $P build_insider.py; fi
$P build_fund.py; $P build_base.py; $P fund_attach.py
$P eval_lead.py; $P build_wide.py
$P clean_growth.py
$P eval_scan.py
for s in price price_fs fund; do $P eval_model.py fit $s & done; wait
for s in price_own all; do $P eval_model.py fit $s & done; wait
$P eval_model.py table; $P early_list.py
$P survivorship.py
# dated.py (names worth $1B+ on the date, 2011-2026) needs the panel of scripts/early_leaders_hold/ (PR 727) in $EL first:
if [ -n "$EL" ] && [ -f "$EL/wide_meta.pkl" ]; then $P dated.py; fi
# filed.py: the app's rules on the day each report was filed; needs dated.py's dated_panel.parquet and dated_breaks.parquet
if [ -n "$EL" ] && [ -f "$EL/wide_meta.pkl" ]; then $P filed.py; fi
# then copy the tables to knowledge/leader_greens/fundamentals/ and run growth_card_numbers.py: the app's GROWTH_TESTED is that file
