[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot
$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $VenvPython)) { throw 'Python virtual environment not found. Run Start-CARDVAULT.ps1 first.' }

Write-Host 'Running CARDVAULT API tests...' -ForegroundColor Cyan
& $VenvPython -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'CARDVAULT API tests failed.' }

Write-Host 'Building CARDVAULT frontend...' -ForegroundColor Cyan
& npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw 'CARDVAULT frontend build failed.' }

Write-Host 'CARDVAULT tests and frontend build passed.' -ForegroundColor Green
