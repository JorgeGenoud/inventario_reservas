import type {
  CategoryMode,
  ColorMode,
  LabelMode,
  MarcoType,
  WellRecord,
} from './models/well';

export type ColorGroupStrategy = (
  well: WellRecord,
  marco: MarcoType,
  categoryMode: CategoryMode
) => string;

export type LabelTextStrategy = (well: WellRecord) => string;

export function resolveActiveCategory(
  well: WellRecord,
  marco: MarcoType,
  categoryMode: CategoryMode
): string {
  if (marco === 'PRMS') {
    return (
      (categoryMode === 'NUEVA' ? well.catPrmsNueva : well.catPrmsPrevia) || ''
    ).trim();
  }
  return (
    (categoryMode === 'NUEVA' ? well.catSecNueva : well.catSecPrevia) || ''
  ).trim();
}

const COLOR_STRATEGIES: Record<ColorMode, ColorGroupStrategy> = {
  CAT_RES: (well, marco, categoryMode) =>
    resolveActiveCategory(well, marco, categoryMode) || 'SIN CATEGORÍA',
  LANDING: (well) => (well.nivel || '').trim() || 'SIN LANDING',
  AREA: (well) => (well.area || '').trim() || 'SIN ÁREA',
  POTI: (well) => (well.poti || '').trim() || 'SIN POTI',
  'AÑO': (well) => (well.anio ? String(well.anio) : 'SIN AÑO'),
};

const LABEL_STRATEGIES: Record<LabelMode, LabelTextStrategy> = {
  PAD: (well) => (well.pad || '').trim(),
  POZO: (well) => (well.pozoDbu || '').trim(),
  NINGUNA: () => '',
};

export function resolveColorGroup(
  well: WellRecord,
  colorMode: ColorMode,
  marco: MarcoType,
  categoryMode: CategoryMode
): string {
  return COLOR_STRATEGIES[colorMode](well, marco, categoryMode);
}

export function resolveLabelText(well: WellRecord, labelMode: LabelMode): string {
  return LABEL_STRATEGIES[labelMode](well);
}

export function resolveHasFrameworkChange(
  well: WellRecord,
  marco: MarcoType
): boolean {
  if (marco === 'PRMS') {
    return (well.catPrmsPrevia || '').trim() !== (well.catPrmsNueva || '').trim();
  }
  return (well.catSecPrevia || '').trim() !== (well.catSecNueva || '').trim();
}
