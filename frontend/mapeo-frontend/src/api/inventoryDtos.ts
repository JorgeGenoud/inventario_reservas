import type { CategoryMode, MarcoType } from '../domain/selectorAndFilters';

export interface DomainVersionSelectionDto {
  mode: 'ACTUAL' | 'HISTORICO' | 'DRAFT';
  year?: string | null;
  version?: string | null;
}

export interface SourceVersionsContextDto {
  inventario?: DomainVersionSelectionDto;
  agrupa_pozos?: DomainVersionSelectionDto;
  res_rec?: DomainVersionSelectionDto;
}

export interface MultiFilterInventoryRequestDto {
  release_id?: number | null;
  versions?: SourceVersionsContextDto;
  marco: MarcoType;
  category_mode: CategoryMode;
  escenario_pt: 'P50' | 'P90';
  hubs: string[];
  tipos_area: string[];
  adrs: string[];
  areas: string[];
  fluidos: string[];
  archivos_fuente: string[];
  tipos_inventario: string[];
  umr_ids: string[];
  trimestres: string[];
  niveles: string[];
  potis: string[];
  categorias: string[];
  pads: string[];
  pozos: string[];
  anios: number[];
  zonas: string[];
  cambios: string[];
  solo_con_cambio: boolean;
  limit?: number | null;
}

export interface EnrichedWellDto {
  pozo_dbu: string;
  pad: string;
  hub: string | null;
  tipo_area: string | null;
  adr: string | null;
  area: string | null;
  fluido: string | null;
  archivo_origen: string | null;
  tipo_inventario: string | null;
  umr_id: string | null;
  trimestre: string | null;
  nivel: string | null;
  nivel_original: string | null;
  p_tipo: string | null;
  categoria_activa: string | null;
  cat_sec_previa?: string | null;
  cat_sec_nueva?: string | null;
  cat_prms_previa?: string | null;
  cat_prms_nueva?: string | null;
  anio: number | null;
  zona: string | null;
  long_m: number;
  grosor: number;
  gor: number | null;
  cambio_flag: boolean;
  cambio_detalle: string;
  en_pa?: boolean;
  anomalia_qaqc?: string | null;
  boca: [number, number];
  lp: [number, number];
  ep: [number, number];
}

export interface InventoryKpisDto {
  total_pozos: number;
  total_pads: number;
  total_landings: number;
  longitud_promedio_ponderada: number;
}

export interface EnrichedInventoryResponseDto {
  status: string;
  kpis: InventoryKpisDto;
  count: number;
  total_visible_count?: number;
  truncated?: boolean;
  wells: EnrichedWellDto[];
}

export interface FilterOptionsResponseDto {
  status: string;
  marco: string;
  category_mode: string;
  options: {
    hub: string[];
    tipo_area: string[];
    adr: string[];
    area: string[];
    fluido: string[];
    archivo_fuente: string[];
    tipo_inventario: string[];
    umr_id: string[];
    trimestre: string[];
    nivel: string[];
    poti: string[];
    categoria: string[];
    pad: string[];
    pozo: string[];
    anio: string[];
    zona: string[];
    cambio: string[];
  };
}

export interface KmzPlacemarkDto {
  source_kmz: string;
  name: string;
  geometry_type: string;
  coordinates_xy: [number, number][];
  holes_xy: [number, number][][];
  line_color: string;
  fill_color: string | null;
  line_width: number;
  predominant_adr: string | null;
}

export interface KmzResponseDto {
  status: string;
  kmz_file: string;
  available_kmz_files: string[];
  count: number;
  placemarks: KmzPlacemarkDto[];
}

export interface GunBarrelResponseDto {
  status: string;
  kpis: {
    pozos_gun_barrel: number;
    pads: number;
    landings: number;
    eje_efectivo: string;
    espaciamiento_mediano_m: number;
  };
  guide_info: {
    guide_mode: string;
    line_value: number | null;
    tolerance_m: number;
    fallback_to_all: boolean;
  };
  bands: Array<{
    band_index: number;
    nivel: string;
    gun_y: number;
    color_hexa: string;
    nivel_orden: number;
  }>;
  wells: Array<{
    pozo_dbu: string;
    pad: string;
    area: string;
    adr: string;
    fluido: string;
    nivel: string;
    band_index: number;
    gun_x: number;
    gun_y: number;
    color_hexa: string;
    categoria_activa: string;
    anio: number | null;
    zona: string | null;
    cambio_flag: boolean;
    cambio_detalle: string;
    spacing_to_neighbor_m: number | null;
    lp_x: number;
    lp_y: number;
  }>;
}

export interface TypeWellCurveDto {
  archivo: string;
  p_tipo: string;
  incr_p50_p90: number;
  factor_fasb_bdp: number | null;
  factor_ngl_bdp: number | null;
  factor_gasol_bdp: number | null;
  arps_params: {
    qi_qmax: number | null;
    t_qmax_mes: number | null;
    dei_anual: number | null;
    b_exponent: number | null;
    t_switch_mes: number | null;
    def_anual: number | null;
    long_referencia_m: number | null;
    long_max_pnd_m: number | null;
  };
  factor_escenario: number;
  eur_oil_km3: number;
  eur_oil_kbbl: number;
  eur_gas_mm3: number;
  eur_gas_kboe: number;
  qi_oil?: number;
  qi_gas?: number;
  points?: Array<{ Periodo: number; Oil: number; Gas: number }>;
}

