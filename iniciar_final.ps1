# Ejecuta la versión de Python aislada de esta aplicación.
param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8502
)

$ErrorActionPreference = "Stop"
$AppDir = $PSScriptRoot
$AppFile = Join-Path $AppDir "app.py"
$PythonExe = Join-Path $AppDir ".venv\Scripts\python.exe"
$VersionFile = Join-Path $AppDir "python_version.txt"

if (-not (Test-Path -LiteralPath $AppFile -PathType Leaf)) {
    Write-Host "No se encontró app.py en $AppDir." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    Write-Host "No se encontró .venv. Ejecutá primero .\instalar_entorno.ps1." -ForegroundColor Red
    exit 1
}

if (Test-Path -LiteralPath $VersionFile -PathType Leaf) {
    $WantedVersion = (Get-Content -LiteralPath $VersionFile -First 1).Trim()
    $ActualVersion = & $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "No se pudo consultar la versión de Python del .venv." -ForegroundColor Red
        exit $LASTEXITCODE
    }
    if ($ActualVersion.Trim() -ne $WantedVersion) {
        Write-Host "El .venv usa Python $($ActualVersion.Trim()); se requiere $WantedVersion." -ForegroundColor Red
        exit 1
    }
}

& $PythonExe -c "import streamlit, pandas, plotly, openpyxl, pyproj, pyxlsb"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Faltan dependencias. Ejecutá .\instalar_entorno.ps1 y revisá el error." -ForegroundColor Red
    exit $LASTEXITCODE
}

Set-Location -LiteralPath $AppDir
$PythonFiles = @(
    Get-ChildItem -LiteralPath $AppDir -File -Filter "*.py" |
        ForEach-Object { $_.FullName }
)
$SourceDir = Join-Path $AppDir "src"
if (Test-Path -LiteralPath $SourceDir -PathType Container) {
    $PythonFiles += @(
        Get-ChildItem -LiteralPath $SourceDir -Recurse -File -Filter "*.py" |
            ForEach-Object { $_.FullName }
    )
}

if ($PythonFiles.Count -gt 0) {
    & $PythonExe -m py_compile $PythonFiles
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Hay errores de sintaxis en los archivos Python." -ForegroundColor Red
        exit $LASTEXITCODE
    }
}

$Listeners = @(Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
if ($Listeners.Count -gt 0) {
    $OwnerIds = ($Listeners.OwningProcess | Sort-Object -Unique) -join ", "
    Write-Host "El puerto $Port ya está ocupado (PID: $OwnerIds)." -ForegroundColor Red
    Write-Host "No se detuvo ningún proceso. Probá con .\iniciar_final.ps1 -Port 8503." -ForegroundColor Yellow
    exit 1
}

$Address = "127.0.0.1"
Write-Host "Python: $PythonExe" -ForegroundColor Cyan
Write-Host "URL: http://$Address`:$Port" -ForegroundColor Green
Write-Host "Para detener la aplicación, presioná Ctrl+C." -ForegroundColor Yellow

& $PythonExe -m streamlit run $AppFile "--server.port=$Port" "--server.address=$Address"
exit $LASTEXITCODE
