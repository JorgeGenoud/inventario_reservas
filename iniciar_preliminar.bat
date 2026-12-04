@echo off
setlocal EnableExtensions

rem ============================================================
rem INICIO CONTROLADO - MAPEO PRELIMINAR (CMD)
rem Puerto: 8502
rem ============================================================

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

set "APP_FILE=%PROJECT_DIR%\app.py"
set "PORT=8502"
set "ADDRESS=127.0.0.1"

rem Detectar entorno virtual (venv o .venv)
set "PYTHON_EXE="
if exist "%PROJECT_DIR%\venv\Scripts\python.exe" (
    set "PYTHON_EXE=%PROJECT_DIR%\venv\Scripts\python.exe"
) else if exist "%PROJECT_DIR%\.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%PROJECT_DIR%\.venv\Scripts\python.exe"
)

if "%PYTHON_EXE%"=="" (
    echo.
    echo ERROR: No se encontro el entorno virtual.
    echo Rutas esperadas:
    echo   %PROJECT_DIR%\venv\Scripts\python.exe
    echo   %PROJECT_DIR%\.venv\Scripts\python.exe
    echo.
    pause
    exit /b 1
)

if not exist "%APP_FILE%" (
    echo.
    echo ERROR: No se encontro app.py.
    echo Ruta esperada: %APP_FILE%
    echo.
    pause
    exit /b 1
)

rem Permitir pasar una ruta de datos opcional como primer argumento
if "%~1"=="" (
    set "DATA_ROOT=%PROJECT_DIR%"
) else (
    set "DATA_ROOT=%~f1"
)

if not exist "%DATA_ROOT%\" (
    echo.
    echo ERROR: La carpeta de datos no existe:
    echo   %DATA_ROOT%
    echo.
    pause
    exit /b 1
)

set "MAPEO_DATA_DIR=%DATA_ROOT%"
cd /d "%PROJECT_DIR%"

echo.
echo ==============================================
echo MAPEO PRELIMINAR
echo ==============================================
echo Proyecto: %PROJECT_DIR%
echo Datos:    %DATA_ROOT%
echo Python:   %PYTHON_EXE%
echo Puerto:   %PORT%
echo.

echo Verificando dependencias...
"%PYTHON_EXE%" -c "import streamlit, pyproj; print('Streamlit:', streamlit.__version__); print('pyproj:', pyproj.__version__)"
if errorlevel 1 (
    echo.
    echo ERROR: Faltan dependencias del proyecto.
    echo La aplicacion no se iniciara.
    echo.
    pause
    exit /b 1
)

echo.
echo Validando sintaxis de app.py...
"%PYTHON_EXE%" -m py_compile "%APP_FILE%"
if errorlevel 1 (
    echo.
    echo ERROR DE SINTAXIS en app.py.
    echo.
    pause
    exit /b 1
)
echo Sintaxis correcta.

echo.
echo Iniciando MAPEO PRELIMINAR...
echo URL: http://localhost:%PORT%
echo.
echo Para detener la aplicacion: Ctrl + C
echo.

"%PYTHON_EXE%" -m streamlit run "%APP_FILE%" --server.port %PORT% --server.address %ADDRESS%
set "EXIT_CODE=%ERRORLEVEL%"

if not "%EXIT_CODE%"=="0" (
    echo.
    echo La aplicacion finalizo con codigo %EXIT_CODE%.
    pause
)

endlocal & exit /b %EXIT_CODE%
