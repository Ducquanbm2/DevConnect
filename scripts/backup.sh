#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${1:-backups}/$(date +%Y%m%d_%H%M%S)"
POSTGRES_USER="${POSTGRES_USER:-devconnect}"
POSTGRES_DB="${POSTGRES_DB:-devconnect_db}"

mkdir -p "$BACKUP_DIR"

echo "Backing up PostgreSQL database '$POSTGRES_DB'..."
docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > "$BACKUP_DIR/db.dump"

echo "Backing up /app/uploads..."
docker compose exec -T backend tar -czf - -C /app uploads > "$BACKUP_DIR/uploads.tar.gz"

echo "Backup completed at $BACKUP_DIR"
