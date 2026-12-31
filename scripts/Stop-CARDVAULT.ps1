$ErrorActionPreference = 'Continue'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$RuntimeDir = Join-Path $ProjectRoot 'runtime'

$ManagedWindows = @(
    @{ PidFile = 'api-window.pid'; Script = (Join-Path $ProjectRoot 'scripts\Run-API.ps1'); Label = 'API' },
    @{ PidFile = 'frontend-window.pid'; Script = (Join-Path $ProjectRoot 'scripts\Run-Frontend.ps1'); Label = 'interfaz' }
)

foreach ($Entry in $ManagedWindows) {
    $PidPath = Join-Path $RuntimeDir $Entry.PidFile
    if (-not (Test-Path -LiteralPath $PidPath)) { continue }

    $PidValue = (Get-Content -LiteralPath $PidPath -Raw -ErrorAction SilentlyContinue).Trim()
    if ($PidValue -match '^\d+$') {
        $ProcessInfo = Get-CimInstance Win32_Process -Filter "ProcessId = $PidValue" -ErrorAction SilentlyContinue
        $CommandLine = ''
        if ($ProcessInfo) { $CommandLine = [string]$ProcessInfo.CommandLine }
        $IsPowerShell = $ProcessInfo -and ([string]$ProcessInfo.Name -match '^(powershell|pwsh)\.exe$')
        $IsExpectedScript = $CommandLine.IndexOf([string]$Entry.Script, [StringComparison]::OrdinalIgnoreCase) -ge 0

        if ($IsPowerShell -and $IsExpectedScript) {
            & taskkill.exe /PID ([int]$PidValue) /T /F 2>$null | Out-Null
            Write-Host "CARDVAULT $($Entry.Label) stopped." -ForegroundColor Green
        }
        elseif ($ProcessInfo) {
            Write-Warning "Skipped PID $PidValue because it is not the expected CARDVAULT $($Entry.Label) launcher."
        }
    }

    Remove-Item -LiteralPath $PidPath -Force -ErrorAction SilentlyContinue
}

Write-Host 'CARDVAULT managed service windows are stopped (or were not running).' -ForegroundColor Green
