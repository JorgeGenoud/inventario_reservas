param(
    [string]$DataRoot
)

# ============================================================
# INICIO CONTROLADO - MAPEO PRELIMINAR
# Puerto: 8502
# ============================================================

$ErrorActionPreference = "Stop"

# Carpeta donde se encuentra este script.
$ProjectDir = $PSScriptRoot

# Entorno virtual propio de MAPEO PRELIMINAR.
$PythonExe = Join-Path `
    $ProjectDir `
    ".venv\Scripts\python.exe"

# Archivo principal.
$AppFile = Join-Path `
    $ProjectDir `
    "app.py"

# Puerto reservado para PRELIMINAR.
$Port = 8502
$Address = "127.0.0.1"


# ============================================================
# 1. VALIDAR ENTORNO PYTHON
# ============================================================

if (-not (Test-Path $PythonExe)) {
    Write-Host ""
    Write-Host "ERROR: No se encontro el entorno virtual." `
        -ForegroundColor Red

    Write-Host "Ruta esperada:" `
        -ForegroundColor Yellow

    Write-Host $PythonExe
    Write-Host ""

    exit 1
}


# ============================================================
# 2. VALIDAR APP.PY
# ============================================================

if (-not (Test-Path $AppFile)) {
    Write-Host ""
    Write-Host "ERROR: No se encontro app.py." `
        -ForegroundColor Red

    Write-Host "Ruta esperada:" `
        -ForegroundColor Yellow

    Write-Host $AppFile
    Write-Host ""

    exit 1
}

if ([string]::IsNullOrWhiteSpace($DataRoot)) {
    $DataRoot = $ProjectDir
}

if (-not [System.IO.Path]::IsPathRooted($DataRoot) -or
    -not (Test-Path -LiteralPath $DataRoot -PathType Container)) {
    Write-Host ""
    Write-Host "ERROR: La ruta de datos debe ser absoluta y existir como carpeta." `
        -ForegroundColor Red

    Write-Host $DataRoot
    Write-Host ""

    exit 1
}

$DataRoot = (Resolve-Path -LiteralPath $DataRoot).Path
$env:MAPEO_DATA_DIR = $DataRoot


# ============================================================
# 3. POSICIONARSE EN EL PROYECTO
# ============================================================

Set-Location $ProjectDir


# ============================================================
# 4. MOSTRAR ENTORNO UTILIZADO
# ============================================================

Write-Host ""
Write-Host "==============================================" `
    -ForegroundColor DarkCyan

Write-Host "MAPEO PRELIMINAR" `
    -ForegroundColor Cyan

Write-Host "==============================================" `
    -ForegroundColor DarkCyan

Write-Host "Proyecto:" `
    -ForegroundColor Gray

Write-Host $ProjectDir

Write-Host ""
Write-Host "Datos:" `
    -ForegroundColor Gray

Write-Host $DataRoot

Write-Host ""
Write-Host "Python:" `
    -ForegroundColor Gray

Write-Host $PythonExe

Write-Host ""
Write-Host "Puerto: $Port" `
    -ForegroundColor Gray


# ============================================================
# 5. VERIFICAR DEPENDENCIAS CRITICAS
# ============================================================

Write-Host ""
Write-Host "Verificando dependencias..." `
    -ForegroundColor Cyan

& $PythonExe -c `
    "import streamlit, pyproj; print('Streamlit:', streamlit.__version__); print('pyproj:', pyproj.__version__)"

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR: Faltan dependencias del proyecto." `
        -ForegroundColor Red

    Write-Host "La aplicacion no se iniciara." `
        -ForegroundColor Red

    exit $LASTEXITCODE
}


# ============================================================
# 6. VALIDAR SINTAXIS
# ============================================================

Write-Host ""
Write-Host "Validando sintaxis de app.py..." `
    -ForegroundColor Cyan

& $PythonExe -m py_compile $AppFile

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "ERROR DE SINTAXIS." `
        -ForegroundColor Red

    Write-Host "Corregir app.py antes de iniciar Streamlit." `
        -ForegroundColor Yellow

    exit $LASTEXITCODE
}


Write-Host "Sintaxis correcta." `
    -ForegroundColor Green


# ============================================================
# 7. INICIAR STREAMLIT
# ============================================================

Write-Host ""
Write-Host "Iniciando MAPEO PRELIMINAR..." `
    -ForegroundColor Green

Write-Host "URL: http://localhost:$Port" `
    -ForegroundColor Green

Write-Host ""
Write-Host "Para detener la aplicacion: Ctrl + C" `
    -ForegroundColor Yellow

Write-Host ""

& $PythonExe -m streamlit run $AppFile `
    --server.port $Port `
    --server.address $Address