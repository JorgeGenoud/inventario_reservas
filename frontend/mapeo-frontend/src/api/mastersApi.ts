import type { CategoryMode, MarcoType } from '../domain/selectorAndFilters';
import type {
  DomainVersionSelectionDto,
  EnrichedInventoryResponseDto,
  FilterOptionsResponseDto,
  GunBarrelResponseDto,
  InventoryKpisDto,
  KmzResponseDto,
  MultiFilterInventoryRequestDto,
  TypeWellCurveDto,
} from './inventoryDtos';
import type {
  ClassificationSummaryResponseDto,
  LegendsAndBalanceResponseDto,
  PaCompareResponseDto,
  QaqcResponseDto,
  ResRecResponseDto,
  TecnicosQueryRequestDto,
  TecnicosResponseDto,
  VersionsResponseDto,
  WellEurGorAnalyticsResponseDto,
} from './analyticsDtos';
import { fetchBlob, fetchJson, triggerBlobDownload } from './httpClient';

export * from './inventoryDtos';
export * from './analyticsDtos';
export * from './mastersMappers';

export const mastersApi = {
  getStatus: () =>
    fetchJson<{
      status: string;
      folders: Record<string, { exists: boolean; file_count: number }>;
    }>('/masters/status', { idempotent: true }),

  getFilterOptions: (
    marco: MarcoType,
    categoryMode: CategoryMode,
    inventoryVersion?: DomainVersionSelectionDto
  ) => {
    const qs = new URLSearchParams({ marco, category_mode: categoryMode });
    if (inventoryVersion?.mode === 'HISTORICO' && inventoryVersion.year && inventoryVersion.version) {
      qs.set('inventory_mode', 'HISTORICO');
      qs.set('inventory_year', inventoryVersion.year);
      qs.set('inventory_version', inventoryVersion.version);
    }
    return fetchJson<FilterOptionsResponseDto>(`/filter/options?${qs.toString()}`, {
      idempotent: true,
    });
  },

  getEnrichedInventory: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<EnrichedInventoryResponseDto>('/masters/inventory/enriched', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getKmzLayers: (
    kmzFile = 'AREAS.kmz',
    attachNeighborAdr = true,
    simplify = true,
    maxPoints = 1000,
    targetEpsg = 'EPSG:22182'
  ) => {
    const qs = new URLSearchParams({
      kmz_file: kmzFile,
      attach_neighbor_adr: String(attachNeighborAdr),
      simplify: String(simplify),
      max_points: String(Math.max(100, Math.min(20000, Math.round(maxPoints || 1000)))),
      target_epsg: (targetEpsg || 'EPSG:22182').trim() || 'EPSG:22182',
    });
    return fetchJson<KmzResponseDto>(`/masters/kmz?${qs.toString()}`, {
      idempotent: true,
    });
  },

  getGroupCentroids: (dto: MultiFilterInventoryRequestDto, groupBy: 'AdR' | 'Área' | 'Ninguna' = 'AdR') =>
    fetchJson<{
      status: string;
      group_by: string;
      count: number;
      centroids: Array<{
        group_name: string;
        group_type: string;
        median_lp_x: number;
        median_lp_y: number;
        pozos_count: number;
        pads_count: number;
      }>;
    }>(`/masters/group-centroids?group_by=${encodeURIComponent(groupBy === 'Área' ? 'Area' : 'AdR')}`, {
      method: 'POST',
      body: dto,
      idempotent: true,
    }),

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
      body: dto,
      idempotent: true,
    });
  },

  getTypeWellCurves: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<{ status: string; count: number; curves: TypeWellCurveDto[] }>('/masters/pozos-tipo', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getResRec: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<ResRecResponseDto>('/masters/resrec', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getTecnicos: (dto: TecnicosQueryRequestDto, signal?: AbortSignal) =>
    fetchJson<TecnicosResponseDto>('/masters/tecnicos', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  exportTecnicos: async (dto: TecnicosQueryRequestDto, fmt: 'txt' | 'xlsx') => {
    const { blob } = await fetchBlob(`/masters/tecnicos/export?fmt=${fmt}`, {
      method: 'POST',
      body: dto,
      idempotent: true,
    });
    return blob;
  },

  getQaqc: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<QaqcResponseDto>('/masters/qaqc', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getPaCompare: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<PaCompareResponseDto>('/masters/pa-compare', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getVersions: (params?: {
    inventory_mode?: string;
    inventory_year?: string;
    inventory_version?: string;
    agrupa_mode?: string;
    agrupa_year?: string;
    agrupa_version?: string;
    resrec_mode?: string;
    resrec_year?: string;
    resrec_version?: string;
  }) => {
    const qs = new URLSearchParams();
    if (params) {
      Object.entries(params).forEach(([k, v]) => {
        if (v) qs.set(k, v);
      });
    }
    const q = qs.toString();
    return fetchJson<VersionsResponseDto>(`/masters/versions${q ? `?${q}` : ''}`, {
      idempotent: true,
    });
  },

  getWellEurGorAnalytics: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<WellEurGorAnalyticsResponseDto>('/masters/well-eur-gor-analytics', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getClassificationSummary: (dto: MultiFilterInventoryRequestDto, signal?: AbortSignal) =>
    fetchJson<ClassificationSummaryResponseDto>('/masters/classification-summary', {
      method: 'POST',
      body: dto,
      signal,
      idempotent: true,
    }),

  getLegendsAndBalance: (dto: MultiFilterInventoryRequestDto, colorMode = 'CAT_RES', signal?: AbortSignal) =>
    fetchJson<LegendsAndBalanceResponseDto>(
      `/masters/legends-and-balance?color_mode=${encodeURIComponent(colorMode)}`,
      {
        method: 'POST',
        body: dto,
        signal,
        idempotent: true,
      }
    ),

  uploadInventoryExcel: async (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return fetchJson<{
      status: string;
      filename: string;
      rows_loaded: number;
      kpis_polars: InventoryKpisDto;
    }>('/load-inventory', {
      method: 'POST',
      body: form,
      idempotent: false,
    });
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
};
