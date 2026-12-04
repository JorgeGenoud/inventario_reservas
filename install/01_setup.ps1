# Ejecutar en Windows Server SIN internet.

$ErrorActionPreference = 'Stop'

. (Join-Path $PSScriptRoot 'config.ps1')

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$req = Join-Path $root 'requirements.txt'
$packages = Join-Path $root 'packages'
$venvDir = Join-Path $root '.venv'
$python = Join-Path $venvDir 'Scripts\python.exe'
$backendMain = Join-Path (Join-Path $root $BackendDir) 'main.py'
$frontendIndex = Join-Path (Join-Path $root $FrontendDistDir) 'index.html'
$envFile = Join-Path $root '.env'
$schemaScript = Join-Path $root 'create_sqlserver_models.py'

if (-not (Test-Path $req)) {
    throw "Falta requirements.txt en $root"
}
if (-not (Test-Path $backendMain)) {
    throw "No existe el entrypoint de backend: $backendMain"
}
if (-not (Test-Path $frontendIndex)) {
    throw "No existe el build del frontend: $frontendIndex"
}
if (-not (Test-Path $packages)) {
    throw "Falta la carpeta packages/ en $root"
}
if (-not (Get-ChildItem $packages -Filter '*.whl' -File | Select-Object -First 1)) {
    throw 'No hay archivos .whl en packages/'
}
if (-not (Test-Path $envFile)) {
    throw 'Falta el archivo .env en la raiz. Copiar desde .env.example y completar credenciales de BD.'
}

if (-not (Test-Path $python)) {
    Write-Host "[1/4] Creando entorno virtual .venv con Python $PythonVersion..."
    & py "-$PythonVersion" -m venv $venvDir
    if ($LASTEXITCODE -ne 0) {
        throw 'No se pudo crear el entorno virtual .venv'
    }
} else {
    Write-Host "[1/4] Entorno virtual .venv ya existe."
}

Write-Host "[2/4] Instalando dependencias Python offline desde $packages..."
& $python -m pip install `
    --no-index `
    "--find-links=$packages" `
    -r $req

if ($LASTEXITCODE -ne 0) {
    throw 'Fallo la instalacion offline desde packages/'
}

Write-Host "[3/4] Verificando integridad de dependencias (pip check)..."
& $python -m pip check
if ($LASTEXITCODE -ne 0) {
    throw 'Se detectaron conflictos de dependencias en pip check'
}

if (Test-Path $schemaScript) {
    Write-Host "[4/4] Verificando/creando esquema de tablas DER_v1 segun .env..."
    & $python $schemaScript
    if ($LASTEXITCODE -ne 0) {
        throw 'Fallo la verificacion/creacion del esquema de base de datos'
    }
}

Write-Host 'Entorno preparado correctamente.'
