#!/usr/bin/env bash
set -euo pipefail
[[ $(id -un) == pgcourse ]] || exit 2
LAB=$(realpath "$(dirname "$0")")
cd "$HOME"
export PATH="$HOME/pg18/bin:$PATH" PGHOST="$HOME/socket" PGPORT=55438
umask 077
mkdir -p socket classes runs
if [[ ! -f .course-pw ]]; then
    python3 -c 'import secrets; print(secrets.token_hex(24))' >.course-pw
fi
if [[ ! -f pristine/.ready ]]; then
    initdb -D pristine --locale=C.UTF-8 -E UTF8 --auth-local=peer --auth-host=scram-sha-256 --pwfile="$HOME/.course-pw"
    cat >>pristine/postgresql.conf <<EOF
listen_addresses = '127.0.0.1'
port = 55438
unix_socket_directories = '$HOME/socket'
logging_collector = on
log_destination = 'csvlog'
log_directory = 'log'
log_filename = 'server'
log_rotation_size = 0
log_rotation_age = 0
log_min_messages = warning
log_min_error_statement = error
statement_timeout = '20s'
max_parallel_workers_per_gather = 0
autovacuum = off
jit = off
EOF
    pg_ctl -D pristine -l "$HOME/init-server.log" -w start
    createdb test
    psql -X -d test -c 'select version(),current_user,inet_server_port();'
    pg_ctl -D pristine -w stop
    mv pristine/log "$HOME/init-logs"
    mkdir pristine/log
    touch pristine/.ready
fi
cd postgresql-18.7
make coverage-clean
lcov --capture --initial --directory src/backend --include "$PWD/src/backend/*" --parallel 4 --ignore-errors unused -o "$HOME/zero.info"
test "$(grep -c "^SF:$PWD/src/backend/" "$HOME/zero.info")" -gt 800
if grep '^SF:' "$HOME/zero.info" | grep -v "^SF:$PWD/src/backend/"; then exit 1; fi
