export type PtSubTab = 'Datos y Curvas PoTi' | 'Mapa GOR PoTi' | 'Mapa EUR PoTi';

export interface PtResumenItem {
  p_tipo: string;
  archivo: string;
  qi_oil: number;
  qi_gas: number;
  eur_oil: number;
  eur_gas: number;
  incr_p50_p90: number;
  factor_fasb: number;
  factor_ngl: number;
  factor_gasol: number;
}

export interface PtCurveItem {
  p_tipo: string;
  archivo: string;
  points: Array<{ Periodo: number; Oil: number; Gas: number }>;
  eur_oil: number;
  eur_gas: number;
}

export interface PtDetalleItem {
  p_tipo: string;
  archivo: string;
  periodo: number;
  oil: number;
  gas: number;
  incr_p50_p90: number;
  factor_fasb: number;
  factor_ngl: number;
  factor_gasol: number;
}

export interface PtConsolidadoData {
  total_pozos_tipo: number;
  resumen: PtResumenItem[];
  curves: PtCurveItem[];
  detalle_sample: PtDetalleItem[];
}
