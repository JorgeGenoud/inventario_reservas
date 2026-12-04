import type { CategoryMode, ColorMode, LabelMode, MarcoType, WellRecord } from './models/well';
import { resolveActiveCategory, resolveHasFrameworkChange } from './viewProjection';

export type { CategoryMode, ColorMode, LabelMode, MarcoType };

export const MARCO_DEFAULT: MarcoType = 'PRMS';
export const MARCO_OPTIONS: readonly MarcoType[] = ['SEC', 'PRMS'];
export const CATEGORY_MODE_OPTIONS: readonly CategoryMode[] = ['NUEVA', 'PREVIA'];
export const COLOR_MODE_OPTIONS: readonly ColorMode[] = [
  'CAT_RES',
  'LANDING',
  'AREA',
  'POTI',
  'AÑO',
];
export const LABEL_MODE_OPTIONS: readonly LabelMode[] = ['PAD', 'POZO', 'NINGUNA'];

export interface SelectorState {
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
}

export interface FilterState {
  hub: string[];
  tipoArea: string[];
  adr: string[];
  area: string[];
  fluido: string[];
  archivoFuente: string[];
  tipoInventario: string[];
  umrId: string[];
  trimestre: string[];
  nivel: string[];
  poti: string[];
  categoria: string[];
  pad: string[];
  pozo: string[];
  anio: string[];
  zona: string[];
  cambio: string[];
}

export const EMPTY_FILTERS: FilterState = {
  hub: [],
  tipoArea: [],
  adr: [],
  area: [],
  fluido: [],
  archivoFuente: [],
  tipoInventario: [],
  umrId: [],
  trimestre: [],
  nivel: [],
  poti: [],
  categoria: [],
  pad: [],
  pozo: [],
  anio: [],
  zona: [],
  cambio: [],
};

// =====================================================
// ORDEN OFICIAL CATEGORÍAS (CAT_RES_ORDER de Streamlit)
// =====================================================
export const CAT_RES_ORDER: readonly string[] = [
  'PD',
  'CDEP',
  'PDNP',
  'CDNP',
  'PND',
  'CND',
  'PRO',
  'POS',
  'PND_J',
  'PRO_J',
  'POS_J',
  'C1',
  'C2',
  'C3',
  'C1_P',
  'C1-P',
  'C2_P',
  'C2-P',
  'C3_P',
  'C3-P',
  'C1_E',
  'C2_E',
  'C3_E',
  'C1_NV',
  'U1',
  'C2_NV',
  'U2',
  'C3_NV',
  'U3',
  'C1_SD',
  'C1-SD',
  'C2_SD',
  'C2-SD',
  'C3_SD',
  'C3-SD',
  'UPS',
  'RecProsp',
];

// =====================================================
// EQUIVALENCIAS Y ORDEN CANÓNICO NIVEL (t_Nivel de Streamlit)
// =====================================================
export const NIVEL_ORDER_MAP: Record<string, number> = {
  '2DACOCINA': 1,
  'SEGUNDACOCINA': 1,
  'BERRSUP': 2,
  'BERRIASSUP': 2,
  'BERRIASIANOSUPERIOR': 2,
  'BERRIASSUPERIOR': 2,
  'BERRINF': 3,
  'BERRIASINF': 3,
  'BERRIASIANOINFERIOR': 3,
  'BERRIASINFERIOR': 3,
  'BERRIAS': 4,
  'BERRIASIANO': 4,
  'OSUP3': 5,
  'OSUP2': 6,
  'OSUP1': 7,
  'OSUP': 8,
  'ORGANICOSUPERIOR': 8,
  'OMED1': 9,
  'OMED': 10,
  'ORGANICOMEDIO': 10,
  'OINF': 11,
  'ORGANICOINFERIOR': 11,
  'OINFB': 12,
  'OIB': 12,
  'OSUPA': 13,
  'OSA': 13,
  'OMEDA': 14,
  'OMA': 14,
  'OINFA': 15,
  'OIA': 15,
  'COCINA4': 16,
  'COCINA3': 17,
  'COCINA2': 18,
  'COCINA1': 19,
  'COCINA': 20,
  'CO': 20,
};

const NIVEL_DISPLAY_MAP: Record<string, string> = {
  '2DACOCINA': '2DACOCINA',
  'SEGUNDACOCINA': '2DACOCINA',
  'BERRSUP': 'BERR SUP',
  'BERRIASSUP': 'BERR SUP',
  'BERRIASIANOSUPERIOR': 'BERR SUP',
  'BERRIASSUPERIOR': 'BERR SUP',
  'BERRINF': 'BERR INF',
  'BERRIASINF': 'BERR INF',
  'BERRIASIANOINFERIOR': 'BERR INF',
  'BERRIASINFERIOR': 'BERR INF',
  'BERRIAS': 'BERRIAS',
  'BERRIASIANO': 'BERRIAS',
  'OSUP3': 'OSUP3',
  'OSUP2': 'OSUP2',
  'OSUP1': 'OSUP1',
  'OSUP': 'OSUP',
  'ORGANICOSUPERIOR': 'OSUP',
  'OMED1': 'OMED1',
  'OMED': 'OMED',
  'ORGANICOMEDIO': 'OMED',
  'OINF': 'OINF',
  'ORGANICOINFERIOR': 'OINF',
  'OINFB': 'OINF B',
  'OIB': 'OINF B',
  'OSUPA': 'OSUP A',
  'OSA': 'OSUP A',
  'OMEDA': 'OMED A',
  'OMA': 'OMED A',
  'OINFA': 'OINF A',
  'OIA': 'OINF A',
  'COCINA4': 'COCINA4',
  'COCINA3': 'COCINA3',
  'COCINA2': 'COCINA2',
  'COCINA1': 'COCINA1',
  'COCINA': 'COCINA',
  'CO': 'COCINA',
};

export function normalizeNivelKey(value: string): string {
  if (!value) return '';
  return String(value)
    .trim()
    .toUpperCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[_\-\s\.]/g, '');
}

export function formatNivelDisplay(value: string): string {
  const norm = normalizeNivelKey(value);
  return NIVEL_DISPLAY_MAP[norm] || String(value ?? '').trim();
}

// =====================================================
// FUNCIONES DE ORDENAMIENTO CANÓNICO
// =====================================================
export function sortCategorias(values: string[]): string[] {
  const orderMap = new Map(CAT_RES_ORDER.map((c, i) => [c, i]));
  return [...values].sort((a, b) => {
    const idxA = orderMap.has(a) ? orderMap.get(a)! : 99999;
    const idxB = orderMap.has(b) ? orderMap.get(b)! : 99999;
    if (idxA !== idxB) return idxA - idxB;
    return a.localeCompare(b, undefined, { sensitivity: 'base' });
  });
}

export function sortNiveles(values: string[]): string[] {
  return [...values].sort((a, b) => {
    const ordA = NIVEL_ORDER_MAP[normalizeNivelKey(a)] ?? 999;
    const ordB = NIVEL_ORDER_MAP[normalizeNivelKey(b)] ?? 999;
    if (ordA !== ordB) return ordA - ordB;
    return a.localeCompare(b, undefined, { sensitivity: 'base' });
  });
}

export function sortAnios(values: string[]): string[] {
  return [...values].sort((a, b) => {
    const numA = Number(a);
    const numB = Number(b);
    if (!Number.isNaN(numA) && !Number.isNaN(numB)) {
      return numA - numB;
    }
    return a.localeCompare(b, undefined, { numeric: true });
  });
}

export function sortAlphabetical(values: string[]): string[] {
  return [...values].sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: 'base', numeric: true })
  );
}

export function sortOptionsForKey(key: keyof FilterState, values: string[]): string[] {
  if (key === 'categoria') return sortCategorias(values);
  if (key === 'nivel') return sortNiveles(values);
  if (key === 'anio') return sortAnios(values);
  return sortAlphabetical(values);
}

export interface FilterFieldSpec {
  key: keyof FilterState;
  label: string;
  formatOption?: (value: string) => string;
}

export const FILTER_FIELD_SPECS: readonly FilterFieldSpec[] = [
  { key: 'hub', label: 'HUB' },
  { key: 'tipoArea', label: 'TIPO DE ÁREA' },
  { key: 'adr', label: 'ADR' },
  { key: 'area', label: 'ÁREA' },
  { key: 'fluido', label: 'FLUIDO PRINCIPAL' },
  { key: 'archivoFuente', label: 'ARCHIVO FUENTE' },
  { key: 'tipoInventario', label: 'TIPO DE INVENTARIO' },
  { key: 'umrId', label: 'UMR ID' },
  { key: 'trimestre', label: 'TRIMESTRE' },
  { key: 'nivel', label: 'NIVEL', formatOption: formatNivelDisplay },
  { key: 'poti', label: 'POTI' },
  { key: 'categoria', label: 'CATEGORÍA' },
  { key: 'pad', label: 'PAD' },
  { key: 'pozo', label: 'POZO' },
  { key: 'anio', label: 'AÑO' },
  { key: 'zona', label: 'ZONA' },
  { key: 'cambio', label: 'CAMBIO CATEGORÍA' },
];

export function hasActiveFilters(filters: FilterState): boolean {
  return Object.values(filters).some((values) => values.length > 0);
}

// =====================================================
// CASCADA CRUZADA DINÁMICA (exclude_key en Streamlit)
// =====================================================
export function matchesWellFilters(
  well: WellRecord,
  filters: FilterState,
  marco: MarcoType,
  categoryMode: CategoryMode,
  soloConCambio: boolean,
  excludeKey?: keyof FilterState
): boolean {
  if (soloConCambio) {
    const hasChange = resolveHasFrameworkChange(well, marco);
    if (!hasChange) return false;
  }

  if (excludeKey !== 'hub' && filters.hub.length > 0 && !filters.hub.includes(well.hub)) return false;
  if (excludeKey !== 'tipoArea' && filters.tipoArea.length > 0 && !filters.tipoArea.includes(well.tipoArea)) return false;
  if (excludeKey !== 'adr' && filters.adr.length > 0 && !filters.adr.includes(well.adr)) return false;
  if (excludeKey !== 'area' && filters.area.length > 0 && !filters.area.includes(well.area)) return false;
  if (excludeKey !== 'fluido' && filters.fluido.length > 0 && !filters.fluido.includes(well.fluido)) return false;
  if (excludeKey !== 'archivoFuente' && filters.archivoFuente.length > 0 && !filters.archivoFuente.includes(well.archivoFuente)) return false;
  if (excludeKey !== 'tipoInventario' && filters.tipoInventario.length > 0 && !filters.tipoInventario.includes(well.tipoInventario)) return false;
  if (excludeKey !== 'umrId' && filters.umrId.length > 0 && !filters.umrId.includes(well.umrId)) return false;
  if (excludeKey !== 'trimestre' && filters.trimestre.length > 0 && !filters.trimestre.includes(well.trimestre)) return false;
  if (excludeKey !== 'nivel' && filters.nivel.length > 0 && !filters.nivel.includes(well.nivel)) return false;
  if (excludeKey !== 'poti' && filters.poti.length > 0 && !filters.poti.includes(well.poti)) return false;

  if (excludeKey !== 'categoria' && filters.categoria.length > 0) {
    const cat = resolveActiveCategory(well, marco, categoryMode);
    if (!filters.categoria.includes(cat)) return false;
  }

  if (excludeKey !== 'pad' && filters.pad.length > 0 && !filters.pad.includes(well.pad)) return false;
  if (excludeKey !== 'pozo' && filters.pozo.length > 0 && !filters.pozo.includes(well.pozoDbu)) return false;
  if (excludeKey !== 'anio' && filters.anio.length > 0 && !filters.anio.includes(String(well.anio))) return false;
  if (excludeKey !== 'zona' && filters.zona.length > 0 && !filters.zona.includes(well.zona)) return false;
  if (excludeKey !== 'cambio' && filters.cambio.length > 0 && !filters.cambio.includes(well.cambioCategoria)) return false;

  return true;
}

export function extractOptionsForDimension(
  wells: WellRecord[],
  key: keyof FilterState,
  filters: FilterState,
  marco: MarcoType,
  categoryMode: CategoryMode,
  soloConCambio: boolean
): string[] {
  const unique = new Set<string>();
  for (const w of wells) {
    if (!matchesWellFilters(w, filters, marco, categoryMode, soloConCambio, key)) {
      continue;
    }
    let val: string | number | undefined;
    switch (key) {
      case 'hub':
        val = w.hub;
        break;
      case 'tipoArea':
        val = w.tipoArea;
        break;
      case 'adr':
        val = w.adr;
        break;
      case 'area':
        val = w.area;
        break;
      case 'fluido':
        val = w.fluido;
        break;
      case 'archivoFuente':
        val = w.archivoFuente;
        break;
      case 'tipoInventario':
        val = w.tipoInventario;
        break;
      case 'umrId':
        val = w.umrId;
        break;
      case 'trimestre':
        val = w.trimestre;
        break;
      case 'nivel':
        val = w.nivel;
        break;
      case 'poti':
        val = w.poti;
        break;
      case 'categoria':
        val = resolveActiveCategory(w, marco, categoryMode);
        break;
      case 'pad':
        val = w.pad;
        break;
      case 'pozo':
        val = w.pozoDbu;
        break;
      case 'anio':
        val = w.anio;
        break;
      case 'zona':
        val = w.zona;
        break;
      case 'cambio':
        val = w.cambioCategoria;
        break;
    }
    if (val !== undefined && val !== null && String(val).trim() !== '') {
      unique.add(String(val).trim());
    }
  }
  return sortOptionsForKey(key, Array.from(unique));
}

export function computeAllDynamicFilterOptions(
  wells: WellRecord[],
  filters: FilterState,
  marco: MarcoType,
  categoryMode: CategoryMode,
  soloConCambio: boolean,
  fallbackOptions?: Record<keyof FilterState, string[]>
): Record<keyof FilterState, string[]> {
  if (!wells || wells.length === 0) {
    if (fallbackOptions) {
      const sorted: Record<keyof FilterState, string[]> = { ...EMPTY_FILTERS };
      for (const spec of FILTER_FIELD_SPECS) {
        sorted[spec.key] = sortOptionsForKey(spec.key, fallbackOptions[spec.key] || []);
      }
      return sorted;
    }
    return EMPTY_FILTERS;
  }

  // Optimización O(N) en una sola pasada (ADR-038):
  // Si un pozo falla en 0 filtros activos, aporta a las 17 dimensiones;
  // si falla exactamente en 1 filtro k, aporta solo a la dimensión k (equivalente a exclude_key).
  const activeSets: Partial<Record<keyof FilterState, Set<string>>> = {};
  for (const spec of FILTER_FIELD_SPECS) {
    const arr = filters[spec.key];
    if (arr && arr.length > 0) {
      activeSets[spec.key] = new Set(arr);
    }
  }
  const activeKeys = Object.keys(activeSets) as Array<keyof FilterState>;

  const buckets: Record<keyof FilterState, Set<string>> = {
    hub: new Set(),
    tipoArea: new Set(),
    adr: new Set(),
    area: new Set(),
    fluido: new Set(),
    archivoFuente: new Set(),
    tipoInventario: new Set(),
    umrId: new Set(),
    trimestre: new Set(),
    nivel: new Set(),
    poti: new Set(),
    categoria: new Set(),
    pad: new Set(),
    pozo: new Set(),
    anio: new Set(),
    zona: new Set(),
    cambio: new Set(),
  };

  for (let i = 0; i < wells.length; i += 1) {
    const w = wells[i];
    if (soloConCambio && !resolveHasFrameworkChange(w, marco)) {
      continue;
    }

    const cat = resolveActiveCategory(w, marco, categoryMode);
    const anioStr = String(w.anio);
    const vals: Record<keyof FilterState, string | undefined> = {
      hub: w.hub,
      tipoArea: w.tipoArea,
      adr: w.adr,
      area: w.area,
      fluido: w.fluido,
      archivoFuente: w.archivoFuente,
      tipoInventario: w.tipoInventario,
      umrId: w.umrId,
      trimestre: w.trimestre,
      nivel: w.nivel,
      poti: w.poti,
      categoria: cat,
      pad: w.pad,
      pozo: w.pozoDbu,
      anio: anioStr,
      zona: w.zona,
      cambio: w.cambioCategoria,
    };

    let failedKey: keyof FilterState | null = null;
    let failCount = 0;
    for (let j = 0; j < activeKeys.length; j += 1) {
      const k = activeKeys[j];
      const set = activeSets[k]!;
      const v = vals[k];
      if (v === undefined || !set.has(v)) {
        failCount += 1;
        failedKey = k;
        if (failCount > 1) break;
      }
    }

    if (failCount === 0) {
      for (let j = 0; j < FILTER_FIELD_SPECS.length; j += 1) {
        const k = FILTER_FIELD_SPECS[j].key;
        const raw = vals[k];
        if (raw !== undefined && raw !== null) {
          const trimmed = raw.trim();
          if (trimmed !== '') buckets[k].add(trimmed);
        }
      }
    } else if (failCount === 1 && failedKey !== null) {
      const raw = vals[failedKey];
      if (raw !== undefined && raw !== null) {
        const trimmed = raw.trim();
        if (trimmed !== '') buckets[failedKey].add(trimmed);
      }
    }
  }

  const result: Record<keyof FilterState, string[]> = { ...EMPTY_FILTERS };
  for (const spec of FILTER_FIELD_SPECS) {
    result[spec.key] = sortOptionsForKey(spec.key, Array.from(buckets[spec.key]));
  }
  return result;
}

export function syncFiltersWithOptions(
  current: FilterState,
  options: Record<keyof FilterState, string[]>
): FilterState {
  const synced: FilterState = { ...current };
  let changed = false;
  for (const k of Object.keys(current) as Array<keyof FilterState>) {
    const valid = new Set(options[k] || []);
    const filtered = current[k].filter((val) => valid.has(val));
    if (filtered.length !== current[k].length) {
      synced[k] = filtered;
      changed = true;
    }
  }
  return changed ? synced : current;
}
