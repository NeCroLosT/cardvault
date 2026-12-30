[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

Write-Host 'CARDVAULT · Local development launcher' -ForegroundColor Yellow

$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
$NodeCommand = Get-Command node -ErrorAction SilentlyContinue
$NpmCommand = Get-Command npm -ErrorAction SilentlyContinue
if (-not $PythonCommand) { throw 'Python 3.11+ is required but was not found on PATH.' }
if (-not $NodeCommand -or -not $NpmCommand) { throw 'Node.js and npm are required but were not found on PATH.' }

$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Host '[1/4] Creating Python virtual environment...' -ForegroundColor Cyan
    & python -m venv (Join-Path $ProjectRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python virtual environment.' }
}
Write-Host '[2/4] Checking backend dependencies...' -ForegroundColor Cyan
& $VenvPython -m pip install -r (Join-Path $ProjectRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }

if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot 'node_modules'))) {
    Write-Host '[3/4] Installing frontend dependencies (first run only)...' -ForegroundColor Cyan
    & npm.cmd install
    if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
} else {
    Write-Host '[3/4] Frontend dependencies already present.' -ForegroundColor DarkGray
}

$RuntimeDir = Join-Path $ProjectRoot 'runtime'
$LogDir = Join-Path $RuntimeDir 'logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$ApiScript = Join-Path $ProjectRoot 'scripts\Run-API.ps1'
$FrontendScript = Join-Path $ProjectRoot 'scripts\Run-Frontend.ps1'
$ApiProcess = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-File', "`"$ApiScript`"") -PassThru
$FrontendProcess = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoExit', '-ExecutionPolicy', 'Bypass', '-File', "`"$FrontendScript`"") -PassThru
Set-Content -LiteralPath (Join-Path $RuntimeDir 'api-window.pid') -Value $ApiProcess.Id -Encoding ASCII
Set-Content -LiteralPath (Join-Path $RuntimeDir 'frontend-window.pid') -Value $FrontendProcess.Id -Encoding ASCII

Write-Host '[4/4] Waiting for local services...' -ForegroundColor Cyan
Start-Sleep -Seconds 3
Start-Process 'http://127.0.0.1:5173'
Write-Host ''
Write-Host 'CARDVAULT UI:  http://127.0.0.1:5173' -ForegroundColor Green
Write-Host 'CARDVAULT API: http://127.0.0.1:8765/docs' -ForegroundColor Green
Write-Host 'Data location: %LOCALAPPDATA%\CARDVAULT' -ForegroundColor Gray
Write-Host 'Stop both service windows with scripts\Stop-CARDVAULT.ps1' -ForegroundColor Gray
