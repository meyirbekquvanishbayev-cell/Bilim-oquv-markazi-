#!/usr/bin/env bash
# Local PostgreSQL cluster, private Unix socket, no TCP listener.
set -eu
cd "$(dirname "$0")"
bin="$(pg_config --bindir)"
data="$PWD/.pgdata"
if [ "${1:-start}" = stop ]; then
    exec "$bin/pg_ctl" -D "$data" stop
fi
if [ ! -e "$data/PG_VERSION" ]; then
    "$bin/initdb" -D "$data" --encoding=UTF8 --locale=C.UTF-8 --auth-local=peer --auth-host=reject --no-instructions
    printf "listen_addresses = ''\nunix_socket_directories = '%s'\n" "$data" >> "$data/postgresql.conf"
fi
if ! "$bin/pg_ctl" -D "$data" status >/dev/null; then
    "$bin/pg_ctl" -D "$data" -l "$data/server.log" start
fi
if [ "$("$bin/psql" -h "$data" -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='bilim'")" != 1 ]; then
    "$bin/createdb" -h "$data" bilim
fi
