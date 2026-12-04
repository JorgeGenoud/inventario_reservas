@echo off
setlocal enabledelayedexpansion

REM Ejecutar en una computadora Windows x64 CON internet.
REM Debe contar con la MISMA version de Python que el servidor destino y Node.js para compilar el frontend.

set "PYTHON_VERSION=3.11"
set "FRONTEND_PROJECT_REL=frontend\mapeo-frontend"
set "FRONTEND_DIST_REL=frontend\mapeo-frontend\dist"

for %%I in ("%~dp0..") do set "ROOT=%%~fI"
set "REQ=%ROOT%\requirements.txt"
set "PACKAGES=%ROOT%\packages"
set "FRONTEND_DIR=%ROOT%\%FRONTEND_PROJECT_REL%"
set "FRONTEND_DIST=%ROOT%\%FRONTEND_DIST_REL%"

if not exist "%REQ%" (
    echo [ERROR] Falta requirements.txt en "%ROOT%"
    exit /b 1
)

if not exist "%PACKAGES%" (
    mkdir "%PACKAGES%"
)

echo [1/2] Descargando wheels Python (%PYTHON_VERSION%) en "%PACKAGES%"...
py -%PYTHON_VERSION% -m pip download --only-binary=:all: --dest "%PACKAGES%" -r "%REQ%"
if errorlevel 1 (
    echo [ERROR] Fallo la descarga de wheels; revisar compatibilidad de versiones en requirements.txt
    exit /b 1
)

dir /b "%PACKAGES%\*.whl" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] No se encontraron archivos .whl en "%PACKAGES%"
    exit /b 1
)

echo [2/2] Compilando frontend React (%FRONTEND_PROJECT_REL%)...
if not exist "%FRONTEND_DIR%\node_modules" (
    call npm --prefix "%FRONTEND_DIR%" install
    if errorlevel 1 (
        echo [ERROR] Fallo npm install en frontend
        exit /b 1
    )
)

call npm --prefix "%FRONTEND_DIR%" run build
if errorlevel 1 (
    echo [ERROR] Fallo npm run build en frontend
    exit /b 1
)

if not exist "%FRONTEND_DIST%\index.html" (
    echo [ERROR] No se genero el bundle en "%FRONTEND_DIST%"
    exit /b 1
)

echo OK: Wheels descargadas en "%PACKAGES%" y frontend compilado en "%FRONTEND_DIST%"
exit /b 0
