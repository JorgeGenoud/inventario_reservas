# App Reservas — Mapeo de Inventario

Aplicación web para cargar y consultar inventarios y reservas, validar archivos maestros y gestionar releases. La API está implementada con FastAPI y el frontend es una SPA React compilada; la persistencia del entorno objetivo es SQL Server.

## ¿Qué hace la aplicación?

La aplicación centraliza la consulta y el análisis del inventario de pozos junto con fuentes relacionadas de Reservas y Recursos. Permite:

- Consultar inventarios bajo los marcos SEC y PRMS, y comparar categorías actuales y previas cuando existen ambas.
- Filtrar pozos y explorar resultados en mapas, indicadores, tablas, gráficos y vistas de control de calidad (QA/QC).
- Consultar información de Agrupa Pozos, Pozos Tipo y perfiles técnicos, incluidas las visualizaciones de GOR y EUR disponibles.
- Relacionar el inventario con volúmenes de Reservas y Recursos (RES-REC), volúmenes técnicos y datos de pozos PA, incluidas sus fechas PEM.
- Elegir releases disponibles y consultar versiones actuales o históricas según los datos cargados.
- Validar y cargar archivos maestros, revisar el historial de cargas y gestionar el ciclo de releases `DRAFT`, `ACTUAL` e `HISTORICO`.
- Exportar tablas o resultados desde las vistas que ofrecen esa opción.

La disponibilidad de cada consulta depende de las fuentes y releases cargados en SQL Server. La carga inicial o promoción de datos productivos no forma parte del arranque de la aplicación y requiere coordinación con negocio y DBA.

## Arquitectura resumida

- **Frontend:** SPA React compilada y servida desde `frontend/mapeo-frontend/dist/`.
- **API:** FastAPI/Uvicorn en el puerto local 8501.
- **Servidor frontend y proxy API:** proceso Python en el puerto local 8502; las solicitudes `/api` se reenvían al backend local.
- **Persistencia:** SQL Server, configurado mediante `.env` protegido. El esquema del entorno objetivo ya está provisionado.
- **Ejecución Windows:** para operación como servicio se registran dos procesos independientes mediante NSSM: backend y frontend/proxy.

## Requisitos de despliegue

- Windows Server x64 con Python **3.11**.
- Driver ODBC de SQL Server aprobado e instalado.
- Conectividad desde el servidor a SQL Server y permisos para la cuenta de servicio.
- Archivo `.env` entregado por un canal seguro y protegido mediante ACL. No guardar credenciales en el repositorio ni en tickets.
- Para instalaciones sin Internet, el paquete debe incluir `packages/` (wheels compatibles con Python 3.11) y `frontend/mapeo-frontend/dist/`.

## Instalación offline

Desde PowerShell, en la raíz de la aplicación:

```powershell
py -3.11 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --no-index --find-links .\packages -r .\requirements.txt
& .\.venv\Scripts\python.exe -m pip check
```

No ejecutar `install/01_setup.ps1`, `create_sqlserver_models.py` ni migraciones contra la base productiva sin aprobación explícita del DBA. El esquema productivo ya está provisionado. No ejecutar el seed ni promover releases como parte de la instalación.

## Ejecución y servicios Windows

Para una prueba interactiva local:

```powershell
.\install\02_test.ps1
```

Esto inicia la API en `127.0.0.1:8501` y el frontend con proxy en `127.0.0.1:8502`. El frontend de producción se sirve desde `frontend/mapeo-frontend/dist/`; no requiere Node.js ni Vite en el servidor.

Para registrar la arquitectura actual como servicios Windows, Infra puede usar NSSM con `install/register_nssm_services.ps1`. Se registran dos servicios —`AppReservasBackend` y `AppReservasFrontend`—, inicialmente detenidos y en inicio manual. Infra debe configurar la cuenta de servicio y sus permisos antes de iniciarlos. El script excluye automáticamente el proxy del sistema para las llamadas locales; el servicio frontend también define `NO_PROXY` para loopback.

Ambos procesos escuchan en loopback por defecto. La publicación a otros equipos requiere un reverse proxy aprobado por Infra, con TLS y controles de acceso. NSSM no proporciona por sí mismo TLS, autenticación de usuarios ni publicación de red.

## Verificación

El endpoint de salud de la API es:

```text
http://127.0.0.1:8501/api/v1/health
```

Validar que la respuesta indique `status: "ok"`, `database_connected: true` y `dbms: "sqlserver"`. La aplicación frontend queda en `http://127.0.0.1:8502/`.

## Documentación

Consultar [MANUAL_ARRANQUE_APAGADO.md](MANUAL_ARRANQUE_APAGADO.md) para el procedimiento completo de instalación offline, prueba, configuración NSSM, permisos, logs, verificación y apagado.

## Desarrollo

Las dependencias Python están fijadas en `requirements.txt`; los scripts de instalación y despliegue se encuentran en `install/`. La wheelhouse offline y los artefactos compilados del frontend se distribuyen en el paquete aprobado, no se regeneran en el Windows Server sin Internet.
