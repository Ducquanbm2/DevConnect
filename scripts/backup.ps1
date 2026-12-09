param(
    [string]$BackupDir = "backups",
    [string]$PostgresUser = "devconnect",
    [string]$PostgresDb = "devconnect_db"
)

$ErrorActionPreference = "Stop"
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$TargetDir = Join-Path $BackupDir $Timestamp
New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null

$DbDumpPath = Join-Path $TargetDir "db.dump"
$UploadsArchivePath = Join-Path $TargetDir "uploads.tar.gz"

Write-Host "Backing up PostgreSQL database '$PostgresDb' to $DbDumpPath..."
docker compose exec -T db pg_dump -U $PostgresUser -d $PostgresDb -Fc > $DbDumpPath
if ($LASTEXITCODE -ne 0) { throw "pg_dump failed" }

Write-Host "Backing up /app/uploads volume to $UploadsArchivePath..."
docker compose exec -T backend tar -czf - -C /app uploads > $UploadsArchivePath
if ($LASTEXITCODE -ne 0) { throw "uploads archive failed" }

Write-Host "Backup completed at $TargetDir"
