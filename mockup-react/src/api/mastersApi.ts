import { CategoryMode, MarcoType, WellRecord } from '../data/mockData';
import { FilterState } from '../components/Sidebar';

const API_BASE = '/api/v1';

export interface MultiFilterInventoryRequestDto {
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
  limit: number;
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
  anio: number | null;
  zona: string | null;
  long_m: number;
  grosor: number;
  gor: number | null;
  cambio_flag: boolean;
  cambio_detalle: string;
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
}

export interface ResRecResponseDto {
  status: string;
  marco: string;
  active_umr_count: number;
  total_records_aggregated: number;
  by_categoria: Array<{
    categoria: string;
    registros: number;
    oil_mmbbl: number;
    gas_bcf: number;
    boe_mmboe: number;
  }>;
  by_umr_id: Array<{
    umr_id: string;
    registros: number;
    oil_mmbbl: number;
    gas_bcf: number;
    boe_mmboe: number;
  }>;
}

export interface TecnicosResponseDto {
  status: string;
  marco: string;
  active_umr_count: number;
  total_records_aggregated: number;
  annual_profile_by_category: Array<{
    anio: number;
    categoria: string;
    oil_m3_d: number;
    gas_km3_d: number;
  }>;
}

export interface QaqcResponseDto {
  status: string;
  marco: string;
  total_wells_evaluated: number;
  unique_wells_with_anomalies: number;
  total_anomaly_occurrences: number;
  critical_completeness_pct: number;
  rules: Array<{
    rule_id: string;
    rule_name: string;
    severity: string;
    affected_count: number;
  }>;
}

export interface PaCompareResponseDto {
  status: string;
  en_reservas_y_pa: number;
  solo_en_reservas: number;
  solo_en_pa: number;
  conflictos: number;
}

export function buildMultiFilterDto(
  filters: FilterState,
  marco: MarcoType,
  categoryMode: CategoryMode,
  soloConCambio: boolean,
  escenarioPt: 'P50' | 'P90' = 'P50',
  limit = 1500
): MultiFilterInventoryRequestDto {
  return {
    marco,
    category_mode: categoryMode,
    escenario_pt: escenarioPt,
    hubs: filters.hub,
    tipos_area: filters.tipoArea,
    adrs: filters.adr,
    areas: filters.area,
    fluidos: filters.fluido,
    archivos_fuente: filters.archivoFuente,
    tipos_inventario: filters.tipoInventario,
    umr_ids: filters.umrId,
    trimestres: filters.trimestre,
    niveles: filters.nivel,
    potis: filters.poti,
    categorias: filters.categoria,
    pads: filters.pad,
    pozos: filters.pozo,
    anios: filters.anio.map((a) => Number(a)).filter((n) => !Number.isNaN(n)),
    zonas: filters.zona,
    cambios: filters.cambio,
    solo_con_cambio: soloConCambio,
    limit,
  };
}

export interface GeoBounds {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
}

export function computeGeoBounds(wells: EnrichedWellDto[]): GeoBounds {
  if (wells.length === 0) {
    return { minX: 2500000, maxX: 2530000, minY: 5750000, maxY: 5780000 };
  }
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const w of wells) {
    for (const pt of [w.boca, w.lp, w.ep]) {
      if (pt[0] < minX) minX = pt[0];
      if (pt[0] > maxX) maxX = pt[0];
      if (pt[1] < minY) minY = pt[1];
      if (pt[1] > maxY) maxY = pt[1];
    }
  }
  const padX = Math.max((maxX - minX) * 0.08, 400);
  const padY = Math.max((maxY - minY) * 0.08, 400);
  return {
    minX: minX - padX,
    maxX: maxX + padX,
    minY: minY - padY,
    maxY: maxY + padY,
  };
}

export function projectToSvgViewBox(
  x: number,
  y: number,
  bounds: GeoBounds
): [number, number] {
  const dx = Math.max(1, bounds.maxX - bounds.minX);
  const dy = Math.max(1, bounds.maxY - bounds.minY);
  const svgX = 115 + ((x - bounds.minX) / dx) * 740;
  const svgY = 475 - ((y - bounds.minY) / dy) * 390;
  return [Number(svgX.toFixed(1)), Number(svgY.toFixed(1))];
}

export function mapEnrichedDtoToWellRecords(
  dtos: EnrichedWellDto[]
): { wells: WellRecord[]; bounds: GeoBounds } {
  const bounds = computeGeoBounds(dtos);
  const wells: WellRecord[] = dtos.map((w) => {
    const [xBoca, yBoca] = projectToSvgViewBox(w.boca[0], w.boca[1], bounds);
    const [xLp, yLp] = projectToSvgViewBox(w.lp[0], w.lp[1], bounds);
    const [xEp, yEp] = projectToSvgViewBox(w.ep[0], w.ep[1], bounds);
    const isGas = (w.fluido || '').toUpperCase().includes('GAS');
    const cat = w.categoria_activa || 'PND';
    return {
      pozoDbu: w.pozo_dbu,
      pad: w.pad || 'Sin Pad',
      hub: (w.hub as 'HUB OIL' | 'HUB GAS') || (isGas ? 'HUB GAS' : 'HUB OIL'),
      tipoArea: 'NOC',
      adr: w.adr || 'Sin AdR',
      area: w.area || 'Sin Área',
      fluido: isGas ? 'Gas' : 'Oil',
      archivoFuente: w.archivo_origen || 'Inventario',
      tipoInventario: 'Oficial',
      umrId: w.umr_id || 'N/D',
      trimestre: w.trimestre || 'Q3-26',
      nivel: w.nivel || 'Cocina',
      poti: w.p_tipo || 'N/D',
      catSecNueva: cat,
      catSecPrevia: cat,
      catPrmsNueva: cat,
      catPrmsPrevia: cat,
      anio: w.anio || 2026,
      zona: w.zona || 'Zona A',
      cambioCategoria: w.cambio_flag ? w.cambio_detalle : 'Sin cambio',
      long: Math.round(w.long_m || 2500),
      eurOilKbbl: isGas ? 45 : 710,
      eurGasMm3: isGas ? 165 : 18,
      gor: Math.round(w.gor || (isGas ? 2800 : 120)),
      enPa: true,
      anomaliaQaqc: null,
      xBoca,
      yBoca,
      xLp,
      yLp,
      xEp,
      yEp,
    };
  });
  return { wells, bounds };
}

async function fetchJson<T>(path: string, init?: RequestInit, timeoutMs = 12000): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(init?.headers ?? {}),
      },
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

async function triggerBlobDownload(path: string, body: unknown, fallbackFilename: string): Promise<string> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    throw new Error(`Error HTTP ${res.status} al descargar archivo`);
  }
  const blob = await res.blob();
  const cd = res.headers.get('Content-Disposition') || '';
  const match = cd.match(/filename="?([^";]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  return filename;
}

export const mastersApi = {
  getStatus: () => fetchJson<{ status: string; folders: Record<string, { exists: boolean; file_count: number }> }>('/masters/status'),

  getFilterOptions: (marco: MarcoType, categoryMode: CategoryMode) =>
    fetchJson<FilterOptionsResponseDto>(`/filter/options?marco=${marco}&category_mode=${categoryMode}`),

  getEnrichedInventory: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<EnrichedInventoryResponseDto>('/masters/inventory/enriched', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  getKmzLayers: (kmzFile = 'AREAS.kmz', attachNeighborAdr = true) =>
    fetchJson<KmzResponseDto>(`/masters/kmz?kmz_file=${encodeURIComponent(kmzFile)}&attach_neighbor_adr=${attachNeighborAdr}`),

  getGunBarrel: (
    dto: MultiFilterInventoryRequestDto,
    params: {
      geometryMode?: string;
      guideMode?: string;
      axisMode?: string;
      lineValue?: number | null;
      toleranceM?: number;
    } = {}
  ) => {
    const qs = new URLSearchParams();
    if (params.geometryMode) qs.set('geometry_mode', params.geometryMode);
    if (params.guideMode) qs.set('guide_mode', params.guideMode);
    if (params.axisMode) qs.set('axis_mode', params.axisMode);
    if (params.lineValue !== undefined && params.lineValue !== null) qs.set('line_value', String(params.lineValue));
    if (params.toleranceM !== undefined) qs.set('tolerance_m', String(params.toleranceM));
    return fetchJson<GunBarrelResponseDto>(`/masters/gunbarrel?${qs.toString()}`, {
      method: 'POST',
      body: JSON.stringify(dto),
    });
  },

  getTypeWellCurves: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<{ status: string; count: number; curves: TypeWellCurveDto[] }>('/masters/pozos-tipo', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  getResRec: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<ResRecResponseDto>('/masters/resrec', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  getTecnicos: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<TecnicosResponseDto>('/masters/tecnicos', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  getQaqc: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<QaqcResponseDto>('/masters/qaqc', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  getPaCompare: (dto: MultiFilterInventoryRequestDto) =>
    fetchJson<PaCompareResponseDto>('/masters/pa-compare', {
      method: 'POST',
      body: JSON.stringify(dto),
    }),

  uploadInventoryExcel: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    const res = await fetch(`${API_BASE}/load-inventory`, {
      method: 'POST',
      body: form,
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return (await res.json()) as {
      status: string;
      filename: string;
      rows_loaded: number;
      kpis_polars: InventoryKpisDto;
    };
  },

  downloadExcelReport: (dto: MultiFilterInventoryRequestDto, reportType = 'inventory') =>
    triggerBlobDownload(
      `/masters/export/excel?report_type=${encodeURIComponent(reportType)}`,
      dto,
      `${reportType}_polars_${dto.marco.toLowerCase()}.xlsx`
    ),

  downloadTxtReport: (dto: MultiFilterInventoryRequestDto, reportType = 'inventory') =>
    triggerBlobDownload(
      `/masters/export/txt?report_type=${encodeURIComponent(reportType)}`,
      dto,
      `${reportType}_polars_${dto.marco.toLowerCase()}_tabulado.txt`
    ),

  downloadAnimation: (
    dto: MultiFilterInventoryRequestDto,
    exportFormat: 'gif' | 'pptx' | 'zip' = 'gif',
    animMode: 'Acumulado' | 'Por año' = 'Acumulado',
    colorMode = 'CAT_RES'
  ) =>
    triggerBlobDownload(
      `/masters/animation/export?export_format=${exportFormat}&anim_mode=${encodeURIComponent(animMode)}&color_mode=${encodeURIComponent(colorMode)}`,
      dto,
      `animacion_inventario_${dto.marco.toLowerCase()}.${exportFormat}`
    ),
};
