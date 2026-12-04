[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$NssmPath,

    [ValidateNotNullOrEmpty()]
    [string]$FrontendHost = '127.0.0.1',

    [switch]$AllowNetworkBinding
)

$ErrorActionPreference = 'Stop'

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Ejecutar este script desde PowerShell como administrador.'
}

$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
. (Join-Path $PSScriptRoot 'config.ps1')

$resolvedNssm = (Resolve-Path -LiteralPath $NssmPath -ErrorAction Stop).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$backendPath = Join-Path $root $BackendDir
$frontendDist = Join-Path $root $FrontendDistDir
$frontendScript = Join-Path $root 'install\serve_frontend.py'
$envFile = Join-Path $root '.env'
$logDir = Join-Path $root 'logs'
$backendServiceName = 'AppReservasBackend'
$frontendServiceName = 'AppReservasFrontend'
$loopbackHosts = @('127.0.0.1', 'localhost', '::1')

if (($loopbackHosts -notcontains $FrontendHost) -and -not $AllowNetworkBinding) {
    throw "FrontendHost '$FrontendHost' no es loopback. Usar -AllowNetworkBinding solo con aprobación de Infra para exposición de red."
}
if (($loopbackHosts -notcontains $FrontendHost) -and $AllowNetworkBinding) {
    Write-Warning "El frontend escuchará en '$FrontendHost'. Confirmar firewall, TLS y publicación aprobada por Infra."
}

$requiredPaths = @(
    $resolvedNssm,
    $python,
    (Join-Path $backendPath 'main.py'),
    (Join-Path $frontendDist 'index.html'),
    $frontendScript,
    $envFile
)
$missingPaths = @($requiredPaths | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
if ($missingPaths.Count -gt 0) {
    throw "Faltan archivos requeridos: $($missingPaths -join '; ')"
}

foreach ($serviceName in @($backendServiceName, $frontendServiceName)) {
    if (Get-Service -Name $serviceName -ErrorAction SilentlyContinue) {
        throw "El servicio '$serviceName' ya existe. Revisar su configuración antes de continuar."
    }
}

$null = New-Item -ItemType Directory -Path $logDir -Force

function Invoke-Nssm {
    param([Parameter(Mandatory = $true)][string[]]$NssmArguments)

    & $resolvedNssm @NssmArguments
    if ($LASTEXITCODE -ne 0) {
        throw "NSSM falló con código $LASTEXITCODE al ejecutar: $($NssmArguments -join ' ')"
    }
}

$backendStdout = Join-Path $logDir 'backend-stdout.log'
$backendStderr = Join-Path $logDir 'backend-stderr.log'
$frontendStdout = Join-Path $logDir 'frontend-stdout.log'
$frontendStderr = Join-Path $logDir 'frontend-stderr.log'
$backendParameters = "-m uvicorn $EntryModule --host 127.0.0.1 --port $BackendPort"
$frontendParameters = '"{0}" --dist "{1}" --host "{2}" --port {3} --backend "http://127.0.0.1:{4}"' -f `
    $frontendScript, $frontendDist, $FrontendHost, $FrontendPort, $BackendPort

Invoke-Nssm @('install', $backendServiceName, $python)
Invoke-Nssm @('set', $backendServiceName, 'DisplayName', 'App Reservas - Backend')
Invoke-Nssm @('set', $backendServiceName, 'Description', 'API FastAPI de App Reservas')
Invoke-Nssm @('set', $backendServiceName, 'AppDirectory', $backendPath)
Invoke-Nssm @('set', $backendServiceName, 'AppParameters', $backendParameters)
Invoke-Nssm @('set', $backendServiceName, 'AppStdout', $backendStdout)
Invoke-Nssm @('set', $backendServiceName, 'AppStderr', $backendStderr)
Invoke-Nssm @('set', $backendServiceName, 'AppRotateFiles', '1')
Invoke-Nssm @('set', $backendServiceName, 'AppRotateOnline', '1')
Invoke-Nssm @('set', $backendServiceName, 'AppRotateBytes', '10485760')
Invoke-Nssm @('set', $backendServiceName, 'AppExit', 'Default', 'Restart')
Invoke-Nssm @('set', $backendServiceName, 'AppRestartDelay', '10000')
Invoke-Nssm @('set', $backendServiceName, 'AppEnvironmentExtra', 'PYTHONUNBUFFERED=1')
Invoke-Nssm @('set', $backendServiceName, 'Start', 'SERVICE_DEMAND_START')

Invoke-Nssm @('install', $frontendServiceName, $python)
Invoke-Nssm @('set', $frontendServiceName, 'DisplayName', 'App Reservas - Frontend')
Invoke-Nssm @('set', $frontendServiceName, 'Description', 'SPA React y proxy local hacia el backend de App Reservas')
Invoke-Nssm @('set', $frontendServiceName, 'AppDirectory', $root)
Invoke-Nssm @('set', $frontendServiceName, 'AppParameters', $frontendParameters)
Invoke-Nssm @('set', $frontendServiceName, 'AppStdout', $frontendStdout)
Invoke-Nssm @('set', $frontendServiceName, 'AppStderr', $frontendStderr)
Invoke-Nssm @('set', $frontendServiceName, 'AppRotateFiles', '1')
Invoke-Nssm @('set', $frontendServiceName, 'AppRotateOnline', '1')
Invoke-Nssm @('set', $frontendServiceName, 'AppRotateBytes', '10485760')
Invoke-Nssm @('set', $frontendServiceName, 'AppExit', 'Default', 'Restart')
Invoke-Nssm @('set', $frontendServiceName, 'AppRestartDelay', '10000')
Invoke-Nssm @('set', $frontendServiceName, 'AppEnvironmentExtra', 'NO_PROXY=localhost,127.0.0.1,::1', 'PYTHONUNBUFFERED=1')
Invoke-Nssm @('set', $frontendServiceName, 'DependOnService', $backendServiceName)
Invoke-Nssm @('set', $frontendServiceName, 'Start', 'SERVICE_DEMAND_START')

Write-Host "Registrados: $backendServiceName y $frontendServiceName."
Write-Host 'Los servicios quedaron en inicio manual y detenidos.'
Write-Host 'Configurar primero la cuenta de servicio y sus permisos; luego validar y habilitar inicio automático.'
