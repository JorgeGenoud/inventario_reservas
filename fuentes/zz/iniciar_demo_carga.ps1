param(
    [string]$DataRoot,
    [int]$Port = 8504
)

$ErrorActionPreference = "Stop"

$ProjectDir = $PSScriptRoot
$PythonExe = Join-Path $ProjectDir ".venv\Scripts\python.exe"
$AppFile = Join-Path $ProjectDir "app.py"
$DefaultDemoRoot = [System.IO.Path]::GetFullPath(
    (Join-Path $ProjectDir ".cache_mapa_inventario\prueba_cargador_20261110")
)

if ([string]::IsNullOrWhiteSpace($DataRoot)) {
    $DataRoot = $DefaultDemoRoot
}
elseif (-not [System.IO.Path]::IsPathRooted($DataRoot)) {
    throw "DataRoot debe ser una ruta absoluta."
}

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "No se encontro el entorno virtual: $PythonExe"
}

if (-not (Test-Path -LiteralPath $AppFile -PathType Leaf)) {
    throw "No se encontro app.py: $AppFile"
}

if (-not (Test-Path -LiteralPath $DataRoot -PathType Container)) {
    throw "La raiz de datos no existe: $DataRoot"
}

$DataRoot = (Resolve-Path -LiteralPath $DataRoot).Path
$IsDefaultDemoRoot = [string]::Equals(
    $DataRoot,
    $DefaultDemoRoot,
    [System.StringComparison]::OrdinalIgnoreCase
)

if (-not (Test-Path -LiteralPath (Join-Path $DataRoot "01-Inventarios") -PathType Container) -or
    -not (Test-Path -LiteralPath (Join-Path $DataRoot "00-Archivos_Pivot") -PathType Container)) {
    throw "La raiz debe contener 01-Inventarios y 00-Archivos_Pivot."
}

if ($IsDefaultDemoRoot) {
    $DemoQ3 = Join-Path $DataRoot "01-Inventarios\HISTORICO\2099\Q3-2099"
    $DemoQ4 = Join-Path $DataRoot "01-Inventarios\HISTORICO\2099\Q4-2099"
    if (-not (Test-Path -LiteralPath $DemoQ3 -PathType Container) -or
        -not (Test-Path -LiteralPath $DemoQ4 -PathType Container)) {
        throw "No se encontraron los historicos ficticios 2099/Q3-2099 y 2099/Q4-2099. No se usaran datos alternativos."
    }

    $Q3Files = @(
        Get-ChildItem -LiteralPath $DemoQ3 -File |
            Where-Object { $_.Extension -in @(".xlsx", ".xlsm") -and -not $_.Name.StartsWith("~$") }
    )
    if ($Q3Files.Count -lt 2) {
        throw "El historico ficticio 2099/Q3-2099 debe incluir al menos dos libros Excel."
    }
}
else {
    Write-Warning "La app puede reemplazar o retirar Excel de ACTUAL dentro de: $DataRoot"
    Write-Warning "Usa una copia descartable de los datos, no la carpeta de trabajo real."
    $Confirmation = Read-Host "Escriba CONTINUAR para usar esta raiz"
    if ($Confirmation -cne "CONTINUAR") {
        throw "Inicio cancelado; no se modificaron datos."
    }
}

if ($Port -lt 1024 -or $Port -gt 65535) {
    throw "El puerto debe estar entre 1024 y 65535."
}

$PortProbe = [System.Net.Sockets.TcpListener]::new(
    [System.Net.IPAddress]::Loopback,
    $Port
)
try {
    $PortProbe.Start()
}
catch {
    throw "El puerto $Port ya esta ocupado o no se puede utilizar."
}
finally {
    $PortProbe.Stop()
}

$CacheDir = Join-Path $DataRoot "cache"
New-Item -ItemType Directory -Path $CacheDir -Force | Out-Null

$EnvironmentNames = @(
    "MAPEO_DATA_DIR",
    "MAPEO_CACHE_DIR",
    "MAPEO_TECNICOS_BACKEND"
)
$PreviousEnvironment = @{}
foreach ($Name in $EnvironmentNames) {
    $PreviousEnvironment[$Name] = [Environment]::GetEnvironmentVariable($Name, "Process")
}

Push-Location $ProjectDir
try {
    $env:MAPEO_DATA_DIR = $DataRoot
    $env:MAPEO_CACHE_DIR = $CacheDir
    $env:MAPEO_TECNICOS_BACKEND = "pandas"

    Write-Host ""
    Write-Host "==============================================" -ForegroundColor DarkCyan
    Write-Host "DEMO DE GESTION DE INVENTARIO" -ForegroundColor Cyan
    Write-Host "==============================================" -ForegroundColor DarkCyan
    Write-Host "Datos: $DataRoot"
    Write-Host "Cache: $CacheDir"
    Write-Host "URL: http://127.0.0.1:$Port"
    if ($IsDefaultDemoRoot) {
        Write-Host "La raiz predeterminada contiene datos ficticios 2099." -ForegroundColor Green
    }
    Write-Host "Para detener la app: Ctrl+C" -ForegroundColor Yellow
    Write-Host ""

    & $PythonExe -c "import streamlit, pyproj; print('Streamlit:', streamlit.__version__); print('pyproj:', pyproj.__version__)"
    if ($LASTEXITCODE -ne 0) {
        throw "Faltan dependencias del entorno virtual."
    }

    & $PythonExe -m py_compile $AppFile
    if ($LASTEXITCODE -ne 0) {
        throw "La sintaxis de app.py no es valida."
    }

    & $PythonExe -m streamlit run $AppFile `
        --server.address 127.0.0.1 `
        --server.port $Port
}
finally {
    foreach ($Name in $EnvironmentNames) {
        [Environment]::SetEnvironmentVariable(
            $Name,
            $PreviousEnvironment[$Name],
            "Process"
        )
    }
    Pop-Location
}
