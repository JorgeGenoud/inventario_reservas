"""Domain Repository Ports (Interfaces) for DER_v1 Relational Persistence.

Applies Interface Segregation Principle (ISP) and Dependency Inversion Principle (DIP)
for ABM (Alta/Baja/Modificación), Release Lifecycle (DRAFT -> ACTUAL -> HISTORICO),
and Multi-Master Queries.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol

from src.domain.entities.masters import (
    AnnualPlanWellEntity,
    DatasetPromotionAuditEntity,
    DatasetReleaseEntity,
    GorPotiLookupRecord,
    HubAdrLookupRecord,
    InventoryWellEntity,
    KmzPlacemarkEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
    WorkbookInicioMetadata,
)


class IReleaseQueryPort(Protocol):
    """Puerto segregado (ISP) de solo lectura sobre lotes de carga periódicos."""

    def get_release(self, release_id: int) -> Optional[DatasetReleaseEntity]:
        ...

    def get_active_actual(self, domain_code: str, marco_code: str = "AMBOS") -> Optional[DatasetReleaseEntity]:
        ...

    def resolve_effective_releases(
        self,
        domain_code: str,
        marco_code: str = "AMBOS",
        mode: str = "ACTUAL",
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
    ) -> List[DatasetReleaseEntity]:
        ...

    def list_historical_tree(
        self,
        domain_codes: tuple[str, ...],
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
    ) -> Dict[str, List[str]]:
        ...

    def list_releases(
        self,
        domain_code: Optional[str] = None,
        status_code: Optional[str] = None,
        ejercicio_anio: Optional[int] = None,
        quarter_code: Optional[str] = None,
    ) -> List[DatasetReleaseEntity]:
        ...


class IReleaseLifecyclePort(Protocol):
    """Puerto segregado (ISP) de mutaciones del ciclo de vida DRAFT -> ACTUAL -> HISTORICO."""

    def create_draft_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
        revision_label: str,
        sha256_manifest: str,
        created_by: str = "system",
        nombre_archivo: Optional[str] = None,
    ) -> DatasetReleaseEntity:
        ...

    def upsert_period_release(
        self,
        domain_code: str,
        marco_code: str,
        ejercicio_anio: int,
        quarter_code: str,
        revision_label: str,
        sha256_manifest: str,
        created_by: str = "system",
        nombre_archivo: Optional[str] = None,
        reference_year: Optional[int] = None,
        reference_quarter: Optional[str] = None,
        as_draft: bool = False,
    ) -> DatasetReleaseEntity:
        ...

    def promote_draft_to_actual(
        self,
        release_id: int,
        actor_user: str,
        qaqc_passed: bool = True,
        comments: Optional[str] = None,
    ) -> DatasetPromotionAuditEntity:
        ...

    def reject_draft(self, release_id: int, actor_user: str, comments: Optional[str] = None) -> DatasetReleaseEntity:
        ...

    def rollover_drafts_to_actual(
        self,
        periodic_domains: tuple[str, ...],
        actor_user: str = "system",
    ) -> Dict[str, Any]:
        ...


class IPromotionAuditPort(Protocol):
    """Puerto segregado (ISP) de consulta de auditoría de promociones."""

    def list_promotion_audit(self, release_id: Optional[int] = None) -> List[DatasetPromotionAuditEntity]:
        ...


class IReleaseRepositoryPort(IReleaseQueryPort, IReleaseLifecyclePort, IPromotionAuditPort, Protocol):
    """Puerto compuesto para compatibilidad hacia atrás con clientes existentes."""
    ...


class IPivotMasterRepositoryPort(Protocol):
    """Puerto ABM y lectura para catálogos 00-Archivos_Pivot en MariaDB."""

    def upsert_hub_adr_rules(self, records: List[HubAdrLookupRecord]) -> int:
        ...

    def load_hub_adr_rules(self) -> List[HubAdrLookupRecord]:
        ...

    def upsert_nivel_equivalences(self, rows: List[Dict[str, Any]]) -> int:
        ...

    def upsert_gor_poti(self, records: List[GorPotiLookupRecord]) -> int:
        ...

    def load_gor_poti(self) -> List[GorPotiLookupRecord]:
        ...


class IInventoryRepositoryPort(Protocol):
    """Puerto ABM y consulta para 01-Inventarios (workbooks + wells) en DER_v1."""

    def save_workbook_and_wells(
        self,
        release_id: int,
        source_filename: str,
        file_sha256: str,
        inicio_meta: WorkbookInicioMetadata,
        wells: List[InventoryWellEntity],
    ) -> int:
        ...

    def load_wells(
        self,
        release_id: Optional[int] = None,
        marco_code: str = "AMBOS",
    ) -> List[InventoryWellEntity]:
        ...

    def load_wells_for_releases(self, release_ids: List[int]) -> List[InventoryWellEntity]:
        ...


class ITypeWellRepositoryPort(Protocol):
    """Puerto ABM y consulta para curvas de Pozos Tipo (02-Agrupa Pozos)."""

    def save_type_well_curves(
        self,
        release_id: int,
        curves: List[TypeWellCurveEntity],
        nombre_archivo: Optional[str] = None,
    ) -> int:
        ...

    def load_type_well_curves(self, release_id: Optional[int] = None) -> List[TypeWellCurveEntity]:
        ...

    def load_type_well_curves_for_releases(self, release_ids: List[int]) -> List[TypeWellCurveEntity]:
        ...


class ITechnicalVolumeRepositoryPort(Protocol):
    """Puerto ABM y consulta para Salida_Inventario (02-Agrupa Pozos)."""

    def save_technical_volumes(
        self,
        release_id: int,
        records: List[TechnicalVolumeRecord],
        nombre_archivo: Optional[str] = None,
    ) -> int:
        ...

    def load_technical_volumes(self, marco: str, release_id: Optional[int] = None) -> List[TechnicalVolumeRecord]:
        ...

    def load_technical_volumes_for_releases(
        self, marco: str, release_ids: List[int]
    ) -> List[TechnicalVolumeRecord]:
        ...


class IResRecRepositoryPort(Protocol):
    """Puerto ABM y consulta para balances 03-RES-REC."""

    def save_resrec_balances(self, release_id: int, records: List[ResRecVolumeRecord]) -> int:
        ...

    def load_resrec_balances(self, marco: str, release_id: Optional[int] = None) -> List[ResRecVolumeRecord]:
        ...

    def load_resrec_balances_for_releases(self, marco: str, release_ids: List[int]) -> List[ResRecVolumeRecord]:
        ...


class IAnnualPlanRepositoryPort(Protocol):
    """Puerto ABM y consulta directa para 05-PA (sin Año ni Q, siempre vigente)."""

    def save_annual_plan(
        self, wells: List[AnnualPlanWellEntity], nombre_archivo: Optional[str] = None
    ) -> int:
        ...

    def load_annual_plan(self) -> List[AnnualPlanWellEntity]:
        ...


class IKmzLayerRepositoryPort(Protocol):
    """Puerto ABM y consulta directa para 04-Poligonos KMZ (sin Año ni Q, siempre vigente)."""

    def save_kmz_layers(
        self, placemarks: List[KmzPlacemarkEntity], nombre_archivo: Optional[str] = None
    ) -> int:
        ...

    def load_kmz_layers(self, kmz_file: Optional[str] = None) -> List[KmzPlacemarkEntity]:
        ...

    def list_kmz_layer_names(self) -> List[str]:
        ...
