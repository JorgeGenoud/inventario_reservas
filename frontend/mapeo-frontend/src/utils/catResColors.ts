import { CategoryMode, ColorMode, MarcoType, WellRecord } from '../data/mockData';
import { resolveActiveCategory } from '../domain/viewProjection';
import {
  CAT_RES_COLORS_GAS_LEGACY,
  CAT_RES_COLORS_OIL_LEGACY,
  CHART_BASE_COLORS,
  ENHANCED_FALLBACK_COLORS,
  LANDING_COLORS_BASE,
  LANDING_FALLBACK_COLORS,
  NIVEL_COLOR_MAP,
  normalizeNivelColorKey,
} from '../theme/chartPalettes';

export const CAT_RES_ORDER: string[] = [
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

export const CAT_RES_COLORS_OIL: Record<string, string> = { ...CAT_RES_COLORS_OIL_LEGACY };

export const CAT_RES_COLORS_GAS: Record<string, string> = { ...CAT_RES_COLORS_GAS_LEGACY };

export const LANDING_COLORS_MAP: Record<string, string> = {
  ...LANDING_COLORS_BASE,
  ...NIVEL_COLOR_MAP,
};

export const FALLBACK_PALETTE: string[] = [...ENHANCED_FALLBACK_COLORS];

export const CAT_RES_UNKNOWN_COLOR = CHART_BASE_COLORS.unknown;

export function normalizeFluidoForColor(fluido: string | null | undefined): 'Oil' | 'Gas' {
  const txt = String(fluido ?? '').trim().toUpperCase();
  return txt.includes('GAS') ? 'Gas' : 'Oil';
}

export function buildCatResFluidKey(fluido: string | null | undefined, cat: string | null | undefined): string {
  const cleanCat = String(cat ?? '').trim() || '(vacío)';
  const fluidNorm = normalizeFluidoForColor(fluido);
  return `${fluidNorm} | ${cleanCat}`;
}

export function splitCatResFluidKey(key: string): { fluid: 'Oil' | 'Gas' | null; cat: string } {
  const idx = key.indexOf('|');
  if (idx === -1) return { fluid: null, cat: key.trim() };
  const left = key.slice(0, idx).trim();
  const right = key.slice(idx + 1).trim();
  return {
    fluid: left === 'Gas' ? 'Gas' : left === 'Oil' ? 'Oil' : null,
    cat: right,
  };
}

export function getCatResOrderIndex(catOrKey: string): number {
  const { cat } = splitCatResFluidKey(catOrKey);
  const idx = CAT_RES_ORDER.indexOf(cat);
  return idx === -1 ? 999 : idx;
}

export function sortCatResKeys(keys: string[]): string[] {
  return [...keys].sort((a, b) => {
    const ia = getCatResOrderIndex(a);
    const ib = getCatResOrderIndex(b);
    if (ia !== ib) return ia - ib;
    return a.localeCompare(b, 'es');
  });
}

export function getCatResColor(key: string, fluidHint?: 'Oil' | 'Gas'): string {
  const parsed = splitCatResFluidKey(key);
  const fluid = parsed.fluid ?? fluidHint ?? 'Oil';
  const cat = parsed.cat;
  if (fluid === 'Gas') {
    return CAT_RES_COLORS_GAS[cat] ?? CAT_RES_COLORS_OIL[cat] ?? CAT_RES_UNKNOWN_COLOR;
  }
  return CAT_RES_COLORS_OIL[cat] ?? CAT_RES_UNKNOWN_COLOR;
}

export function getWellCategoryActive(w: WellRecord, marco: MarcoType, catMode: CategoryMode): string {
  return resolveActiveCategory(w, marco, catMode);
}

export function getWellMapColorKey(
  w: WellRecord,
  colorMode: ColorMode,
  marco: MarcoType,
  catMode: CategoryMode
): string {
  switch (colorMode) {
    case 'CAT_RES':
      return buildCatResFluidKey(w.fluido, getWellCategoryActive(w, marco, catMode));
    case 'LANDING':
      return w.nivel || '(vacío)';
    case 'AREA':
      return w.area || '(vacío)';
    case 'POTI':
      return w.poti || '(vacío)';
    case 'AÑO':
      return w.anioReal !== undefined ? (w.anioReal === null ? '(vacío)' : String(w.anioReal)) : String(w.anio || '(vacío)');
  }
}

export function buildColorMapForKeys(keys: string[], colorMode: ColorMode): Record<string, string> {
  const unique = Array.from(new Set(keys.map((k) => String(k).trim() || '(vacío)')));
  const map: Record<string, string> = {};
  let fallbackIdx = 0;

  for (const key of unique) {
    if (colorMode === 'CAT_RES') {
      map[key] = getCatResColor(key);
    } else if (colorMode === 'LANDING') {
      const normNivel = normalizeNivelColorKey(key);
      if (NIVEL_COLOR_MAP[normNivel]) {
        map[key] = NIVEL_COLOR_MAP[normNivel];
      } else if (LANDING_COLORS_BASE[key]) {
        map[key] = LANDING_COLORS_BASE[key];
      } else {
        map[key] = LANDING_FALLBACK_COLORS[fallbackIdx % LANDING_FALLBACK_COLORS.length];
        fallbackIdx += 1;
      }
    } else {
      map[key] = FALLBACK_PALETTE[fallbackIdx % FALLBACK_PALETTE.length];
      fallbackIdx += 1;
    }
  }
  return map;
}
