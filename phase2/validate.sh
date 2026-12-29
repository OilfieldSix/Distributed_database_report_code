#!/usr/bin/env bash
set -euo pipefail
[[ $(id -un) == pgcourse ]]
cd "$(dirname "$0")"
export PATH="$HOME/pg18/bin:$PATH" PGHOST="$HOME/socket" PGPORT=55438
exec 9>"$HOME/experiment.lock"
flock -n 9
work=$(mktemp -d "$HOME/runs/validation.XXXXXXXX")
cp -a "$HOME/pristine" "$work/data"
pg_ctl -w -D "$work/data" -l "$work/startup.log" start
trap 'pg_ctl -w -D "$work/data" stop' EXIT
psql -X -d test -v ON_ERROR_STOP=1 -f validate.sql >truth-table.txt
cat truth-table.txt

