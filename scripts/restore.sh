#!/usr/bin/env bash
set -euo pipefail

BACKUP_PATH="${1:?Usage: restore.sh <backup_dir> [target_db]}"
TARGET_DB="${2:-${POSTGRES_DB:-devconnect_db}}"
POSTGRES_USER="${POSTGRES_USER:-devconnect}"

[ -f "$BACKUP_PATH/db.dump" ]
[ -f "$BACKUP_PATH/uploads.tar.gz" ]

docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$TARGET_DB'" | grep -q 1 || \
  docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE $TARGET_DB;"

cat "$BACKUP_PATH/db.dump" | docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d "$TARGET_DB" --clean --if-exists --no-owner
cat "$BACKUP_PATH/uploads.tar.gz" | docker compose exec -T backend tar -xzf - -C /app

echo "Restore completed into '$TARGET_DB'"
