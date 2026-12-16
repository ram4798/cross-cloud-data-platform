#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "$0")/.."

echo "Initializing PostgreSQL source database..."

for file in sql/postgres/*.sql; do
    echo "Applying migration: $file"

    docker compose exec -T postgres sh -c \
        'psql -v ON_ERROR_STOP=1 \
        -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
        < "$file"
done

echo "Database initialization completed."
