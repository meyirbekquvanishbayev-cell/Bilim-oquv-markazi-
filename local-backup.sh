#!/usr/bin/env bash
# For the isolated PostgreSQL cluster created by local-db.sh only.
set -eu
cd "$(dirname "$0")"
umask 077
export PGHOST="$PWD/.pgdata"
bin="$(pg_config --bindir)"
mkdir -p backups
out=$(mktemp "backups/bilim-$(date +%Y%m%d-%H%M%S)-XXXXXX.dump")
"$bin/pg_dump" --format=custom --file="$out" bilim
printf 'Zaxira nusxa: %s\n' "$out"
if [ "${1:-}" = verify ]; then
    scratch="bilim_verify_$(date +%s)_$$"
    "$bin/createdb" "$scratch"
    # Only remove the scratch DB created by the preceding successful command.
    trap '"$bin/dropdb" "$scratch"' EXIT
    "$bin/pg_restore" --exit-on-error --no-owner --dbname="$scratch" "$out"
    query="SELECT (SELECT COUNT(*) FROM center_student), (SELECT COUNT(*) FROM center_attendance), (SELECT COALESCE(SUM(amount),0) FROM center_payment WHERE status='approved')"
    restored=$("$bin/psql" -XAt -d "$scratch" -c "$query")
    live=$("$bin/psql" -XAt -d bilim -c "$query")
    if [ "$restored" != "$live" ]; then
        echo "Asosiy va tiklangan baza orasida farq bor." >&2
        exit 1
    fi
    echo "Tiklash tekshiruvi muvaffaqiyatli. O‘quvchilar | Davomatlar | Tushum"
    echo "$restored"
fi
