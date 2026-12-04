"""Composition Root único del Backend (`MastersDependencyContainer`).

Inicializado explícitamente en FastAPI `lifespan` (`app.state.container`) en lugar
de ejecutarse en import-time, evitando efectos secundarios al importar routers o tests.
"""
from __future__ import annotations

from pathlib import Path
import re
import threading
from typing import Any, Dict, List, Optional, Tuple

from cachetools import TTLCache
from fastapi import FastAPI, Request

from src.config.app_config import App_config
from src.config.settings import settings
from src.domain.entities.masters import InventarioPozo
from src.domain.ports.master_loaders import (
    PuertoCargaAgrupaPozosCurvas,
    PuertoCargaAgrupaPozosTecnicos,
    PuertoCargaArchivosPivot,
    PuertoCargaInventarios,
    PuertoCargaPa,
    PuertoCargaPoligonosKmz,
    PuertoCargaResRec,
)
from src.domain.services.join_engines import (
    AnnualPlanMatchingDomainService,
    InventoryKpiDomainService,
    PivotEnrichmentService,
    SpatialKmzDomainService,
)
from src.domain.services.calculation_engines import (
    ActivityByYearDomainService,
    ClassificationSummaryDomainService,
    GunBarrelDomainService,
    LegendAndCategoryBalanceDomainService,
    QaqcAuditDomainService,
    SpatialGroupCentroidsDomainService,
    VolumetricAggregationDomainService,
    WellEurAndGorAnalyticsDomainService,
)
from src.domain.services.tecnicos_domain_service import TecnicosDomainService
from src.infrastructure.loaders.masters_filesystem_adapters import (
    ExcelAgrupaPozosLoaderAdapter,
    ExcelAnnualPlanLoaderAdapter,
    ExcelInventoryLoaderAdapter,
    ExcelPivotLoaderAdapter,
    ExcelResRecLoaderAdapter,
    FileSignatureCacheDecorator,
    KmzPolygonLoaderAdapter,
)
from src.infrastructure.loaders.polars_excel_adapters import (
    PolarsParquetCacheDecorator,
    PolarsXlsxWriterStreamingExporter,
)
from src.infrastructure.cache.cached_release_repository import CachedMasterReleaseRepository
from src.infrastructure.cache.inventory_enrichment_cache import InventoryEnrichmentCache
from src.infrastructure.persistence.container import get_repositories


class DataFoldersConfig:
    """Resuelve las rutas de las 6 carpetas locales."""

    def __init__(self, base_dir: Optional[Path] = None) -> None:
        candidates = [
            base_dir,
            Path("C:/proyectos/App_Mapeo_Inventario_Reservas"),
            Path(__file__).resolve().parents[4] / "App_Mapeo_Inventario_Reservas",
            Path.cwd(),
        ]
        self.root: Path = next(
            (p for p in candidates if p is not None and (p / "01-Inventarios").exists()),
            Path("C:/proyectos/App_Mapeo_Inventario_Reservas"),
        )

    @property
    def pivot_dir(self) -> Path:
        return self.root / "00-Archivos_Pivot"

    @property
    def inventarios_dir(self) -> Path:
        return self.root / "01-Inventarios"

    @property
    def agrupa_dir(self) -> Path:
        return self.root / "02-Agrupa Pozos"

    @property
    def resrec_dir(self) -> Path:
        return self.root / "03-RES-REC"

    @property
    def kmz_dir(self) -> Path:
        return self.root / "04-Poligonos KMZ"

    @property
    def pa_dir(self) -> Path:
        return self.root / "05-PA"

    @staticmethod
    def _natural_version_key(value: str) -> Tuple[Any, ...]:
        parts = re.split(r"(\d+)", str(value or "").strip().upper())
        return tuple(int(p) if p.isdigit() else p for p in parts)

    @classmethod
    def _has_valid_excels(cls, folder: Path) -> bool:
        if not folder.exists() or not folder.is_dir():
            return False
        valid_exts = {".xlsx", ".xlsm", ".xlsb", ".xls"}
        return any(
            item.is_file() and item.suffix.lower() in valid_exts and not item.name.startswith("~$")
            for item in folder.rglob("*")
        )

    @classmethod
    def list_history_tree(cls, base_folder: Path) -> Dict[str, List[str]]:
        hist_root = base_folder / "HISTORICO"
        if not hist_root.exists() or not hist_root.is_dir():
            return {}
        tree: Dict[str, List[str]] = {}
        years = sorted(
            [d.name for d in hist_root.iterdir() if d.is_dir()],
            key=cls._natural_version_key,
            reverse=True,
        )
        for yr in years:
            yr_dir = hist_root / yr
            versions = sorted(
                [v.name for v in yr_dir.iterdir() if v.is_dir() and cls._has_valid_excels(v)],
                key=cls._natural_version_key,
                reverse=True,
            )
            if versions:
                tree[yr] = versions
        return tree

    @classmethod
    def resolve_source_folder(
        cls,
        base_folder: Path,
        mode: str = "ACTUAL",
        year: Optional[str] = None,
        version: Optional[str] = None,
    ) -> Tuple[Path, Dict[str, Any]]:
        if (mode or "ACTUAL").strip().upper() == "HISTORICO" and year and version:
            candidate = base_folder / "HISTORICO" / str(year).strip() / str(version).strip()
            if candidate.exists() and cls._has_valid_excels(candidate):
                return candidate, {
                    "mode": "HISTORICO",
                    "year": str(year).strip(),
                    "version": str(version).strip(),
                    "path": str(candidate),
                }
        return base_folder, {
            "mode": "ACTUAL",
            "year": None,
            "version": "ACTUAL",
            "path": str(base_folder),
        }


class MastersDependencyContainer:
    """Contenedor singleton que inyecta Repositorios DER_v1 (MariaDB o SQL Server según .env) + Adaptadores Filesystem."""

    def __init__(self, dbms: Optional[str] = None) -> None:
        self.folders = DataFoldersConfig()
        self.cache = FileSignatureCacheDecorator()
        self.polars_cache = PolarsParquetCacheDecorator()
        self.inventory_loader: PuertoCargaInventarios = ExcelInventoryLoaderAdapter(self.cache)
        self.pivot_loader: PuertoCargaArchivosPivot = ExcelPivotLoaderAdapter(self.cache)
        agrupa_adapter = ExcelAgrupaPozosLoaderAdapter(self.cache)
        self.type_well_loader: PuertoCargaAgrupaPozosCurvas = agrupa_adapter
        self.tecnicos_loader: PuertoCargaAgrupaPozosTecnicos = agrupa_adapter
        self.resrec_loader: PuertoCargaResRec = ExcelResRecLoaderAdapter(self.cache)
        self.kmz_loader: PuertoCargaPoligonosKmz = KmzPolygonLoaderAdapter(self.cache)
        self.pa_loader: PuertoCargaPa = ExcelAnnualPlanLoaderAdapter(self.cache)
        # Repositorios DER_v1 resueltos dinámicamente por DBMS (MariaDB / SQL Server)
        repos = get_repositories(dbms=dbms)
        self.release_repo = CachedMasterReleaseRepository(repos["release"])
        self.pivot_repo = repos["pivot"]
        self.inventory_repo = repos["inventory"]
        self.type_well_repo = repos["type_well"]
        self.tecnicos_repo = repos["technical_volume"]
        self.resrec_repo = repos["resrec"]
        self.pa_repo = repos["pa"]
        self.kmz_repo = repos["kmz"]
        self.config_repo = repos["config"]
        self.enrichment_cache = InventoryEnrichmentCache()
        self._db_mem_cache: TTLCache = TTLCache(maxsize=128, ttl=300)
        self._db_cache_lock = threading.RLock()

    def _get_cached_db(self, key: Tuple[Any, ...], loader_fn):
        with self._db_cache_lock:
            if key in self._db_mem_cache:
                return self._db_mem_cache[key]
        val = loader_fn()
        if val:
            with self._db_cache_lock:
                self._db_mem_cache[key] = val
        return val

    def invalidate_db_cache(self) -> None:
        with self._db_cache_lock:
            self._db_mem_cache.clear()
        if hasattr(self.release_repo, "invalidate"):
            self.release_repo.invalidate()
        self.enrichment_cache.invalidate()

    def load_enriched_inventory(
        self,
        release_id: Optional[int] = None,
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ) -> List[InventarioPozo]:
        rels = (
            [r for r in [self.release_repo.get_release(release_id)] if r is not None]
            if release_id is not None
            else self.release_repo.resolve_effective_releases(
                "INVENTARIO",
                "AMBOS",
                mode=mode,
                ejercicio_anio=ejercicio_anio,
                quarter_code=quarter_code,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
            )
        )
        rids = tuple(r.release_id for r in rels if r.release_id is not None)
        if not rids:
            return []
        shas = tuple(r.sha256_manifest for r in rels)
        cache_key = ("INVENTARIO", mode, ejercicio_anio, quarter_code, rids, shas)

        def _build_from_db():
            wells_db = self.inventory_repo.load_wells_for_releases(list(rids))
            if not wells_db:
                return []
            hub_db = self.pivot_repo.load_hub_adr_rules()
            gor_db = self.pivot_repo.load_gor_poti()
            enriched_db, _ = PivotEnrichmentService.enrich_wells(wells_db, hub_db, gor_db)
            return enriched_db

        return self._get_cached_db(cache_key, _build_from_db)

    def load_type_wells(
        self,
        release_id: Optional[int] = None,
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ):
        rels = (
            [r for r in [self.release_repo.get_release(release_id)] if r is not None]
            if release_id is not None
            else self.release_repo.resolve_effective_releases(
                "POZOS_TIPO",
                "AMBOS",
                mode=mode,
                ejercicio_anio=ejercicio_anio,
                quarter_code=quarter_code,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
            )
        )
        rids = tuple(r.release_id for r in rels if r.release_id is not None)
        if not rids:
            return []
        shas = tuple(r.sha256_manifest for r in rels)
        return self._get_cached_db(
            ("POZOS_TIPO", mode, ejercicio_anio, quarter_code, rids, shas),
            lambda: self.type_well_repo.load_type_well_curves_for_releases(list(rids)),
        )

    def resolve_tecnicos_release_ids(
        self,
        marco: str,
        release_id: Optional[int] = None,
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ) -> Tuple[str, Tuple[int, ...], Tuple[str, ...]]:
        marco_norm = (marco or "SEC").strip().upper()
        rels = (
            [r for r in [self.release_repo.get_release(release_id)] if r is not None]
            if release_id is not None
            else self.release_repo.resolve_effective_releases(
                "TECNICOS",
                marco_norm,
                mode=mode,
                ejercicio_anio=ejercicio_anio,
                quarter_code=quarter_code,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
            )
        )
        rids = tuple(r.release_id for r in rels if r.release_id is not None)
        shas = tuple(r.sha256_manifest for r in rels)
        return marco_norm, rids, shas

    def load_tecnicos(
        self,
        marco: str,
        release_id: Optional[int] = None,
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
        include_raw_detail: bool = False,
        source_filenames: Optional[List[str]] = None,
        umr_ids: Optional[List[str]] = None,
        documentos: Optional[List[str]] = None,
    ):
        marco_norm, rids, shas = self.resolve_tecnicos_release_ids(
            marco, release_id=release_id, mode=mode, ejercicio_anio=ejercicio_anio, quarter_code=quarter_code
        )
        if not rids:
            return []
        use_summary = (not include_raw_detail) and (not documentos)
        src_key = tuple(sorted(source_filenames)) if source_filenames else ()
        umr_key = tuple(sorted(umr_ids)) if umr_ids else ()
        doc_key = tuple(sorted(documentos)) if documentos else ()
        cache_key = ("TECNICOS", "SUM" if use_summary else "RAW", marco_norm, mode, ejercicio_anio, quarter_code, rids, shas, src_key, umr_key, doc_key)

        def _fetch():
            if use_summary and hasattr(self.tecnicos_repo, "load_technical_summary_for_releases"):
                summary_rows = self.tecnicos_repo.load_technical_summary_for_releases(
                    marco_norm,
                    list(rids),
                    source_filenames=source_filenames or None,
                    umr_ids=umr_ids or None,
                )
                if summary_rows:
                    return summary_rows
            return self.tecnicos_repo.load_technical_volumes_for_releases(
                marco_norm,
                list(rids),
                source_filenames=source_filenames or None,
                umr_ids=umr_ids or None,
                documentos=documentos or None,
            )

        return self._get_cached_db(cache_key, _fetch)

    def load_resrec(
        self,
        marco: str,
        release_id: Optional[int] = None,
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ):
        marco_norm = (marco or "SEC").strip().upper()
        rels = (
            [r for r in [self.release_repo.get_release(release_id)] if r is not None]
            if release_id is not None
            else self.release_repo.resolve_effective_releases(
                "RESREC",
                marco_norm,
                mode=mode,
                ejercicio_anio=ejercicio_anio,
                quarter_code=quarter_code,
                reference_year=App_config.anio_actual,
                reference_quarter=App_config.q_actual,
            )
        )
        rids = tuple(r.release_id for r in rels if r.release_id is not None)
        if not rids:
            return []
        shas = tuple(r.sha256_manifest for r in rels)
        return self._get_cached_db(
            ("RESREC", marco_norm, mode, ejercicio_anio, quarter_code, rids, shas),
            lambda: self.resrec_repo.load_resrec_balances_for_releases(marco_norm, list(rids)),
        )

    def load_pa(self):
        return self._get_cached_db(
            ("PA", "GLOBAL"),
            lambda: self.pa_repo.load_annual_plan(),
        )

    def load_kmz(
        self,
        kmz_file: str,
        simplify: bool = True,
        max_points: int = 1000,
        target_epsg: str = "EPSG:22182",
    ):
        from src.domain.services.kmz_geometry_service import (
            normalize_epsg,
            transform_kmz_placemarks,
        )

        epsg_norm = normalize_epsg(target_epsg)
        eff_max_points = max(100, min(20000, int(max_points))) if simplify else 0
        raw_placemarks = self._get_cached_db(
            ("KMZ", "GLOBAL", "RAW", kmz_file),
            lambda: self.kmz_repo.load_kmz_layers(kmz_file=kmz_file),
        )
        return self._get_cached_db(
            ("KMZ", "GLOBAL", "VIEW", kmz_file, bool(simplify), eff_max_points, epsg_norm),
            lambda: transform_kmz_placemarks(
                raw_placemarks,
                simplify=bool(simplify),
                max_points=eff_max_points or 1000,
                target_epsg=epsg_norm,
            ),
        )


_FALLBACK_LOCK = threading.RLock()
_FALLBACK_CONTAINER: Optional[MastersDependencyContainer] = None


def init_app_container(app: FastAPI, dbms: Optional[str] = None) -> MastersDependencyContainer:
    """Inicializa el Composition Root en `app.state.container` durante `lifespan`."""
    global _FALLBACK_CONTAINER
    container = MastersDependencyContainer(dbms=dbms)
    app.state.container = container
    with _FALLBACK_LOCK:
        _FALLBACK_CONTAINER = container
    return container


def get_container() -> MastersDependencyContainer:
    """Dependencia FastAPI / resolver lazy del Composition Root."""
    global _FALLBACK_CONTAINER
    if _FALLBACK_CONTAINER is None:
        with _FALLBACK_LOCK:
            if _FALLBACK_CONTAINER is None:
                _FALLBACK_CONTAINER = MastersDependencyContainer()
    return _FALLBACK_CONTAINER
