/**
 * Motor de dominio puro para el Resumen de Clasificación de Pozos SEC / PRMS.
 *
 * Paridad 1:1 con C:\proyectos\Inventario_Reservas:
 * - src/visualization/classification_summary.py (L1-163)
 * - src/ui/sections/classification_summary.py (L520-761)
 *
 * Referencias: ADR-036, SPEC-015.
 */

import type { CategoryMode, MarcoType, WellRecord } from './models/well';
import { normalizeFluidoForColor } from '../utils/catResColors';

export type SummaryFluid = 'Oil' | 'Gas' | 'Otros';

export interface SummaryDefinition {
  label: string;
  categories: ReadonlySet<string>;
  colorKey: string;
}

export interface NormalizedSummaryWell {
  pozoDbu: string;
  category: string;
  fluid: SummaryFluid;
}

export interface PreparedClassificationSummary {
  work: NormalizedSummaryWell[];
  upsRows: number;
  visibleFluids: SummaryFluid[];
  totalUnique: number;
  sourceColumn: string;
}

export interface SummaryTableData {
  columns: string[];
  rows: Array<{ label: string; values: number[] }>;
}

const CATEGORY_ALIASES: Record<string, string> = {
  C1P: 'C1-P',
  C2P: 'C2-P',
  C3P: 'C3-P',
  C1SD: 'C1-SD',
  C2SD: 'C2-SD',
  C3SD: 'C3-SD',
};

const FLUID_DISPLAY_ORDER: readonly SummaryFluid[] = ['Oil', 'Gas', 'Otros'];

// Conjuntos canónicos acordados en legacy (classification_summary.py:L523-526)
export const PROVED_DEVELOPED_CATS: ReadonlySet<string> = new Set([
  'CDEP',
  'CDNP',
]);
export const PROVED_UNDEVELOPED_CATS: ReadonlySet<string> = new Set(['CND']);
export const PROBABLE_CATS: ReadonlySet<string> = new Set(['PRO']);
export const POSSIBLE_CATS: ReadonlySet<string> = new Set(['POS']);

// Conjuntos PRMS (classification_summary.py:L651-737)
export const PRMS_C1_CATS: ReadonlySet<string> = new Set(['C1-P']);
export const PRMS_C2_CATS: ReadonlySet<string> = new Set(['C2-P']);
export const PRMS_C3_CATS: ReadonlySet<string> = new Set(['C3-P']);

export const PRMS_U1_CATS: ReadonlySet<string> = new Set(['U1']);
export const PRMS_U2_CATS: ReadonlySet<string> = new Set(['U2']);
export const PRMS_U3_CATS: ReadonlySet<string> = new Set(['U3']);

export const PRMS_SD1_CATS: ReadonlySet<string> = new Set(['C1-SD']);
export const PRMS_SD2_CATS: ReadonlySet<string> = new Set(['C2-SD']);
export const PRMS_SD3_CATS: ReadonlySet<string> = new Set(['C3-SD']);

export const PRMS_CONTINGENT_DETAIL_DEFS: readonly SummaryDefinition[] = [
  { label: 'C1-P', categories: PRMS_C1_CATS, colorKey: 'C1-P' },
  { label: 'C2-P', categories: PRMS_C2_CATS, colorKey: 'C2-P' },
  { label: 'C3-P', categories: PRMS_C3_CATS, colorKey: 'C3-P' },
];

export const PRMS_CONTINGENT_CUMULATIVE_DEFS: readonly SummaryDefinition[] = [
  { label: '1C', categories: PRMS_C1_CATS, colorKey: 'C1-P' },
  {
    label: '2C',
    categories: new Set(['C1-P', 'C2-P']),
    colorKey: 'C2-P',
  },
  {
    label: '3C',
    categories: new Set(['C1-P', 'C2-P', 'C3-P']),
    colorKey: 'C3-P',
  },
];

export const PRMS_PROSPECTIVE_DEFS: readonly SummaryDefinition[] = [
  { label: 'U1', categories: PRMS_U1_CATS, colorKey: 'U1' },
  { label: 'U2', categories: PRMS_U2_CATS, colorKey: 'U2' },
  { label: 'U3', categories: PRMS_U3_CATS, colorKey: 'U3' },
];

export const PRMS_OUTSIDE_DEFS: readonly SummaryDefinition[] = [
  { label: 'C1-SD', categories: PRMS_SD1_CATS, colorKey: 'C1-SD' },
  { label: 'C2-SD', categories: PRMS_SD2_CATS, colorKey: 'C2-SD' },
  { label: 'C3-SD', categories: PRMS_SD3_CATS, colorKey: 'C3-SD' },
];

export function unionSets(...sets: ReadonlySet<string>[]): Set<string> {
  const out = new Set<string>();
  for (const s of sets) {
    s.forEach((item) => out.add(item));
  }
  return out;
}

/**
 * Normaliza prefijos visuales, separadores y aliases de categorías.
 * Paridad exacta con normalize_reserve_resource_category (L25-41).
 */
export function normalizeReserveResourceCategory(
  value: string | null | undefined
): string {
  if (value === null || value === undefined) return '';
  let text = String(value).trim().toUpperCase();
  if (!text) return '';
  if (text.includes('|')) {
    text = text.split('|').pop()?.trim() ?? '';
  }
  text = text.replace(/\s+/g, '').replace(/_/g, '-');
  const compact = text.replace(/-/g, '');
  return CATEGORY_ALIASES[compact] ?? text;
}

/**
 * Devuelve el nombre canónico de la columna fuente SEC/PRMS y Nueva/Previa.
 * Paridad exacta con classification_source_column (L44-53).
 */
export function classificationSourceColumn(
  marco: MarcoType,
  categoryMode: CategoryMode
): string {
  const fw = String(marco || 'SEC').trim().toUpperCase();
  const moment = String(categoryMode || 'NUEVA').trim().toUpperCase();
  if (fw === 'PRMS') {
    return moment === 'PREVIA' ? 'CatRes_PRMS_Previa' : 'CatRes_PRMS_Nueva';
  }
  return moment === 'PREVIA' ? 'CatRes_Previa' : 'CatRes_Nueva';
}

function readRawCategory(
  well: WellRecord,
  marco: MarcoType,
  categoryMode: CategoryMode
): string {
  if (marco === 'PRMS') {
    return categoryMode === 'PREVIA' ? well.catPrmsPrevia : well.catPrmsNueva;
  }
  return categoryMode === 'PREVIA' ? well.catSecPrevia : well.catSecNueva;
}

function resolveSummaryFluid(rawFluid: string | null | undefined): SummaryFluid {
  const raw = String(rawFluid ?? '').trim();
  if (!raw) return 'Oil';
  return normalizeFluidoForColor(raw);
}

/**
 * Prepara filas normalizadas sin UPS, conteo de filas UPS excluidas, fluidos visibles
 * y total de pozos únicos (nunique sobre Pozo DBU no vacío).
 * Paridad exacta con prepare_classification_summary_data (L98-163).
 */
export function prepareClassificationSummaryData(
  wells: WellRecord[],
  marco: MarcoType,
  categoryMode: CategoryMode
): PreparedClassificationSummary {
  const sourceColumn = classificationSourceColumn(marco, categoryMode);
  const work: NormalizedSummaryWell[] = [];
  const presentFluids = new Set<SummaryFluid>();
  const uniqueDbu = new Set<string>();
  let upsRows = 0;

  for (let i = 0; i < wells.length; i += 1) {
    const w = wells[i];
    const cat = normalizeReserveResourceCategory(
      readRawCategory(w, marco, categoryMode)
    );
    if (cat === 'UPS') {
      upsRows += 1;
      continue;
    }
    const fluid = resolveSummaryFluid(w.fluido);
    const pozoDbu = String(w.pozoDbu ?? '').trim();
    work.push({ pozoDbu, category: cat, fluid });
    presentFluids.add(fluid);
    if (pozoDbu) {
      uniqueDbu.add(pozoDbu);
    }
  }

  const visibleFluids = FLUID_DISPLAY_ORDER.filter((f) => presentFluids.has(f));

  return {
    work,
    upsRows,
    visibleFluids,
    totalUnique: uniqueDbu.size,
    sourceColumn,
  };
}

/**
 * Cuenta pozos DBU únicos no vacíos para las categorías indicadas y fluido opcional.
 * Paridad exacta con summary_unique_count (L56-73).
 */
export function summaryUniqueCount(
  work: readonly NormalizedSummaryWell[],
  categories: ReadonlySet<string>,
  fluid?: SummaryFluid
): number {
  if (work.length === 0 || categories.size === 0) return 0;
  const unique = new Set<string>();
  for (let i = 0; i < work.length; i += 1) {
    const row = work[i];
    if (fluid !== undefined && row.fluid !== fluid) continue;
    if (!categories.has(row.category)) continue;
    if (row.pozoDbu) {
      unique.add(row.pozoDbu);
    }
  }
  return unique.size;
}

/**
 * Construye tabla corporativa de resumen:
 * Clasificación | N° de Pozos | Oil · N° de Pozos | Gas · N° de Pozos
 * Paridad exacta con build_summary_table (L76-95).
 */
export function buildSummaryTable(
  work: readonly NormalizedSummaryWell[],
  definitions: readonly SummaryDefinition[],
  visibleFluids: readonly SummaryFluid[]
): SummaryTableData {
  const columns = [
    'Clasificación',
    'N° de Pozos',
    ...visibleFluids.map((f) => `${f} · N° de Pozos`),
  ];

  const rows = definitions.map((def) => {
    const total = summaryUniqueCount(work, def.categories);
    const fluidValues = visibleFluids.map((f) =>
      summaryUniqueCount(work, def.categories, f)
    );
    return {
      label: def.label,
      values: [total, ...fluidValues],
    };
  });

  return { columns, rows };
}

/**
 * Construye definiciones compactas, abiertas y acumulativas (1P/2P/3P) para Reservas.
 */
export function buildReserveDefinitions(includeProvedDeveloped: boolean): {
  provedTotal: Set<string>;
  compact: SummaryDefinition[];
  open: SummaryDefinition[];
  cumulative: SummaryDefinition[];
  classifiedBase: Set<string>;
} {
  const provedTotal = includeProvedDeveloped
    ? unionSets(PROVED_UNDEVELOPED_CATS, PROVED_DEVELOPED_CATS)
    : new Set(PROVED_UNDEVELOPED_CATS);

  const compact: SummaryDefinition[] = [
    { label: 'Probadas', categories: provedTotal, colorKey: 'PD' },
    { label: 'Probables', categories: PROBABLE_CATS, colorKey: 'PRO' },
    { label: 'Posibles', categories: POSSIBLE_CATS, colorKey: 'POS' },
  ];

  const open: SummaryDefinition[] = [];
  if (includeProvedDeveloped) {
    open.push({
      label: 'Probadas desarrolladas',
      categories: PROVED_DEVELOPED_CATS,
      colorKey: 'PD',
    });
  }
  open.push(
    {
      label: 'Probadas no desarrolladas',
      categories: PROVED_UNDEVELOPED_CATS,
      colorKey: 'PND',
    },
    { label: 'Probables', categories: PROBABLE_CATS, colorKey: 'PRO' },
    { label: 'Posibles', categories: POSSIBLE_CATS, colorKey: 'POS' }
  );

  const cumulative: SummaryDefinition[] = [
    { label: '1P', categories: provedTotal, colorKey: 'PD' },
    {
      label: '2P',
      categories: unionSets(provedTotal, PROBABLE_CATS),
      colorKey: 'PRO',
    },
    {
      label: '3P',
      categories: unionSets(provedTotal, PROBABLE_CATS, POSSIBLE_CATS),
      colorKey: 'POS',
    },
  ];

  const classifiedBase = unionSets(provedTotal, PROBABLE_CATS, POSSIBLE_CATS);

  return { provedTotal, compact, open, cumulative, classifiedBase };
}

/**
 * Construye la tabla de categorías no clasificadas (app.py / classification_summary.py:L739-761).
 */
export function buildUnclassifiedTable(
  work: readonly NormalizedSummaryWell[],
  classifiedCategories: ReadonlySet<string>,
  visibleFluids: readonly SummaryFluid[]
): SummaryTableData {
  const unclassifiedSet = new Set<string>();
  for (let i = 0; i < work.length; i += 1) {
    const cat = work[i].category;
    if (cat && !classifiedCategories.has(cat)) {
      unclassifiedSet.add(cat);
    }
  }

  const sortedCats = Array.from(unclassifiedSet).sort((a, b) =>
    a.localeCompare(b, 'es')
  );
  const columns = ['Categoría', 'Total', ...visibleFluids];

  const rows = sortedCats.map((cat) => {
    const singleSet = new Set([cat]);
    const total = summaryUniqueCount(work, singleSet);
    const fluidValues = visibleFluids.map((f) =>
      summaryUniqueCount(work, singleSet, f)
    );
    return {
      label: cat,
      values: [total, ...fluidValues],
    };
  });

  return { columns, rows };
}

/**
 * Conjunto total de categorías clasificadas para el marco indicado.
 */
export function getAllClassifiedCategories(
  marco: MarcoType,
  reserveClassifiedBase: ReadonlySet<string>
): Set<string> {
  if (marco !== 'PRMS') {
    return new Set(reserveClassifiedBase);
  }
  return unionSets(
    reserveClassifiedBase,
    PRMS_C1_CATS,
    PRMS_C2_CATS,
    PRMS_C3_CATS,
    PRMS_U1_CATS,
    PRMS_U2_CATS,
    PRMS_U3_CATS,
    PRMS_SD1_CATS,
    PRMS_SD2_CATS,
    PRMS_SD3_CATS
  );
}
