"""Pruebas deterministas de FASE 3: cadena Alembic v11-v15 y lint SQL offline dual."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

REPO_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = REPO_ROOT / "alembic.ini"
MARIADB_LINTER = REPO_ROOT / "skills" / "dba-mariadb" / "scripts" / "lint_sql.py"
SQLSERVER_LINTER = REPO_ROOT / "skills" / "dba-sqlserver" / "scripts" / "lint_sql.py"


def _run_alembic_offline(dbms: str, rev_range: str, direction: str = "upgrade") -> str:
    res = subprocess.run(
        [
            sys.executable,
            "-m",
            "alembic",
            "-c",
            str(ALEMBIC_INI),
            "-x",
            f"dbms={dbms}",
            direction,
            rev_range,
            "--sql",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"alembic {direction} ({dbms}) falló:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    return res.stdout


def test_alembic_revision_graph_has_single_linear_head_v15() -> None:
    cfg = Config(str(ALEMBIC_INI))
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert heads == ["v15_seed_app_config"], f"Se esperaba head único v15_seed_app_config, encontrado: {heads}"

    revs = [rev.revision for rev in script.walk_revisions(head="v15_seed_app_config", base="v10_agrupa_pozos_summary")]
    assert revs == [
        "v15_seed_app_config",
        "v14_datetime2_precision",
        "v13_json_native_app_config",
        "v12_filtered_unique_active_actual",
        "v11_baseline_sqlserver",
        "v10_agrupa_pozos_summary",
    ]


def test_alembic_v11_to_v15_offline_sqlserver_passes_dba_linter() -> None:
    sql_up = _run_alembic_offline("sqlserver", "v10_agrupa_pozos_summary:head", "upgrade")
    assert "UQ_lotes_carga_maestros_active_actual_key" in sql_up
    assert "ISJSON([datos]) = 1" in sql_up
    assert "DATETIME2(6)" in sql_up
    assert "MERGE INTO dbo.[app_config] WITH (HOLDLOCK)" in sql_up

    lint = subprocess.run(
        [sys.executable, str(SQLSERVER_LINTER), "-"],
        input=sql_up,
        capture_output=True,
        text=True,
        check=False,
    )
    report = json.loads(lint.stdout)
    assert lint.returncode == 0, f"SQL Server linter falló en v11-v15: {report['summary']} -> {report['findings'][:5]}"
    assert report["summary"]["by_severity"]["critical"] == 0
    assert report["summary"]["by_severity"]["high"] == 0

    sql_down = _run_alembic_offline("sqlserver", "head:v10_agrupa_pozos_summary", "downgrade")
    assert "DROP TABLE IF EXISTS dbo.[app_config]" in sql_down


def test_alembic_v11_to_v15_offline_mariadb_passes_dba_linter() -> None:
    sql_up = _run_alembic_offline("mariadb", "v10_agrupa_pozos_summary:head", "upgrade")
    assert "UQ_lotes_carga_maestros_active_actual_key" in sql_up
    assert "JSON_VALID(`datos`)" in sql_up
    assert "DATETIME(6)" in sql_up
    assert "ON DUPLICATE KEY UPDATE" in sql_up

    lint = subprocess.run(
        [sys.executable, str(MARIADB_LINTER), "-"],
        input=sql_up,
        capture_output=True,
        text=True,
        check=False,
    )
    report = json.loads(lint.stdout)
    assert lint.returncode == 0, f"MariaDB linter falló en v11-v15: {report['summary']} -> {report['findings'][:5]}"
    assert report["summary"]["by_severity"]["critical"] == 0
    assert report["summary"]["by_severity"]["high"] == 0

    sql_down = _run_alembic_offline("mariadb", "head:v10_agrupa_pozos_summary", "downgrade")
    assert "DROP TABLE IF EXISTS `app_config`" in sql_down
