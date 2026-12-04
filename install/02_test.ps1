# Inicia Backend (puerto 8501) y Frontend (puerto 8502) en el propio servidor.
# La consola debe quedar abierta mientras se prueba. Presionar Ctrl+C para detener ambos.

$ErrorActionPreference = 'Stop'

. (Join-Path $PSScriptRoot 'config.ps1')

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$backendPath = Join-Path $root $BackendDir
$frontendDist = Join-Path $root $FrontendDistDir
$proxyScript = Join-Path $PSScriptRoot 'serve_frontend.py'

if (-not (Test-Path $python)) {
    throw 'Primero ejecutar install\01_setup.ps1'
}
if (-not (Test-Path (Join-Path $backendPath 'main.py'))) {
    throw "Archivo principal de backend inexistente en $backendPath"
}
if (-not (Test-Path (Join-Path $frontendDist 'index.html'))) {
    throw "Build de frontend inexistente en $frontendDist"
}

Write-Host "Iniciando Backend FastAPI en http://127.0.0.1:$BackendPort ..."
$backendProc = Start-Process `
    -FilePath $python `
    -ArgumentList '-m', 'uvicorn', $EntryModule, '--host', '127.0.0.1', '--port', "$BackendPort" `
    -WorkingDirectory $backendPath `
    -PassThru `
    -NoNewWindow

try {
    $healthy = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:$BackendPort/api/v1/health" -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -eq 200) {
                $healthy = $true
                break
            }
        } catch {
            # Reintentar mientras Uvicorn termina de arrancar
        }
    }

    if (-not $healthy) {
        throw "El backend no respondio en http://127.0.0.1:$BackendPort/api/v1/health luego de 30 segundos"
    }

    Write-Host "Backend OK: http://127.0.0.1:$BackendPort/api/v1/health"
    Write-Host "Abrir Frontend en el servidor: http://127.0.0.1:$FrontendPort"

    & $python $proxyScript `
        --dist $frontendDist `
        --host '127.0.0.1' `
        --port $FrontendPort `
        --backend "http://127.0.0.1:$BackendPort"
}
finally {
    if ($backendProc -and -not $backendProc.HasExited) {
        Write-Host "Deteniendo Backend (PID $($backendProc.Id))..."
        Stop-Process -Id $backendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
