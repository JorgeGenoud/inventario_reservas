# Manual de instalación y prueba local de App Reservas

**Estado:** procedimiento para prueba local y registro opcional de servicios NSSM en Windows. El registro no inicia los servicios ni publica la aplicación en la red. Infra debe validar el paquete, la cuenta de servicio y la publicación antes del uso productivo.

## Condiciones del entorno

- Runtime objetivo: **CPython 3.11 x64**. En el equipo de desarrollo se validó con Python 3.11.9.
- La aplicación se conecta a **SQL Server**. La base configurada corresponde al entorno de producción y su esquema ya está creado.
- El paquete offline debe incluir `requirements.txt`, la carpeta `packages/` con wheels CPython 3.11 y `frontend/mapeo-frontend/dist/`.
- El archivo `.env` no se versiona ni se incluye en el paquete. Infra debe recibirlo por el canal seguro aprobado y colocarlo en la raíz de instalación, con ACL limitada a la cuenta de servicio y administradores.
- Se requiere el ODBC Driver de SQL Server aprobado y conectividad desde el servidor a la instancia y puerto configurados.
- Backend y frontend usan por defecto `127.0.0.1`: puertos 8501 y 8502. El script NSSM deja el backend ligado a loopback y el frontend solo puede cambiar de interfaz con una opción explícita. Este procedimiento no configura IIS, TLS, DNS ni reglas de firewall.

## Precauciones con la base productiva

**No ejecutar `install/01_setup.ps1` contra la base productiva sin autorización expresa del DBA.** El script ejecuta `create_sqlserver_models.py`, que puede crear o ajustar tablas. El esquema ya está provisionado; este manual usa creación del entorno virtual e instalación de paquetes sin invocar ese paso.

Al arrancar, el backend lee la configuración `App_config`. Si no encuentra la fila, el código intenta guardar valores predeterminados. En la última comprobación la fila existía; si vuelve a faltar, detenerse y consultar al dueño de la base antes de arrancar.

La instancia revisada contiene inventario, pero el release disponible está marcado `HISTORICO` (2025-Q4); la configuración indica 2026-Q3 y no hay un release `ACTUAL`. Por eso la vista predeterminada puede mostrar cero pozos. La carga inicial y promoción a ACTUAL deben planificarse y reconciliarse por separado; **no subir, promover ni sembrar datos en producción como parte de esta prueba**.

## Preparar el entorno Python offline

Copiar el paquete aprobado a la ruta de instalación acordada. El ejemplo usa `D:\App_Reservas`; reemplazarla si Infra define otra ubicación.

1. Colocar el `.env` autorizado en la raíz, fuera del repositorio de desarrollo y con los permisos NTFS definidos por Infra. No mostrar ni copiar sus valores en logs o tickets.
2. Desde PowerShell:

```powershell
Set-Location 'D:\App_Reservas'
py -3.11 --version
py -3.11 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno virtual Python 3.11.' }

& .\.venv\Scripts\python.exe -m pip install --no-index --find-links .\packages -r .\requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Falló la instalación offline desde packages.' }

& .\.venv\Scripts\python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw 'pip check detectó dependencias incompatibles.' }
```

La carpeta `venv` incluida en la entrega del desarrollador no se reutiliza: fue creada con Python 3.14.2 y apunta a una ruta local que no existe en el servidor. Crear un entorno `.venv` nuevo en el destino.

No ejecutar `install/00_download_wheels.ps1` ni `npm install` en el servidor sin Internet. La descarga de wheels y la compilación React se hacen en una estación de preparación autorizada; transferir el wheelhouse y el `dist` resultantes.

## Arrancar backend y frontend de prueba

Con el `.env`, `.venv`, `packages/` y `frontend/mapeo-frontend/dist/` presentes, desde la raíz:

```powershell
.\install\02_test.ps1
```

El script inicia FastAPI en `http://127.0.0.1:8501`, sirve la SPA compilada en `http://127.0.0.1:8502` y mantiene la consola abierta mientras se prueba. En el servidor, abrir `http://127.0.0.1:8502`.

El frontend principal se sirve desde `frontend/mapeo-frontend/dist/` mediante `install/serve_frontend.py`; **no necesita Vite ni Node en tiempo de ejecución**. `frontend/loader` es un proyecto separado: ejecutar `npm run dev` ahí requiere sus propias dependencias Node y no es el procedimiento de arranque de este paquete.

El proxy del frontend omite automáticamente los proxies del sistema al conectarse a un backend configurado en loopback (`127.0.0.1`, `localhost` o `::1`). El registro NSSM también define `NO_PROXY` para el servicio frontend como defensa adicional; no configurar estas variables dentro de `.env`.

## Verificar la conexión y apagar

En otra ventana de PowerShell:

```powershell
$health = Invoke-RestMethod 'http://127.0.0.1:8501/api/v1/health'
$health | Select-Object status, database_connected, dbms
if ($health.status -ne 'ok' -or -not $health.database_connected -or $health.dbms -ne 'sqlserver') {
    throw 'La API no confirmó una conexión saludable al SQL Server esperado.'
}
Invoke-WebRequest 'http://127.0.0.1:8502/' -UseBasicParsing |
    Select-Object StatusCode
```

No aceptar como saludable un HTTP 200 si `database_connected` es `false` o `status` no es `ok`. `02_test.ps1` espera cualquier HTTP 200 del backend, por lo que la comprobación JSON anterior es necesaria.

Para apagar, presionar **Ctrl+C** en la consola de `02_test.ps1`. Su bloque `finally` detiene el backend de prueba.

## Registrar los servicios Windows con NSSM

La aplicación actual consta de dos procesos. NSSM registra cada proceso como servicio independiente: `AppReservasBackend` (FastAPI/Uvicorn, 8501) y `AppReservasFrontend` (SPA/proxy, 8502). El servicio frontend depende del backend. Esto conserva la arquitectura probada; no es la arquitectura de un único Uvicorn que sirve ambos componentes.

1. Infra debe obtener/aprobar NSSM x64 y dejar `nssm.exe` en una ruta estable que no se moverá después del registro.
2. Preparar el entorno offline según la sección anterior y colocar el `.env` autorizado en la raíz.
3. Abrir PowerShell como administrador en la raíz de instalación y registrar los servicios, indicando la ruta aprobada a NSSM:

```powershell
.\install\register_nssm_services.ps1 -NssmPath 'C:\Tools\nssm\win64\nssm.exe'
```

El script comprueba los archivos requeridos, configura los comandos, logs, reinicio ante caída y `NO_PROXY` para el frontend. Registra ambos servicios detenidos y en inicio manual; **no** los inicia ni configura una identidad con contraseña.

4. En `services.msc`, configurar la pestaña **Log On** de ambos servicios con la cuenta de servicio aprobada por Infra. No poner contraseñas en comandos, scripts ni tickets.
5. Otorgar a esa cuenta:
   - Lectura/ejecución del código y lectura del `.env`; restringir la ACL del `.env` a esa cuenta y administradores.
   - Modificación en `logs\`, `backend\.cache_polars_parquet\`, `exports\` y la carpeta temporal de uploads que use la aplicación.
   - Permiso de conexión al SQL Server y acceso al driver ODBC instalado.
6. Confirmar con Infra cómo se publicará la interfaz:
   - Recomendado: dejar frontend en `127.0.0.1:8502` y publicar mediante IIS/reverse proxy con TLS.
   - Solo con aprobación explícita de red/firewall, se puede registrar con `-FrontendHost '0.0.0.0' -AllowNetworkBinding`. Esto no agrega autenticación ni TLS por sí solo.
7. Tras configurar la cuenta y permisos, iniciar y verificar:

```powershell
$nssm = 'C:\Tools\nssm\win64\nssm.exe'
& $nssm start AppReservasBackend
& $nssm start AppReservasFrontend
& $nssm status AppReservasBackend
& $nssm status AppReservasFrontend
```

Validar el health check SQL Server y la SPA con los comandos de la sección anterior. Después de la aprobación de Infra, habilitar inicio automático:

```powershell
& $nssm set AppReservasBackend Start SERVICE_AUTO_START
& $nssm set AppReservasFrontend Start SERVICE_AUTO_START
```

Los logs se guardan en `logs\backend-stdout.log`, `logs\backend-stderr.log`, `logs\frontend-stdout.log` y `logs\frontend-stderr.log`; NSSM rota los archivos al alcanzar 10 MB. Para detener ordenadamente, detener primero el frontend y luego el backend desde `services.msc` o `nssm stop`.

## Antes de publicar para usuarios

La prueba local solo valida el proceso, el acceso a la base y la SPA en loopback. El registro NSSM no configura por sí solo identidad/autorización para usuarios, TLS, DNS, IIS/reverse proxy ni reglas de firewall. La instalación o validación de datos oficiales requiere además aprobación de negocio/DBA y una estrategia de respaldo y reconciliación.
