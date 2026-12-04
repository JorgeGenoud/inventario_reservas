/**
 * Paletas de Color Oficiales de Gráficos (Paridad 1:1 con App_Mapeo_Inventario_Reservas).
 *
 * Fuente canónica: _bmad-output/adr-specs/specs/companions/chart-color-palettes.md
 * Regla arquitectónica: 100% de los colores de gráficos provienen de estos tokens semánticos
 * en código (nunca de hojas CSS genéricas).
 */

export const CHART_BASE_COLORS = {
  primary: '#156082',
  primaryDark: '#000000',
  plotBg: '#FFFFFF',
  paperBg: '#FFFFFF',
  textPrimary: '#111827',
  textSecondary: '#1F2937',
  textMuted: '#374151',
  axisDark: '#4B5563',
  axisLight: '#9CA3AF',
  grid: '#E5E7EB',
  gridMap: '#EEF2F5',
  gridResRec: 'rgba(210,220,225,0.55)',
  unknown: '#A5A5A5',
  bannerBg: '#EAF3F6',
  bannerBorder: '#8FB6C3',
} as const;

export const ENHANCED_FALLBACK_COLORS: readonly string[] = [
  '#0072B2', // azul fuerte
  '#E69F00', // naranja
  '#009E73', // verde
  '#D55E00', // rojo/naranja
  '#CC79A7', // magenta
  '#56B4E9', // celeste
  '#F0E442', // amarillo
  '#7F3C8D', // violeta oscuro
  '#11A579', // verde petróleo
  '#3969AC', // azul acero
  '#E73F74', // rosa fuerte
  '#80BA5A', // verde claro
  '#E68310', // naranja oscuro
  '#008695', // teal
  '#CF1C90', // fucsia
  '#F97B72', // salmón
  '#4B4B8F', // índigo
  '#A5AA99', // gris oliva
  '#000000', // negro
  '#F2B701', // dorado
];

export const LANDING_FALLBACK_COLORS: readonly string[] = [
  '#D55E00', '#CC79A7', '#56B4E9', '#F0E442', '#7F3C8D',
  '#11A579', '#3969AC', '#E73F74', '#80BA5A', '#E68310',
  '#008695', '#CF1C90', '#F97B72', '#4B4B8F', '#A5AA99',
  '#F2B701', '#6F4E37', '#8B0000', '#2E8B57', '#483D8B',
  '#FF7F50', '#20B2AA', '#B8860B', '#708090', '#DC143C',
  '#00CED1', '#9ACD32', '#BA55D3', '#CD5C5C', '#4682B4',
  '#006400', '#FF1493', '#1E90FF', '#DAA520', '#9932CC',
];

export const CAT_RES_COLORS_OIL_LEGACY: Record<string, string> = {
  PD: '#A3FF73',
  CDEP: '#A3FF73',
  PDNP: '#A3FF73',
  CDNP: '#A3FF73',
  PND: '#00A884',
  CND: '#00A884',
  PRO: '#A8A800',
  POS: '#E9FFBE',
  PND_J: '#00A884',
  PRO_J: '#A8A800',
  POS_J: '#E9FFBE',
  C1: '#686868',
  C2: '#B2B2B2',
  C3: '#E1E1E1',
  C1_P: '#8C4A2F',
  'C1-P': '#8C4A2F',
  C2_P: '#C97A40',
  'C2-P': '#C97A40',
  C3_P: '#E8B07A',
  'C3-P': '#E8B07A',
  C1_E: '#686868',
  C2_E: '#B2B2B2',
  C3_E: '#E1E1E1',
  C1_NV: '#393939',
  U1: '#393939',
  C2_NV: '#808080',
  U2: '#808080',
  C3_NV: '#BFBFBF',
  U3: '#E1E1E1',
  C1_SD: '#393939',
  'C1-SD': '#393939',
  C2_SD: '#808080',
  'C2-SD': '#808080',
  C3_SD: '#E1E1E1',
  'C3-SD': '#E1E1E1',
  UPS: '#FFFFFF',
  RecProsp: '#E1E1E1',
};

export const CAT_RES_COLORS_GAS_LEGACY: Record<string, string> = {
  PD: '#FFBEBE',
  CDEP: '#FFBEBE',
  PDNP: '#FFBEBE',
  CDNP: '#FFBEBE',
  PND: '#E64C00',
  CND: '#E64C00',
  PRO: '#FFAA00',
  POS: '#FFEBAF',
  PND_J: '#E64C00',
  PRO_J: '#FFAA00',
  POS_J: '#FFEBAF',
  C1: '#6677CD',
  C2: '#9EBBD7',
  C3: '#BEE8FF',
  C1_P: '#6677CD',
  'C1-P': '#6677CD',
  C2_P: '#9EBBD7',
  'C2-P': '#9EBBD7',
  C3_P: '#BEE8FF',
  'C3-P': '#BEE8FF',
  C1_E: '#6677CD',
  C2_E: '#9EBBD7',
  C3_E: '#BEE8FF',
  C1_NV: '#6677CD',
  U1: '#6677CD',
  C2_NV: '#9EBBD7',
  U2: '#9EBBD7',
  C3_NV: '#BEE8FF',
  U3: '#BEE8FF',
  C1_SD: '#393939',
  'C1-SD': '#393939',
  C2_SD: '#808080',
  'C2-SD': '#808080',
  C3_SD: '#E1E1E1',
  'C3-SD': '#E1E1E1',
  UPS: '#FFFFFF',
  RecProsp: '#BEE8FF',
};

export const NIVEL_COLOR_MAP: Record<string, string> = {
  '2DACOCINA': '#FF00FF',
  'BERR SUP': '#7030A0',
  'BERR INF': '#8C5A00',
  BERRIAS: '#7030A0',
  OSUP3: '#B4C7E7',
  OSUP2: '#B4C7E7',
  OSUP1: '#B4C7E7',
  OSUP: '#B4C7E7',
  OMED1: '#FFFF99',
  OMED: '#FFFF99',
  OINF: '#FF7C80',
  'OINF B': '#B4C7E7',
  'OSUP A': '#FF7C80',
  'OMED A': '#FF7C80',
  'OINF A': '#FF7C80',
  COCINA3: '#B5E6A2',
  COCINA2: '#B5E6A2',
  COCINA1: '#B5E6A2',
  COCINA: '#B5E6A2',
};

export const LANDING_COLORS_BASE: Record<string, string> = {
  Cocina: '#0072B2',
  Oinf: '#E69F00',
  Omed: '#009E73',
};

export const RESREC_PRODUCT_COLORS: Record<string, string> = {
  'Pet.Prim': '#00A884',
  PetPrim: '#00A884',
  PetSec: '#00A884',
  'Gas Libre': '#D62728',
  'Gas Disuelto': '#FF9999',
  Gasolina: '#8B5A2B',
  Condensado: '#7F3C8D',
  NGL: '#E69F00',
};

export const TECNICOS_PROFILE_COLORS: Record<string, string> = {
  Primaria: '#2E8B57',
  Condensado: '#7030A0',
  NGL: '#E69F00',
  Gasolina: '#8C5A00',
  'Gas Libre': '#D7191C',
  'Gas Disuelto': '#FF8A80',
};

export const RES_PA_COLORS = {
  magenta: '#E6007E',
  magentaBorder: '#9E0057',
  soloReservas: '#156082',
  soloReservasBorder: '#0E405A',
  soloPaFill: '#F5A3CF',
  soloPaBadgeBg: '#F9C6E1',
  soloPaBadgeText: '#7A0046',
  soloPaMapLine: '#000000',
  soloPaMapBorder: '#FF00A8',
  noCategory: '#E67E22',
} as const;

export const WATERFALL_COLORS = {
  inventory: {
    increasing: '#70AD47',
    increasingBorder: '#375623',
    decreasing: '#C00000',
    decreasingBorder: '#7F0000',
    total: '#4472C4',
    totalBorder: '#17365D',
    connector: 'rgba(55,65,81,0.75)',
  },
  resrec: {
    increasing: '#156082',
    decreasing: '#C0392B',
    total: '#111827',
    connector: 'rgba(80,80,80,0.45)',
  },
} as const;

export const KMZ_LAYER_COLORS = {
  areas: { line: '#808080', fill: 'rgba(0,0,0,0)' },
  fluidos: { line: '#D55E00', fill: 'rgba(0,0,0,0)' },
  rpGsZonaA: { line: '#D9789B', fill: 'rgba(244,166,193,0.42)' },
  rpGsZonaB: { line: '#6674C9', fill: 'rgba(145,156,235,0.42)' },
  rpGsZonaC: { line: '#D6C85A', fill: 'rgba(255,249,176,0.48)' },
  rpOilZonaA: { line: '#55A86A', fill: 'rgba(171,255,174,0.58)' },
  rpOilZonaB: { line: '#7776B8', fill: 'rgba(199,198,246,0.58)' },
  rpOilZonaC: { line: '#C98568', fill: 'rgba(255,198,169,0.58)' },
  qaqc: { line: '#000000', fill: '#FF0000' },
  locatorPrimary: '#FF00A8',
  locatorSecondary: '#FF7A00',
} as const;

export const EUR_CLIMA_COLORSCALE: Array<[number, [number, number, number]]> = [
  [0.0, [207, 232, 243]],  // #cfe8f3
  [0.25, [107, 174, 214]], // #6baed6
  [0.5, [8, 48, 107]],     // #08306B
  [0.5, [254, 224, 210]],  // #fee0d2
  [0.75, [252, 146, 114]], // #fc9272
  [1.0, [203, 24, 29]],    // #cb181d
];

export const POZOS_TIPO_TITLES = {
  oil: '#008000', // "green" en app.py:L30557
  gas: '#DC2626', // "red" en app.py:L30568
} as const;

export function normalizeNivelColorKey(raw: string | null | undefined): string {
  return String(raw ?? '')
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .trim()
    .toUpperCase()
    .replace(/[_-]+/g, ' ')
    .replace(/\s+/g, ' ');
}

export function resolveResRecProductColor(productName: string, fallbackIdx = 0): string {
  if (RESREC_PRODUCT_COLORS[productName]) {
    return RESREC_PRODUCT_COLORS[productName];
  }
  const norm = String(productName ?? '').trim().toUpperCase().replace(/\s+/g, ' ');
  if (norm === 'PET.PRIM' || norm === 'PET PRIM' || norm === 'PETPRIM' || norm === 'PETROLEO PRIMARIO') {
    return '#00A884';
  }
  if (norm === 'GAS LIBRE') return '#D62728';
  if (norm === 'GAS DISUELTO') return '#FF9999';
  if (norm === 'GASOLINA') return '#8B5A2B';
  if (norm === 'CONDENSADO') return '#7F3C8D';
  if (norm === 'NGL') return '#E69F00';
  return ENHANCED_FALLBACK_COLORS[fallbackIdx % ENHANCED_FALLBACK_COLORS.length];
}
