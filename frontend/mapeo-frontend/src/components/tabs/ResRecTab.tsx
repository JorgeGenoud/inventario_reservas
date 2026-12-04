import React, { useState, useMemo } from 'react';
import { MarcoType, WellRecord } from '../../data/mockData';
import { ResRecResponseDto } from '../../api/mastersApi';
import { DataTable } from '../ui/StreamlitWidgets';
import { downloadTextFile } from '../../utils/download';

interface ResRecPivotRecord {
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

interface BaseResRecRow {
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

interface MarcoResRecData {
  source_file: string;
  scopes_data: {
    Ambos: Record<string, Record<string, number>>;
    Res: Record<string, Record<string, number>>;
    Rec: Record<string, Record<string, number>>;
  };
  pivot_records: ResRecPivotRecord[];
  base_rows_count: number;
  base_rows: BaseResRecRow[];
  operadores: string[];
  participaciones: number[];
}

interface StackedChartData {
  categories: string[];
  fluids: string[];
  matrix: Record<string, number[]>;
}

interface WaterfallChartData {
  x: string[];
  y: number[];
  measures: string[];
  text: string[];
}

interface SectionChartsData {
  stacked: Record<string, StackedChartData>;
  waterfall: Record<string, Record<string, WaterfallChartData>>;
}

interface MarcoChartsData {
  Gross: SectionChartsData;
  Net: SectionChartsData;
}

type ScopeType = 'Ambos' | 'Res' | 'Rec';
type VolumeTypeGross = 'Volumen Métrico Gross' | 'Volumen Imperial Gross' | 'Volumen BOE Gross';
type VolumeTypeNet = 'Volumen Métrico Net' | 'Volumen Imperial Net' | 'Volumen BOE Net';

import {
  ResRecStackedBarChart,
  ResRecWaterfallChart,
} from '../charts/ResRecCharts';

export const ResRecTab: React.FC<{
  wells: WellRecord[];
  marco: MarcoType;
  liveResRec?: ResRecResponseDto | null;
}> = ({ wells, marco, liveResRec }) => {
  // Proyección en vivo desde /api/v1/masters/resrec (sin JSON estáticos)
  const currentData = useMemo<MarcoResRecData>(() => {
    const emptyScope: Record<string, Record<string, number>> = {
      metric_gross: {},
      imperial_gross: {},
      boe_gross: {},
      metric_net: {},
      imperial_net: {},
      boe_net: {},
    };
    return {
      source_file: liveResRec?.source_file || '',
      scopes_data: liveResRec?.scopes_data
        ? {
            Ambos: liveResRec.scopes_data.Ambos as unknown as Record<string, Record<string, number>>,
            Res: liveResRec.scopes_data.Res as unknown as Record<string, Record<string, number>>,
            Rec: liveResRec.scopes_data.Rec as unknown as Record<string, Record<string, number>>,
          }
        : { Ambos: emptyScope, Res: emptyScope, Rec: emptyScope },
      pivot_records: (liveResRec?.pivot_records || []) as ResRecPivotRecord[],
      base_rows_count: liveResRec?.base_rows_count ?? liveResRec?.total_records_aggregated ?? 0,
      base_rows: (liveResRec?.base_rows || []) as BaseResRecRow[],
      operadores: liveResRec?.operadores || [],
      participaciones: liveResRec?.participaciones || [],
    };
  }, [liveResRec]);

  // Construcción dinámica de gráficos Barras Apiladas + Waterfall desde pivot_records reales
  const currentCharts = useMemo<MarcoChartsData>(() => {
    const fluidsOrder = ['Condensado', 'Gas Disuelto', 'Gas Libre', 'Gasolina', 'NGL', 'PetPrim', 'PetSec'];
    const volTypes = [
      { vtShort: 'Volumen Métrico', grossKey: 'metric_gross' as const, netKey: 'metric_net' as const },
      { vtShort: 'Volumen Imperial', grossKey: 'imperial_gross' as const, netKey: 'imperial_net' as const },
      { vtShort: 'Volumen BOE', grossKey: 'boe_gross' as const, netKey: 'boe_net' as const },
    ];

    const buildSection = (isGross: boolean): SectionChartsData => {
      const stacked: Record<string, StackedChartData> = {};
      const waterfall: Record<string, Record<string, WaterfallChartData>> = {};

      for (const vt of volTypes) {
        const key = isGross ? vt.grossKey : vt.netKey;
        const catSet = new Set<string>();
        const catFluidTotals = new Map<string, Record<string, number>>();
        const resByFluid: Record<string, number> = {};
        const recByFluid: Record<string, number> = {};

        for (const rec of currentData.pivot_records) {
          const cat = rec.categoria || 'N/D';
          catSet.add(cat);
          const bucket = catFluidTotals.get(cat) || {};
          const vals = rec[key] || {};
          const isRec = (rec.resrec || '').trim().toUpperCase() === 'REC';

          for (const fl of fluidsOrder) {
            const v = Number(vals[fl] || 0);
            if (!v) continue;
            bucket[fl] = (bucket[fl] || 0) + v;
            if (isRec) {
              recByFluid[fl] = (recByFluid[fl] || 0) + v;
            } else {
              resByFluid[fl] = (resByFluid[fl] || 0) + v;
            }
          }
          catFluidTotals.set(cat, bucket);
        }

        const categories = Array.from(catSet).sort();
        const activeFluids = fluidsOrder.filter((fl) =>
          categories.some((cat) => Math.abs(catFluidTotals.get(cat)?.[fl] || 0) > 1e-6)
        );
        const matrix: Record<string, number[]> = {};
        for (const fl of activeFluids) {
          matrix[fl] = categories.map((cat) => Number((catFluidTotals.get(cat)?.[fl] || 0).toFixed(2)));
        }
        stacked[vt.vtShort] = { categories, fluids: activeFluids, matrix };

        const wfMap: Record<string, WaterfallChartData> = {};
        for (const fl of activeFluids) {
          const resVal = Number((resByFluid[fl] || 0).toFixed(2));
          const recVal = Number((recByFluid[fl] || 0).toFixed(2));
          const totalVal = Number((resVal + recVal).toFixed(2));
          if (Math.abs(resVal) > 1e-6 || Math.abs(recVal) > 1e-6) {
            wfMap[fl] = {
              x: ['Reservas (Res)', 'Recursos (Rec)', 'Total (Res + Rec)'],
              y: [resVal, recVal, totalVal],
              measures: ['relative', 'relative', 'total'],
              text: [
                resVal.toLocaleString('es-AR', { maximumFractionDigits: 2 }),
                recVal.toLocaleString('es-AR', { maximumFractionDigits: 2 }),
                totalVal.toLocaleString('es-AR', { maximumFractionDigits: 2 }),
              ],
            };
          }
        }
        waterfall[vt.vtShort] = wfMap;
      }

      return { stacked, waterfall };
    };

    return {
      Gross: buildSection(true),
      Net: buildSection(false),
    };
  }, [currentData.pivot_records]);

  // Estados de GROSS
  const [grossScope, setGrossScope] = useState<ScopeType>('Ambos');
  const [grossVolType, setGrossVolType] = useState<VolumeTypeGross>('Volumen Métrico Gross');
  const [showChartsGross, setShowChartsGross] = useState<boolean>(false);
  const [waterfallFluidGross, setWaterfallFluidGross] = useState<string>('Gas Libre');

  // Estados de NET
  const [netScope, setNetScope] = useState<ScopeType>('Ambos');
  const [netVolType, setNetVolType] = useState<VolumeTypeNet>('Volumen Métrico Net');
  const [showChartsNet, setShowChartsNet] = useState<boolean>(false);
  const [waterfallFluidNet, setWaterfallFluidNet] = useState<string>('Gas Libre');

  // Estado de Base RES-REC
  const [showBaseTable, setShowBaseTable] = useState<boolean>(false);
  const [baseSearch, setBaseSearch] = useState<string>('');

  // Fluidos estándar
  const allFluids = ['Condensado', 'Gas Disuelto', 'Gas Libre', 'Gasolina', 'NGL', 'PetPrim', 'PetSec'];

  // Función para obtener unidad según producto y tipo
  const getUnit = (volType: string, fluid: string): string => {
    const isGas = fluid === 'Gas Libre' || fluid === 'Gas Disuelto';
    if (volType.includes('BOE')) return 'KBOE';
    if (volType.includes('Métrico')) return isGas ? 'Mm3' : 'Km3';
    if (volType.includes('Imperial')) return isGas ? 'Mscf' : 'Kbbl';
    return '';
  };

  // Totales GROSS por fluido
  const grossTotalsMap = useMemo(() => {
    const scopeData = currentData?.scopes_data?.[grossScope] || {};
    if (grossVolType === 'Volumen Métrico Gross') return scopeData.metric_gross || {};
    if (grossVolType === 'Volumen Imperial Gross') return scopeData.imperial_gross || {};
    return scopeData.boe_gross || {};
  }, [currentData, grossScope, grossVolType]);

  // Totales NET por fluido
  const netTotalsMap = useMemo(() => {
    const scopeData = currentData?.scopes_data?.[netScope] || {};
    if (netVolType === 'Volumen Métrico Net') return scopeData.metric_net || {};
    if (netVolType === 'Volumen Imperial Net') return scopeData.imperial_net || {};
    return scopeData.boe_net || {};
  }, [currentData, netScope, netVolType]);

  // Indicadores en 2 filas exactas de 4 columnas cada una:
  // Fila 1: Operador | Participación | Condensado | Gas Libre
  // Fila 2: Gasolina | NGL | Gas Disuelto | PetPrim
  const renderKpiCard = (label: string, value: string, helpText?: string) => (
    <div
      style={{
        background: '#FFFFFF',
        border: '1px solid #E2E8F0',
        borderRadius: '0.5rem',
        padding: '0.65rem 0.85rem',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        minHeight: '4.25rem',
        boxShadow: '0 1px 2px rgba(0,0,0,0.03)',
      }}
      title={helpText}
    >
      <div style={{ color: '#475569', fontSize: '0.78rem', fontWeight: 600, marginBottom: '0.2rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
        {label}
      </div>
      <div style={{ color: '#0F4C66', fontSize: '1.28rem', fontWeight: 800, lineHeight: 1.1 }}>
        {value}
      </div>
    </div>
  );

  const renderTwoRowKpis = (
    totalsMap: Record<string, number>,
    volType: string,
    prefix: 'GROSS' | 'NET'
  ) => {
    const fmt = (f: string) => {
      const v = totalsMap[f] || 0;
      return v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    };
    const lbl = (f: string) => `${prefix} - ${f} [${getUnit(volType, f)}]`;

    const operadorLabel =
      currentData.operadores.length === 0
        ? '-'
        : currentData.operadores.length === 1
          ? currentData.operadores[0]
          : `Múltiples (${currentData.operadores.length})`;
    const participacionLabel =
      currentData.participaciones.length === 0
        ? '-'
        : currentData.participaciones.length === 1
          ? `${(currentData.participaciones[0] * 100).toFixed(1)}%`
          : `Múltiples (${currentData.participaciones.length})`;

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem', margin: '0.65rem 0 1rem 0' }}>
        {/* Fila 1: Operador, Participación, Condensado, Gas Libre */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.6rem' }}>
          {renderKpiCard('Operador', operadorLabel, 'Operador detectado en la base RES-REC')}
          {renderKpiCard('Participación', participacionLabel, 'Participación de la base RES-REC')}
          {renderKpiCard(lbl('Condensado'), fmt('Condensado'))}
          {renderKpiCard(lbl('Gas Libre'), fmt('Gas Libre'))}
        </div>
        {/* Fila 2: Gasolina, NGL, Gas Disuelto, PetPrim */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '0.6rem' }}>
          {renderKpiCard(lbl('Gasolina'), fmt('Gasolina'))}
          {renderKpiCard(lbl('NGL'), fmt('NGL'))}
          {renderKpiCard(lbl('Gas Disuelto'), fmt('Gas Disuelto'))}
          {renderKpiCard(lbl('PetPrim'), fmt('PetPrim'))}
        </div>
      </div>
    );
  };

  // Tabla Pivot GROSS
  const grossPivotRows = useMemo(() => {
    const records = (currentData?.pivot_records || []).filter((r) => {
      if (grossScope === 'Ambos') return true;
      return r.resrec.toUpperCase() === grossScope.toUpperCase();
    });

    const keyField = grossVolType === 'Volumen Métrico Gross' ? 'metric_gross' : grossVolType === 'Volumen Imperial Gross' ? 'imperial_gross' : 'boe_gross';

    return records.map((r) => {
      const row: Record<string, any> = {
        'Área de Reservas': r.adr,
        'Tipo': r.resrec,
        'Categoría': r.categoria,
      };
      let total = 0;
      allFluids.forEach((f) => {
        const v = r[keyField]?.[f] || 0;
        row[f] = Math.abs(v) > 0.005 ? v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '-';
        total += v;
      });
      if (grossVolType.includes('BOE')) {
        row['Total general'] = total.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      }
      return row;
    });
  }, [currentData, grossScope, grossVolType]);

  // Tabla Pivot NET
  const netPivotRows = useMemo(() => {
    const records = (currentData?.pivot_records || []).filter((r) => {
      if (netScope === 'Ambos') return true;
      return r.resrec.toUpperCase() === netScope.toUpperCase();
    });

    const keyField = netVolType === 'Volumen Métrico Net' ? 'metric_net' : netVolType === 'Volumen Imperial Net' ? 'imperial_net' : 'boe_net';

    return records.map((r) => {
      const row: Record<string, any> = {
        'Área de Reservas': r.adr,
        'Tipo': r.resrec,
        'Categoría': r.categoria,
      };
      let total = 0;
      allFluids.forEach((f) => {
        const v = r[keyField]?.[f] || 0;
        row[f] = Math.abs(v) > 0.005 ? v.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : '-';
        total += v;
      });
      if (netVolType.includes('BOE')) {
        row['Total general'] = total.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      }
      return row;
    });
  }, [currentData, netScope, netVolType]);

  // Base RES-REC filtrada
  const filteredBaseRows = useMemo(() => {
    const rows = currentData?.base_rows || [];
    if (!baseSearch.trim()) return rows;
    const q = baseSearch.toLowerCase();
    return rows.filter((r) =>
      r.umr_id.toLowerCase().includes(q) ||
      r.adr.toLowerCase().includes(q) ||
      r.concesion.toLowerCase().includes(q) ||
      r.categoria.toLowerCase().includes(q) ||
      r.fluido.toLowerCase().includes(q)
    );
  }, [currentData, baseSearch]);

  const baseTableRows = useMemo(() => {
    return filteredBaseRows.slice(0, 100).map((r) => ({
      'UMR ID': r.umr_id,
      'Área': r.adr,
      'Concesión': r.concesion,
      'Operador': r.operador,
      'Part.': `${(r.participacion * 100).toFixed(0)}%`,
      'ResRec': r.resrec,
      'Categoría': r.categoria,
      'Fluido': r.fluido,
      'Métrico Gross': r.vol_metrico_gross.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      'Imperial Gross': r.vol_imperial_gross.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      'BOE Gross': r.vol_boe_gross.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      'Métrico Net': r.vol_metrico_net.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      'Imperial Net': r.vol_imperial_net.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
      'BOE Net': r.vol_boe_net.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
    }));
  }, [filteredBaseRows]);

  const exportBaseCsv = () => {
    const rows = currentData?.base_rows || [];
    if (rows.length === 0) return;
    const headers = Object.keys(rows[0]).join(',');
    const csvContent = [headers, ...rows.map((r) => Object.values(r).join(','))].join('\n');
    downloadTextFile(csvContent, `base_res_rec_${marco}.csv`);
  };

  // Renderizador interactivo de Gráficos (Barras Apiladas + Waterfall) idéntico a Streamlit
  const renderChartsExpander = (
    kind: 'Gross' | 'Net',
    volTypeKey: string,
    waterfallFluid: string,
    setWaterfallFluid: (f: string) => void
  ) => {
    const vtShort = volTypeKey.includes('BOE') ? 'Volumen BOE' : volTypeKey.includes('Imperial') ? 'Volumen Imperial' : 'Volumen Métrico';
    const sectionCharts = currentCharts?.[kind] || { stacked: {}, waterfall: {} };
    const stacked = sectionCharts.stacked?.[vtShort];
    const wfFluidMap = sectionCharts.waterfall?.[vtShort] || {};
    const fluidsAvailable = Object.keys(wfFluidMap);
    const currentWf = wfFluidMap[waterfallFluid] || wfFluidMap[fluidsAvailable[0]];

    const sectionTitle = `Volumenes ${kind.toUpperCase()}`;

    return (
      <div style={{ background: '#F8FAFC', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #CBD5E1', marginBottom: '1.5rem' }}>
        {/* Gráfico 1: Barras Apiladas por fluido y categoría (app.py:L16274-L16289) */}
        <ResRecStackedBarChart
          title={`${sectionTitle} - Barras apiladas por fluido y categoría`}
          volumeLabel={vtShort}
          categories={stacked?.categories || []}
          fluids={stacked?.fluids || []}
          matrix={stacked?.matrix || {}}
          height={500}
        />

        <hr style={{ border: 'none', borderTop: '1px solid #CBD5E1', margin: '1.25rem 0' }} />

        {/* Selectbox exacto encima del Waterfall (app.py:L16293-L16297) */}
        <div className="st-field" style={{ marginBottom: '0.85rem' }}>
          <label className="st-label" style={{ fontSize: '0.86rem', fontWeight: 700, color: '#1F2937' }}>
            Fluido para Waterfall Res a Rec
          </label>
          <select
            className="st-select"
            value={waterfallFluid}
            onChange={(e) => setWaterfallFluid(e.target.value)}
            style={{ width: '100%' }}
          >
            {fluidsAvailable.map((f) => (
              <option key={`wf-opt-${f}`} value={f}>{f}</option>
            ))}
          </select>
        </div>

        {/* Gráfico 2: Waterfall Res a Rec por fluido (app.py:L16299-L16315) */}
        {currentWf ? (
          <ResRecWaterfallChart
            title={`${sectionTitle} - Waterfall Res a Rec - ${waterfallFluid}`}
            volumeLabel={vtShort}
            selectedProduct={waterfallFluid}
            xLabels={currentWf.x}
            yValues={currentWf.y}
            measures={currentWf.measures}
            textValues={currentWf.text}
            height={470}
          />
        ) : (
          <div style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF', borderRadius: '0.375rem', padding: '0.75rem 1rem', fontSize: '0.86rem' }}>
            No hay datos distintos de cero para el gráfico Waterfall.
          </div>
        )}
      </div>
    );
  };

  if (liveResRec === null || liveResRec === undefined) {
    return (
      <div style={{ padding: '1.5rem', background: '#F8FAFC', border: '1px solid #CBD5E1', borderRadius: '0.5rem', color: '#334155' }}>
        Cargando balances volumétricos RES-REC ({marco}) desde el servidor...
      </div>
    );
  }

  if (!liveResRec.total_records_aggregated) {
    return (
      <div style={{ padding: '1.5rem', background: '#EFF6FF', border: '1px solid #BFDBFE', borderRadius: '0.5rem', color: '#1E40AF' }}>
        No se encontraron registros RES-REC ({marco}) para los filtros seleccionados.
      </div>
    );
  }

  return (
    <div style={{ paddingBottom: '2rem' }}>
      <h2 style={{ fontSize: '1.45rem', margin: '0.2rem 0 0.35rem 0', color: '#0065BD' }}>
        Volumenes RES-REC ({marco})
      </h2>

      {/* Archivo fuente visible debajo del título */}
      <div style={{
        padding: '0.45rem 0.75rem',
        background: '#F0F8FF',
        border: '1px solid #D0E3F0',
        borderRadius: '0.375rem',
        margin: '0.25rem 0 0.85rem 0',
        color: '#0F3440',
        fontSize: '0.88rem',
      }}>
        <span style={{ fontWeight: 800, color: '#0F4C66', marginRight: '0.375rem' }}>Archivo fuente:</span>
        <code style={{ background: '#E2EEF8', padding: '0.125rem 0.375rem', borderRadius: '0.25rem', fontSize: '0.84rem' }}>
          {currentData?.source_file || 'PRMS_YPF_2026_Q3_Reservas y Recursos por UMR_20261016_1144.xlsb'}
        </code>
      </div>

      <div style={{
        padding: '0.55rem 0.85rem',
        background: '#F8FAFC',
        borderLeft: '4px solid #1976D2',
        borderRadius: '0.25rem',
        marginBottom: '1.25rem',
        fontSize: '0.86rem',
        color: '#334155'
      }}>
        La base RES-REC se vincula contra la selección actual del inventario usando UMR ID. Pozos asociados: <strong>{wells.length.toLocaleString()}</strong>.
      </div>

      {/* =====================================================
          SECCIÓN 1 - VOLUMENES GROSS
      ===================================================== */}
      <div id="volumenes-gross" style={{ scrollMarginTop: '3.75rem' }}>
        <h3 style={{ fontSize: '1.18rem', color: '#0065BD', margin: '0.5rem 0 0.85rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.35rem' }}>
          Volumenes GROSS
        </h3>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.6fr', gap: '1.2rem', marginBottom: '1rem', background: '#FFFFFF', padding: '0.85rem', borderRadius: '0.5rem', border: '1px solid #E2E8F0' }}>
          {/* Radio Mostrar GROSS */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '0.4rem' }}>
              Mostrar GROSS
            </label>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              {(['Ambos', 'Res', 'Rec'] as ScopeType[]).map((scope) => (
                <label key={`gross-scope-${scope}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3125rem', fontSize: '0.88rem', cursor: 'pointer' }}>
                  <input
                    type="radio"
                    name="gross_scope"
                    value={scope}
                    checked={grossScope === scope}
                    onChange={() => setGrossScope(scope)}
                  />
                  <span>{scope}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Radio Tipo de volumen GROSS */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '0.4rem' }}>
              Tipo de volumen GROSS
            </label>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
              {(['Volumen Métrico Gross', 'Volumen Imperial Gross', 'Volumen BOE Gross'] as VolumeTypeGross[]).map((vt) => (
                <label key={`gross-vt-${vt}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3125rem', fontSize: '0.88rem', cursor: 'pointer' }}>
                  <input
                    type="radio"
                    name="gross_vol_type"
                    value={vt}
                    checked={grossVolType === vt}
                    onChange={() => setGrossVolType(vt)}
                  />
                  <span>{vt}</span>
                </label>
              ))}
            </div>
          </div>
        </div>

        {/* Totales GROSS por fluido (Indicadores en 2 filas exactas de 4 columnas) */}
        <div id="totales-gross-por-fluido" style={{ scrollMarginTop: '3.75rem' }}>
          <h4 style={{ fontSize: '0.98rem', fontWeight: 700, color: '#334155', margin: '0.85rem 0 0.5rem 0' }}>
            Totales GROSS por fluido
          </h4>
          {renderTwoRowKpis(grossTotalsMap, grossVolType, 'GROSS')}
        </div>

        {/* Tabla resumen Gross */}
        <div style={{ marginTop: '1rem', marginBottom: '1.2rem' }}>
          <div style={{ fontWeight: 700, fontSize: '0.86rem', color: '#0065BD', marginBottom: '0.45rem' }}>
            {grossVolType} por AdR / Cat. RES ({grossPivotRows.length} filas agregadas)
          </div>
          <DataTable
            columns={[
              'Área de Reservas',
              'Tipo',
              'Categoría',
              ...allFluids,
              ...(grossVolType.includes('BOE') ? ['Total general'] : []),
            ]}
            rows={grossPivotRows.slice(0, 100)}
          />
          {grossPivotRows.length > 100 && (
            <div style={{ fontSize: '0.78rem', color: '#64748B', marginTop: '0.3rem', fontStyle: 'italic' }}>
              * Mostrando las primeras 100 filas de {grossPivotRows.length} totales.
            </div>
          )}
        </div>

        {/* Checkbox Mostrar gráficos GROSS */}
        <div style={{ margin: '0.65rem 0 1.25rem 0' }}>
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.86rem', cursor: 'pointer', fontWeight: 600, color: '#334155' }}>
            <input
              type="checkbox"
              checked={showChartsGross}
              onChange={(e) => setShowChartsGross(e.target.checked)}
            />
            <span>Mostrar gráficos GROSS</span>
          </label>
        </div>

        {showChartsGross && renderChartsExpander('Gross', grossVolType, waterfallFluidGross, setWaterfallFluidGross)}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #E2E8F0', margin: '1.75rem 0' }} />

      {/* =====================================================
          SECCIÓN 2 - VOLUMENES NET
      ===================================================== */}
      <div id="volumenes-net" style={{ scrollMarginTop: '3.75rem' }}>
        <h3 style={{ fontSize: '1.18rem', color: '#0065BD', margin: '0.5rem 0 0.85rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.35rem' }}>
          Totales GROSS por fluido
        </h3>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.6fr', gap: '1.2rem', marginBottom: '1rem', background: '#FFFFFF', padding: '0.85rem', borderRadius: '0.5rem', border: '1px solid #E2E8F0' }}>
          {/* Radio Mostrar NET */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '0.4rem' }}>
              Mostrar NET
            </label>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
              {(['Ambos', 'Res', 'Rec'] as ScopeType[]).map((scope) => (
                <label key={`net-scope-${scope}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3125rem', fontSize: '0.88rem', cursor: 'pointer' }}>
                  <input
                    type="radio"
                    name="net_scope"
                    value={scope}
                    checked={netScope === scope}
                    onChange={() => setNetScope(scope)}
                  />
                  <span>{scope}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Radio Tipo de volumen NET */}
          <div>
            <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 700, color: '#475569', marginBottom: '0.4rem' }}>
              Tipo de volumen NET
            </label>
            <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
              {(['Volumen Métrico Net', 'Volumen Imperial Net', 'Volumen BOE Net'] as VolumeTypeNet[]).map((vt) => (
                <label key={`net-vt-${vt}`} style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3125rem', fontSize: '0.88rem', cursor: 'pointer' }}>
                  <input
                    type="radio"
                    name="net_vol_type"
                    value={vt}
                    checked={netVolType === vt}
                    onChange={() => setNetVolType(vt)}
                  />
                  <span>{vt}</span>
                </label>
              ))}
            </div>
          </div>
        </div>

        {/* Totales NET por fluido en 2 filas exactas de 4 columnas */}
        <div>
          <h4 style={{ fontSize: '0.98rem', fontWeight: 700, color: '#334155', margin: '0.85rem 0 0.5rem 0' }}>
            Totales NET por fluido
          </h4>
          {renderTwoRowKpis(netTotalsMap, netVolType, 'NET')}
        </div>

        {/* Tabla resumen Net */}
        <div style={{ marginTop: '1rem', marginBottom: '1.2rem' }}>
          <div style={{ fontWeight: 700, fontSize: '0.86rem', color: '#0065BD', marginBottom: '0.45rem' }}>
            {netVolType} por AdR / Cat. RES ({netPivotRows.length} filas agregadas)
          </div>
          <DataTable
            columns={[
              'Área de Reservas',
              'Tipo',
              'Categoría',
              ...allFluids,
              ...(netVolType.includes('BOE') ? ['Total general'] : []),
            ]}
            rows={netPivotRows.slice(0, 100)}
          />
          {netPivotRows.length > 100 && (
            <div style={{ fontSize: '0.78rem', color: '#64748B', marginTop: '0.3rem', fontStyle: 'italic' }}>
              * Mostrando las primeras 100 filas de {netPivotRows.length} totales.
            </div>
          )}
        </div>

        {/* Checkbox Mostrar gráficos NET */}
        <div style={{ margin: '0.65rem 0 1.25rem 0' }}>
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.86rem', cursor: 'pointer', fontWeight: 600, color: '#334155' }}>
            <input
              type="checkbox"
              checked={showChartsNet}
              onChange={(e) => setShowChartsNet(e.target.checked)}
            />
            <span>📊 Mostrar gráficos NET</span>
          </label>
        </div>

        {showChartsNet && renderChartsExpander('Net', netVolType, waterfallFluidNet, setWaterfallFluidNet)}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #E2E8F0', margin: '1.75rem 0' }} />

      {/* =====================================================
          SECCIÓN 3 - BASE RES-REC A DEMANDA
      ===================================================== */}
      <div id="base-res-rec" style={{ scrollMarginTop: '3.75rem' }}>
        <h3 style={{ fontSize: '1.18rem', color: '#0065BD', margin: '0.5rem 0 0.85rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.35rem' }}>
          Base RES-REC
        </h3>

        <div style={{ margin: '0.75rem 0' }}>
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.88rem', cursor: 'pointer', fontWeight: 600, color: '#1E293B' }}>
            <input
              type="checkbox"
              checked={showBaseTable}
              onChange={(e) => setShowBaseTable(e.target.checked)}
            />
            <span>Mostrar Base RES-REC para visualización y descarga</span>
          </label>
        </div>

        {showBaseTable && (
          <div style={{ background: '#FFFFFF', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #CBD5E1', marginTop: '0.85rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem', flexWrap: 'wrap', gap: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <input
                  type="text"
                  placeholder="Buscar por UMR, Área, Concesión..."
                  value={baseSearch}
                  onChange={(e) => setBaseSearch(e.target.value)}
                  style={{
                    padding: '0.4rem 0.65rem',
                    borderRadius: '0.25rem',
                    border: '1px solid #94A3B8',
                    fontSize: '0.85rem',
                    width: '17.5rem',
                  }}
                />
                <span style={{ fontSize: '0.8rem', color: '#64748B' }}>
                  ({filteredBaseRows.length} registros encontrados de {currentData?.base_rows_count || 0})
                </span>
              </div>

              <button
                onClick={exportBaseCsv}
                style={{
                  padding: '0.4rem 0.85rem',
                  background: '#0F4C66',
                  color: '#FFFFFF',
                  border: 'none',
                  borderRadius: '0.25rem',
                  fontWeight: 600,
                  fontSize: '0.84rem',
                  cursor: 'pointer',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.375rem',
                }}
              >
                📥 Descargar Base RES-REC (CSV)
              </button>
            </div>

            <DataTable
              columns={[
                'UMR ID',
                'Área',
                'Concesión',
                'Operador',
                'Part.',
                'ResRec',
                'Categoría',
                'Fluido',
                'Métrico Gross',
                'Imperial Gross',
                'BOE Gross',
                'Métrico Net',
                'Imperial Net',
                'BOE Net',
              ]}
              rows={baseTableRows}
            />
            {filteredBaseRows.length > 100 && (
              <div style={{ fontSize: '0.78rem', color: '#64748B', marginTop: '0.4rem', fontStyle: 'italic' }}>
                * Mostrando las primeras 100 filas en pantalla. Al descargar se exporta la base completa.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
