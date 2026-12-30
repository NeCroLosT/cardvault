[CmdletBinding()]
param(
    [string]$Destination = 'G:\workspaces\Projects\cardvault',
    [string]$BlackForgeRoot = 'G:\workspaces\Blackforge',
    [string]$BlackForgeDataRoot = 'G:\workspaces\BlackForgeData',
    [switch]$SkipBlackForgeRegistration
)

$ErrorActionPreference = 'Stop'
$SourceRoot = [IO.Path]::GetFullPath($PSScriptRoot)
$Destination = [IO.Path]::GetFullPath($Destination)
$SamePath = [string]::Equals($SourceRoot.TrimEnd('\'), $Destination.TrimEnd('\'), [StringComparison]::OrdinalIgnoreCase)

Write-Host 'CARDVAULT installer' -ForegroundColor Yellow
Write-Host "Source:      $SourceRoot"
Write-Host "Destination: $Destination"

if (-not $SamePath) {
    if (Test-Path -LiteralPath $Destination) {
        if (Test-Path -LiteralPath (Join-Path $Destination 'blackforge\manifest.json')) {
            Write-Host "An existing CARDVAULT project was found at '$Destination'. Source files will not be overwritten; continuing with registration checks only." -ForegroundColor DarkYellow
        } else {
            throw "Destination already exists and is not an identified CARDVAULT project: '$Destination'. Nothing was overwritten."
        }
    } else {
        $Parent = Split-Path -Parent $Destination
        New-Item -ItemType Directory -Force -Path $Parent | Out-Null
        New-Item -ItemType Directory -Force -Path $Destination | Out-Null
        $ExcludeDirs = @('.git', '.venv', 'node_modules', '__pycache__', '.pytest_cache', 'dist', 'runtime', 'data')
        $ExcludeFiles = @('*.pyc', '*.pid', '.env')
        $RoboArgs = @($SourceRoot, $Destination, '/E', '/COPY:DAT', '/DCOPY:DAT', '/R:2', '/W:1', '/NFL', '/NDL', '/NP')
        if ($ExcludeDirs.Count -gt 0) {
            $RoboArgs += '/XD'
            foreach ($DirName in $ExcludeDirs) { $RoboArgs += (Join-Path $SourceRoot $DirName) }
        }
        if ($ExcludeFiles.Count -gt 0) {
            $RoboArgs += '/XF'
            foreach ($FilePattern in $ExcludeFiles) { $RoboArgs += $FilePattern }
        }
        & robocopy.exe @RoboArgs | Out-Host
        $RoboCode = $LASTEXITCODE
        if ($RoboCode -ge 8) { throw "Project copy failed (robocopy exit code $RoboCode). Inspect the destination before retrying." }
    }
}

New-Item -ItemType Directory -Force -Path (Join-Path $Destination 'runtime\logs') | Out-Null

$Git = Get-Command git -ErrorAction SilentlyContinue
$VcsType = 'none'
if ($Git -and -not (Test-Path -LiteralPath (Join-Path $Destination '.git'))) {
    & git -C $Destination init | Out-Null
    if ($LASTEXITCODE -eq 0) {
        & git -C $Destination add -A
        if ($LASTEXITCODE -eq 0) {
            & git -C $Destination -c user.name='CARDVAULT Bootstrap' -c user.email='cardvault-bootstrap@local.invalid' commit -m 'chore: establish CARDVAULT project baseline' | Out-Null
            if ($LASTEXITCODE -eq 0) { $VcsType = 'git' }
        }
    }
} elseif (Test-Path -LiteralPath (Join-Path $Destination '.git')) {
    $VcsType = 'git'
}
if (Test-Path -LiteralPath (Join-Path $Destination '.git')) { $VcsType = 'git' }

if (-not $SkipBlackForgeRegistration) {
    $RegistryPath = Join-Path $BlackForgeRoot 'workspace\registry\projects.json'
    $ProjectSchemaPath = Join-Path $BlackForgeRoot 'workspace\registry\schemas\project.schema.json'
    if (-not (Test-Path -LiteralPath $RegistryPath) -or -not (Test-Path -LiteralPath $ProjectSchemaPath)) {
        Write-Warning "CARDVAULT was copied, but BlackForge registry files were not found at '$BlackForgeRoot'. Run this installer again with the correct BlackForgeRoot after verifying the registry, or use -SkipBlackForgeRegistration."
    } else {
        $Registry = Get-Content -LiteralPath $RegistryPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($null -eq $Registry.projects) { throw 'BlackForge registry does not contain a projects array. Registration stopped.' }
        $Existing = @($Registry.projects | Where-Object { $_.id -eq 'cardvault' })
        if ($Existing.Count -gt 0) {
            $ExistingPath = [IO.Path]::GetFullPath([string]$Existing[0].path)
            if (-not [string]::Equals($ExistingPath.TrimEnd('\'), $Destination.TrimEnd('\'), [StringComparison]::OrdinalIgnoreCase)) {
                throw "The BlackForge registry already contains id 'cardvault' at '$ExistingPath'. No registry changes were made."
            }
            Write-Host 'CARDVAULT is already registered at this path. Registry left unchanged.' -ForegroundColor Green
        } else {
            $ProjectRecord = [ordered]@{
                id = 'cardvault'
                name = 'CARDVAULT'
                description = 'Local-first TCG collection manager, card catalogue and printing tracker.'
                path = $Destination
                kind = 'application'
                status = 'active'
                vcs = $(if ($VcsType -eq 'git') { [ordered]@{ type = 'git'; root = $Destination } } else { [ordered]@{ type = 'none' } })
                runtime = [ordered]@{
                    languages = @('Python', 'TypeScript')
                    tools = @('Python 3.13', 'Node.js', 'npm', 'FastAPI', 'SQLite', 'Vite', 'PowerShell')
                }
                memory = [ordered]@{ enabled = $true; path = 'projects/cardvault' }
                access = [ordered]@{ read = $true; write = $true; execute = $true }
                tags = @('tcg', 'collection-management', 'card-catalogue', 'scanner')
            }
            $BackupPath = "$RegistryPath.cardvault-backup-$(Get-Date -Format 'yyyyMMdd-HHmmss').json"
            Copy-Item -LiteralPath $RegistryPath -Destination $BackupPath
            $UpdatedProjects = @($Registry.projects) + @([pscustomobject]$ProjectRecord)
            $Registry.projects = $UpdatedProjects
            $Json = $Registry | ConvertTo-Json -Depth 20
            $TempPath = "$RegistryPath.cardvault.tmp"
            [IO.File]::WriteAllText($TempPath, $Json, ([System.Text.UTF8Encoding]::new($false)))
            $null = Get-Content -LiteralPath $TempPath -Raw -Encoding UTF8 | ConvertFrom-Json
            Move-Item -LiteralPath $TempPath -Destination $RegistryPath -Force
            Write-Host "Registered CARDVAULT in BlackForge. Backup: $BackupPath" -ForegroundColor Green
        }

        if (Test-Path -LiteralPath $BlackForgeDataRoot) {
            New-Item -ItemType Directory -Force -Path (Join-Path $BlackForgeDataRoot 'memory\projects\cardvault') | Out-Null
        }
        $RegistrationInfo = [ordered]@{
            project_id = 'cardvault'
            project_path = $Destination
            registry_path = $RegistryPath
            registered = $true
            registered_at = (Get-Date).ToUniversalTime().ToString('o')
            access_flags_are_metadata_only = $true
        }
        $RegistrationJson = $RegistrationInfo | ConvertTo-Json -Depth 10
        [IO.File]::WriteAllText((Join-Path $Destination 'blackforge\registration.json'), $RegistrationJson, ([System.Text.UTF8Encoding]::new($false)))
    }
} else {
    Write-Host 'BlackForge registration skipped by request.' -ForegroundColor DarkYellow
}

Write-Host ''
Write-Host 'Installation stage completed.' -ForegroundColor Green
Write-Host "Project: $Destination"
Write-Host 'Next: run scripts\Start-CARDVAULT.ps1 inside the installed project.'
Write-Host 'NOTE: registry access flags are intent metadata. They do not enforce sandbox/OS permissions by themselves.' -ForegroundColor Yellow
