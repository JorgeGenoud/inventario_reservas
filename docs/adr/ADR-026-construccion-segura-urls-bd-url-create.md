# ADR-026 — Construcción Segura de URLs y Procesamiento de Contraseñas de Base de Datos (`URL.create`)

- **Estado:** `ACCEPTED / IMPLEMENTED`
- **Previene:** ruptura del parser de URLs de SQLAlchemy ante contraseñas con caracteres reservados (`@`, `:`, `/`, `?`, `#`, `%`, `&`, espacios); ruptura de cadenas `odbc_connect` con `;`, `{` o `}`; fuga accidental de `DATABASE_PASSWORD` o `SQL_DATABASE_PASSWORD` en logs o `repr()`; duplicación de lógica de armado de URLs entre dialectos.

## Contexto

Las estrategias de dialecto (`MariaDbDialectStrategy` y `SqlServerDialectStrategy`) construían las URLs de conexión interpolando directamente `creds.password` en `f-strings` (`f"...://{creds.user}:{creds.password}@..."`) y concatenando `PWD={creds.password}` en cadenas `odbc_connect`. Además, `DatabaseCredentials` almacenaba `password: str` plano con representación por defecto en `@dataclass`, exponiendo secretos en `repr()`.

Dado que `new_mapeo` soporta credenciales diferenciadas (`DATABASE_PASSWORD` para MariaDB y `SQL_DATABASE_PASSWORD` para SQL Server) y prevé extensibilidad a otros motores corporativos, se requiere un artefacto reutilizable basado en `sqlalchemy.engine.URL.create` que procese cualquier contraseña de base de datos respetando Arquitectura Hexagonal y SOLID, **sin alterar ninguna estructura de base de datos ni migraciones**.

## Decisión Arquitectónica (Hexagonal + SOLID)

### 1. Capa de Dominio (`backend/src/domain/ports/database_port.py`) — Cero dependencias externas

- **Value Object `DatabasePassword` (`@dataclass(frozen=True)`):**
  - Encapsula cualquier contraseña de base de datos preservando su valor exacto.
  - Enmascara `__str__()` (`"***"`) y `__repr__()` (`"DatabasePassword(***)"`) para evitar fugas en logs y tracebacks.
  - Expone el valor real únicamente mediante `reveal() -> str` y ofrece `odbc_escaped() -> str` conforme a la regla ODBC (`{...}` con `}` duplicado como `}}`).
- **Value Object `ConnectionSpec` (`@dataclass(frozen=True)`):**
  - Especificación agnóstica de framework (`drivername`, `username`, `password`, `host`, `port`, `database`, `query`).
- **Puerto `IDatabaseUrlBuilder` (`Protocol`):**
  - Define el contrato reutilizable `build(spec)`, `render(spec, hide_password=...)` y `build_odbc_connect(...)`.
- **`DatabaseCredentials` e `IDatabaseDialectStrategy`:**
  - `DatabaseCredentials` normaliza `password` a `DatabasePassword` (`repr=False`) manteniendo compatibilidad con `str` en el constructor.
  - `IDatabaseDialectStrategy` agrega `build_sync_url_object(creds)` y `build_async_url_object(creds)` manteniendo `build_sync_url(creds)` y `build_async_url(creds)` como `str`.

### 2. Artefacto Reutilizable de Infraestructura (`backend/src/infrastructure/config/sqlalchemy_url_builder.py`)

- **`SqlAlchemyUrlBuilder`** implementa `IDatabaseUrlBuilder` utilizando **`sqlalchemy.engine.URL.create(...)`** como único punto de construcción de URLs para cualquier motor soportado por SQLAlchemy.
- Extrae `spec.password.reveal()` exclusivamente dentro de `URL.create(...)`, delegando el percent-encoding y enmascaramiento nativo a SQLAlchemy.
- Expone `build_odbc_connect(...)` usando `URL.create(drivername, query={"odbc_connect": ...})` + `password.odbc_escaped()` y el atajo reutilizable `build_from_raw(...)` (instancia compartida `default_url_builder`).

### 3. Integración en Dialectos y Consumidores

- **`database_dialects.py`:** `MariaDbDialectStrategy` y `SqlServerDialectStrategy` reciben `IDatabaseUrlBuilder` por inyección de dependencias (DIP) y eliminan todos los `f-strings` con contraseñas.
- **`settings.py`:** declara `alias="DATABASE_PASSWORD"` explícito (paridad con `SQL_DATABASE_PASSWORD`), construye `DatabaseCredentials` con `DatabasePassword.from_raw(...)` y expone `database_url_sync_object` / `database_url_async_object`.
- **`database.py`, `alembic/env.py` y `sqlalchemy_schema_provisioner.py`:** pasan objetos `sqlalchemy.engine.URL` directamente a `create_engine` / `create_async_engine`, evitando re-parsing de strings.

## Consecuencias

- **Pro:** Soporte seguro para cualquier contraseña con caracteres especiales en `DATABASE_PASSWORD`, `SQL_DATABASE_PASSWORD` y futuros motores; protección contra fugas en logs (`***`); cero cambios en tablas, índices, datos o migraciones; compatibilidad 100 % hacia atrás para consumidores que esperan `str`.
- **Con:** Introduce un módulo adicional en infraestructura (`sqlalchemy_url_builder.py`) y dos Value Objects en `database_port.py`.

## Verificación

- Suite unitaria `backend/tests/test_database_url_builder.py`: **22/22 tests aprobados**, cubriendo `DATABASE_PASSWORD`, `SQL_DATABASE_PASSWORD`, caracteres especiales (`@ : / ? # % ! ; { }` y espacios), enmascaramiento, `trusted_connection`, extensibilidad con `postgresql+psycopg` e inyección DIP.

## Trazabilidad en Código

- `backend/src/domain/ports/database_port.py`, `backend/src/infrastructure/config/sqlalchemy_url_builder.py`, `database_dialects.py`
- `backend/src/config/settings.py`, `backend/src/config/database.py`, `alembic/env.py`, `sqlalchemy_schema_provisioner.py`
