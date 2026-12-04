"""Pruebas deterministas de paridad DDL MariaDB ↔ SQL Server (FASE 1 + FASE 2)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

_BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from sqlalchemy.dialects import mssql, mysql
from sqlalchemy.schema import CreateIndex, CreateTable

from src.config.database import Base as ConfigBase
from src.infrastructure.persistence.models import Base as ModelsBase
from src.infrastructure.persistence.types import (
    ASCII_CHAR,
    BIG_INT,
    BOOL_TYPE,
    DATE_TYPE,
    DATETIME_TYPE,
    DECIMAL_4_2,
    DECIMAL_8_2,
    DECIMAL_8_4,
    DECIMAL_10_2,
    DECIMAL_10_6,
    DECIMAL_14_2,
    DECIMAL_14_4,
    DECIMAL_14_6,
    DECIMAL_16_6,
    DECIMAL_18_6,
    DECIMAL_19_4,
    INT_TYPE,
    JSON_PORTABLE,
    NAMING_CONVENTION,
    NCHAR,
    NVARCHAR,
    NVARCHAR_LIST,
    NVARCHAR_MAX,
    PK_INT,
    PORTABLE_JSON,
    SMALL_INT,
    UUID_PORTABLE,
    utc_now,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
MARIADB_LINTER = REPO_ROOT / "skills" / "dba-mariadb" / "scripts" / "lint_sql.py"
SQLSERVER_LINTER = REPO_ROOT / "skills" / "dba-sqlserver" / "scripts" / "lint_sql.py"


def _compile_all_ddl(dialect, batch_sep: str = "") -> str:
    stmts: list[str] = []
    for tbl in ModelsBase.metadata.sorted_tables:
        stmts.append(str(CreateTable(tbl).compile(dialect=dialect)) + ";" + batch_sep)
        for idx in tbl.indexes:
            stmts.append(str(CreateIndex(idx).compile(dialect=dialect)) + ";" + batch_sep)
    return "\n".join(stmts)


def test_single_unified_base_and_naming_convention() -> None:
    assert ConfigBase is ModelsBase
    assert len(ConfigBase.metadata.tables) == 19
    for key in ("pk", "fk", "uq", "ck", "ix"):
        assert key in ConfigBase.metadata.naming_convention
    assert ConfigBase.metadata.naming_convention["pk"] == NAMING_CONVENTION["pk"]


def test_portable_types_compile_without_classic_datetime_or_truncated_text() -> None:
    mssql_d = mssql.dialect()
    mysql_d = mysql.dialect()

    assert str(DATETIME_TYPE.compile(dialect=mssql_d)).upper() == "DATETIME2(6)"
    assert str(DATETIME_TYPE.compile(dialect=mysql_d)).upper() == "DATETIME(6)"
    assert str(DATE_TYPE.compile(dialect=mssql_d)).upper() == "DATE"
    assert str(DATE_TYPE.compile(dialect=mysql_d)).upper() == "DATE"
    assert str(NVARCHAR_MAX().compile(dialect=mssql_d)).upper() == "NVARCHAR(MAX)"
    assert str(NVARCHAR_MAX().compile(dialect=mysql_d)).upper() == "LONGTEXT"
    assert str(BOOL_TYPE.compile(dialect=mssql_d)).upper() == "BIT"
    assert str(BOOL_TYPE.compile(dialect=mysql_d)).upper() == "TINYINT(1)"
    assert str(JSON_PORTABLE.compile(dialect=mssql_d)).upper() == "NVARCHAR(MAX)"
    assert str(JSON_PORTABLE.compile(dialect=mysql_d)).upper() == "LONGTEXT"
    assert str(UUID_PORTABLE.compile(dialect=mssql_d)).upper() == "UNIQUEIDENTIFIER"
    # Ensure all documented exports remain importable
    assert all(
        x is not None
        for x in (
            PK_INT, INT_TYPE, SMALL_INT, BIG_INT, NVARCHAR, NCHAR, ASCII_CHAR,
            NVARCHAR_LIST, DECIMAL_19_4, DECIMAL_14_2, DECIMAL_14_4, DECIMAL_14_6,
            DECIMAL_16_6, DECIMAL_18_6, DECIMAL_10_6, DECIMAL_10_2, DECIMAL_8_2,
            DECIMAL_8_4, DECIMAL_4_2, PORTABLE_JSON, utc_now,
        )
    )


def test_all_fks_named_and_no_sqlserver_multiple_cascade_paths() -> None:
    for tbl in ModelsBase.metadata.tables.values():
        for fk in tbl.foreign_keys:
            assert fk.name and fk.name.startswith("FK_"), f"FK sin nombre estándar en {tbl.name}.{fk.parent.name}"

    # Verify Msg 1785-safe branches on diamond/dual FKs
    aud_fks = {fk.parent.name: fk.ondelete for fk in ModelsBase.metadata.tables["auditoria_promocion_lotes"].foreign_keys}
    assert aud_fks["release_id"] == "CASCADE"
    assert aud_fks["previous_actual_release_id"] == "NO ACTION"

    inv_fks = {fk.parent.name: fk.ondelete for fk in ModelsBase.metadata.tables["inventarios_pozos"].foreign_keys}
    assert inv_fks["workbook_id"] == "CASCADE"
    assert inv_fks["release_id"] == "NO ACTION"


def test_compiled_ddl_passes_both_dba_linters() -> None:
    mariadb_ddl = _compile_all_ddl(mysql.dialect())
    m_res = subprocess.run(
        [sys.executable, str(MARIADB_LINTER), "-"],
        input=mariadb_ddl,
        capture_output=True,
        text=True,
        check=False,
    )
    m_report = json.loads(m_res.stdout)
    assert m_res.returncode == 0, f"MariaDB linter falló: {m_report['summary']} -> {m_report['findings'][:3]}"
    assert m_report["status"] == "pass"

    mssql_ddl = _compile_all_ddl(mssql.dialect(), batch_sep="\nGO")
    s_res = subprocess.run(
        [sys.executable, str(SQLSERVER_LINTER), "-"],
        input=mssql_ddl,
        capture_output=True,
        text=True,
        check=False,
    )
    s_report = json.loads(s_res.stdout)
    assert s_res.returncode == 0, f"SQL Server linter falló: {s_report['summary']} -> {s_report['findings'][:3]}"
    assert s_report["status"] == "pass"
    assert s_report["summary"]["by_severity"]["critical"] == 0
    assert s_report["summary"]["by_severity"]["high"] == 0
