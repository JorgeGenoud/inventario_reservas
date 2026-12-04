/**
 * Modelos de dominio puros para el inventario de pozos (sin dependencias de UI ni mocks).
 * Rompe el ciclo `domain/* <-> data/mockData.ts`.
 */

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
  anioReal?: number | null;
  zona: string;
  cambioCategoria: string;
  long: number;
  eurOilKbbl: number;
  eurGasMm3: number;
  gor: number;
  enPa: boolean;
  anomaliaQaqc: string | null;
  xBoca: number;
  yBoca: number;
  xLp: number;
  yLp: number;
  xEp: number;
  yEp: number;
  rawBoca?: [number, number];
  rawLp?: [number, number];
  rawEp?: [number, number];
}
