[CmdletBinding()]
param(
    [ValidateSet('App', 'Api')]
    [string]$Action = 'App'
)

$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $ProjectRoot

$ApiHealthUrl = 'http://127.0.0.1:8765/api/health'
$FrontendUrl = 'http://127.0.0.1:5173/'

function Get-CARDVAULTApiHealth {
    try {
        $health = Invoke-RestMethod -Uri $ApiHealthUrl -Method Get -TimeoutSec 2
        if ($health.app -eq 'CARDVAULT' -and $health.status -eq 'ok' -and $health.database -eq 'connected') {
            return $health
        }
    }
    catch {
        return $null
    }
    return $null
}

function Test-CARDVAULTFrontend {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $FrontendUrl -TimeoutSec 2
        return ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400)
    }
    catch {
        return $false
    }
}

function Start-CARDVAULTServiceWindow {
    param(
        [Parameter(Mandatory = $true)][string]$ServiceName,
        [Parameter(Mandatory = $true)][string]$ScriptPath,
        [Parameter(Mandatory = $true)][string]$PidPath,
        [Parameter(Mandatory = $true)][scriptblock]$HealthCheck,
        [int]$TimeoutSeconds = 35
    )

    if (& $HealthCheck) {
        Write-Host "$ServiceName is already running." -ForegroundColor DarkGray
        return
    }

    $arguments = @(
        '-NoProfile',
        '-NoExit',
        '-ExecutionPolicy', 'Bypass',
        '-File', "`"$ScriptPath`""
    )
    $process = Start-Process -FilePath 'powershell.exe' -ArgumentList $arguments -PassThru
    Set-Content -LiteralPath $PidPath -Value $process.Id -Encoding ASCII

    Write-Host "Starting $ServiceName..." -ForegroundColor Cyan
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    do {
        if (& $HealthCheck) {
            Write-Host "$ServiceName is ready." -ForegroundColor Green
            return
        }

        $stillRunning = Get-Process -Id $process.Id -ErrorAction SilentlyContinue
        if (-not $stillRunning) {
            break
        }
        Start-Sleep -Seconds 1
    } while ((Get-Date) -lt $deadline)

    throw "$ServiceName did not become ready. Check its PowerShell window for the startup error."
}

$PythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $PythonCommand) {
    throw 'Python 3.11+ is required but was not found on PATH.'
}
& $PythonCommand.Source -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw 'Python 3.11 or newer is required. The interpreter found on PATH is too old.'
}

$VenvPython = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Host 'Creating CARDVAULT Python virtual environment...' -ForegroundColor Cyan
    & $PythonCommand.Source -m venv (Join-Path $ProjectRoot '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python virtual environment.' }
}

Write-Host 'Checking CARDVAULT backend dependencies...' -ForegroundColor Cyan
$BaseRequirements = Join-Path $ProjectRoot 'requirements.txt'
$BaseMarker = Join-Path $ProjectRoot '.venv\.cardvault-base-requirements.sha256'
$BaseHash = (Get-FileHash -LiteralPath $BaseRequirements -Algorithm SHA256).Hash
$BaseNeedsInstall = $true

if (Test-Path -LiteralPath $BaseMarker) {
    $SavedBaseHash = (Get-Content -LiteralPath $BaseMarker -Raw).Trim()

    if ($SavedBaseHash -eq $BaseHash) {
        & $VenvPython -c "import fastapi, uvicorn"
        if ($LASTEXITCODE -eq 0) {
            & $VenvPython -m pip check
            if ($LASTEXITCODE -eq 0) {
                $BaseNeedsInstall = $false
            }
        }
    }
}

if ($BaseNeedsInstall) {
    Write-Host 'Installing or repairing CARDVAULT backend dependencies...' -ForegroundColor Cyan
    & $VenvPython -m pip install -r $BaseRequirements
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }

    & $VenvPython -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency validation failed.' }

    Set-Content -LiteralPath $BaseMarker -Value $BaseHash -Encoding ASCII
}
else {
    Write-Host 'Backend dependencies already verified. No installation needed.' -ForegroundColor Green
}

if ($Action -eq 'App') {
    $NodeCommand = Get-Command node -ErrorAction SilentlyContinue
    $NpmCommand = Get-Command npm -ErrorAction SilentlyContinue
    if (-not $NodeCommand -or -not $NpmCommand) {
        throw 'Node.js and npm are required to open the CARDVAULT interface.'
    }

    if (-not (Test-Path -LiteralPath (Join-Path $ProjectRoot 'node_modules'))) {
        Write-Host 'Installing frontend dependencies (first run only)...' -ForegroundColor Cyan
        & npm.cmd install
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    }
}

$RuntimeDir = Join-Path $ProjectRoot 'runtime'
$LogDir = Join-Path $RuntimeDir 'logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$ApiScript = Join-Path $ProjectRoot 'scripts\Run-API.ps1'
$ApiPidPath = Join-Path $RuntimeDir 'api-window.pid'
$ApiHealthCheck = { return [bool](Get-CARDVAULTApiHealth) }
Start-CARDVAULTServiceWindow -ServiceName 'CARDVAULT API' -ScriptPath $ApiScript -PidPath $ApiPidPath -HealthCheck $ApiHealthCheck -TimeoutSeconds 40

if ($Action -eq 'App') {
    $FrontendScript = Join-Path $ProjectRoot 'scripts\Run-Frontend.ps1'
    $FrontendPidPath = Join-Path $RuntimeDir 'frontend-window.pid'
    $FrontendHealthCheck = { return [bool](Test-CARDVAULTFrontend) }
    Start-CARDVAULTServiceWindow -ServiceName 'CARDVAULT interface' -ScriptPath $FrontendScript -PidPath $FrontendPidPath -HealthCheck $FrontendHealthCheck -TimeoutSeconds 35
    Start-Process $FrontendUrl
    Write-Host ''
    Write-Host 'CARDVAULT interface opened: http://127.0.0.1:5173' -ForegroundColor Green
}
else {
    Start-Process 'http://127.0.0.1:8765/docs'
    Write-Host ''
    Write-Host 'CARDVAULT API documentation opened: http://127.0.0.1:8765/docs' -ForegroundColor Green
}

Write-Host 'Data location: %LOCALAPPDATA%\CARDVAULT' -ForegroundColor Gray
Write-Host 'Use the CARDVAULT control panel to check status or stop the services.' -ForegroundColor Gray
