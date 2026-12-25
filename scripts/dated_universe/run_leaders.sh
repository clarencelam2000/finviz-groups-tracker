#!/usr/bin/env bash
# run_leaders.sh — the leader studies, unchanged, in a folder made by build_leader_root.py. Usage: bash run_leaders.sh DST ; about an hour on 4 cores.
# Each step logs to DST/log/<step>.log; a failed step is named at the end and the rest go on.
set -u
D=$1; mkdir -p "$D/log"; export LG_ROOT="$D"; fail=""
run() { local n=$1; shift; ( cd "$1" && shift && python3 "$@" ) > "$D/log/$n.log" 2>&1 || fail="$fail $n"; echo "$n $(date +%T)" >> "$D/log/steps"; }
run opt1 "$D/code" build_opt1.py
run opt1_fills "$D/code" addon_opt1_fills.py
run opt1_flags "$D/code" opt1_green_flags.py
run model_book "$D/code" build_model_book.py
run states "$D/next/score" build_states.py
run opt4 "$D/opt4" build_opt4.py
run opt4_base "$D/opt4" baseline_opt4.py
run opt4_e6 "$D/opt4" addon_e6.py
run opt3 "$D/opt3" build_groups.py
run opt2 "$D/opt2" build_opt2.py
run opt2_an "$D/opt2" analyze_opt2.py
run score "$D/next/score" analyze_score.py
run edge1 "$D/next/edges" edge1_emergence.py
run edge2 "$D/next/edges" edge2_fallen.py
run edge3 "$D/next/edges" edge3_groups.py
run held "$(cd "$(dirname "$0")" && pwd)" held_returns.py "$D"
run edge3_ic "$D/next/edges" edge3_ic_check.py
run edge3_themes "$D/next/edges" edge3_themes.py
echo "failed:${fail:- none}" | tee -a "$D/log/steps"
