"""Shared SQL Server Repository Base Utilities (TDS 2,100-parameter safe chunking & NCHAR normalization)."""
from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Callable, Dict, Iterator, List, Optional, Sequence, Tuple, TypeVar

from sqlalchemy import insert
from sqlalchemy.orm import Session

from src.config.database import SyncSessionLocal
from src.domain.entities.masters import DatasetReleaseEntity
from src.infrastructure.persistence.models import DatasetReleaseModel

# Microsoft SQL Server TDS hard limit is 2,100 parameters per RPC/batch statement.
# Keeping a 2,000-parameter ceiling leaves safe headroom for extra predicates/outputs.
SQLSERVER_MAX_PARAMS = 2000
SQLSERVER_MAX_IN_CLAUSE = 1000

_T = TypeVar("_T")


def sqlserver_safe_chunk_size(columns_per_row: int, max_params: int = SQLSERVER_MAX_PARAMS) -> int:
    """Compute maximum batch size so `batch_rows * columns_per_row <= max_params < 2100`."""
    cols = max(1, int(columns_per_row))
    limit = min(int(max_params), 2050)
    return max(1, limit // cols)


def sqlserver_chunked(items: Sequence[_T], size: int) -> Iterator[Sequence[_T]]:
    step = max(1, int(size))
    for i in range(0, len(items), step):
        yield items[i : i + step]


def sqlserver_chunked_ids(ids: Sequence[_T], size: int = SQLSERVER_MAX_IN_CLAUSE) -> Iterator[List[_T]]:
    """Split IN (...) lists into chunks strictly below SQL Server's 2,100 parameter limit."""
    step = max(1, min(int(size), SQLSERVER_MAX_IN_CLAUSE))
    seq = list(ids)
    for i in range(0, len(seq), step):
        yield seq[i : i + step]


def sqlserver_chunked_insert(
    db: Session,
    model: Any,
    payload: List[Dict[str, Any]],
    max_params: int = SQLSERVER_MAX_PARAMS,
) -> int:
    """Execute multi-row INSERTs respecting SQL Server's 2,100 parameter limit per statement."""
    if not payload:
        return 0
    cols_per_row = len(payload[0])
    batch_size = sqlserver_safe_chunk_size(cols_per_row, max_params=max_params)
    for batch in sqlserver_chunked(payload, batch_size):
        db.execute(insert(model), list(batch))
    return len(payload)


def strip_fixed_char(val: Optional[str]) -> Optional[str]:
    """Trim right-padding produced by SQL Server fixed-length NCHAR/CHAR columns."""
    if val is None:
        return None
    return str(val).strip()


def utc_now_naive() -> datetime:
    """Return UTC timestamp without tzinfo for consistent DATETIME2(6) / DATETIME(6) storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def parse_date_safe(val: Optional[str]) -> Optional[date]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    s = str(val).strip()[:10]
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except Exception:
            continue
    return None


def parse_datetime_safe(val: Optional[str]) -> Optional[datetime]:
    d = parse_date_safe(val)
    return datetime(d.year, d.month, d.day) if d is not None else None


def resolve_release_period(db: Session, release_id: int) -> Tuple[int, str]:
    rel = db.get(DatasetReleaseModel, release_id)
    if rel is None or rel.ejercicio_anio is None or not rel.quarter_code:
        raise ValueError(f"El lote release_id={release_id} no tiene ejercicio_anio y quarter_code válidos.")
    return int(rel.ejercicio_anio), str(rel.quarter_code).strip().upper()


def to_release_entity(m: DatasetReleaseModel) -> DatasetReleaseEntity:
    return DatasetReleaseEntity(
        release_id=m.release_id,
        domain_code=str(m.domain_code).strip(),
        marco_code=str(m.marco_code).strip(),
        ejercicio_anio=(int(m.ejercicio_anio) if m.ejercicio_anio is not None else None),
        quarter_code=(str(m.quarter_code).strip() if m.quarter_code is not None else None),
        revision_label=str(m.revision_label).strip(),
        status_code=str(m.status_code).strip(),
        is_current_actual=bool(m.is_current_actual),
        sha256_manifest=str(m.sha256_manifest).strip(),
        nombre_archivo=m.nombre_archivo,
        created_by=m.created_by,
        created_at=m.created_at,
        promoted_by=m.promoted_by,
        promoted_at=m.promoted_at,
    )


from src.infrastructure.persistence.sqlalchemy_repositories.dialect_strategy import (
    IDialectWriteStrategy,
    MariaDbWriteStrategy,
)


class SqlAlchemyRepositoryBase:
    """Base mixin supporting explicit session_factory & dialect write strategy injection."""

    def __init__(
        self,
        session_factory: Optional[Callable[[], Session]] = None,
        write_strategy: Optional[IDialectWriteStrategy] = None,
    ) -> None:
        self._session_factory = session_factory
        self._write_strategy: IDialectWriteStrategy = write_strategy or MariaDbWriteStrategy()

    def _open_session(self) -> Session:
        factory = self._session_factory or SyncSessionLocal
        return factory()


SqlServerRepositoryBase = SqlAlchemyRepositoryBase
_SqlServerRepositoryBase = SqlAlchemyRepositoryBase
chunked_ids = sqlserver_chunked_ids
chunked_insert = sqlserver_chunked_insert
