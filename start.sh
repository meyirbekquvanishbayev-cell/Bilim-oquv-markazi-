#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if grep -q '^DB_HOST=\.pgdata$' .env 2>/dev/null; then
    ./local-db.sh
fi
.venv/bin/python manage.py migrate --noinput
exec .venv/bin/python manage.py runserver "127.0.0.1:${1:-8000}"
