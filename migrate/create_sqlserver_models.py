#!/usr/bin/env python
"""
Script: create_sqlserver_models.py

Propósito:
  Leer credenciales del archivo .env y crear TODAS las tablas del modelo
  ORM (DER_v1) en una base de datos SQL Server.

  OBJETIVO: Adaptar el código para SQL Server SIN migrar datos.
  La base de datos SQL Server quedará con el esquema vacío (todas las tablas
  creadas pero sin datos). Esto permite tener el código 100% portable.

  ADVERTENCIA:
  - Este script CREA el esquema vacío en SQL Server.
  - No migra datos de MariaDB a SQL Server (eso es un proceso aparte).
  - Requiere SQL Server corriendo y ODBC Driver 18 instalado.
"""

import sys
from pathlib import Path

# El script está en la raíz del proyecto (C:\proyectos\new_mapeo).
# Para que 'src' resuelva a 'backend/src', debemos agregar 'backend' al sys.path.
_backend_dir = str((Path(__file__).resolve().parent / "backend").resolve())
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

# Ahora 'src' resolverá a 'backend/src'
from src.config.settings import Settings


def obtener_configuracion_sqlserver():
    """Lee la configuración desde .env y retorna parámetros para SQL Server."""
    settings = Settings()

    driver = getattr(settings, 'database_driver', 'ODBC Driver 18 for SQL Server')
    host = getattr(settings, 'database_host', 'localhost')
    port = getattr(settings, 'database_port', 1433)
    database = getattr(settings, 'database_name', 'mapeo_inventario')
    user = getattr(settings, 'database_user', 'sa')
    password = getattr(settings, 'database_password', '')
    encrypt = getattr(settings, 'database_encrypt', True)
    trust_sc = getattr(settings, 'database_trust_server_certificate', True)

    print("==========================================")
    print("Configuración leída desde .env:")
    print("==========================================")
    print(" DBMS        : " + settings.dbms)
    print(" Host        : " + host)
    print(" Puerto      : " + str(port))
    print(" Base datos  : " + database)
    print(" Usuario     : " + user)
    print(" Driver      : " + driver)
    print(" Encrypt     : " + str(encrypt))
    print(" Trust CB    : " + str(trust_sc))
    print("==========================================")

    return {
        'driver': driver,
        'host': host,
        'port': port,
        'database': database,
        'user': user,
        'password': password,
        'encrypt': encrypt,
        'trust_server_certificate': trust_sc,
    }


def crear_url_conexion(params):
    """Construye la cadena de conexión ODBC para SQL Server."""
    import urllib.parse

    odbc_params = {
        'DRIVER': params['driver'],
        'SERVER': params['host'] + "," + str(params['port']),
        'DATABASE': params['database'],
        'UID': params['user'],
        'PWD': params['password'],
    }

    if params['encrypt']:
        odbc_params['Encrypt'] = 'yes'
    if params['trust_server_certificate'] is not None:
        odbc_params['TrustServerCertificate'] = 'yes' if params['trust_server_certificate'] else 'no'

    odbc_str = ";".join(f"{k}={v}" for k, v in odbc_params.items())
    quoted = urllib.parse.quote_plus(odbc_str)
    conn_url = "mssql+pyodbc:///?odbc_connect=" + quoted
    return conn_url


def main():
    print("==========================================")
    print("SCRIPT: Crear modelo SQL Server desde .env")
    print("==========================================")

    # 1. Leer configuración
    print("\n[1/4] Leyendo configuración desde .env...")
    params = obtener_configuracion_sqlserver()

    # 2. Crear engine
    print("\n[2/4] Creando engine SQLAlchemy para SQL Server...")
    try:
        conn_url = crear_url_conexion(params)
        print("   URL: " + conn_url[:60] + "...")
        from sqlalchemy import create_engine, text
        engine = create_engine(conn_url, future=True, echo=False)

        # Probar conexión
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1 as test"))
            row = result.fetchone()
            print("   OK Conexión SQL Server exitosa. SELECT 1 = " + str(row))
    except Exception as e:
        print("   ERROR Conexión a SQL Server fallida: " + str(e))
        print("\nPosibles causas:")
        print("  1. SQL Server no está corriendo en el host/port indicado")
        print("  2. ODBC Driver 18 for SQL Server no está instalado")
        print("  3. Las credenciales en .env son inválidas para SQL Server")
        return

    # 3. Crear todas las tablas del modelo DER_v1
    # Importar Base y todos los modelos desde models.py para que estén registrados en Base.metadata
    from src.infrastructure.persistence.models import (  # noqa: F401
        Base,
        LoteCargaMaestroModel,
        AuditoriaPromocionLoteModel,
        ArchivoPivotHubAdrModel,
        ArchivoPivotGorPotiModel,
        ArchivoPivotEquivalenciaNivelesModel,
        ArchivoPivotPozosPdRefModel,
        InventarioLibroModel,
        InventarioPozoModel,
        InventarioPoligonoLibroModel,
        AgrupaPozosCurvaModel,
        AgrupaPozosCurvaMesModel,
        AgrupaPozosVolumenTecnicoModel,
        AgrupaPozosArchivoModel,
        AgrupaPozosVolumenResumenModel,
        ResRecBalanceModel,
        PaPozoModel,
        PoligonoKmzCapaModel,
        PoligonoKmzVerticeModel,
        AppConfigModel,
    )

    tablas_modelo = sorted(Base.metadata.tables.keys())
    print(f"\n[3/4] Creando tablas del modelo ORM ({len(tablas_modelo)} tablas DER_v1)...")
    print("   Total tablas a crear: " + str(len(tablas_modelo)))
    for t in tablas_modelo:
        print("     - " + t)

    try:
        Base.metadata.create_all(engine)
        print("   OK Todas las tablas creadas exitosamente en SQL Server")
    except Exception as e:
        print("   ERROR Al crear tablas: " + str(e))
        print("   Posibles causas:")
        print("   - La base de datos no existe en SQL Server")
        print("   - El usuario no tiene permisos CREATE TABLE")
        print("   - Conflictos de nombres o constraints")
        return

    # 4. Verificación final
    print("\n[4/4] Verificación final...")
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tablas_bd = inspector.get_table_names()
    print("   Tablas efectivamente en SQL Server: " + str(len(tablas_bd)))

    esperadas = set(tablas_modelo)
    actuales = set(tablas_bd)
    faltantes = esperadas - actuales
    extras = actuales - esperadas

    if faltantes:
        print("   WARNING Tablas faltantes: " + (", ".join(faltantes) if faltantes else "ninguna"))
    if extras:
        print("   INFO Tablas adicionales en BD: " + (", ".join(extras) if extras else "ninguna"))
    if not faltantes and not extras:
        print("   OK esquema DER_v1 coincide 100% con tablas en SQL Server")

    print("\n==========================================")
    print("SCRIPT COMPLETADO")
    print("==========================================")
    print("Resumen:")
    print("  Base de datos: SQL Server (usando credenciales .env)")
    print("  Motor: sqlalchemy + pyodbc + ODBC Driver")
    print("  Tablas creadas: " + str(len(tablas_bd)) + " del modelo DER_v1")
    print("  Datos: BASE VACÍA (sin datos, esquema solo)")
    print("  Próximo paso: Si es necesario, migrar datos desde MariaDB")
    print("==========================================")


if __name__ == "__main__":
    main()