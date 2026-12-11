#!/usr/bin/env bash
set -euo pipefail

BACKUP_ROOT="${1:-backups}"
SOURCE_DB="${2:-${POSTGRES_DB:-devconnect_db}}"
SOURCE_UPLOADS_DIR="${3:-${SOURCE_UPLOADS_DIR:-/app/uploads}}"
POSTGRES_USER="${POSTGRES_USER:-devconnect}"

if [[ ! "$SOURCE_DB" =~ ^[a-zA-Z0-9_]+$ ]]; then
  echo "Invalid database name: $SOURCE_DB" >&2
  exit 1
fi

BACKUP_DIR="$BACKUP_ROOT/$(date +%Y%m%d_%H%M%S)"
mkdir -p "$BACKUP_DIR"

echo "Backing up PostgreSQL database '$SOURCE_DB'..."
docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$SOURCE_DB" -Fc > "$BACKUP_DIR/db.dump"

echo "Backing up '$SOURCE_UPLOADS_DIR'..."
docker compose exec -T backend tar -czf - -C "$SOURCE_UPLOADS_DIR" . > "$BACKUP_DIR/uploads.tar.gz"

echo "Backup completed at $BACKUP_DIR"
