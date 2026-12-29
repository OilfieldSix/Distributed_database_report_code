#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == pgcourse ]] || exit 2
run_one() {
    if test -f "results/$1/complete"; then return; fi
    echo "$(date -Is) start $*"
    bash run.sh "$@"
    echo "$(date -Is) done $1"
}
run_one idle EMPTY 0 0
run_one trial_WHERE WHERE 719 300
run_one trial_NOREC NOREC 719 300
for seed in 101 202 303; do
    for oracle in WHERE NOREC; do
        run_one "A_${oracle}_$seed" "$oracle" "$seed" 1800
        python3 report.py
    done
done
bash html.sh
