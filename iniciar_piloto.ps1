$projectRoot = $PSScriptRoot
$pilotCache = [System.IO.Path]::GetFullPath(
    (Join-Path $projectRoot ".cache_mapa_inventario\duckdb_piloto")
)
$previousCache = [Environment]::GetEnvironmentVariable("MAPEO_CACHE_DIR", "Process")
$previousBackend = [Environment]::GetEnvironmentVariable("MAPEO_TECNICOS_BACKEND", "Process")

Push-Location $projectRoot
try {
    $env:MAPEO_CACHE_DIR = $pilotCache
    $env:MAPEO_TECNICOS_BACKEND = "duckdb"
    & (Join-Path $projectRoot ".venv\Scripts\python.exe") -m streamlit run (Join-Path $projectRoot "app.py") --server.address 127.0.0.1 --server.port 8503
}
finally {
    if ($null -eq $previousCache) {
        Remove-Item Env:MAPEO_CACHE_DIR -ErrorAction SilentlyContinue
    }
    else {
        $env:MAPEO_CACHE_DIR = $previousCache
    }

    if ($null -eq $previousBackend) {
        Remove-Item Env:MAPEO_TECNICOS_BACKEND -ErrorAction SilentlyContinue
    }
    else {
        $env:MAPEO_TECNICOS_BACKEND = $previousBackend
    }

    Pop-Location
}
