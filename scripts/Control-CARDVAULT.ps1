$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$StartScript = Join-Path $PSScriptRoot 'Start-CARDVAULT.ps1'
$StopScript = Join-Path $PSScriptRoot 'Stop-CARDVAULT.ps1'
$ImportScript = Join-Path $PSScriptRoot 'Import-YGJSON-Catalog.py'
$Python = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
$ApiHealthUrl = 'http://127.0.0.1:8765/api/health'
$FrontendUrl = 'http://127.0.0.1:5173/'

function Get-CARDVAULTApiHealth {
    try {
        $health = Invoke-RestMethod -Uri $ApiHealthUrl -Method Get -TimeoutSec 3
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

function Wait-ForEnter {
    [void](Read-Host 'Pulsa ENTER para volver al panel')
}

while ($true) {
    Clear-Host
    $apiHealth = Get-CARDVAULTApiHealth
    $frontendOnline = Test-CARDVAULTFrontend

    Write-Host '==============================================' -ForegroundColor DarkCyan
    Write-Host '             CARDVAULT CONTROL                ' -ForegroundColor Yellow
    Write-Host '          The TCG Collection System           ' -ForegroundColor DarkGray
    Write-Host '==============================================' -ForegroundColor DarkCyan
    if ($apiHealth) {
        Write-Host ' API:       ONLINE  | DB: connected | Schema: ' -NoNewline -ForegroundColor Green
        Write-Host ([string]$apiHealth.database_schema_version) -ForegroundColor Green
    }
    else {
        Write-Host ' API:       OFFLINE' -ForegroundColor Red
    }
    if ($frontendOnline) {
        Write-Host ' Interfaz:  ONLINE  | http://127.0.0.1:5173' -ForegroundColor Green
    }
    else {
        Write-Host ' Interfaz:  OFFLINE' -ForegroundColor DarkGray
    }
    Write-Host ''
    Write-Host '  1. Abrir CARDVAULT (iniciar API + interfaz)'
    Write-Host '  2. Abrir documentación de la API (Swagger)'
    Write-Host '  3. Comprobar API y base de datos'
    Write-Host '  4. Cerrar CARDVAULT (detener los servicios)'
    Write-Host '  5. Importar/actualizar catálogo Yu-Gi-Oh!'
    Write-Host '  6. Salir'
    Write-Host ''
    $selection = Read-Host 'Elige una opcion'

    switch ($selection) {
        '1' {
            try {
                & $StartScript -Action App
                Write-Host 'CARDVAULT está listo.' -ForegroundColor Green
            }
            catch {
                Write-Host ('No se pudo abrir CARDVAULT: ' + $_.Exception.Message) -ForegroundColor Red
            }
            Wait-ForEnter
        }
        '2' {
            try {
                & $StartScript -Action Api
                Write-Host 'La documentación de la API está abierta en el navegador.' -ForegroundColor Green
            }
            catch {
                Write-Host ('No se pudo abrir la API: ' + $_.Exception.Message) -ForegroundColor Red
            }
            Wait-ForEnter
        }
        '3' {
            $health = Get-CARDVAULTApiHealth
            if ($health) {
                Write-Host ''
                Write-Host 'API: ONLINE' -ForegroundColor Green
                Write-Host ('Aplicación:       ' + $health.app + ' ' + $health.version)
                Write-Host ('Base de datos:    ' + $health.database)
                Write-Host ('Esquema:          v' + $health.database_schema_version)
                Write-Host ('Cartas catálogo:  ' + $health.catalog_card_count)
                Write-Host ('Entradas colección: ' + $health.collection_item_count)
                Write-Host ('Ruta de datos:    ' + $health.database_path)
                Write-Host ('Swagger:          http://127.0.0.1:8765/docs')
            }
            else {
                Write-Host ''
                Write-Host 'API: OFFLINE o sin respuesta válida.' -ForegroundColor Red
                Write-Host 'Usa la opción 2 para iniciar la API y abrir Swagger.' -ForegroundColor Yellow
            }
            Wait-ForEnter
        }
        '4' {
            & $StopScript
            Wait-ForEnter
        }
        '5' {
            if ($apiHealth) {
                Write-Host ''
                Write-Host 'Antes de importar, cierra CARDVAULT con la opción 4.' -ForegroundColor Yellow
                Wait-ForEnter
                continue
            }
            if (-not (Test-Path -LiteralPath $Python)) {
                Write-Host 'No existe el entorno Python. Abre CARDVAULT una vez con la opción 1.' -ForegroundColor Red
                Wait-ForEnter
                continue
            }
            try {
                Write-Host ''
                Write-Host 'El importador descargará el dataset ygjson y verificará sus SHA-256.' -ForegroundColor Cyan
                Write-Host 'No descarga imágenes ni importa precios. Tu colección no se elimina.' -ForegroundColor Gray
                & $Python $ImportScript
                if ($LASTEXITCODE -eq 0) {
                    Write-Host 'Catálogo importado. Abre CARDVAULT con la opción 1 para verlo.' -ForegroundColor Green
                }
                else {
                    Write-Host ('El importador terminó con código ' + $LASTEXITCODE + '.') -ForegroundColor Red
                }
            }
            catch {
                Write-Host ('No se pudo importar el catálogo: ' + $_.Exception.Message) -ForegroundColor Red
            }
            Wait-ForEnter
        }
        '6' { return }
        default {
            Write-Host 'Opción no válida.' -ForegroundColor Yellow
            Start-Sleep -Seconds 1
        }
    }
}
