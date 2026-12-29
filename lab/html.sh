#!/usr/bin/env bash
set -euo pipefail
[[ $(id -un) == pgcourse ]] || exit 2
lab=$(realpath "$(dirname "$0")")
out="$lab/results"
cd "$HOME/runs"
inputs=()
for trial in A_{WHERE,NOREC}_{101,202,303}; do
    test -f "$out/$trial/complete"
    inputs+=(-a "$trial/coverage.info")
done
lcov "${inputs[@]}" -o baseline.info >"$out/merged.log" 2>&1
gzip -c baseline.info >"$out/baseline.info.gz"
genhtml --ignore-errors unmapped --title 'PostgreSQL 18.7 | SQLancer | Baseline' --prefix "$HOME/postgresql-18.7/src/backend" -o html baseline.info >"$out/genhtml.log" 2>&1
python3 -m zipfile -c "$out/coverage-html.zip" html
tail -5 "$out/genhtml.log"
