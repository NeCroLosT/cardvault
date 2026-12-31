[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ApiBase = 'http://127.0.0.1:8765'

try {
    $null = Invoke-RestMethod -Uri "$ApiBase/api/health" -Method Get -TimeoutSec 3
} catch {
    Write-Host 'CARDVAULT API is not running. Start CARDVAULT first, then retry.' -ForegroundColor Red
    exit 1
}

try {
    $backup = Invoke-RestMethod -Uri "$ApiBase/api/backups" -Method Post -TimeoutSec 60
} catch {
    Write-Host "Backup failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ''
Write-Host 'CARDVAULT backup created and integrity-checked.' -ForegroundColor Green
Write-Host "Backup ID: $($backup.id)" -ForegroundColor Cyan
Write-Host "Size:      $([math]::Round($backup.size_bytes / 1MB, 2)) MB"
Write-Host "SHA-256:   $($backup.sha256)"
Write-Host 'Default folder: %LOCALAPPDATA%\CARDVAULT\backups (unless a custom data path is configured)' -ForegroundColor Gray
Write-Host 'Keep this backup ID if you later need to restore it.' -ForegroundColor Gray
exit 0
