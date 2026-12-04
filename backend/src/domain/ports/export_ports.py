"""Puerto de salida (Driven Port) para exportación tabular streaming (ADR-005 / ADR-037)."""
from __future__ import annotations

from io import BytesIO
from typing import Any, Dict, Protocol, Sequence


class TabularExportPort(Protocol):
    """Contrato desacoplado para exportar filas tabulares a XLSX o TSV en memoria."""

    def export_rows_to_xlsx(
        self,
        rows: Sequence[Dict[str, Any]],
        headers: Sequence[str],
        sheet_name: str,
    ) -> BytesIO:
        ...

    def export_rows_to_tsv(
        self,
        rows: Sequence[Dict[str, Any]],
        headers: Sequence[str],
    ) -> BytesIO:
        ...
