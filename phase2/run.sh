#!/usr/bin/env bash
set -euo pipefail
[[ $(id -un) == pgcourse ]] || exit 2
LAB=$(realpath "$(dirname "$0")")
export PATH="$HOME/pg18/bin:$PATH" PGHOST="$HOME/socket" PGPORT=55438
export LC_ALL=C.UTF-8
umask 077
exec 9>"$HOME/experiment.lock"
flock -n 9 || { echo 'Another run is active'; exit 2; }
name=$1; oracle=$2; seed=$3; seconds=$4
[[ $name =~ ^[a-zA-Z0-9_-]+$ && $oracle =~ ^(EMPTY|WHERE|NOREC)$ && $seed =~ ^[0-9]+$ && $seconds =~ ^[0-9]+$ ]]
src="$HOME/postgresql-18.7"
work="$HOME/runs/$name"
out="$LAB/results/$name"
rate=${5:-15}
[[ $rate =~ ^([0-9]|[1-9][0-9]|100)$ ]] || exit 2
tool=sqlancer-arrays
if [[ $name == control_* ]]; then tool=sqlancer; rate=0; fi
test -f "$HOME/$tool/target/sqlancer-2.0.0.jar"
test -f "$HOME/pristine/.ready"
test -s "$HOME/zero.info"
test ! -e "$out"
mkdir "$work"
mkdir -p "$out"
cd "$work"
if [[ $oracle != EMPTY ]]; then
    cpjava="$HOME/classes:$HOME/$tool/target/*:$HOME/$tool/target/lib/*"
    javac -proc:none -cp "$cpjava" -d "$HOME/classes" "$LAB/../lab/CourseRunner.java"
fi
cp -a "$HOME/pristine" data
make -s -C "$src" coverage-clean
pg_ctl -D "$work/data" -l "$work/startup.log" -w start
trap 'pg_ctl -D "$work/data" -m fast -w stop || true' EXIT
psql -X -d test -Atc "select version(),current_user,current_setting('port'),current_setting('data_directory')" > "$out/instance.txt"
grep -Fq "$work/data" "$out/instance.txt"
rc=0
args=(--username pgcourse --host 127.0.0.1 --port 55438 --num-threads 1 --num-tries 100 --exit-code-error 1 --random-seed "$seed" --num-queries 500 --timeout-seconds "$seconds" --print-progress-summary true)
args+=(--num-statement-kind-retries 20)
args+=(postgres --oracle "$oracle")
if [[ $tool == sqlancer-arrays ]]; then args+=(--array-percent "$rate"); fi
sha256sum "$HOME/$tool/target/sqlancer-2.0.0.jar" "$HOME/pg18/bin/postgres" > "$out/binaries.sha256"
printf '%s\n' "${args[*]}" > "$out/options.txt"
start=$(date +%s)
printf '%s\n' "$start" > "$out/start.epoch"
if [[ $oracle != EMPTY ]]; then
    timeout -k 15 "$((seconds + 90))" java -Xmx1400m -cp "$cpjava" CourseRunner "${args[@]}" >console.log 2>&1 || rc=$?
else
    touch console.log
fi
end=$(date +%s)
printf '%s %s %s %s %s %s\n' "$oracle" "$seed" "$seconds" "$start" "$end" "$rc" > "$out/timing.txt"
cp console.log "$out/"
pg_ctl -D "$work/data" -m fast -w stop
trap - EXIT
cp startup.log "$out/"
if [[ -d logs ]]; then tar czf "$out/sqlancer-logs.tar.gz" logs; fi
gzip -c data/log/*.csv > "$out/postgres.csv.gz"
python3 "$LAB/../lab/errors.py" "$out"
cd "$src"
lcov -c -d src/backend --include "$src/src/backend/*" -j 4 --ignore-errors unused -o "$work/live.info" >"$out/lcov.log" 2>&1
grep -q "^SF:$src/src/backend/" "$work/live.info"
if grep '^SF:' "$work/live.info" | grep -v "^SF:$src/src/backend/"; then exit 1; fi
lcov -a "$HOME/zero.info" -a "$work/live.info" -o "$work/coverage.info" >>"$out/lcov.log" 2>&1
lcov --summary "$work/coverage.info" >"$out/summary.txt" 2>&1
gzip -c "$work/coverage.info" > "$out/coverage.info.gz"
cat "$out/summary.txt"
tail -7 "$out/console.log"
if [[ $oracle != EMPTY ]]; then
    grep -Eq 'COURSE_RESULT checks=[1-9]' "$out/console.log"
    [[ $((end-start)) -ge $seconds && $rc -le 1 ]]
fi
touch "$out/complete"
