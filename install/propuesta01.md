# Propuesta 01 — Guía de despliegue offline en Windows Server (nueva versión de App Reservas)

## OBJETIVO

Preparar la nueva versión de App Reservas, descargar dependencias compatibles con Python 3.11 y compilar el frontend React en una computadora Windows con acceso a internet, entregar el paquete al administrador de un **Windows Server sin internet**, instalar dependencias en un entorno virtual aislado (`.venv`) y validar la aplicación localmente en:

- **Backend (FastAPI + Uvicorn):** `http://127.0.0.1:8501`
- **Frontend (React SPA + Proxy `/api`):** `http://127.0.0.1:8502`

Esta fase **no** incluye NSSM, IIS, DNS ni HTTPS.

---

## 1. CONCEPTOS FUNDAMENTALES ADAPTADOS AL PROYECTO

1. **Backend FastAPI (`backend/main.py`) en puerto `8501`:**
   - Se ejecuta con `uvicorn main:app --host 127.0.0.1 --port 8501` desde la carpeta `backend/`.
   - Expone los endpoints `/api/v1/*`, `/api/v1/health` y `/health`.
2. **Frontend React + Vite (`frontend/mapeo-frontend`) en puerto `8502`:**
   - En la PC con internet se compila a estáticos (`frontend/mapeo-frontend/dist/`) mediante `npm run build`.
   - En el Windows Server sin internet **no se requiere Node.js**: el script `install/serve_frontend.py` (librería estándar Python) sirve `dist/` en `127.0.0.1:8502` y reenvía `/api/*` y `/health` al backend en `127.0.0.1:8501`.
3. **Entorno virtual (`.venv`) y wheels offline (`packages/`):**
   - `requirements.txt` fija las dependencias; sus pins deben ser compatibles con CPython 3.11 x64.
   - La wheelhouse entregada debe contener ruedas compatibles con Python 3.11. No reutilizar como válidas las ruedas `cp314`.
   - Validar la instalación offline desde `packages/`, ejecutar `pip check` y probar imports antes de transferir.
   - `pip install --no-index --find-links=packages` instala sin acceso a internet.
4. **Base de datos configurable vía `.env`:**
   - `SQL_SERVER="TRUE"` conecta a **SQL Server** (`SQL_DATABASE_HOST`, `SQL_DATABASE_PORT=1433`, `SQL_DATABASE_USER`, `SQL_DATABASE_PASSWORD`, `SQL_DATABASE_NAME`).
   - `SQL_SERVER="FALSE"` conecta a **MariaDB** (`DATABASE_HOST`, `DATABASE_PORT=3306`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_NAME`).
   - `create_sqlserver_models.py` verifica o crea las **19 tablas** del modelo ORM (`DER_v1`).

---

## 2. FICHA OBLIGATORIA DE DESPLIEGUE (PARA `README.md`)

| Campo | Valor definido |
| :--- | :--- |
| **Nombre de aplicación** | Mapeo Inventario Reservas (`new_mapeo`) |
| **Finalidad** | Ingesta, validación, versionado (`DRAFT`/`ACTUAL`/`HISTORICO`), análisis y exportación de reservas e inventario |
| **Versión de Python** | `3.11` (Windows x64; disponible localmente como 3.11.9, confirmar parche exacto en servidor) |
| **Entrypoint Backend** | `backend/main.py` (`uvicorn main:app`) |
| **Puerto Backend** | `8501` (`127.0.0.1:8501`) |
| **Entrypoint Frontend** | `frontend/mapeo-frontend/dist/index.html` servido por `install/serve_frontend.py` |
| **Puerto Frontend** | `8502` (`127.0.0.1:8502`) |
| **Archivo de dependencias** | `requirements.txt` (en la raíz del repositorio, 75 paquetes fijados) |
| **Carpetas de lectura/escritura** | `backend/.cache_polars_parquet/`, `exports/`, carpeta temporal de uploads |
| **Base de datos y drivers** | SQL Server (`1433`, ODBC Driver) o MariaDB (`3306`), seleccionado con `SQL_SERVER` en `.env` |
| **Variables de entorno requeridas** | `SQL_SERVER`, `SQL_DATABASE_HOST`, `SQL_DATABASE_PORT`, `SQL_DATABASE_USER`, `SQL_DATABASE_PASSWORD`, `SQL_DATABASE_NAME`, `DATABASE_HOST`, `DATABASE_PORT`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_NAME`, `APP_ENV`, `API_PREFIX`, `CORS_ORIGINS` |
| **Salida a internet en ejecución** | **No** (operación 100% offline) |
| **Criterio funcional de aprobación** | `http://127.0.0.1:8501/api/v1/health` responde `status: "ok"` y `database_connected: true`; `http://127.0.0.1:8502` carga la UI, lee `q_actual` y completa la subida de un maestro |

---

## 3. ESTRUCTURA DEL PAQUETE DE ENTREGA

```text
new_mapeo/
├── backend/
│   ├── main.py
│   └── src/
├── frontend/
│   └── mapeo-frontend/
│       └── dist/                 # Generado en PC con internet (00_download_wheels.ps1)
├── install/
│   ├── config.ps1                # Puertos 8501 / 8502 y rutas
│   ├── 00_download_wheels.ps1    # Descarga wheels + compila frontend
│   ├── 01_setup.ps1              # Crea .venv, instala offline, verifica pip y esquema BD
│   ├── 02_test.ps1               # Inicia backend (8501) + frontend (8502)
│   ├── serve_frontend.py         # Servidor estático SPA + proxy /api -> 8501
│   └── propuesta01.md            # Este documento
├── packages/                     # Wheels .whl descargados (transferir al servidor)
├── create_sqlserver_models.py    # Provisión de las 19 tablas DER_v1 según .env
├── requirements.txt              # Dependencias fijadas
└── .env.example                  # Plantilla sin credenciales (no incluir .env ni .venv)
```

**Regla de seguridad:** no incluir `.venv/`, `venv/`, `node_modules/` ni `.env` con contraseñas en el paquete de entrega.

---

## 4. PROCEDIMIENTO PASO A PASO

### Fase A — En la PC del desarrollador (CON internet)

1. Confirmar que el código funciona localmente y que `requirements.txt` está actualizado en la raíz del proyecto.
2. Verificar que `install/config.ps1` y los scripts batch coincidan con Python `3.11` y puertos (`8501` backend, `8502` frontend).
3. Abrir PowerShell en la raíz del repositorio y ejecutar:
   ```powershell
   .\install\00_download_wheels.ps1
   ```
4. Verificar que `packages/` contenga los archivos `.whl` y que `frontend/mapeo-frontend/dist/index.html` exista.
5. Empaquetar y transferir al servidor el árbol del proyecto **sin** `.venv/`, `venv/`, `frontend/*/node_modules/` ni `.env` (sí incluir `packages/`, `install/` y `frontend/mapeo-frontend/dist/`).

### Fase B — En Windows Server (SIN internet)

6. Copiar el paquete en la ruta definida (por ejemplo `D:\MapeoInventario`).
7. Copiar `.env.example` a `.env` y completar las credenciales reales (`SQL_SERVER="TRUE"` + `SQL_DATABASE_*` para SQL Server, o `SQL_SERVER="FALSE"` + `DATABASE_*` para MariaDB).
8. Confirmar que `py -3.11` esté instalado, que la wheelhouse CPython 3.11 pase instalación offline y `pip check`, que el driver ODBC de SQL Server esté disponible y que el usuario tenga permisos autorizados.
9. Abrir PowerShell en la raíz del proyecto (`D:\MapeoInventario`) y ejecutar:
   ```powershell
   .\install\01_setup.ps1
   ```
10. Verificar que `01_setup.ps1` termine con `OK esquema DER_v1 coincide 100%` y `Entorno preparado correctamente.`.
11. Iniciar ambos servicios en la misma consola de prueba:
    ```powershell
    .\install\02_test.ps1
    ```
12. Abrir en el navegador del propio servidor:
    - Frontend: `http://127.0.0.1:8502`
    - API Health: `http://127.0.0.1:8501/api/v1/health`
13. Si no hay navegador disponible, verificar desde otra consola PowerShell:
    ```powershell
    Invoke-WebRequest http://127.0.0.1:8501/api/v1/health -UseBasicParsing
    Invoke-WebRequest http://127.0.0.1:8502 -UseBasicParsing
    ```
14. Probar carga de un archivo maestro y lectura de datos; presionar `Ctrl+C` para detener frontend y backend.

---

## 5. PROBLEMAS HABITUALES Y SOLUCIÓN

| Síntoma | Causa | Acción |
| :--- | :--- | :--- |
| `py` no reconocido | Falta Python Launcher o Python 3.11 en `PATH` | Solicitar instalación de Python 3.11 por el proceso de TI |
| `No matching distribution` | Falta `.whl` compatible en `packages/` o el pin no soporta Python 3.11 | Corregir pins, regenerar la wheelhouse CPython 3.11 y probar instalación limpia |
| Error `IM002` ODBC | Driver ODBC no instalado en el servidor | Instalar ODBC Driver 18/17 o usar driver `SQL Server` |
| Puerto `8501` o `8502` ocupado | Proceso previo escuchando en ese puerto | Liberar el puerto o ajustar `$BackendPort`/`$FrontendPort` en `install\config.ps1` |
| Script `.ps1` bloqueado por política | `ExecutionPolicy` restrictiva | Solicitar autorización de TI (no eludir controles) |

---

## 6. CRITERIO DE FINALIZACIÓN

La etapa queda aprobada cuando el administrador instala offline desde `packages/` sin errores, `install\01_setup.ps1` valida las 19 tablas en la base de datos configurada, `install\02_test.ps1` levanta el backend en `127.0.0.1:8501` y el frontend en `127.0.0.1:8502`, y la prueba funcional de salud + subida de archivo finaliza con éxito.
