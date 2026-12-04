"""Estrategias de escritura dependientes de dialecto (MariaDB vs SQL Server — OCP/DIP).

Encapsula únicamente las 2 diferencias reales de escritura entre motores:
  1. Upsert atómico sobre `app_config` (`ON DUPLICATE KEY UPDATE` vs `MERGE WITH (HOLDLOCK)`).
  2. Eliminación segura de lotes en cascada (respetando ausencia de `ON DELETE CASCADE`
     en ciertas relaciones de SQL Server sin alterar ninguna estructura de tabla).
"""
from __future__ import annotations

import json
from typing import Any, Dict, Protocol

from sqlalchemy import delete, select, text, update
from sqlalchemy.orm import Session

from src.infrastructure.persistence.models import (
    AppConfigModel,
    DatasetPromotionAuditModel,
    DatasetReleaseModel,
    InventoryWellRecordModel,
    InventoryWorkbookModel,
    InventoryWorkbookPolygonModel,
    ResRecUmrBalanceModel,
    TechnicalVolumeProfileModel,
    TypeWellHeaderModel,
    TypeWellMonthlyPointModel,
)

MARIADB_UPSERT_APP_CONFIG_SQL = (
    "INSERT INTO app_config (nombre, datos) VALUES (:nombre, :datos) "
    "ON DUPLICATE KEY UPDATE datos = VALUES(datos)"
)

SQLSERVER_MERGE_APP_CONFIG_SQL = (
    "MERGE INTO dbo.[app_config] WITH (HOLDLOCK) AS tgt "
    "USING (SELECT :nombre AS nombre, :datos AS datos) AS src "
    "ON tgt.[nombre] = src.[nombre] "
    "WHEN MATCHED THEN UPDATE SET tgt.[datos] = src.[datos] "
    "WHEN NOT MATCHED THEN INSERT ([nombre], [datos]) VALUES (src.[nombre], src.[datos]);"
)


class IDialectWriteStrategy(Protocol):
    """Contrato común para diferencias de escritura entre dialectos relacionales."""

    @property
    def dialect_name(self) -> str:
        ...

    def upsert_app_config(self, db: Session, nombre: str, datos: Dict[str, Any]) -> None:
        ...

    def delete_release_cascade_safe(self, db: Session, release_id: int) -> None:
        ...


class MariaDbWriteStrategy:
    """Estrategia de escritura para MariaDB / MySQL (con fallback ORM para SQLite en tests)."""

    @property
    def dialect_name(self) -> str:
        return "mariadb"

    def upsert_app_config(self, db: Session, nombre: str, datos: Dict[str, Any]) -> None:
        key = str(nombre).strip()[:50]
        json_str = json.dumps(datos, ensure_ascii=False)
        dialect_name = db.bind.dialect.name if db.bind is not None else ""
        if dialect_name in ("mysql", "mariadb"):
            db.execute(text(MARIADB_UPSERT_APP_CONFIG_SQL), {"nombre": key, "datos": json_str})
        else:
            existing = db.execute(select(AppConfigModel).where(AppConfigModel.nombre == key)).scalar_one_or_none()
            if existing is not None:
                existing.datos = json_str
            else:
                db.add(AppConfigModel(nombre=key, datos=json_str))

    def delete_release_cascade_safe(self, db: Session, release_id: int) -> bool:
        res = db.execute(delete(DatasetReleaseModel).where(DatasetReleaseModel.release_id == release_id))
        return (res.rowcount or 0) > 0


class SqlServerWriteStrategy:
    """Estrategia de escritura para Microsoft SQL Server (MERGE + borrado hijo->padre)."""

    @property
    def dialect_name(self) -> str:
        return "sqlserver"

    def upsert_app_config(self, db: Session, nombre: str, datos: Dict[str, Any]) -> None:
        key = str(nombre).strip()[:50]
        json_str = json.dumps(datos, ensure_ascii=False)
        dialect_name = db.bind.dialect.name if db.bind is not None else ""
        if dialect_name == "mssql":
            db.execute(text(SQLSERVER_MERGE_APP_CONFIG_SQL), {"nombre": key, "datos": json_str})
        else:
            existing = db.execute(select(AppConfigModel).where(AppConfigModel.nombre == key)).scalar_one_or_none()
            if existing is not None:
                existing.datos = json_str
            else:
                db.add(AppConfigModel(nombre=key, datos=json_str))

    def delete_release_cascade_safe(self, db: Session, release_id: int) -> bool:
        db.execute(
            update(DatasetPromotionAuditModel)
            .where(DatasetPromotionAuditModel.previous_actual_release_id == release_id)
            .values(previous_actual_release_id=None)
        )
        db.execute(
            delete(DatasetPromotionAuditModel).where(
                DatasetPromotionAuditModel.release_id == release_id
            )
        )
        db.execute(delete(InventoryWellRecordModel).where(InventoryWellRecordModel.release_id == release_id))
        wb_ids = list(
            db.execute(
                select(InventoryWorkbookModel.workbook_id).where(InventoryWorkbookModel.release_id == release_id)
            ).scalars().all()
        )
        if wb_ids:
            db.execute(delete(InventoryWellRecordModel).where(InventoryWellRecordModel.workbook_id.in_(wb_ids)))
            db.execute(delete(InventoryWorkbookPolygonModel).where(InventoryWorkbookPolygonModel.workbook_id.in_(wb_ids)))
        db.execute(delete(InventoryWorkbookModel).where(InventoryWorkbookModel.release_id == release_id))

        tw_ids = list(
            db.execute(
                select(TypeWellHeaderModel.type_well_id).where(TypeWellHeaderModel.release_id == release_id)
            ).scalars().all()
        )
        if tw_ids:
            db.execute(delete(TypeWellMonthlyPointModel).where(TypeWellMonthlyPointModel.type_well_id.in_(tw_ids)))
        db.execute(delete(TypeWellHeaderModel).where(TypeWellHeaderModel.release_id == release_id))
        db.execute(delete(TechnicalVolumeProfileModel).where(TechnicalVolumeProfileModel.release_id == release_id))
        db.execute(delete(ResRecUmrBalanceModel).where(ResRecUmrBalanceModel.release_id == release_id))
        res = db.execute(delete(DatasetReleaseModel).where(DatasetReleaseModel.release_id == release_id))
        return (res.rowcount or 0) > 0
        db.execute(delete(DatasetReleaseModel).where(DatasetReleaseModel.release_id == release_id))


def resolve_write_strategy(dbms: str) -> IDialectWriteStrategy:
    return SqlServerWriteStrategy() if (dbms or "").strip().lower() == "sqlserver" else MariaDbWriteStrategy()
