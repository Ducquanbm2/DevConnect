#!/usr/bin/env bash
set -euo pipefail

BACKUP_PATH="${1:?Usage: restore.sh <backup_dir> [target_db] [target_uploads_dir]}"
TARGET_DB="${2:-${TARGET_DB:-${POSTGRES_DB:-devconnect_db}}}"
TARGET_UPLOADS_DIR="${3:-${TARGET_UPLOADS_DIR:-/app/uploads}}"
TARGET_UPLOADS_VOLUME="${TARGET_UPLOADS_VOLUME:-}"
POSTGRES_USER="${POSTGRES_USER:-devconnect}"

if [[ ! "$TARGET_DB" =~ ^[a-zA-Z0-9_]+$ ]]; then
  echo "Invalid target database name: $TARGET_DB" >&2
  exit 1
fi

[ -f "$BACKUP_PATH/db.dump" ] || { echo "Missing $BACKUP_PATH/db.dump" >&2; exit 1; }
[ -f "$BACKUP_PATH/uploads.tar.gz" ] || { echo "Missing $BACKUP_PATH/uploads.tar.gz" >&2; exit 1; }

echo "Ensuring target database '$TARGET_DB' exists..."
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$TARGET_DB'" | grep -q 1 || \
  docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE $TARGET_DB;"

echo "Restoring database dump into '$TARGET_DB'..."
cat "$BACKUP_PATH/db.dump" | docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d "$TARGET_DB" --clean --if-exists --no-owner

if [[ -n "$TARGET_UPLOADS_VOLUME" ]]; then
  echo "Restoring uploads archive into Docker volume '$TARGET_UPLOADS_VOLUME'..."
  docker volume create "$TARGET_UPLOADS_VOLUME" >/dev/null
  cat "$BACKUP_PATH/uploads.tar.gz" | docker run --rm -i -v "${TARGET_UPLOADS_VOLUME}:/restore_target" alpine:3.20 sh -c "rm -rf /restore_target/* && tar -xzf - -C /restore_target"
  echo "Restore completed into DB '$TARGET_DB' and volume '$TARGET_UPLOADS_VOLUME'"
else
  echo "Restoring uploads archive into directory '$TARGET_UPLOADS_DIR' (inside backend container)..."
  docker compose exec -T backend sh -c "mkdir -p '$TARGET_UPLOADS_DIR'"
  cat "$BACKUP_PATH/uploads.tar.gz" | docker compose exec -T backend tar -xzf - -C "$TARGET_UPLOADS_DIR"
  echo "Restore completed into DB '$TARGET_DB' and directory '$TARGET_UPLOADS_DIR'"
fi
