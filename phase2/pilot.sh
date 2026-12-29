#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for entry in 'pilot_WHERE WHERE' 'control_WHERE WHERE' 'control_NOREC NOREC' 'pilot_NOREC NOREC';do
    read -r tag method <<< "$entry"
    if test -f "results/$tag/complete"; then continue; fi
    echo "$(date -Is) $entry"
    bash run.sh "$tag" "$method" 719 300 15
done
python3 compare.py

