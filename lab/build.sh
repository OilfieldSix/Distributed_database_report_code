#!/usr/bin/env bash
set -euo pipefail
[[ $(id -un) == pgcourse ]] || exit 2
cd "$HOME"
case "$1" in
  postgres)
    echo '441dfae4280cae3e0425e5f876f80559fb0731c140f1aae22b3e5a54d0411bfd  postgresql-18.7.tar.bz2' | sha256sum -c -
    if [[ ! -d postgresql-18.7 ]]; then
      python3 -m tarfile -e postgresql-18.7.tar.bz2 .
    fi
    cd postgresql-18.7
    ./configure --prefix="$HOME/pg18" --enable-coverage CFLAGS='-O0 -g'
    make -j8
    make install
    "$HOME/pg18/bin/postgres" --version
    ;;
  sqlancer)
    cd sqlancer
    test "$(git rev-parse HEAD)" = a513c87781ed879e5aae6bc78f8b6c6056bd7a99
    mvn -B -ntp package -DskipTests -Djacoco.skip=true
    ;;
  *) exit 2 ;;
esac
