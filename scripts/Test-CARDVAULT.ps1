[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $VenvPython)) { throw 'Python virtual environment not found. Run Start-CARDVAULT.ps1 first.' }

$BaseRequirements = Join-Path $ProjectRoot 'requirements.txt'
$DevRequirements = Join-Path $ProjectRoot 'requirements-dev.txt'
$DevMarker = Join-Path $ProjectRoot '.venv\.cardvault-dev-requirements.sha256'

$RequirementsHash = (Get-FileHash -LiteralPath $BaseRequirements -Algorithm SHA256).Hash +
                    (Get-FileHash -LiteralPath $DevRequirements -Algorithm SHA256).Hash

$DevNeedsInstall = $true

if (Test-Path -LiteralPath $DevMarker) {
    $SavedHash = (Get-Content -LiteralPath $DevMarker -Raw).Trim()
    if ($SavedHash -eq $RequirementsHash) {
        & $VenvPython -c "import pytest, httpx2; from fastapi.testclient import TestClient"
        if ($LASTEXITCODE -eq 0) {
            & $VenvPython -m pip check
            if ($LASTEXITCODE -eq 0) {
                $DevNeedsInstall = $false
            }
        }
    }
}

if ($DevNeedsInstall) {
    Write-Host 'Installing or repairing CARDVAULT development dependencies...' -ForegroundColor Cyan
    & $VenvPython -m pip install -r $DevRequirements
    if ($LASTEXITCODE -ne 0) { throw 'CARDVAULT development dependency installation failed.' }

    & $VenvPython -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Development dependency validation failed.' }

    Set-Content -LiteralPath $DevMarker -Value $RequirementsHash -Encoding ASCII
}
else {
    Write-Host 'Development dependencies already verified. No installation needed.' -ForegroundColor Green
}

Write-Host 'Running CARDVAULT API tests...' -ForegroundColor Cyan
& $VenvPython -m pytest -q .\tests
if ($LASTEXITCODE -ne 0) { throw 'CARDVAULT API tests failed.' }

Write-Host 'Building CARDVAULT frontend...' -ForegroundColor Cyan
& npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw 'CARDVAULT frontend build failed.' }

Write-Host 'CARDVAULT tests and frontend build passed.' -ForegroundColor Green
