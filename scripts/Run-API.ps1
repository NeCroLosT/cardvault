$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python)) { throw "Python virtual environment not found. Run Start-CARDVAULT.ps1 first." }
if (-not $env:CARDVAULT_DATA_DIR) { $env:CARDVAULT_DATA_DIR = Join-Path $env:LOCALAPPDATA 'CARDVAULT' }
New-Item -ItemType Directory -Force -Path $env:CARDVAULT_DATA_DIR | Out-Null
Set-Location -LiteralPath $ProjectRoot
& $Python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8765
