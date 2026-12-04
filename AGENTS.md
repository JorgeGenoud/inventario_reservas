# Directivas de Agentes — `App_Mapeo_Inventario_Reservas`

## Reglas Generales de Trabajo (Obligatorias)

Todo agente o LLM que opere en este repositorio debe cumplir sin excepción las siguientes reglas:

1. **Decisión del usuario:** Siempre decide el usuario; el LLM propone opciones, analiza compromisos y espera
   confirmación.
2. **Permiso obligatorio:** No modificar código, configuración, documentación ni archivos del proyecto sin pedir
   y recibir permiso explícito del usuario.
3. **Propuesta técnica fundamentada:** Cuando sea necesario realizar una modificación, se debe fundamentar el
   motivo y presentar una propuesta técnica clara antes de ejecutar cambios.
4. **Idioma obligatorio:** Hablar, responder y documentar siempre en castellano.
5. **Límite de ancho de texto:** No generar textos, respuestas ni archivos con líneas de más de 120 columnas.
6. **Ubicación de documentos:** Todos los documentos se generan exclusivamente dentro del proyecto.
7. **Cero deuda técnica y ejecución completa:** No acumular deuda técnica ni recortar tareas; todo lo aprobado se
   ejecuta en su totalidad sin dejar pendientes.
8. **Protección de base de datos:** PROHIBIDO MODIFICAR BASE DE DATOS SIN PEDIDO EXPRESO Y PERMISO DE USUARIO.

## Especialistas DBA (MariaDB y Microsoft SQL Server)

Consolidado desde `docs/AGENTS.md`. Para evitar la contaminación cruzada de dialectos SQL y garantizar tipado
estricto, índices óptimos, migraciones seguras y control de diferencias DDL en este repositorio, aplica siempre
estas reglas de enrutamiento:

1. **Tareas en MariaDB (10.6+ / 11.x):** Para cualquier diseño de base de datos, DDL, migración (SQL o Alembic),
   índice, rutina almacenada o consulta en MariaDB, invoca obligatoriamente la skill **`dba-mariadb`**.
2. **Tareas en Microsoft SQL Server (2019 / 2022 / Azure SQL):** Para cualquier diseño de base de datos, DDL,
   T-SQL, migración, índice, procedimiento almacenado o consulta en SQL Server, invoca obligatoriamente la skill
   **`dba-sqlserver`**.
3. **Invocación conjunta (comparación, paridad o migración MariaDB <-> SQL Server):** Cuando una tarea involucre
   ambos motores simultáneamente (ej. traducción DDL, sincronización de modelos, comparación de esquemas o
   migraciones duales), invoca **ambas skills (`dba-mariadb` y `dba-sqlserver`)** manteniendo salidas
   estrictamente separadas por dialecto y documentando explícitamente las diferencias semánticas entre ambos
   motores.
4. **Validación determinista obligatoria:** Antes de aprobar cualquier script `.sql` generado o modificado,
   ejecuta el validador `scripts/lint_sql.py` del especialista correspondiente:
   - `uv run .agent/skills/dba-mariadb/scripts/lint_sql.py <archivo.sql>`
   - `uv run .agent/skills/dba-sqlserver/scripts/lint_sql.py <archivo.sql>`

### Ejemplos de invocación DBA

- *"Usa `@dba-mariadb` para generar el DDL de la tabla de facturación a partir de este modelo."*
- *"Audita este stored procedure usando `@dba-sqlserver`."*
- *"Invoca `@dba-mariadb` y `@dba-sqlserver` juntos para traducir este esquema de SQL Server a MariaDB y listar
  todas las brechas DDL."*
