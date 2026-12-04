/**
 * Motor de dominio puro para Actividad por Año (Oil / Gas) y Detalle por Categoría.
 *
 * Paridad 1:1 con C:\proyectos\Inventario_Reservas\app.py:
 * - _exclude_ups_from_mapeo (L15059-15094)
 * - _build_activity_by_year_figure (L5348-5699)
 * - _build_double_entry_legend_dataframe (L4741-4854)
 * - _format_int_comma (L1790-1800)
 *
 * Referencias: ADR-035, SPEC-014.
 */

import type { MarcoType, WellRecord } from './models/well';
import {
  getCatResColor,
  normalizeFluidoForColor,
  sortCatResKeys,
} from '../utils/catResColors';

export type ActivityFluid = 'Oil' | 'Gas';

export interface ActivityYearRow {
  year: number;
  counts: Record<string, number>;
  total: number;
}

export interface FluidActivityDataset {
  fluid: ActivityFluid;
  marco: MarcoType;
  /** Cantidad de filas del fluido luego de excluir UPS (antes de filtrar por Año válido). */
  fluidWellCount: number;
  years: number[];
  categories: string[];
  rows: ActivityYearRow[];
  categoryTotals: Record<string, number>;
  grandTotal: number;
  maxYearTotal: number;
  colorByCategory: Record<string, string>;
}

const UPS_PATTERN = /^(OIL|GAS)\s*\|\s*UPS$/;

/**
 * Formatea enteros con separador de miles coma (ej. 1234 -> "1,234").
 * Paridad exacta con _format_int_comma en app.py:L1790-1800.
 */
export function formatIntComma(value: number): string {
  if (!Number.isFinite(value)) return '';
  const rounded = Math.round(value);
  return String(rounded).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
}

/**
 * Devuelve la Categoría Nueva del marco activo (siempre Nueva, igual que app.py:L5382 y L4601).
 */
export function resolveActivityNewCategory(
  well: WellRecord,
  marco: MarcoType
): string {
  const raw = (marco === 'PRMS' ? well.catPrmsNueva : well.catSecNueva) ?? '';
  const trimmed = String(raw).trim();
  if (!trimmed) return '(vacío)';
  const pipeIdx = trimmed.indexOf('|');
  if (pipeIdx !== -1) {
    const afterPipe = trimmed.slice(pipeIdx + 1).trim();
    return afterPipe || '(vacío)';
  }
  return trimmed;
}

/**
 * Excluye pozos cuya Categoría Nueva activa sea UPS (o "Oil | UPS" / "Gas | UPS").
 * Paridad exacta con _exclude_ups_from_mapeo en app.py:L15059-15094.
 */
export function excludeUpsForMapeo(
  wells: WellRecord[],
  marco: MarcoType
): WellRecord[] {
  return wells.filter((w) => {
    const raw = (marco === 'PRMS' ? w.catPrmsNueva : w.catSecNueva) ?? '';
    const key = String(raw).trim().toUpperCase();
    if (key === 'UPS' || UPS_PATTERN.test(key)) {
      return false;
    }
    return true;
  });
}

/**
 * Resuelve el Año numérico válido del pozo o null si no tiene año asignado.
 */
export function resolveValidWellYear(well: WellRecord): number | null {
  const raw = well.anioReal !== undefined ? well.anioReal : well.anio;
  if (raw === null || raw === undefined) return null;
  const num = Number(raw);
  if (!Number.isFinite(num) || num <= 0) return null;
  return Math.trunc(num);
}

/**
 * Predicado de pozo con cambio de categoría consistente con MapeoTab / MapLegendPanel.
 */
export function isWellWithCategoryChange(well: WellRecord): boolean {
  const txt = String(well.cambioCategoria ?? '').trim();
  return txt.length > 0 && txt.toLowerCase() !== 'sin cambio';
}

/**
 * Construye el dataset agregado por Año y Categoría Nueva para un fluido (Oil o Gas),
 * deduplicando estrictamente por Pozo DBU (nunique) y ordenando por CAT_RES_ORDER.
 */
export function buildFluidActivityDataset(
  wells: WellRecord[],
  marco: MarcoType,
  fluid: ActivityFluid,
  options?: {
    soloConCambio?: boolean;
    alreadyExcludedUps?: boolean;
  }
): FluidActivityDataset {
  const visible = options?.alreadyExcludedUps
    ? wells
    : excludeUpsForMapeo(wells, marco);

  const fluidWells = visible.filter(
    (w) => normalizeFluidoForColor(w.fluido) === fluid
  );

  const scopedWells = options?.soloConCambio
    ? fluidWells.filter(isWellWithCategoryChange)
    : fluidWells;

  // Mapa Año -> Categoría -> Set de Pozo DBU únicos (nunique)
  const matrixSets = new Map<number, Map<string, Set<string>>>();
  const catSet = new Set<string>();
  const yearSet = new Set<number>();

  for (let i = 0; i < scopedWells.length; i += 1) {
    const w = scopedWells[i];
    const yr = resolveValidWellYear(w);
    if (yr === null) continue;

    const cat = resolveActivityNewCategory(w, marco);
    const dbu = String(w.pozoDbu ?? '').trim() || `__row_${i}`;

    yearSet.add(yr);
    catSet.add(cat);

    let byCat = matrixSets.get(yr);
    if (!byCat) {
      byCat = new Map<string, Set<string>>();
      matrixSets.set(yr, byCat);
    }
    let dbuSet = byCat.get(cat);
    if (!dbuSet) {
      dbuSet = new Set<string>();
      byCat.set(cat, dbuSet);
    }
    dbuSet.add(dbu);
  }

  const years = Array.from(yearSet).sort((a, b) => a - b);
  const categories = sortCatResKeys(Array.from(catSet));

  const categoryTotals: Record<string, number> = {};
  const colorByCategory: Record<string, string> = {};
  for (const cat of categories) {
    categoryTotals[cat] = 0;
    colorByCategory[cat] = getCatResColor(cat, fluid);
  }

  let grandTotal = 0;
  let maxYearTotal = 0;

  const rows: ActivityYearRow[] = years.map((yr) => {
    const byCat = matrixSets.get(yr);
    const counts: Record<string, number> = {};
    let rowTotal = 0;
    for (const cat of categories) {
      const n = byCat?.get(cat)?.size ?? 0;
      counts[cat] = n;
      rowTotal += n;
      categoryTotals[cat] += n;
    }
    grandTotal += rowTotal;
    if (rowTotal > maxYearTotal) maxYearTotal = rowTotal;
    return { year: yr, counts, total: rowTotal };
  });

  return {
    fluid,
    marco,
    fluidWellCount: fluidWells.length,
    years,
    categories,
    rows,
    categoryTotals,
    grandTotal,
    maxYearTotal,
    colorByCategory,
  };
}
