# =====================================================================
# preparar_paquetes_offline.ps1
# Ejecutar UNA VEZ en la PC donde la app YA FUNCIONA (carpeta de la app).
# Genera:
#   requirements.txt    -> lista exacta de paquetes del .venv
#   python_version.txt  -> versión de Python (ej. 3.11)
#   wheels\             -> instaladores de todos los paquetes (sin internet)
# Uso:   .\preparar_paquetes_offline.ps1
# =====================================================================
$ErrorActionPreference = "Continue"
$AppDir = $PSScriptRoot
Set-Location $AppDir
$Py = Join-Path $AppDir ".venv\Scripts\python.exe"

if (-not (Test-Path $Py)) {
    Write-Host "No existe .venv en $AppDir. Ejecutá primero .\instalar_entorno.ps1 en esta PC." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}

& $Py -c "import streamlit, pandas, plotly, openpyxl" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "El .venv no tiene streamlit/pandas/plotly/openpyxl. Revisalo antes de exportar." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}

Write-Host "1/3 Guardando requirements.txt..." -ForegroundColor Cyan
& $Py -m pip freeze |
    Where-Object { $_ -and $_ -notmatch '^\s*(-e|#)' -and $_ -notmatch ' @ ' } |
    Set-Content -Path (Join-Path $AppDir "requirements.txt") -Encoding ascii

& $Py -c "import sys;print('%d.%d' % sys.version_info[:2])" |
    Set-Content -Path (Join-Path $AppDir "python_version.txt") -Encoding ascii
$ver = (Get-Content (Join-Path $AppDir "python_version.txt") -First 1).Trim()
Write-Host "    Python $ver" -ForegroundColor Cyan

Write-Host "2/3 Descargando paquetes a .\wheels (requiere internet una sola vez)..." -ForegroundColor Cyan
$Wheels = Join-Path $AppDir "wheels"
New-Item -ItemType Directory -Force -Path $Wheels | Out-Null
& $Py -m pip download -r requirements.txt -d $Wheels --use-feature=truststore
if ($LASTEXITCODE -ne 0) {
    & $Py -m pip download -r requirements.txt -d $Wheels
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "No se pudieron descargar todos los paquetes (red/certificados)." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}

$n = (Get-ChildItem $Wheels -File).Count
Write-Host "3/3 Listo: $n archivos en .\wheels" -ForegroundColor Green
Write-Host "Copiá la carpeta completa de la app (SIN .venv) a la otra PC y ejecutá .\instalar_entorno.ps1" -ForegroundColor Green
Read-Host "Enter para salir"
