"""Domain Entities and Value Objects for the 6 Local Data Masters.

Applies Domain-Driven Design (DDD) and Single Responsibility Principle (SRP).
Zero dependencies on FastAPI, Streamlit, or database drivers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
import math
from typing import Dict, List, Optional, Tuple

DIAS_PROMEDIO_MES: float = 30.4167
FACTOR_M3_A_BBL: float = 6.28935


@dataclass(frozen=True)
class InventarioTrayectoriaPozo:
    """Value Object inmutable que garantiza las 6 coordenadas Gauss-Krüger completas."""
    boca_x: float
    boca_y: float
    lp_x: float
    lp_y: float
    ep_x: float
    ep_y: float

    def is_valid(self) -> bool:
        coords = (self.boca_x, self.boca_y, self.lp_x, self.lp_y, self.ep_x, self.ep_y)
        try:
            return all(c is not None and math.isfinite(float(c)) and float(c) != 0.0 for c in coords)
        except (TypeError, ValueError):
            return False

    @property
    def horizontal_branch_length_m(self) -> float:
        return round(math.hypot(self.ep_x - self.lp_x, self.ep_y - self.lp_y), 2)


@dataclass(frozen=True)
class InventarioCabeceraInicio:
    """Value Object con los metadatos extraídos de la hoja 'Inicio' (B1:D4 y cols V, X, Y)."""
    source_file: str
    area: Optional[str] = None
    fluido_principal: Optional[str] = None
    trimestre: Optional[str] = None
    umr_id: Optional[str] = None
    adr: Optional[str] = None
    fin_concesion: Optional[str] = None
    ejercicio: Optional[str] = None


@dataclass
class InventarioPozo:
    """Entidad rica del Maestro Inventarios (01-Inventarios) enriquecida."""
    pozo_dbu: str
    trajectory: InventarioTrayectoriaPozo
    pad: Optional[str] = None
    nivel_original: Optional[str] = None
    nivel: Optional[str] = None
    zona: Optional[str] = None
    cat_sec_previa: Optional[str] = None
    cat_sec_nueva: Optional[str] = None
    cat_prms_previa: Optional[str] = None
    cat_prms_nueva: Optional[str] = None
    anio: Optional[int] = None
    pem: Optional[str] = None
    long_m: Optional[float] = None
    p_tipo: Optional[str] = None
    grosor: float = 2.8
    area: Optional[str] = None
    umr_id: Optional[str] = None
    ejercicio: Optional[str] = None
    fluido_principal: Optional[str] = None
    trimestre: Optional[str] = None
    archivo_origen: Optional[str] = None
    adr: Optional[str] = None
    fin_concesion: Optional[str] = None
    # Atributos enriquecidos desde 00-Archivos_Pivot
    hub: Optional[str] = None
    tipo_area: Optional[str] = None
    tipo_inventario: Optional[str] = None
    gor: Optional[float] = None

    @property
    def cambio_flag_sec(self) -> bool:
        return (self.cat_sec_previa or "").strip() != (self.cat_sec_nueva or "").strip()

    @property
    def cambio_detalle_sec(self) -> str:
        prev = (self.cat_sec_previa or "").strip() or "(vacío)"
        new = (self.cat_sec_nueva or "").strip() or "(vacío)"
        return f"{prev} > {new}"

    def cambio_flag_for(self, marco: str = "SEC") -> bool:
        is_prms = (marco or "SEC").strip().upper() == "PRMS"
        if is_prms:
            return (self.cat_prms_previa or "").strip() != (self.cat_prms_nueva or "").strip()
        return self.cambio_flag_sec

    def cambio_detalle_for(self, marco: str = "SEC") -> str:
        is_prms = (marco or "SEC").strip().upper() == "PRMS"
        if is_prms:
            prev = (self.cat_prms_previa or "").strip() or "(vacío)"
            new = (self.cat_prms_nueva or "").strip() or "(vacío)"
            return f"{prev} > {new}"
        return self.cambio_detalle_sec

    def active_category(self, marco: str = "SEC", category_mode: str = "NUEVA") -> str:
        is_prms = (marco or "SEC").strip().upper() == "PRMS"
        is_nueva = (category_mode or "NUEVA").strip().upper() == "NUEVA"
        if is_prms:
            return (self.cat_prms_nueva if is_nueva else self.cat_prms_previa) or ""
        return (self.cat_sec_nueva if is_nueva else self.cat_sec_previa) or ""

    def is_ups_in_framework(self, marco: str = "SEC") -> bool:
        is_prms = (marco or "SEC").strip().upper() == "PRMS"
        raw_new = ((self.cat_prms_nueva if is_prms else self.cat_sec_nueva) or "").strip().upper()
        if raw_new == "UPS":
            return True
        normalized = raw_new.replace(" ", "")
        return normalized in ("OIL|UPS", "GAS|UPS")


@dataclass(frozen=True)
class ArchivoPivotHubAdr:
    """Registro normalizado del Maestro 00-Archivos_Pivot/01_Hub y AdR.xlsx."""
    archivo_key: str
    umr_key: str
    tipo_key: str
    adr: str
    area: str
    hub: Optional[str] = None
    tipo_area: Optional[str] = None
    tipo_inventario: Optional[str] = None


@dataclass(frozen=True)
class ArchivoPivotGorPoti:
    """Registro normalizado del Maestro 00-Archivos_Pivot/00_GOR_PoTi.xlsx."""
    p_tipo_key: str
    gor: float = 0.0
    archivo_key: str = ""
    area: Optional[str] = None


@dataclass(frozen=True)
class AgrupaPozosMesCurva:
    """Punto mensual de una curva de Pozo Tipo (02-Agrupa Pozos)."""
    periodo: int
    oil_m3_d: float
    gas_km3_d: float


@dataclass(frozen=True)
class AgrupaPozosDeclinacionArps:
    """Value Object con los 6 parámetros de declinación Arps y longitudes de referencia del encabezado de curva."""
    qi_qmax: Optional[float] = None
    t_qmax_mes: Optional[float] = None
    dei_anual: Optional[float] = None
    b_exponent: Optional[float] = None
    t_switch_mes: Optional[float] = None
    def_anual: Optional[float] = None
    long_referencia_m: Optional[float] = None
    long_max_pnd_m: Optional[float] = None


@dataclass(frozen=True)
class SourceVersionDescriptor:
    """Value Object que describe la versión activa (ACTUAL o HISTORICO) de una fuente de datos."""
    source_name: str
    mode: str  # "ACTUAL" | "HISTORICO"
    year: Optional[str] = None
    version: Optional[str] = None
    resolved_path: str = ""


@dataclass
class AgrupaPozosCurvaTipo:
    """Entidad Maestro de Pozo Tipo (02-Agrupa Pozos) con factores, parámetros Arps y cálculo P50/P90."""
    archivo: str
    p_tipo: str
    incr_p50_p90: float = 0.0
    factor_fasb_bdp: Optional[float] = None
    factor_ngl_bdp: Optional[float] = None
    factor_gasol_bdp: Optional[float] = None
    arps_params: AgrupaPozosDeclinacionArps = field(default_factory=AgrupaPozosDeclinacionArps)
    points: List[AgrupaPozosMesCurva] = field(default_factory=list)
    nombre_archivo: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.nombre_archivo:
            self.nombre_archivo = self.archivo

    @property
    def archivo_key(self) -> str:
        return self.archivo.strip().upper()

    @property
    def p_tipo_key(self) -> str:
        return self.p_tipo.strip().upper()

    def scenario_factor(self, escenario: str = "P50") -> float:
        if (escenario or "P50").strip().upper() == "P50":
            return 1.0 + float(self.incr_p50_p90 or 0.0)
        return 1.0

    def compute_eur_totals(self, escenario: str = "P50") -> Dict[str, float]:
        factor = self.scenario_factor(escenario)
        oil_km3 = sum((pt.oil_m3_d * factor) * DIAS_PROMEDIO_MES / 1000.0 for pt in self.points)
        gas_mm3 = sum((pt.gas_km3_d * factor) * DIAS_PROMEDIO_MES / 1000.0 for pt in self.points)
        return {
            "factor_escenario": round(factor, 4),
            "eur_oil_km3": round(oil_km3, 3),
            "eur_oil_kbbl": round(oil_km3 * FACTOR_M3_A_BBL, 2),
            "eur_gas_mm3": round(gas_mm3, 3),
            "eur_gas_kboe": round(gas_mm3 * FACTOR_M3_A_BBL, 2),
        }


@dataclass(frozen=True)
class AgrupaPozosVolumenTecnico:
    """Registro consolidado del Maestro de Volúmenes Técnicos (02-Agrupa Pozos)."""
    marco: str
    archivo: str
    umr_id: str
    categoria: str
    anio: int
    oil_m3_d: float
    gas_km3_d: float
    documento: str = ""
    fecha_ym: Optional[str] = None
    primaria_km3: float = 0.0
    condensado_km3: float = 0.0
    ngl_km3: float = 0.0
    gasolina_km3: float = 0.0
    gas_libre_mm3: float = 0.0
    gas_disuelto_mm3: float = 0.0
    nombre_archivo: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.nombre_archivo:
            object.__setattr__(self, "nombre_archivo", self.archivo)


@dataclass(frozen=True)
class ResRecBalance:
    """Registro consolidado del Maestro 03-RES-REC."""
    marco: str
    archivo: str
    umr_id: str
    categoria: str
    fluido: str
    volumen_oil_mmbbl: float
    volumen_gas_bcf: float
    volumen_boe_mmboe: float
    adr: str = ""
    concesion: str = ""
    operador: str = ""
    participacion: float = 0.0
    resrec: str = "Res"
    vol_metrico_gross: float = 0.0
    vol_imperial_gross: float = 0.0
    vol_boe_gross: float = 0.0
    vol_metrico_net: float = 0.0
    vol_imperial_net: float = 0.0
    vol_boe_net: float = 0.0


@dataclass(frozen=True)
class PoligonoKmz:
    """Entidad geoespacial del Maestro 04-Poligonos KMZ reproyectada al CRS plano (con huecos y estilos KML)."""
    source_kmz: str
    name: str
    geometry_type: str  # "Polygon" | "LineString"
    coordinates_xy: List[Tuple[float, float]]
    holes_xy: List[List[Tuple[float, float]]] = field(default_factory=list)
    line_color: str = "#64748B"
    fill_color: Optional[str] = None
    line_width: float = 1.4
    predominant_adr: Optional[str] = None


@dataclass(frozen=True)
class PaPozoPlanAnual:
    """Entidad del Maestro 05-PA (DATOS PA.xlsx, hoja PA)."""
    pozo_pa: str
    pozo_dbu: str
    umr_id: str
    fecha_pem_pa: Optional[date]
    pa_nivel: str = ""
    pa_area_reserva: str = ""
    pa_coords: Optional[InventarioTrayectoriaPozo] = None

    def days_to_pem(self, ref_date: Optional[date] = None) -> Optional[int]:
        if not self.fecha_pem_pa:
            return None
        today = ref_date or datetime.now().date()
        return (self.fecha_pem_pa - today).days

    def estado_pem(self, ref_date: Optional[date] = None) -> str:
        days = self.days_to_pem(ref_date)
        if days is None:
            return "Sin fecha"
        if days < 0:
            return "Vencida"
        if days <= 30:
            return "0-30 días"
        if days <= 90:
            return "31-90 días"
        if days <= 180:
            return "91-180 días"
        return ">180 días"


VALID_DOMAIN_CODES = ("INVENTARIO", "POZOS_TIPO", "TECNICOS", "RESREC")
VALID_QUARTER_CODES = ("Q1", "Q2", "Q3", "Q4")
VALID_RELEASE_STATUSES = ("DRAFT", "ACTUAL", "HISTORICO", "REJECTED")


def current_calendar_year() -> int:
    return datetime.now().year


def is_historical_period(ejercicio_anio: Optional[int], reference_year: Optional[int] = None) -> bool:
    """Regla de negocio: HISTORICO es una condición lógica = todo lo anterior al año actual."""
    if ejercicio_anio is None:
        return False
    ref = reference_year if reference_year is not None else current_calendar_year()
    return int(ejercicio_anio) < int(ref)


@dataclass(frozen=True)
class DescriptorVersionDominio:
    """Selector de versión por dominio periódico (ACTUAL o HISTORICO por Año/Q)."""
    mode: str = "ACTUAL"  # ACTUAL | HISTORICO
    ejercicio_anio: Optional[int] = None
    quarter_code: Optional[str] = None


@dataclass(frozen=True)
class LoteCargaMaestro:
    """Entidad de Gobierno de Versiones Trimestrales (DRAFT -> ACTUAL -> HISTORICO)."""
    release_id: Optional[int]
    domain_code: str          # INVENTARIO | POZOS_TIPO | TECNICOS | RESREC | PA | KMZ
    marco_code: str           # SEC | PRMS | AMBOS
    ejercicio_anio: Optional[int] = None
    quarter_code: Optional[str] = None    # Q1 | Q2 | Q3 | Q4 (solo trimestrales)
    revision_label: str = ""
    status_code: str = "DRAFT"
    is_current_actual: bool = False
    sha256_manifest: str = ""
    nombre_archivo: Optional[str] = None
    created_by: str = "system"
    created_at: Optional[datetime] = None
    promoted_by: Optional[str] = None
    promoted_at: Optional[datetime] = None

    def can_promote(self) -> bool:
        return self.status_code == "DRAFT"


@dataclass(frozen=True)
class AuditoriaPromocionLote:
    """Registro inmutable de auditoría de promociones ACID en DER_v1."""
    audit_id: Optional[int]
    release_id: int
    previous_actual_release_id: Optional[int]
    from_status: str
    to_status: str
    sha256_verified: str
    qaqc_passed: bool
    actor_user: str
    comments: Optional[str] = None
    executed_at: Optional[datetime] = None


# Alias de compatibilidad hacia atrás
WellTrajectory = InventarioTrayectoriaPozo
InventariosTrayectoria = InventarioTrayectoriaPozo
WorkbookInicioMetadata = InventarioCabeceraInicio
InventariosInicio = InventarioCabeceraInicio
InventoryWellEntity = InventarioPozo
InventariosPozo = InventarioPozo
HubAdrLookupRecord = ArchivoPivotHubAdr
ArchivosPivotHubAdr = ArchivoPivotHubAdr
GorPotiLookupRecord = ArchivoPivotGorPoti
ArchivosPivotGorPoti = ArchivoPivotGorPoti
TypeWellMonthlyPoint = AgrupaPozosMesCurva
AgrupaPozosPuntoMensual = AgrupaPozosMesCurva
ArpsDeclineParameters = AgrupaPozosDeclinacionArps
AgrupaPozosParametrosArps = AgrupaPozosDeclinacionArps
TypeWellCurveEntity = AgrupaPozosCurvaTipo
AgrupaPozosCurva = AgrupaPozosCurvaTipo
TechnicalVolumeRecord = AgrupaPozosVolumenTecnico
ResRecVolumeRecord = ResRecBalance
KmzPlacemarkEntity = PoligonoKmz
PoligonosKmzGeometria = PoligonoKmz
AnnualPlanWellEntity = PaPozoPlanAnual
PaPozo = PaPozoPlanAnual
DatasetReleaseEntity = LoteCargaMaestro
DatasetPromotionAuditEntity = AuditoriaPromocionLote
