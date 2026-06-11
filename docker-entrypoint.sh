#!/bin/sh
set -e

mkdir -p "$(dirname "$BUDGETTE_DB")"

python -c "from app import init_db; init_db()"

# Seed demo data once (demo@budgette.fr / demo) when SEED_DEMO=1
if [ "${SEED_DEMO:-0}" = "1" ] && [ ! -f "${BUDGETTE_DB}.seeded" ]; then
  python seed.py
  touch "${BUDGETTE_DB}.seeded"
fi

exec "$@"
