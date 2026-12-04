export type MarcoType = 'SEC' | 'PRMS';
export type CategoryMode = 'NUEVA' | 'PREVIA';
export type ColorMode = 'CAT_RES' | 'LANDING' | 'AREA' | 'POTI' | 'AÑO';
export type LabelMode = 'PAD' | 'POZO' | 'NINGUNA';

export interface WellRecord {
  pozoDbu: string;
  pad: string;
  hub: string;
  tipoArea: string;
  adr: string;
  area: string;
  fluido: 'Oil' | 'Gas';
  archivoFuente: string;
  tipoInventario: string;
  umrId: string;
  trimestre: string;
  nivel: string;
  poti: string;
  catSecNueva: string;
  catSecPrevia: string;
  catPrmsNueva: string;
  catPrmsPrevia: string;
  anio: number;
  zona: string;
  cambioCategoria: string;
  long: number;
  eurOilKbbl: number;
  eurGasMm3: number;
  gor: number;
  enPa: boolean;
  anomaliaQaqc: string | null;
  // Coordenadas Gauss-Krüger simplificadas (normalizadas para el viewport del mapa)
  xBoca: number;
  yBoca: number;
  xLp: number;
  yLp: number;
  xEp: number;
  yEp: number;
}

export const CATEGORY_COLORS: Record<string, string> = {
  PD: '#1B5E20',
  PDNP: '#2E7D32',
  PND: '#4CAF50',
  PRO: '#F59E0B',
  POS: '#EF4444',
  'C1-P': '#8D6E63',
  'C2-P': '#A1887F',
  'C3-P': '#BCAAA4',
  U1: '#6366F1',
  U2: '#818CF8',
};

export const LANDING_COLORS: Record<string, string> = {
  Cocina: '#0F766E',
  'Orgánico Inferior': '#156082',
  'Orgánico Medio': '#2563EB',
  'Orgánico Superior': '#7C3AED',
  Berriasiano: '#D97706',
};

export const AREA_COLORS: Record<string, string> = {
  'Loma Campana': '#156082',
  'La Amarga Chica': '#0D9488',
  'Bandurria Sur': '#D97706',
  'Aguada del Chañar': '#7C3AED',
};

export const POTI_COLORS: Record<string, string> = {
  'PT-LC-OIL-01': '#156082',
  'PT-ACH-OIL-02': '#0D9488',
  'PT-BS-OIL-03': '#D97706',
  'PT-ADC-GAS-01': '#DC2626',
};

export const YEAR_COLORS: Record<string, string> = {
  '2024': '#1D4ED8',
  '2025': '#0D9488',
  '2026': '#156082',
  '2027': '#D97706',
  '2028': '#7C3AED',
};

export const NIVEL_ORDER = [
  'Berriasiano',
  'Orgánico Superior',
  'Orgánico Medio',
  'Orgánico Inferior',
  'Cocina',
];

export const MOCK_WELLS: WellRecord[] = [
  // Loma Campana (Oil)
  {
    pozoDbu: 'LC-101H', pad: 'PAD-LC-10', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Norte', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Orgánico Inferior', poti: 'PT-LC-OIL-01', catSecNueva: 'PD', catSecPrevia: 'PD', catPrmsNueva: 'PD', catPrmsPrevia: 'PD',
    anio: 2024, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 2850, eurOilKbbl: 740, eurGasMm3: 85, gor: 115, enPa: true, anomaliaQaqc: null,
    xBoca: 180, yBoca: 160, xLp: 205, yLp: 175, xEp: 310, yEp: 182,
  },
  {
    pozoDbu: 'LC-102H', pad: 'PAD-LC-10', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Norte', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Orgánico Medio', poti: 'PT-LC-OIL-01', catSecNueva: 'PD', catSecPrevia: 'PND', catPrmsNueva: 'PD', catPrmsPrevia: 'PND',
    anio: 2024, zona: 'Zona A', cambioCategoria: 'PND → PD', long: 2920, eurOilKbbl: 780, eurGasMm3: 90, gor: 118, enPa: true, anomaliaQaqc: null,
    xBoca: 180, yBoca: 160, xLp: 205, yLp: 195, xEp: 315, yEp: 202,
  },
  {
    pozoDbu: 'LC-103H', pad: 'PAD-LC-10', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Norte', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Cocina', poti: 'PT-LC-OIL-01', catSecNueva: 'PND', catSecPrevia: 'PND', catPrmsNueva: 'PND', catPrmsPrevia: 'PND',
    anio: 2025, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 3000, eurOilKbbl: 810, eurGasMm3: 95, gor: 120, enPa: true, anomaliaQaqc: null,
    xBoca: 180, yBoca: 160, xLp: 205, yLp: 215, xEp: 320, yEp: 222,
  },
  {
    pozoDbu: 'LC-201H', pad: 'PAD-LC-20', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Sur', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Orgánico Inferior', poti: 'PT-LC-OIL-01', catSecNueva: 'PND', catSecPrevia: 'PRO', catPrmsNueva: 'PND', catPrmsPrevia: 'PRO',
    anio: 2026, zona: 'Zona B', cambioCategoria: 'PRO → PND', long: 3100, eurOilKbbl: 760, eurGasMm3: 88, gor: 116, enPa: true, anomaliaQaqc: null,
    xBoca: 230, yBoca: 270, xLp: 255, yLp: 285, xEp: 365, yEp: 292,
  },
  {
    pozoDbu: 'LC-202H', pad: 'PAD-LC-20', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Sur', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Orgánico Superior', poti: 'PT-LC-OIL-01', catSecNueva: 'PRO', catSecPrevia: 'PRO', catPrmsNueva: 'PRO', catPrmsPrevia: 'PRO',
    anio: 2027, zona: 'Zona B', cambioCategoria: 'Sin cambio', long: 3050, eurOilKbbl: 690, eurGasMm3: 78, gor: 112, enPa: false, anomaliaQaqc: null,
    xBoca: 230, yBoca: 270, xLp: 255, yLp: 305, xEp: 360, yEp: 312,
  },
  {
    pozoDbu: 'LC-203H', pad: 'PAD-LC-20', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'LC-Sur', area: 'Loma Campana',
    fluido: 'Oil', archivoFuente: 'Inv_LC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-01', trimestre: '4Q25',
    nivel: 'Cocina', poti: 'PT-LC-OIL-01', catSecNueva: 'POS', catSecPrevia: 'C1-P', catPrmsNueva: 'C1-P', catPrmsPrevia: 'C1-P',
    anio: 2028, zona: 'Zona C', cambioCategoria: 'C1-P → POS', long: 3200, eurOilKbbl: 650, eurGasMm3: 70, gor: 108, enPa: false, anomaliaQaqc: 'Verificación de Coordenadas en Y',
    xBoca: 230, yBoca: 270, xLp: 255, yLp: 325, xEp: 375, yEp: 332,
  },
  // La Amarga Chica (Oil)
  {
    pozoDbu: 'ACH-301H', pad: 'PAD-ACH-30', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'ACH-Centro', area: 'La Amarga Chica',
    fluido: 'Oil', archivoFuente: 'Inv_ACH_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-02', trimestre: '4Q25',
    nivel: 'Orgánico Inferior', poti: 'PT-ACH-OIL-02', catSecNueva: 'PD', catSecPrevia: 'PD', catPrmsNueva: 'PD', catPrmsPrevia: 'PD',
    anio: 2024, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 2950, eurOilKbbl: 820, eurGasMm3: 105, gor: 128, enPa: true, anomaliaQaqc: null,
    xBoca: 450, yBoca: 130, xLp: 470, yLp: 148, xEp: 585, yEp: 155,
  },
  {
    pozoDbu: 'ACH-302H', pad: 'PAD-ACH-30', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'ACH-Centro', area: 'La Amarga Chica',
    fluido: 'Oil', archivoFuente: 'Inv_ACH_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-02', trimestre: '4Q25',
    nivel: 'Orgánico Medio', poti: 'PT-ACH-OIL-02', catSecNueva: 'PDNP', catSecPrevia: 'PND', catPrmsNueva: 'PDNP', catPrmsPrevia: 'PND',
    anio: 2025, zona: 'Zona A', cambioCategoria: 'PND → PDNP', long: 3020, eurOilKbbl: 790, eurGasMm3: 102, gor: 129, enPa: true, anomaliaQaqc: null,
    xBoca: 450, yBoca: 130, xLp: 470, yLp: 168, xEp: 590, yEp: 175,
  },
  {
    pozoDbu: 'ACH-303H', pad: 'PAD-ACH-30', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'ACH-Centro', area: 'La Amarga Chica',
    fluido: 'Oil', archivoFuente: 'Inv_ACH_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-02', trimestre: '4Q25',
    nivel: 'Cocina', poti: 'PT-ACH-OIL-02', catSecNueva: 'PND', catSecPrevia: 'PND', catPrmsNueva: 'PND', catPrmsPrevia: 'PND',
    anio: 2026, zona: 'Zona B', cambioCategoria: 'Sin cambio', long: 3150, eurOilKbbl: 840, eurGasMm3: 110, gor: 131, enPa: true, anomaliaQaqc: null,
    xBoca: 450, yBoca: 130, xLp: 470, yLp: 188, xEp: 600, yEp: 195,
  },
  {
    pozoDbu: 'ACH-401H', pad: 'PAD-ACH-40', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'ACH-Este', area: 'La Amarga Chica',
    fluido: 'Oil', archivoFuente: 'Inv_ACH_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-02', trimestre: '4Q25',
    nivel: 'Orgánico Superior', poti: 'PT-ACH-OIL-02', catSecNueva: 'PRO', catSecPrevia: 'PRO', catPrmsNueva: 'C1-P', catPrmsPrevia: 'C1-P',
    anio: 2027, zona: 'Zona B', cambioCategoria: 'Sin cambio', long: 3200, eurOilKbbl: 710, eurGasMm3: 92, gor: 130, enPa: false, anomaliaQaqc: null,
    xBoca: 510, yBoca: 230, xLp: 530, yLp: 245, xEp: 650, yEp: 252,
  },
  // Bandurria Sur (Oil)
  {
    pozoDbu: 'BS-501H', pad: 'PAD-BS-50', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'BS-Oeste', area: 'Bandurria Sur',
    fluido: 'Oil', archivoFuente: 'Inv_BS_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-03', trimestre: '4Q25',
    nivel: 'Orgánico Inferior', poti: 'PT-BS-OIL-03', catSecNueva: 'PD', catSecPrevia: 'PD', catPrmsNueva: 'PD', catPrmsPrevia: 'PD',
    anio: 2024, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 2800, eurOilKbbl: 775, eurGasMm3: 95, gor: 122, enPa: true, anomaliaQaqc: null,
    xBoca: 330, yBoca: 365, xLp: 355, yLp: 380, xEp: 465, yEp: 388,
  },
  {
    pozoDbu: 'BS-502H', pad: 'PAD-BS-50', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'BS-Oeste', area: 'Bandurria Sur',
    fluido: 'Oil', archivoFuente: 'Inv_BS_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-03', trimestre: '4Q25',
    nivel: 'Cocina', poti: 'PT-BS-OIL-03', catSecNueva: 'PND', catSecPrevia: 'PND', catPrmsNueva: 'PND', catPrmsPrevia: 'PND',
    anio: 2025, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 2980, eurOilKbbl: 805, eurGasMm3: 98, gor: 121, enPa: true, anomaliaQaqc: null,
    xBoca: 330, yBoca: 365, xLp: 355, yLp: 400, xEp: 475, yEp: 408,
  },
  {
    pozoDbu: 'BS-503H', pad: 'PAD-BS-50', hub: 'HUB OIL', tipoArea: 'NOC', adr: 'BS-Oeste', area: 'Bandurria Sur',
    fluido: 'Oil', archivoFuente: 'Inv_BS_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-03', trimestre: '4Q25',
    nivel: 'Berriasiano', poti: 'PT-BS-OIL-03', catSecNueva: 'POS', catSecPrevia: 'POS', catPrmsNueva: 'C2-P', catPrmsPrevia: 'C2-P',
    anio: 2028, zona: 'Zona C', cambioCategoria: 'Sin cambio', long: 3120, eurOilKbbl: 620, eurGasMm3: 75, gor: 120, enPa: false, anomaliaQaqc: 'Posibles anomalías en EUR',
    xBoca: 330, yBoca: 365, xLp: 355, yLp: 420, xEp: 480, yEp: 428,
  },
  // Aguada del Chañar (Gas)
  {
    pozoDbu: 'ADC-601H', pad: 'PAD-ADC-60', hub: 'HUB GAS', tipoArea: 'NOC', adr: 'ADC-Norte', area: 'Aguada del Chañar',
    fluido: 'Gas', archivoFuente: 'Inv_ADC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-04', trimestre: '4Q25',
    nivel: 'Cocina', poti: 'PT-ADC-GAS-01', catSecNueva: 'PD', catSecPrevia: 'PD', catPrmsNueva: 'PD', catPrmsPrevia: 'PD',
    anio: 2024, zona: 'Zona A', cambioCategoria: 'Sin cambio', long: 3100, eurOilKbbl: 120, eurGasMm3: 320, gor: 2660, enPa: true, anomaliaQaqc: null,
    xBoca: 630, yBoca: 320, xLp: 655, yLp: 338, xEp: 780, yEp: 344,
  },
  {
    pozoDbu: 'ADC-602H', pad: 'PAD-ADC-60', hub: 'HUB GAS', tipoArea: 'NOC', adr: 'ADC-Norte', area: 'Aguada del Chañar',
    fluido: 'Gas', archivoFuente: 'Inv_ADC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-04', trimestre: '4Q25',
    nivel: 'Orgánico Inferior', poti: 'PT-ADC-GAS-01', catSecNueva: 'PND', catSecPrevia: 'PRO', catPrmsNueva: 'PND', catPrmsPrevia: 'PRO',
    anio: 2026, zona: 'Zona B', cambioCategoria: 'PRO → PND', long: 3250, eurOilKbbl: 115, eurGasMm3: 345, gor: 3000, enPa: true, anomaliaQaqc: null,
    xBoca: 630, yBoca: 320, xLp: 655, yLp: 358, xEp: 790, yEp: 364,
  },
  {
    pozoDbu: 'ADC-603H', pad: 'PAD-ADC-60', hub: 'HUB GAS', tipoArea: 'NOC', adr: 'ADC-Norte', area: 'Aguada del Chañar',
    fluido: 'Gas', archivoFuente: 'Inv_ADC_4Q25.xlsx', tipoInventario: 'Oficial', umrId: 'UMR-04', trimestre: '4Q25',
    nivel: 'Orgánico Medio', poti: 'PT-ADC-GAS-01', catSecNueva: 'PRO', catSecPrevia: 'PRO', catPrmsNueva: 'U1', catPrmsPrevia: 'U1',
    anio: 2027, zona: 'Zona B', cambioCategoria: 'Sin cambio', long: 3300, eurOilKbbl: 105, eurGasMm3: 295, gor: 2810, enPa: false, anomaliaQaqc: null,
    xBoca: 630, yBoca: 320, xLp: 655, yLp: 378, xEp: 795, yEp: 384,
  },
];

export const KMZ_POLYGONS = [
  { name: 'Loma Campana', adr: 'LC-Norte / LC-Sur', points: '140,120 400,120 400,345 140,345', labelX: 270, labelY: 145 },
  { name: 'La Amarga Chica', adr: 'ACH-Centro / Este', points: '420,95 680,95 680,280 420,280', labelX: 550, labelY: 115 },
  { name: 'Bandurria Sur', adr: 'BS-Oeste', points: '295,348 530,348 530,460 295,460', labelX: 410, labelY: 365 },
  { name: 'Aguada del Chañar', adr: 'ADC-Norte', points: '590,295 830,295 830,435 590,435', labelX: 710, labelY: 315 },
];

export const TYPE_WELL_CURVES = [
  {
    name: 'PT-LC-OIL-01',
    area: 'Loma Campana',
    fluido: 'Oil',
    qi: 195,
    b: 1.15,
    dei: '72%',
    eurOilKbbl: 765,
    eurGasMm3: 89,
    months: [195, 162, 138, 118, 102, 89, 79, 70, 63, 57, 52, 48],
  },
  {
    name: 'PT-ACH-OIL-02',
    area: 'La Amarga Chica',
    fluido: 'Oil',
    qi: 210,
    b: 1.2,
    dei: '70%',
    eurOilKbbl: 810,
    eurGasMm3: 105,
    months: [210, 176, 150, 129, 112, 98, 86, 77, 69, 62, 57, 52],
  },
  {
    name: 'PT-BS-OIL-03',
    area: 'Bandurria Sur',
    fluido: 'Oil',
    qi: 185,
    b: 1.1,
    dei: '74%',
    eurOilKbbl: 735,
    eurGasMm3: 90,
    months: [185, 152, 128, 108, 93, 81, 71, 63, 56, 51, 46, 42],
  },
  {
    name: 'PT-ADC-GAS-01',
    area: 'Aguada del Chañar',
    fluido: 'Gas',
    qi: 420,
    b: 1.25,
    dei: '68%',
    eurOilKbbl: 112,
    eurGasMm3: 320,
    months: [420, 360, 312, 272, 240, 212, 190, 171, 155, 141, 129, 119],
  },
];

export function getWellCategory(w: WellRecord, marco: MarcoType, catMode: CategoryMode): string {
  if (marco === 'SEC') {
    return catMode === 'NUEVA' ? w.catSecNueva : w.catSecPrevia;
  }
  return catMode === 'NUEVA' ? w.catPrmsNueva : w.catPrmsPrevia;
}

export function getWellColorKey(w: WellRecord, colorMode: ColorMode, marco: MarcoType, catMode: CategoryMode): string {
  switch (colorMode) {
    case 'CAT_RES': return getWellCategory(w, marco, catMode);
    case 'LANDING': return w.nivel;
    case 'AREA': return w.area;
    case 'POTI': return w.poti;
    case 'AÑO': return String(w.anio);
  }
}

export function getColorForKey(key: string, colorMode: ColorMode): string {
  if (colorMode === 'CAT_RES') return CATEGORY_COLORS[key] ?? '#64748B';
  if (colorMode === 'LANDING') return LANDING_COLORS[key] ?? '#64748B';
  if (colorMode === 'AREA') return AREA_COLORS[key] ?? '#64748B';
  if (colorMode === 'POTI') return POTI_COLORS[key] ?? '#64748B';
  return YEAR_COLORS[key] ?? '#64748B';
}
