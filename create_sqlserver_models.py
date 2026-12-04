#!/usr/bin/env python
"""
Script CLI: create_sqlserver_models.py (Adaptador primario Hexagonal + SOLID)

Lee la configuración desde .env (`SQL_SERVER`, `SQL_DATABASE_*`), resuelve la
estrategia de dialecto vía `default_dialect_registry` y delega la creación del
esquema DER_v1 a `ProvisionSchemaUseCase` + `SqlAlchemySchemaProvisioner`.
"""
import sys
from pathlib import Path

_backend_dir = str((Path(__file__).resolve().parent / "backend").resolve())
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from src.application.use_cases.provision_schema import ProvisionSchemaUseCase
from src.config.settings import Settings
from src.domain.ports.database_port import DatabaseCredentials
from src.infrastructure.config.database_dialects import (
    SqlServerDialectStrategy,
    default_dialect_registry,
)
from src.infrastructure.persistence.sqlalchemy_schema_provisioner import SqlAlchemySchemaProvisioner


def obtener_configuracion_bd():
    """Lee credenciales activas desde .env (SQL Server si SQL_SERVER='TRUE', si no MariaDB)."""
    settings = Settings()
    creds = settings.to_database_credentials()

    print("==========================================")
    print("Configuración leída desde .env:")
    print("==========================================")
    print(f" SQL_SERVER  : {settings.sql_server} (activo: {settings.is_sqlserver})")
    print(f" DBMS activo : {settings.active_dbms}")
    print(f" Host        : {creds.host}")
    print(f" Puerto      : {creds.port}")
    print(f" Base datos  : {creds.database}")
    print(f" Usuario     : {creds.user}")
    if settings.is_sqlserver:
        print(f" Driver      : {creds.driver}")
        print(f" Encrypt     : {creds.encrypt}")
        print(f" Trust CB    : {creds.trust_server_certificate}")
    print("==========================================")

    return {
        "settings": settings,
        "credentials": creds,
        "driver": creds.driver,
        "host": creds.host,
        "port": creds.port,
        "database": creds.database,
        "user": creds.user,
        "password": creds.password,
        "encrypt": creds.encrypt,
        "trust_server_certificate": creds.trust_server_certificate,
    }


def obtener_configuracion_sqlserver():
    """Alias de compatibilidad."""
    return obtener_configuracion_bd()


def crear_url_conexion(params) -> str:
    """Construye la cadena de conexión según el dialecto activo en .env."""
    settings = params.get("settings") if isinstance(params, dict) else None
    creds = params.get("credentials") if isinstance(params, dict) else params
    if not isinstance(creds, DatabaseCredentials):
        creds = DatabaseCredentials(
            host=params["host"],
            port=int(params["port"]),
            database=params["database"],
            user=params["user"],
            password=params["password"],
            driver=params.get("driver", "ODBC Driver 18 for SQL Server"),
            encrypt=bool(params.get("encrypt", True)),
            trust_server_certificate=bool(params.get("trust_server_certificate", True)),
        )
    if settings is not None and not settings.is_sqlserver:
        return default_dialect_registry.resolve(settings.active_dbms).build_sync_url(creds)
    return SqlServerDialectStrategy.build_odbc_connect_url(creds)


def main() -> None:
    print("==========================================")
    print("SCRIPT: Crear modelo ORM en BD desde .env")
    print("==========================================")

    print("\n[1/3] Leyendo configuración desde .env...")
    params = obtener_configuracion_bd()
    settings: Settings = params["settings"]
    creds: DatabaseCredentials = params["credentials"]
    strategy = settings.database_strategy

    print(f"\n[2/3] Ejecutando ProvisionSchemaUseCase ({strategy.dialect_name})...")
    provisioner = SqlAlchemySchemaProvisioner(credentials=creds, strategy=strategy)
    use_case = ProvisionSchemaUseCase(provisioner=provisioner)

    try:
        result = use_case.execute()
    except Exception as exc:
        print(f"   ERROR ejecutando provisión de esquema ({strategy.dialect_name}): {exc}")
        return

    print("\n[3/3] Verificación final...")
    print(f"   Tablas esperadas (DER_v1) : {len(result['expected_tables'])}")
    print(f"   Tablas en {strategy.dialect_name} : {len(result['actual_tables'])}")
    if result["missing_tables"]:
        print("   WARNING Tablas faltantes  : " + ", ".join(result["missing_tables"]))
    if result["extra_tables"]:
        print("   INFO Tablas adicionales   : " + ", ".join(result["extra_tables"]))
    if result["in_sync"]:
        print(f"   OK esquema DER_v1 coincide 100% con tablas en {strategy.dialect_name}")


if __name__ == "__main__":
    main()
