# =====================================================================
# instalar_entorno.ps1
# Crea/recrea el entorno .venv de la app en ESTA PC.
# - Usa .\wheels (o ..\PAQUETES_PY) si existe: instala SIN internet.
# - Si no hay wheels, instala desde internet usando los certificados de Windows.
# Uso:   .\instalar_entorno.ps1            (automático)
#        .\instalar_entorno.ps1 -Online    (forzar internet)
# =====================================================================
param([switch]$Online)
$ErrorActionPreference = "Continue"
$AppDir = $PSScriptRoot
Set-Location $AppDir

$Req = Join-Path $AppDir "requirements.txt"
if (-not (Test-Path $Req)) {
    Write-Host "Falta requirements.txt en $AppDir (generalo con preparar_paquetes_offline.ps1)." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}
$Wanted = ""
if (Test-Path (Join-Path $AppDir "python_version.txt")) {
    $Wanted = (Get-Content (Join-Path $AppDir "python_version.txt") -First 1).Trim()
}

# ---------- 1) Buscar un Python base (misma versión que los paquetes) ----------
$cands = @()
if ($Wanted -and (Get-Command py -ErrorAction SilentlyContinue)) {
    $p = & py "-$Wanted" -c "import sys;print(sys.executable)" 2>$null
    if ($LASTEXITCODE -eq 0 -and $p) { $cands += $p.Trim() }
}
$verDir = if ($Wanted) { "Python" + $Wanted.Replace(".", "") } else { "Python311" }
$cands += @(
    "$env:LOCALAPPDATA\Programs\Python\$verDir\python.exe",
    "C:\Program Files\Python\$verDir\python.exe",
    "C:\$verDir\python.exe",
    "$env:LOCALAPPDATA\anaconda3\python.exe",
    "$env:USERPROFILE\anaconda3\python.exe",
    "C:\ProgramData\anaconda3\python.exe"
) | Where-Object { Test-Path $_ }
$cands += Get-Command python -All -ErrorAction SilentlyContinue |
    Where-Object { $_.Source -notlike "*WindowsApps*" -and $_.Source -notlike "*\.venv\*" } |
    ForEach-Object { $_.Source }

$Base = $null; $BaseVer = ""
foreach ($c in ($cands | Select-Object -Unique)) {
    $v = & $c -c "import sys;print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $v) { continue }
    $v = $v.Trim()
    if (-not $Wanted -or $v -eq $Wanted) { $Base = $c; $BaseVer = $v; break }
}
if (-not $Base) {
    Write-Host "No se encontró Python $Wanted en esta PC." -ForegroundColor Red
    Write-Host "Instalá Python $Wanted (python.org o Anaconda con Python $Wanted) y volvé a ejecutar." -ForegroundColor Yellow
    Read-Host "Enter para salir"; exit 1
}
Write-Host "Python base: $Base ($BaseVer)" -ForegroundColor Cyan

# ---------- 2) Crear .venv (el anterior se conserva como respaldo) ----------
$Venv = Join-Path $AppDir ".venv"
if (Test-Path $Venv) {
    $bak = Join-Path $AppDir (".venv_respaldo_" + (Get-Date -Format "yyyyMMdd_HHmmss"))
    Write-Host "Renombrando .venv anterior a $(Split-Path $bak -Leaf)" -ForegroundColor Yellow
    Rename-Item $Venv $bak
}
& $Base -m venv $Venv
$Py = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "No se pudo crear el .venv." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}

# ---------- 3) Instalar paquetes ----------
$WheelDir = @((Join-Path $AppDir "wheels"), (Join-Path (Split-Path $AppDir -Parent) "PAQUETES_PY")) |
    Where-Object { (Test-Path $_) -and (Get-ChildItem $_ -File -ErrorAction SilentlyContinue).Count -gt 0 } |
    Select-Object -First 1

if ($WheelDir -and -not $Online) {
    Write-Host "Instalando SIN internet desde $WheelDir ..." -ForegroundColor Cyan
    & $Py -m pip install --no-index --find-links $WheelDir -r $Req
} else {
    Write-Host "Instalando desde internet (certificados de Windows)..." -ForegroundColor Cyan
    & $Py -m pip install -r $Req --use-feature=truststore
    if ($LASTEXITCODE -ne 0) { & $Py -m pip install -r $Req }
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "La instalación terminó con errores. Revisá el mensaje anterior." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}

# ---------- 4) Verificar ----------
& $Py -c "import streamlit, pandas, plotly, openpyxl; print('Base OK - streamlit', streamlit.__version__)"
if ($LASTEXITCODE -ne 0) {
    Write-Host "Faltan paquetes obligatorios." -ForegroundColor Red
    Read-Host "Enter para salir"; exit 1
}
foreach ($m in @("pyproj", "matplotlib", "pptx", "PIL")) {
    & $Py -c "import $m" 2>$null
    if ($LASTEXITCODE -eq 0) { Write-Host "  $m : OK" -ForegroundColor Green }
    else { Write-Host "  $m : no instalado (opcional)" -ForegroundColor Yellow }
}
Write-Host "Entorno listo. Iniciá la app con el lanzador (.\iniciar_*.ps1)." -ForegroundColor Green
Read-Host "Enter para salir"
