import type { MultiFilterInventoryRequestDto } from './inventoryDtos';

export interface ResRecScopeTotalsDto {
  metric_gross: Record<string, number>;
  imperial_gross: Record<string, number>;
  boe_gross: Record<string, number>;
  metric_net: Record<string, number>;
  imperial_net: Record<string, number>;
  boe_net: Record<string, number>;
}

export interface ResRecPivotRecordDto {
  adr: string;
  resrec: string;
  categoria: string;
  metric_gross: Record<string, number>;
  imperial_gross: Record<string, number>;
  boe_gross: Record<string, number>;
  metric_net: Record<string, number>;
  imperial_net: Record<string, number>;
  boe_net: Record<string, number>;
}

export interface ResRecBaseRowDto {
  umr_id: string;
  adr: string;
  concesion: string;
  operador: string;
  participacion: number;
  resrec: string;
  categoria: string;
  fluido: string;
  vol_metrico_gross: number;
  vol_imperial_gross: number;
  vol_boe_gross: number;
  vol_metrico_net: number;
  vol_imperial_net: number;
  vol_boe_net: number;
}

export interface ResRecResponseDto {
  status: string;
  marco: string;
  active_umr_count: number;
  total_records_aggregated: number;
  source_file?: string;
  operadores?: string[];
  participaciones?: number[];
  scopes_data?: {
    Ambos: ResRecScopeTotalsDto;
    Res: ResRecScopeTotalsDto;
    Rec: ResRecScopeTotalsDto;
  };
  pivot_records?: ResRecPivotRecordDto[];
  base_rows_count?: number;
  base_rows?: ResRecBaseRowDto[];
  by_categoria: Array<{
    categoria: string;
    registros: number;
    oil_mmbbl: number;
    gas_bcf: number;
    boe_mmboe: number;
  }>;
  by_umr_id: Array<{
    umr_id: string;
    registros: number;
    oil_mmbbl: number;
    gas_bcf: number;
    boe_mmboe: number;
  }>;
}

export interface TecnicosQueryRequestDto extends MultiFilterInventoryRequestDto {
  tecnicos_archivos?: string[];
  sistema_unidades?: 'Volumen Métrico' | 'Volumen Imperial' | 'Volumen BOE';
  horizonte_tecnico?: 'FIN DE VIDA UTIL' | 'FIN DE CONCESION';
  tecnicos_documentos?: string[];
  tecnicos_categorias?: string[];
  inicio_mes?: string | null;
  fin_mes?: string | null;
  profile_rate_mode?: 'Volumen mensual' | 'Producción diaria';
  include_post_fc_profiles?: boolean;
  include_full_data?: boolean;
}

export interface TecnicosMonthlyProfilePoint {
  fecha_ym: string;
  categoria: string;
  Primaria: number;
  Condensado: number;
  NGL: number;
  Gasolina: number;
  'Gas Libre': number;
  'Gas Disuelto': number;
}

export interface TecnicosSummaryRow {
  AdR: string;
  Cat_Actual: string;
  is_total?: boolean;
  [column: string]: string | number | boolean | undefined;
}

export interface TecnicosResponseDto {
  status: string;
  marco: string;
  active_umr_count: number;
  total_records_aggregated: number;
  horizonte_tecnico?: string;
  sistema_unidades?: string;
  unit_meta?: {
    token: 'METRIC' | 'IMPERIAL' | 'BOE';
    liquid_unit: string;
    gas_unit: string;
    include_total_boe: boolean;
  };
  display_columns?: Record<string, string>;
  volume_columns?: string[];
  options?: {
    archivos: string[];
    documentos: string[];
    categorias: string[];
    months: string[];
  };
  applied_range?: {
    min_month: string | null;
    max_month: string | null;
    inicio_mes: string | null;
    fin_mes: string | null;
    invalid: boolean;
  };
  summary_principal?: TecnicosSummaryRow[];
  summary_post_fc?: TecnicosSummaryRow[];
  monthly_profiles?: TecnicosMonthlyProfilePoint[];
  post_fc_profiles?: TecnicosMonthlyProfilePoint[];
  annual_profile_by_category: Array<{
    anio: number;
    categoria: string;
    oil_m3_d: number;
    gas_km3_d: number;
  }>;
  full_data?: Array<Record<string, string | number>>;
  full_data_total?: number;
}

export interface QaqcResponseDto {
  status: string;
  marco: string;
  total_wells_evaluated: number;
  unique_wells_with_anomalies: number;
  total_anomaly_occurrences: number;
  critical_completeness_pct: number;
  rules: Array<{
    rule_id: string;
    rule_name: string;
    severity: string;
    affected_count: number;
  }>;
}

export interface PaMatchedItemDto {
  pozo_pa: string;
  pozo_dbu: string;
  umr_id: string | null;
  area: string | null;
  nivel: string | null;
  fecha_pem_pa: string | null;
  estado_pem: string;
  dias_a_pem: number | null;
  estado_cruce: string;
  modo_cruce: string;
}

export interface PaOnlyItemDto {
  pozo_pa: string;
  pozo_dbu: string;
  umr_id: string | null;
  nivel: string | null;
  fecha_pem_pa: string | null;
  estado_pem: string;
  estado_cruce: string;
  tiene_coordenadas_pa: boolean;
  boca?: [number, number] | null;
  lp?: [number, number] | null;
  ep?: [number, number] | null;
}

export interface PaCompareResponseDto {
  status: string;
  en_reservas_y_pa: number;
  solo_en_reservas: number;
  solo_en_pa: number;
  conflictos: number;
  matched?: PaMatchedItemDto[];
  pa_only?: PaOnlyItemDto[];
}

export interface VersionsResponseDto {
  status: string;
  is_historical_mode: boolean;
  is_draft_mode?: boolean;
  active_sources: Record<
    string,
    { mode: string; year?: string | null; version?: string | null; path?: string }
  >;
  available_history: Record<string, Record<string, string[]>>;
  available_drafts?: Record<
    string,
    Array<{
      release_id: number;
      domain_code: string;
      marco_code: string;
      ejercicio_anio: number | null;
      quarter_code: string | null;
      nombre_archivo: string | null;
    }>
  >;
}

export interface WellEurGorAnalyticsResponseDto {
  status: string;
  engine: string;
  escenario: string;
  matched_wells_with_curve: number;
  eur_by_fluid_analytics: Record<
    string,
    {
      eur_oil_kbbl: { count: number; mean: number; median: number; min: number; max: number; sum: number };
      eur_gas_mm3: { count: number; mean: number; median: number; min: number; max: number; sum: number };
    }
  >;
  gor_by_poti_analytics: Array<{
    p_tipo: string;
    count: number;
    mean: number;
    median: number;
    min: number;
    max: number;
  }>;
  wells_eur: Array<{
    pozo_dbu: string;
    p_tipo: string;
    eur_oil_kbbl: number;
    eur_gas_mm3: number;
    eur_fasb_mm3?: number;
    eur_ngl_m3?: number;
    eur_gasol_m3?: number;
  }>;
}

export interface ClassificationSummaryRowDto {
  categoria: string;
  total: number;
  oil: number;
  gas: number;
}

export interface ClassificationSummaryResponseDto {
  status: string;
  marco: string;
  category_mode: string;
  reserves_detail: ClassificationSummaryRowDto[];
  reserves_cumulative: ClassificationSummaryRowDto[];
  prms_resources: {
    contingent_detail: ClassificationSummaryRowDto[];
    contingent_cumulative: ClassificationSummaryRowDto[];
    prospective: ClassificationSummaryRowDto[];
    outside_project: ClassificationSummaryRowDto[];
  } | null;
  unclassified_categories: Array<{ categoria: string; count: number }>;
}

export interface LegendsAndBalanceResponseDto {
  status: string;
  color_mode: string;
  marco: string;
  category_balance: {
    total_records: number;
    changed_records: number;
    unchanged_records: number;
    transitions: Array<{
      categoria_previa: string;
      categoria_nueva: string;
      es_cambio: boolean;
      pozos: number;
    }>;
  };
}

