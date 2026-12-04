# Directivas de Enrutamiento de Agentes — `new_mapeo`

## Especialistas DBA (MariaDB y Microsoft SQL Server)

Para evitar la contaminación cruzada de dialectos SQL y garantizar tipado estricto, índices óptimos, migraciones seguras y control de diferencias DDL en este repositorio, aplica siempre estas reglas de enrutamiento:

1. **Tareas en MariaDB (10.6+ / 11.x):** Para cualquier diseño de base de datos, DDL, migración (SQL o Alembic), índice, rutina almacenada o consulta en MariaDB, invoca obligatoriamente la skill **`dba-mariadb`**.
2. **Tareas en Microsoft SQL Server (2019 / 2022 / Azure SQL):** Para cualquier diseño de base de datos, DDL, T-SQL, migración, índice, procedimiento almacenado o consulta en SQL Server, invoca obligatoriamente la skill **`dba-sqlserver`**.
3. **Invocación conjunta (comparación, paridad o migración MariaDB ↔ SQL Server):** Cuando una tarea involucre ambos motores simultáneamente (ej. traducción DDL, sincronización de modelos, comparación de esquemas o migraciones duales), invoca **ambas skills (`dba-mariadb` y `dba-sqlserver`)** manteniendo salidas estrictamente separadas por dialecto y documentando explícitamente las diferencias semánticas entre ambos motores.
4. **Validación determinista obligatoria:** Antes de aprobar cualquier script `.sql` generado o modificado, ejecuta el validador `scripts/lint_sql.py` del especialista correspondiente (`uv run .agent/skills/dba-mariadb/scripts/lint_sql.py <archivo.sql>` o `uv run .agent/skills/dba-sqlserver/scripts/lint_sql.py <archivo.sql>`).

### Ejemplos de invocación
- *"Usa `@dba-mariadb` para generar el DDL de la tabla de facturación a partir de este modelo."*
- *"Audita este stored procedure usando `@dba-sqlserver`."*
- *"Invoca `@dba-mariadb` y `@dba-sqlserver` juntos para traducir este esquema de SQL Server a MariaDB y listar todas las brechas DDL."*
