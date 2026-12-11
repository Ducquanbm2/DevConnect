param(
    [Parameter(Mandatory = $true)]
    [string]$BackupPath,
    [string]$PostgresUser = "devconnect",
    [string]$TargetDb = "devconnect_db",
    [string]$TargetUploadsDir = "/app/uploads",
    [string]$TargetUploadsVolume = ""
)

$ErrorActionPreference = "Stop"
if ($TargetDb -notmatch '^[a-zA-Z0-9_]+$') {
    throw "Invalid target database name: $TargetDb"
}

$DbDumpPath = Join-Path $BackupPath "db.dump"
$UploadsArchivePath = Join-Path $BackupPath "uploads.tar.gz"

if (-not (Test-Path $DbDumpPath)) { throw "Missing $DbDumpPath" }
if (-not (Test-Path $UploadsArchivePath)) { throw "Missing $UploadsArchivePath" }

$Stamp = Get-Date -Format "yyyyMMddHHmmss"
$RemoteDump = "/tmp/devconnect_restore_$Stamp.dump"
$RemoteUploads = "/tmp/devconnect_restore_uploads_$Stamp.tar.gz"

Write-Host "Ensuring target database '$TargetDb' exists..."
$DbExists = (docker compose exec -T db psql -U $PostgresUser -d postgres -tc "SELECT 1 FROM pg_database WHERE datname = '$TargetDb'").Trim()
if ($DbExists -ne "1") {
    docker compose exec -T db psql -U $PostgresUser -d postgres -c "CREATE DATABASE $TargetDb;"
    if ($LASTEXITCODE -ne 0) { throw "Failed to create database $TargetDb" }
}

Write-Host "Restoring database dump into '$TargetDb'..."
docker compose cp $DbDumpPath "db:$RemoteDump"
if ($LASTEXITCODE -ne 0) { throw "Failed to copy dump into db container" }
docker compose exec -T db pg_restore -U $PostgresUser -d $TargetDb --clean --if-exists --no-owner $RemoteDump
$RestoreCode = $LASTEXITCODE
docker compose exec -T db rm -f $RemoteDump | Out-Null
if ($RestoreCode -ne 0) { throw "pg_restore failed" }

if (-not [string]::IsNullOrWhiteSpace($TargetUploadsVolume)) {
    Write-Host "Restoring uploads archive into Docker volume '$TargetUploadsVolume'..."
    docker volume create $TargetUploadsVolume | Out-Null
    $AbsArchive = (Resolve-Path $UploadsArchivePath).Path
    docker run --rm -v "${AbsArchive}:/backup.tar.gz:ro" -v "${TargetUploadsVolume}:/restore_target" alpine:3.20 sh -c "rm -rf /restore_target/* && tar -xzf /backup.tar.gz -C /restore_target"
    if ($LASTEXITCODE -ne 0) { throw "uploads volume restore failed" }
    Write-Host "Restore completed successfully into DB '$TargetDb' and volume '$TargetUploadsVolume'."
} else {
    Write-Host "Restoring uploads archive into directory '$TargetUploadsDir'..."
    docker compose exec -T backend sh -c "mkdir -p '$TargetUploadsDir'"
    docker compose cp $UploadsArchivePath "backend:$RemoteUploads"
    if ($LASTEXITCODE -ne 0) { throw "Failed to copy uploads archive into backend container" }
    docker compose exec -T backend tar -xzf $RemoteUploads -C $TargetUploadsDir
    $TarCode = $LASTEXITCODE
    docker compose exec -T backend rm -f $RemoteUploads | Out-Null
    if ($TarCode -ne 0) { throw "uploads restore failed" }
    Write-Host "Restore completed successfully into DB '$TargetDb' and directory '$TargetUploadsDir'."
}
