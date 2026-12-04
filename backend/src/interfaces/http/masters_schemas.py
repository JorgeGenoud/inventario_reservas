"""DTOs Pydantic y helpers de versionado/filtrado para endpoints de maestros."""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from src.domain.entities.masters import InventarioPozo
from src.domain.services.tecnicos_domain_service import TecnicosQueryCriteria
from src.domain.specifications.inventory_filter_spec import (
    InventoryFilterCriteria,
    InventoryFilterEngine,
)


class DomainVersionSelectionDto(BaseModel):
    mode: str = Field(default="ACTUAL", description="ACTUAL o HISTORICO")
    year: Optional[str] = None
    version: Optional[str] = None


class SourceVersionsContextDto(BaseModel):
    inventario: Optional[DomainVersionSelectionDto] = None
    agrupa_pozos: Optional[DomainVersionSelectionDto] = None
    res_rec: Optional[DomainVersionSelectionDto] = None


def _parse_version_tuple(
    sel: Optional[DomainVersionSelectionDto],
) -> Tuple[str, Optional[int], Optional[str]]:
    if sel is None:
        return "ACTUAL", None, None
    mode_norm = (sel.mode or "ACTUAL").strip().upper()
    if mode_norm == "DRAFT":
        return "DRAFT", None, None
    if mode_norm != "HISTORICO":
        return "ACTUAL", None, None
    yr_val: Optional[int] = None
    if sel.year:
        try:
            yr_val = int(str(sel.year).strip())
        except ValueError:
            yr_val = None
    q_val = str(sel.version).strip().upper() if sel.version else None
    return "HISTORICO", yr_val, q_val


class MultiFilterInventoryRequest(BaseModel):
    release_id: Optional[int] = Field(default=None, description="ID de lote específico; None = según selector ACTUAL/HISTORICO")
    versions: Optional[SourceVersionsContextDto] = Field(default=None, description="Contexto ACTUAL vs HISTORICO por dominio")
    marco: str = Field(default="SEC", description="Marco regulatorio: SEC o PRMS")
    category_mode: str = Field(default="NUEVA", description="NUEVA o PREVIA")
    escenario_pt: str = Field(default="P50", description="P50 o P90")
    hubs: List[str] = Field(default_factory=list)
    tipos_area: List[str] = Field(default_factory=list)
    adrs: List[str] = Field(default_factory=list)
    areas: List[str] = Field(default_factory=list)
    fluidos: List[str] = Field(default_factory=list)
    archivos_fuente: List[str] = Field(default_factory=list)
    tipos_inventario: List[str] = Field(default_factory=list)
    umr_ids: List[str] = Field(default_factory=list)
    trimestres: List[str] = Field(default_factory=list)
    niveles: List[str] = Field(default_factory=list)
    potis: List[str] = Field(default_factory=list)
    categorias: List[str] = Field(default_factory=list)
    pads: List[str] = Field(default_factory=list)
    pozos: List[str] = Field(default_factory=list)
    anios: List[int] = Field(default_factory=list)
    zonas: List[str] = Field(default_factory=list)
    cambios: List[str] = Field(default_factory=list)
    solo_con_cambio: bool = False
    limit: Optional[int] = Field(default=None, ge=1, le=200000)

    def to_criteria(self) -> InventoryFilterCriteria:
        return InventoryFilterCriteria(
            marco=self.marco,
            category_mode=self.category_mode,
            hubs=tuple(self.hubs),
            tipos_area=tuple(self.tipos_area),
            adrs=tuple(self.adrs),
            areas=tuple(self.areas),
            fluidos=tuple(self.fluidos),
            archivos_fuente=tuple(self.archivos_fuente),
            tipos_inventario=tuple(self.tipos_inventario),
            umr_ids=tuple(self.umr_ids),
            trimestres=tuple(self.trimestres),
            niveles=tuple(self.niveles),
            potis=tuple(self.potis),
            categorias=tuple(self.categorias),
            pads=tuple(self.pads),
            pozos=tuple(self.pozos),
            anios=tuple(self.anios),
            zonas=tuple(self.zonas),
            cambios=tuple(self.cambios),
            solo_con_cambio=self.solo_con_cambio,
        )


def _apply_multi_filters(
    wells: List[InventarioPozo], req: MultiFilterInventoryRequest
) -> List[InventarioPozo]:
    return InventoryFilterEngine.filter_wells(wells, req.to_criteria())


class TecnicosQueryRequest(MultiFilterInventoryRequest):
    tecnicos_archivos: List[str] = Field(default_factory=list)
    sistema_unidades: str = Field(default="Volumen Métrico")
    horizonte_tecnico: str = Field(default="FIN DE VIDA UTIL")
    tecnicos_documentos: List[str] = Field(default_factory=list)
    tecnicos_categorias: List[str] = Field(default_factory=list)
    inicio_mes: Optional[str] = None
    fin_mes: Optional[str] = None
    profile_rate_mode: str = Field(default="Volumen mensual")
    include_post_fc_profiles: bool = False
    include_full_data: bool = False

    def to_tecnicos_criteria(self) -> TecnicosQueryCriteria:
        return TecnicosQueryCriteria(
            marco=self.marco,
            archivos=tuple(self.tecnicos_archivos),
            sistema_unidades=self.sistema_unidades,
            horizonte_tecnico=self.horizonte_tecnico,
            documentos=tuple(self.tecnicos_documentos),
            categorias=tuple(self.tecnicos_categorias),
            inicio_mes=self.inicio_mes,
            fin_mes=self.fin_mes,
            profile_rate_mode=self.profile_rate_mode,
            include_post_fc_profiles=self.include_post_fc_profiles,
            include_full_data=self.include_full_data,
        )

