$ErrorActionPreference = 'Continue'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$RuntimeDir = Join-Path $ProjectRoot 'runtime'
foreach ($Name in @('api-window.pid', 'frontend-window.pid')) {
    $PidPath = Join-Path $RuntimeDir $Name
    if (Test-Path -LiteralPath $PidPath) {
        $PidValue = (Get-Content -LiteralPath $PidPath -Raw).Trim()
        if ($PidValue -match '^\d+$') {
            & taskkill.exe /PID ([int]$PidValue) /T /F 2>$null | Out-Null
        }
        Remove-Item -LiteralPath $PidPath -Force -ErrorAction SilentlyContinue
    }
}
Write-Host 'CARDVAULT development windows stopped (where they were still running).' -ForegroundColor Green
