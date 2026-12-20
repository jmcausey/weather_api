#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

if [[ ! -f .env ]]; then
    echo "Error: .env not found in $PROJECT_ROOT" >&2
    exit 1
fi

set -a
source .env
set +a

SQLITE_DB="${1:-../locations/data/locations.sqlite3}"

if [[ ! -f "$SQLITE_DB" ]]; then
    echo "Error: SQLite database not found: $SQLITE_DB" >&2
    exit 1
fi

exec .venv/bin/python scripts/import_geonames.py \
    --sqlite "$SQLITE_DB"
