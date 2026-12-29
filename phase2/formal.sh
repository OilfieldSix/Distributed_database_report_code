#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == pgcourse ]]
for seed in 101 202 303; do
    for method in WHERE NOREC; do
        tag="B_${method}_$seed"
        if test -e "results/$tag/complete"; then continue; fi
        echo "$(date -Is) start $tag"
        bash run.sh "$tag" "$method" "$seed" 1800 15
        grep -E 'COURSE_RESULT|ARRAY_STATS' "results/$tag/console.log"
        grep -Eq 'ARRAY_STATS .*completed=[1-9]' "results/$tag/console.log"
        echo "$(date -Is) done $tag"
    done
done
python3 compare.py --formal

