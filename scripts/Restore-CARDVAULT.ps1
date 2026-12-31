[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ApiBase = 'http://127.0.0.1:8765'

try {
    $backups = @(Invoke-RestMethod -Uri "$ApiBase/api/backups" -Method Get -TimeoutSec 10)
} catch {
    Write-Host 'CARDVAULT API is not running. Start CARDVAULT first, then retry.' -ForegroundColor Red
    exit 1
}

if ($backups.Count -eq 0) {
    Write-Host 'No CARDVAULT backups were found.' -ForegroundColor Yellow
    exit 0
}

Write-Host ''
Write-Host 'Available CARDVAULT backups (newest first):' -ForegroundColor Cyan
for ($i = 0; $i -lt $backups.Count; $i++) {
    $item = $backups[$i]
    $created = ([datetime]$item.created_at).ToLocalTime().ToString('yyyy-MM-dd HH:mm:ss')
    $size = [math]::Round($item.size_bytes / 1MB, 2)
    Write-Host ("[{0}] {1} | {2} MB | {3}" -f ($i + 1), $created, $size, $item.id)
}

$selection = Read-Host 'Enter the number of the backup to restore (blank to cancel)'
if ([string]::IsNullOrWhiteSpace($selection)) {
    Write-Host 'Restore cancelled.' -ForegroundColor Yellow
    exit 0
}

$number = 0
if (-not [int]::TryParse($selection, [ref]$number) -or $number -lt 1 -or $number -gt $backups.Count) {
    Write-Host 'Invalid selection. No changes were made.' -ForegroundColor Red
    exit 1
}

$chosen = $backups[$number - 1]
Write-Host ''
Write-Host 'WARNING: restoring this snapshot replaces the current collection database.' -ForegroundColor Yellow
Write-Host 'CARDVAULT will automatically create a recovery backup of the current database first.' -ForegroundColor Gray
Write-Host "Selected: $($chosen.id)" -ForegroundColor Cyan
$confirmation = Read-Host 'Type RESTORE to continue'
if ($confirmation -cne 'RESTORE') {
    Write-Host 'Restore cancelled. No changes were made.' -ForegroundColor Yellow
    exit 0
}

try {
    $result = Invoke-RestMethod -Uri "$ApiBase/api/backups/$($chosen.id)/restore" -Method Post -TimeoutSec 120
} catch {
    Write-Host "Restore failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

Write-Host ''
Write-Host 'CARDVAULT database restored successfully.' -ForegroundColor Green
Write-Host "Restored snapshot: $($result.restored_backup_id)"
Write-Host "Automatic recovery copy: $($result.recovery_backup_id)" -ForegroundColor Cyan
Write-Host 'The recovery copy can be selected later to return to the state from before this restore.' -ForegroundColor Gray
exit 0
