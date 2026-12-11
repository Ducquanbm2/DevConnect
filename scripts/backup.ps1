param(
    [string]$BackupDir = "backups",
    [string]$PostgresUser = "devconnect",
    [string]$PostgresDb = "devconnect_db",
    [string]$SourceUploadsDir = "/app/uploads"
)

$ErrorActionPreference = "Stop"
if ($PostgresDb -notmatch '^[a-zA-Z0-9_]+$') {
    throw "Invalid database name: $PostgresDb"
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$TargetDir = Join-Path $BackupDir $Timestamp
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

$DbDumpPath = Join-Path $TargetDir "db.dump"
$UploadsArchivePath = Join-Path $TargetDir "uploads.tar.gz"

$RemoteDump = "/tmp/devconnect_backup_$Timestamp.dump"
$RemoteUploads = "/tmp/devconnect_uploads_$Timestamp.tar.gz"

Write-Host "Backing up PostgreSQL database '$PostgresDb' to $DbDumpPath..."
docker compose exec -T db pg_dump -U $PostgresUser -d $PostgresDb -Fc -f $RemoteDump
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed" }
docker compose cp "db:$RemoteDump" $DbDumpPath
if ($LASTEXITCODE -ne 0) { throw "Failed to copy db.dump from container" }
docker compose exec -T db rm -f $RemoteDump | Out-Null

Write-Host "Backing up '$SourceUploadsDir' to $UploadsArchivePath..."
docker compose exec -T backend tar -czf $RemoteUploads -C $SourceUploadsDir .
if ($LASTEXITCODE -ne 0) { throw "uploads archive failed" }
docker compose cp "backend:$RemoteUploads" $UploadsArchivePath
if ($LASTEXITCODE -ne 0) { throw "Failed to copy uploads.tar.gz from container" }
docker compose exec -T backend rm -f $RemoteUploads | Out-Null

Write-Host "Backup completed at $TargetDir"
