"""Puertos de Dominio para los 6 Maestros de Archivos (Arquitectura Hexagonal)."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import List, Optional, Protocol, Tuple

from src.domain.entities.masters import (
    AgrupaPozosCurvaTipo,
    AgrupaPozosVolumenTecnico,
    ArchivoPivotGorPoti,
    ArchivoPivotHubAdr,
    InventarioPozo,
    PaPozoPlanAnual,
    PoligonoKmz,
    ResRecBalance,
)


class PuertoCargaInventarios(Protocol):
    """Puerto para cargar y normalizar libros de 01-Inventarios."""

    def load_from_path(self, folder_or_file: Path) -> List[InventarioPozo]:
        ...


class PuertoCargaArchivosPivot(Protocol):
    """Puerto para cargar los maestros 00-Archivos_Pivot (01_Hub y AdR.xlsx y 00_GOR_PoTi.xlsx)."""

    def load_hub_adr_lookup(self, hub_excel_path: Path) -> List[ArchivoPivotHubAdr]:
        ...

    def load_gor_poti_lookup(self, gor_excel_path: Path) -> List[ArchivoPivotGorPoti]:
        ...

    def load_nivel_equivalences(self, hub_excel_path: Path) -> List[Tuple[str, str]]:
        ...

    def load_reference_pd_wells(self, hub_excel_path: Path) -> List[Tuple[str, str]]:
        ...


class PuertoCargaAgrupaPozosCurvas(Protocol):
    """Puerto para consolidar curvas de Pozos Tipo desde 02-Agrupa Pozos."""

    def load_type_well_curves(self, folder_path: Path) -> List[AgrupaPozosCurvaTipo]:
        ...


class PuertoCargaAgrupaPozosTecnicos(Protocol):
    """Puerto para consolidar Volúmenes Técnicos desde 02-Agrupa Pozos/{SEC,PRMS}."""

    def load_technical_volumes(self, folder_path: Path, marco: str) -> List[AgrupaPozosVolumenTecnico]:
        ...


class PuertoCargaResRec(Protocol):
    """Puerto para consolidar balances volumétricos desde 03-RES-REC/{SEC,PRMS}."""

    def load_resrec_balances(self, folder_path: Path, marco: str) -> List[ResRecBalance]:
        ...


class PuertoCargaPoligonosKmz(Protocol):
    """Puerto para extraer y reproyectar polígonos/líneas desde 04-Poligonos KMZ."""

    def load_kmz_geometries(
        self, kmz_path: Path, target_epsg: str = "EPSG:22182", max_points: int = 1000
    ) -> List[PoligonoKmz]:
        ...


class PuertoCargaPa(Protocol):
    """Puerto para cargar el Plan Anual desde 05-PA/DATOS PA.xlsx (hoja PA)."""

    def load_annual_plan(self, pa_excel_path: Path) -> List[PaPozoPlanAnual]:
        ...


# Alias de compatibilidad hacia atrás
IInventoryWorkbookLoaderPort = PuertoCargaInventarios
IPivotLookupLoaderPort = PuertoCargaArchivosPivot
ITypeWellLoaderPort = PuertoCargaAgrupaPozosCurvas
ITechnicalVolumeLoaderPort = PuertoCargaAgrupaPozosTecnicos
IResRecLoaderPort = PuertoCargaResRec
IKmzGeometryLoaderPort = PuertoCargaPoligonosKmz
IAnnualPlanLoaderPort = PuertoCargaPa
