param(
    [Parameter(Mandatory = $true)]
    [string]$BackupPath,
    [string]$PostgresUser = "devconnect",
    [string]$TargetDb = "devconnect_db"
)

$ErrorActionPreference = "Stop"
$DbDumpPath = Join-Path $BackupPath "db.dump"
$UploadsArchivePath = Join-Path $BackupPath "uploads.tar.gz"

if (-not (Test-Path $DbDumpPath)) { throw "Missing $DbDumpPath" }
if (-not (Test-Path $UploadsArchivePath)) { throw "Missing $UploadsArchivePath" }

Write-Host "Ensuring target database '$TargetDb' exists..."
docker compose exec -T db psql -U $PostgresUser -d postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$TargetDb'" | Select-String -Quiet "1"
if (-not $?) {
    docker compose exec -T db psql -U $PostgresUser -d postgres -c "CREATE DATABASE $TargetDb;"
    if ($LASTEXITCODE -ne 0) { throw "Failed to create database $TargetDb" }
}

Write-Host "Restoring database dump into '$TargetDb'..."
Get-Content -Encoding Byte -ReadCount 0 $DbDumpPath | docker compose exec -T db pg_restore -U $PostgresUser -d $TargetDb --clean --if-exists --no-owner
if ($LASTEXITCODE -ne 0) { throw "pg_restore failed" }

Write-Host "Restoring uploads archive into /app/uploads..."
Get-Content -Encoding Byte -ReadCount 0 $UploadsArchivePath | docker compose exec -T backend tar -xzf - -C /app
if ($LASTEXITCODE -ne 0) { throw "uploads restore failed" }

Write-Host "Restore completed successfully into '$TargetDb'."
