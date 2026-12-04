"""Domain Specifications for Inventory Filtering & Dynamic Filter Options.

Implements the Specification + Composite patterns for the 17 sidebar filter
dimensions, ensuring pure domain logic free of HTTP/FastAPI dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

from src.domain.entities.masters import InventoryWellEntity
from src.domain.services.join_engines import normalize_key


class WellSpecification(Protocol):
    """Contract for composable inventory well filter predicates."""

    def is_satisfied_by(self, well: InventoryWellEntity) -> bool:
        ...


class NormalizedSetSpecification:
    """Matches a well attribute against a pre-normalized set of allowed strings."""

    def __init__(
        self,
        selected: Sequence[str],
        extractor: Callable[[InventoryWellEntity], Optional[str]],
    ) -> None:
        self._normalized_values = {normalize_key(item) for item in selected}
        self._extractor = extractor

    def is_satisfied_by(self, well: InventoryWellEntity) -> bool:
        if not self._normalized_values:
            return True
        return normalize_key(self._extractor(well)) in self._normalized_values


class YearSetSpecification:
    """Matches well.anio against a precomputed set of selected integer years."""

    def __init__(self, years: Sequence[int]) -> None:
        self._years = set(years)

    def is_satisfied_by(self, well: InventoryWellEntity) -> bool:
        if not self._years:
            return True
        return well.anio is not None and well.anio in self._years


class ChangeFlagSpecification:
    """Requires a category change under the active regulatory framework."""

    def __init__(self, marco: str) -> None:
        self._marco = marco

    def is_satisfied_by(self, well: InventoryWellEntity) -> bool:
        return well.cambio_flag_for(self._marco)


class CompositeAndSpecification:
    """Evaluates a sequence of specifications with short-circuit logical AND."""

    def __init__(self, specs: Sequence[WellSpecification]) -> None:
        self._specs = list(specs)

    def is_satisfied_by(self, well: InventoryWellEntity) -> bool:
        return all(spec.is_satisfied_by(well) for spec in self._specs)


@dataclass(frozen=True)
class InventoryFilterCriteria:
    """Immutable Value Object encapsulating Selector + Sidebar filter criteria."""

    marco: str = "SEC"
    category_mode: str = "NUEVA"
    hubs: Tuple[str, ...] = field(default_factory=tuple)
    tipos_area: Tuple[str, ...] = field(default_factory=tuple)
    adrs: Tuple[str, ...] = field(default_factory=tuple)
    areas: Tuple[str, ...] = field(default_factory=tuple)
    fluidos: Tuple[str, ...] = field(default_factory=tuple)
    archivos_fuente: Tuple[str, ...] = field(default_factory=tuple)
    tipos_inventario: Tuple[str, ...] = field(default_factory=tuple)
    umr_ids: Tuple[str, ...] = field(default_factory=tuple)
    trimestres: Tuple[str, ...] = field(default_factory=tuple)
    niveles: Tuple[str, ...] = field(default_factory=tuple)
    potis: Tuple[str, ...] = field(default_factory=tuple)
    categorias: Tuple[str, ...] = field(default_factory=tuple)
    pads: Tuple[str, ...] = field(default_factory=tuple)
    pozos: Tuple[str, ...] = field(default_factory=tuple)
    anios: Tuple[int, ...] = field(default_factory=tuple)
    zonas: Tuple[str, ...] = field(default_factory=tuple)
    cambios: Tuple[str, ...] = field(default_factory=tuple)
    solo_con_cambio: bool = False


CAT_RES_ORDER = [
    "PD", "CDEP", "PDNP", "CDNP", "PND", "CND", "PRO", "POS",
    "PND_J", "PRO_J", "POS_J", "C1", "C2", "C3", "C1_P", "C1-P",
    "C2_P", "C2-P", "C3_P", "C3-P", "C1_E", "C2_E", "C3_E",
    "C1_NV", "U1", "C2_NV", "U2", "C3_NV", "U3", "C1_SD", "C1-SD",
    "C2_SD", "C2-SD", "C3_SD", "C3-SD", "UPS", "RecProsp",
]

NIVEL_ORDER_MAP = {
    "2DACOCINA": 1, "SEGUNDACOCINA": 1,
    "BERRSUP": 2, "BERRIASSUP": 2, "BERRIASIANOSUPERIOR": 2,
    "BERRINF": 3, "BERRIASINF": 3, "BERRIASIANOINFERIOR": 3,
    "BERRIAS": 4, "BERRIASIANO": 4,
    "OSUP3": 5, "OSUP2": 6, "OSUP1": 7,
    "OSUP": 8, "ORGANICOSUPERIOR": 8,
    "OMED1": 9, "OMED": 10, "ORGANICOMEDIO": 10,
    "OINF": 11, "ORGANICOINFERIOR": 11,
    "OINFB": 12, "OIB": 12,
    "OSUPA": 13, "OSA": 13,
    "OMEDA": 14, "OMA": 14,
    "OINFA": 15, "OIA": 15,
    "COCINA4": 16, "COCINA3": 17, "COCINA2": 18, "COCINA1": 19,
    "COCINA": 20, "CO": 20,
}


class InventoryFilterEngine:
    """Domain service that builds specifications and extracts sidebar options."""

    @staticmethod
    def build_specification(criteria: InventoryFilterCriteria) -> WellSpecification:
        specs: List[WellSpecification] = []

        if criteria.solo_con_cambio:
            specs.append(ChangeFlagSpecification(criteria.marco))

        if criteria.anios:
            specs.append(YearSetSpecification(criteria.anios))

        string_dimensions: List[
            Tuple[Tuple[str, ...], Callable[[InventoryWellEntity], Optional[str]]]
        ] = [
            (criteria.hubs, lambda w: w.hub),
            (criteria.tipos_area, lambda w: w.tipo_area),
            (criteria.adrs, lambda w: w.adr),
            (criteria.areas, lambda w: w.area),
            (criteria.fluidos, lambda w: w.fluido_principal),
            (criteria.archivos_fuente, lambda w: w.archivo_origen),
            (criteria.tipos_inventario, lambda w: w.tipo_inventario),
            (criteria.umr_ids, lambda w: w.umr_id),
            (criteria.trimestres, lambda w: w.trimestre),
            (criteria.niveles, lambda w: w.nivel),
            (criteria.potis, lambda w: w.p_tipo),
            (criteria.categorias, lambda w: w.active_category(criteria.marco, criteria.category_mode)),
            (criteria.pads, lambda w: w.pad),
            (criteria.pozos, lambda w: w.pozo_dbu),
            (criteria.zonas, lambda w: w.zona),
            (criteria.cambios, lambda w: w.cambio_detalle_for(criteria.marco)),
        ]

        for selected, extractor in string_dimensions:
            if selected:
                specs.append(NormalizedSetSpecification(selected, extractor))

        return CompositeAndSpecification(specs)

    @classmethod
    def filter_wells(
        cls,
        wells: Sequence[InventoryWellEntity],
        criteria: InventoryFilterCriteria,
    ) -> List[InventoryWellEntity]:
        spec = cls.build_specification(criteria)
        return [well for well in wells if spec.is_satisfied_by(well)]

    @staticmethod
    def extract_filter_options(
        wells: Sequence[InventoryWellEntity],
        marco: str = "SEC",
        category_mode: str = "NUEVA",
    ) -> Dict[str, List[str]]:
        def uniq_str(values: Iterable[Optional[object]]) -> List[str]:
            return sorted(
                {str(v).strip() for v in values if v is not None and str(v).strip() != ""}
            )

        def sort_cat_res(values: Iterable[Optional[object]]) -> List[str]:
            cats = {str(v).strip() for v in values if v is not None and str(v).strip() != ""}
            order_map = {c: i for i, c in enumerate(CAT_RES_ORDER)}
            return sorted(cats, key=lambda c: (order_map.get(c, 99999), c))

        def norm_key(s: str) -> str:
            import unicodedata
            txt = "".join(c for c in unicodedata.normalize("NFKD", str(s).strip().upper()) if not unicodedata.combining(c))
            return txt.replace("_", "").replace("-", "").replace(" ", "").replace(".", "")

        def sort_niveles(values: Iterable[Optional[object]]) -> List[str]:
            nivs = {str(v).strip() for v in values if v is not None and str(v).strip() != ""}
            return sorted(nivs, key=lambda n: (NIVEL_ORDER_MAP.get(norm_key(n), 999), n))

        def sort_anios(values: Iterable[Optional[object]]) -> List[str]:
            valid = []
            for v in values:
                if v is not None and str(v).strip():
                    try:
                        valid.append(int(float(str(v).strip())))
                    except Exception:
                        pass
            return [str(a) for a in sorted(set(valid))]

        return {
            "hub": uniq_str(w.hub for w in wells),
            "tipo_area": uniq_str(w.tipo_area for w in wells),
            "adr": uniq_str(w.adr for w in wells),
            "area": uniq_str(w.area for w in wells),
            "fluido": uniq_str(w.fluido_principal for w in wells),
            "archivo_fuente": uniq_str(w.archivo_origen for w in wells),
            "tipo_inventario": uniq_str(w.tipo_inventario for w in wells),
            "umr_id": uniq_str(w.umr_id for w in wells),
            "trimestre": uniq_str(w.trimestre for w in wells),
            "nivel": sort_niveles(w.nivel for w in wells),
            "poti": uniq_str(w.p_tipo for w in wells),
            "categoria": sort_cat_res(w.active_category(marco, category_mode) for w in wells),
            "pad": uniq_str(w.pad for w in wells),
            "pozo": uniq_str(w.pozo_dbu for w in wells),
            "anio": sort_anios(w.anio for w in wells),
            "zona": uniq_str(w.zona for w in wells),
            "cambio": uniq_str(w.cambio_detalle_for(marco) for w in wells),
        }
