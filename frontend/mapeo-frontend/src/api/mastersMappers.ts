import type { WellRecord } from '../domain/models/well';
import type { CategoryMode, FilterState, MarcoType } from '../domain/selectorAndFilters';
import type {
  DomainVersionSelectionDto,
  EnrichedWellDto,
  MultiFilterInventoryRequestDto,
  SourceVersionsContextDto,
} from './inventoryDtos';

export function parseSelectedVersionOption(raw?: string): DomainVersionSelectionDto {
  const s = (raw || 'ACTUAL').trim();
  if (s.toUpperCase().startsWith('HISTORICO')) {
    const match = s.match(/(\d{4})\s*\/\s*(Q[1-4])/i);
    if (match) {
      return { mode: 'HISTORICO', year: match[1], version: match[2].toUpperCase() };
    }
  }
  return { mode: 'ACTUAL' };
}

export function buildSourceVersionsContext(
  selectedVersions: Record<string, string>,
  advancedVersions: boolean,
  draftMode = false
): SourceVersionsContextDto | undefined {
  if (!advancedVersions) {
    return undefined;
  }
  if (draftMode) {
    return {
      inventario: { mode: 'DRAFT' },
      agrupa_pozos: { mode: 'DRAFT' },
      res_rec: { mode: 'DRAFT' },
    };
  }
  return {
    inventario: parseSelectedVersionOption(selectedVersions['Inventario']),
    agrupa_pozos: parseSelectedVersionOption(selectedVersions['Agrupa Pozos']),
    res_rec: parseSelectedVersionOption(selectedVersions['RES-REC']),
  };
}

export function buildMultiFilterDto(
  filters: FilterState,
  marco: MarcoType,
  categoryMode: CategoryMode,
  soloConCambio: boolean,
  escenarioPt: 'P50' | 'P90' = 'P50',
  limit: number | null = null,
  releaseId: number | null = null,
  versions?: SourceVersionsContextDto
): MultiFilterInventoryRequestDto {
  return {
    release_id: releaseId,
    versions,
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
  return [Math.round(svgX * 10) / 10, Math.round(svgY * 10) / 10];
}

export function mapEnrichedDtoToWellRecords(
  dtos: EnrichedWellDto[],
  eurByPozo?: Map<string, { eur_oil_kbbl: number; eur_gas_mm3: number }>
): { wells: WellRecord[]; bounds: GeoBounds } {
  const bounds = computeGeoBounds(dtos);
  const wells: WellRecord[] = dtos.map((w) => {
    const [xBoca, yBoca] = projectToSvgViewBox(w.boca[0], w.boca[1], bounds);
    const [xLp, yLp] = projectToSvgViewBox(w.lp[0], w.lp[1], bounds);
    const [xEp, yEp] = projectToSvgViewBox(w.ep[0], w.ep[1], bounds);
    const isGas = (w.fluido || '').toUpperCase().includes('GAS');
    const cat = w.categoria_activa || 'PND';
    const eurMatch = eurByPozo?.get(w.pozo_dbu.trim().toUpperCase());
    return {
      pozoDbu: w.pozo_dbu,
      pad: w.pad || 'Sin Pad',
      hub: (w.hub as 'HUB OIL' | 'HUB GAS') || (isGas ? 'HUB GAS' : 'HUB OIL'),
      tipoArea: w.tipo_area || 'NOC',
      adr: w.adr || 'Sin AdR',
      area: w.area || 'Sin Área',
      fluido: isGas ? 'Gas' : 'Oil',
      archivoFuente: w.archivo_origen || 'Inventario',
      tipoInventario: w.tipo_inventario || 'Oficial',
      umrId: w.umr_id || 'N/D',
      trimestre: w.trimestre || 'Q3-26',
      nivel: w.nivel || 'Cocina',
      poti: w.p_tipo || 'N/D',
      catSecNueva: w.cat_sec_nueva || cat,
      catSecPrevia: w.cat_sec_previa || cat,
      catPrmsNueva: w.cat_prms_nueva || cat,
      catPrmsPrevia: w.cat_prms_previa || cat,
      anio: w.anio ?? 0,
      anioReal: w.anio,
      zona: w.zona || 'Zona A',
      cambioCategoria: w.cambio_flag ? w.cambio_detalle : 'Sin cambio',
      long: Math.round(w.long_m || 2500),
      eurOilKbbl: eurMatch ? Math.round(eurMatch.eur_oil_kbbl) : 0,
      eurGasMm3: eurMatch ? Math.round(eurMatch.eur_gas_mm3) : 0,
      gor: Math.round(w.gor || 0),
      enPa: w.en_pa ?? false,
      anomaliaQaqc: w.anomalia_qaqc ?? null,
      xBoca,
      yBoca,
      xLp,
      yLp,
      xEp,
      yEp,
      rawBoca: w.boca,
      rawLp: w.lp,
      rawEp: w.ep,
    };
  });
  return { wells, bounds };
}

