# Ejecutar en una computadora Windows x64 CON internet.
# Debe contar con la MISMA version de Python que el servidor destino y Node.js para compilar el frontend.

$ErrorActionPreference = 'Stop'

. (Join-Path $PSScriptRoot 'config.ps1')

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$req = Join-Path $root 'requirements.txt'
$packages = Join-Path $root 'packages'
$frontendDir = Join-Path $root $FrontendProjectDir
$frontendDist = Join-Path $root $FrontendDistDir

if (-not (Test-Path $req)) {
    throw "Falta requirements.txt en $root"
}

New-Item -ItemType Directory -Force -Path $packages | Out-Null

Write-Host "[1/2] Descargando wheels Python ($PythonVersion) en $packages..."
& py "-$PythonVersion" -m pip download `
    --only-binary=:all: `
    --dest $packages `
    -r $req

if ($LASTEXITCODE -ne 0) {
    throw 'Fallo la descarga de wheels; revisar compatibilidad de versiones en requirements.txt'
}

if (-not (Get-ChildItem $packages -Filter '*.whl' -File | Select-Object -First 1)) {
    throw 'No se encontraron archivos .whl en packages'
}

Write-Host "[2/2] Compilando frontend React ($FrontendProjectDir)..."
if (-not (Test-Path (Join-Path $frontendDir 'node_modules'))) {
    & npm --prefix $frontendDir install
    if ($LASTEXITCODE -ne 0) {
        throw 'Fallo npm install en frontend'
    }
}

& npm --prefix $frontendDir run build
if ($LASTEXITCODE -ne 0) {
    throw 'Fallo npm run build en frontend'
}

if (-not (Test-Path (Join-Path $frontendDist 'index.html'))) {
    throw "No se genero el bundle en $frontendDist"
}

Write-Host "OK: Wheels descargadas en $packages y frontend compilado en $frontendDist"
