import React, { useEffect, useMemo, useState } from 'react';
import { MarcoType, WellRecord } from '../../data/mockData';
import {
  MultiFilterInventoryRequestDto,
  TecnicosMonthlyProfilePoint,
  TecnicosQueryRequestDto,
  TecnicosResponseDto,
  TecnicosSummaryRow,
  mastersApi,
} from '../../api/mastersApi';
import {
  Checkbox,
  DataTable,
  Expander,
  KpiRow,
  MultiSelect,
  Toggle,
} from '../ui/StreamlitWidgets';

import {
  TecnicosProfileChart,
  resolveTecnicosCategoryColor,
  resolveTecnicosFluidColor,
} from '../charts/TecnicosProfileChart';

import { downloadBlob } from '../../utils/download';

type UnitSystem = 'Volumen Métrico' | 'Volumen Imperial' | 'Volumen BOE';
type HorizonType = 'FIN DE VIDA UTIL' | 'FIN DE CONCESION';
type RateMode = 'Volumen mensual' | 'Producción diaria';

function formatNumberEs(val: unknown): string {
  const num = Number(val ?? 0);
  if (!Number.isFinite(num)) return '0';
  return num.toLocaleString('es-AR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
}

const SectionTitleBanner: React.FC<{
  icon: string;
  title: string;
  subtitle?: string;
}> = ({ icon, title, subtitle }) => (
  <div
    style={{
      marginTop: '1.1rem',
      marginBottom: '0.75rem',
      padding: '0.70rem 0.85rem',
      borderLeft: '6px solid #0065BD',
      background: 'linear-gradient(90deg, #EBF8FF 0%, #FFFFFF 85%)',
      borderRadius: '0.625rem',
      boxShadow: '0 1px 4px rgba(0, 101, 189, 0.10)',
    }}
  >
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: '0.50rem',
        color: '#004A8F',
        fontSize: '1.22rem',
        fontWeight: 800,
        lineHeight: 1.15,
      }}
    >
      <span style={{ fontSize: '1.30rem' }}>{icon}</span>
      <span>{title}</span>
    </div>
    {subtitle && (
      <div
        style={{
          fontSize: '0.88rem',
          fontWeight: 500,
          color: '#52657A',
          marginTop: '0.15rem',
          lineHeight: 1.35,
        }}
      >
        {subtitle}
      </div>
    )}
  </div>
);

const TecnicosSummaryTable: React.FC<{
  title: string;
  rows: TecnicosSummaryRow[];
  volumeColumns: string[];
  showSectionBanner?: boolean;
}> = ({ title, rows, volumeColumns, showSectionBanner = false }) => {
  if (!rows.length || !volumeColumns.length) {
    return (
      <div style={{ marginBottom: '1rem' }}>
        {showSectionBanner && (
          <SectionTitleBanner
            icon="📊"
            title={title}
            subtitle="Resumen agregado del escenario técnico filtrado"
          />
        )}
        <div className="st-alert info">
          No hay volumenes para construir la tabla resumen.
        </div>
      </div>
    );
  }

  // Agrupación jerárquica exacta de _build_tecnicos_corporate_table_html (app.py:L13287-L13430):
  // - Fila subtotal AdR (#0d6677 texto blanco negrita)
  // - Filas Cat_Actual indentadas 28px (#f3f7f9 / #ffffff)
  // - Fila Total general al pie (#156082 texto blanco negrita)
  const detailRows = rows.filter((r) => !r.is_total && String(r.AdR ?? '').trim() !== 'Total general');
  const explicitTotalRow = rows.find((r) => r.is_total || String(r.AdR ?? '').trim() === 'Total general');

  const adrOrder: string[] = [];
  const rowsByAdr = new Map<string, TecnicosSummaryRow[]>();
  for (const r of detailRows) {
    const adr = String(r.AdR ?? '(sin dato)').trim() || '(sin dato)';
    if (!rowsByAdr.has(adr)) {
      adrOrder.push(adr);
      rowsByAdr.set(adr, []);
    }
    rowsByAdr.get(adr)!.push(r);
  }

  const grandTotals: Record<string, number> = {};
  for (const col of volumeColumns) {
    grandTotals[col] = explicitTotalRow
      ? Number(explicitTotalRow[col] ?? 0)
      : detailRows.reduce((acc, r) => acc + (Number(r[col]) || 0), 0);
  }

  let detailCounter = 0;

  return (
    <div style={{ marginBottom: '1rem' }}>
      {showSectionBanner && (
        <SectionTitleBanner
          icon="📊"
          title={title}
          subtitle="Resumen agregado del escenario técnico filtrado"
        />
      )}

      {/* Tabla corporativa jerárquica (Paleta oficial YPF: Azul #0065BD / Azul Oscuro #004A8F / Celeste #7FD4FA) */}
      <div
        style={{
          fontFamily: 'inherit',
          color: '#1E293B',
          background: '#FFFFFF',
          border: '1px solid #CBEAFC',
          borderRadius: '0.5rem',
          padding: '0.65rem 0.75rem',
          overflowX: 'auto',
          boxShadow: '0 1px 4px rgba(0, 101, 189, 0.06)',
        }}
      >
        <div style={{ fontSize: '1rem', fontWeight: 800, color: '#0065BD', margin: '0 0 0.4375rem 0' }}>
          {title}
        </div>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.75rem', tableLayout: 'auto' }}>
          <thead>
            <tr>
              <th
                style={{
                  background: '#0065BD',
                  color: '#FFFFFF',
                  border: '1px solid #7FD4FA',
                  padding: '0.375rem 0.4375rem',
                  textAlign: 'left',
                  whiteSpace: 'nowrap',
                }}
              >
                AdR / Cat. RES
              </th>
              {volumeColumns.map((col) => (
                <th
                  key={col}
                  style={{
                    background: '#0065BD',
                    color: '#FFFFFF',
                    border: '1px solid #7FD4FA',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'right',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {adrOrder.map((adr) => {
              const adrRows = rowsByAdr.get(adr) ?? [];
              const adrTotals: Record<string, number> = {};
              for (const col of volumeColumns) {
                adrTotals[col] = adrRows.reduce((acc, r) => acc + (Number(r[col]) || 0), 0);
              }

              return (
                <React.Fragment key={`grp-${adr}`}>
                  {/* Fila Subtotal AdR (Azul YPF Oscuro #004A8F) */}
                  <tr>
                    <td
                      style={{
                        background: '#004A8F',
                        color: '#FFFFFF',
                        fontWeight: 800,
                        border: '1px solid #CBEAFC',
                        padding: '0.3125rem 0.4375rem',
                        textAlign: 'left',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {adr}
                    </td>
                    {volumeColumns.map((col) => (
                      <td
                        key={`adr-${adr}-${col}`}
                        style={{
                          background: '#004A8F',
                          color: '#FFFFFF',
                          fontWeight: 800,
                          border: '1px solid #CBEAFC',
                          padding: '0.3125rem 0.4375rem',
                          textAlign: 'right',
                          whiteSpace: 'nowrap',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {formatNumberEs(adrTotals[col])}
                      </td>
                    ))}
                  </tr>

                  {/* Filas de categorías indentadas 28px */}
                  {adrRows.map((row, rIdx) => {
                    const bg = detailCounter % 2 === 0 ? '#F3F9FD' : '#FFFFFF';
                    detailCounter += 1;
                    return (
                      <tr key={`cat-${adr}-${row.Cat_Actual}-${rIdx}`}>
                        <td
                          style={{
                            background: bg,
                            border: '1px solid #CBEAFC',
                            padding: '0.3125rem 0.4375rem 0.3125rem 1.75rem',
                            textAlign: 'left',
                            whiteSpace: 'nowrap',
                          }}
                        >
                          {row.Cat_Actual || '(vacío)'}
                        </td>
                        {volumeColumns.map((col) => (
                          <td
                            key={`val-${adr}-${rIdx}-${col}`}
                            style={{
                              background: bg,
                              border: '1px solid #CBEAFC',
                              padding: '0.3125rem 0.4375rem',
                              textAlign: 'right',
                              whiteSpace: 'nowrap',
                              fontVariantNumeric: 'tabular-nums',
                            }}
                          >
                            {formatNumberEs(row[col])}
                          </td>
                        ))}
                      </tr>
                    );
                  })}
                </React.Fragment>
              );
            })}

            {/* Fila Total general (Azul YPF #0065BD) */}
            <tr>
              <td
                style={{
                  background: '#0065BD',
                  color: '#FFFFFF',
                  fontWeight: 800,
                  border: '1px solid #7FD4FA',
                  padding: '0.375rem 0.4375rem',
                  textAlign: 'left',
                  whiteSpace: 'nowrap',
                }}
              >
                Total general
              </td>
              {volumeColumns.map((col) => (
                <td
                  key={`tot-${col}`}
                  style={{
                    background: '#0065BD',
                    color: '#FFFFFF',
                    fontWeight: 800,
                    border: '1px solid #7FD4FA',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'right',
                    whiteSpace: 'nowrap',
                    fontVariantNumeric: 'tabular-nums',
                  }}
                >
                  {formatNumberEs(grandTotals[col])}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
};

const MonthlyProfileChart: React.FC<{
  title: string;
  points: TecnicosMonthlyProfilePoint[];
  fluids: Array<keyof Pick<TecnicosMonthlyProfilePoint, 'Primaria' | 'Condensado' | 'NGL' | 'Gasolina' | 'Gas Libre' | 'Gas Disuelto'>>;
  unitLabel: string;
  stackByCategory: boolean;
  rateModeLabel?: string;
  chartType?: 'bar' | 'line';
}> = ({ title, points, fluids, unitLabel, stackByCategory, rateModeLabel = 'Volumen mensual' }) => {
  const isGas = fluids.every((f) => f === 'Gas Libre' || f === 'Gas Disuelto');

  const { months, seriesKeys, matrix } = useMemo(() => {
    const monthSet = new Set<string>();
    const keySet = new Set<string>();
    const map = new Map<string, number>();

    for (const p of points) {
      let rowHasPositive = false;
      for (const f of fluids) {
        if (Math.abs(Number(p[f] ?? 0)) > 0) {
          rowHasPositive = true;
          break;
        }
      }
      if (!rowHasPositive) continue;
      monthSet.add(p.fecha_ym);

      if (stackByCategory) {
        const key = p.categoria || '(vacío)';
        keySet.add(key);
        const total = fluids.reduce((acc, f) => acc + Number(p[f] ?? 0), 0);
        const mk = `${p.fecha_ym}__${key}`;
        map.set(mk, (map.get(mk) ?? 0) + total);
      } else {
        for (const f of fluids) {
          const val = Number(p[f] ?? 0);
          if (val !== 0) {
            keySet.add(f);
            const mk = `${p.fecha_ym}__${f}`;
            map.set(mk, (map.get(mk) ?? 0) + val);
          }
        }
      }
    }

    return {
      months: Array.from(monthSet).sort(),
      seriesKeys: Array.from(keySet),
      matrix: map,
    };
  }, [points, fluids, stackByCategory]);

  if (!months.length || !seriesKeys.length) {
    return (
      <div className="st-alert info">
        {fluids.join(' y ')} no tiene valores mayores que cero para el contexto actual.
      </div>
    );
  }

  const shortTitle = title.replace(/^Perfil\s+/i, '');
  const chartSeries = seriesKeys.map((k) => ({
    id: k,
    label: k,
    color: stackByCategory ? resolveTecnicosCategoryColor(k, isGas) : resolveTecnicosFluidColor(k),
    values: months.map((m) => Math.max(0, matrix.get(`${m}__${k}`) ?? 0)),
  }));

  return (
    <TecnicosProfileChart
      title={`${shortTitle} | ${rateModeLabel}`}
      xLabels={months}
      yAxisTitle={unitLabel}
      series={chartSeries}
      stackedArea={stackByCategory}
      legendTitle={stackByCategory ? 'Categoría' : undefined}
      height={450}
    />
  );
};

export const TecnicosTab: React.FC<{
  wells: WellRecord[];
  marco: MarcoType;
  activeFilterDto?: MultiFilterInventoryRequestDto;
  liveTecnicos?: TecnicosResponseDto | null;
}> = ({ wells, marco, activeFilterDto, liveTecnicos }) => {
  const [archivosSel, setArchivosSel] = useState<string[]>([]);
  const [sistemaUnidades, setSistemaUnidades] = useState<UnitSystem>('Volumen Métrico');
  const [horizonteTecnico, setHorizonteTecnico] = useState<HorizonType>('FIN DE VIDA UTIL');
  const [documentosSel, setDocumentosSel] = useState<string[]>([]);
  const [categoriasSel, setCategoriasSel] = useState<string[]>([]);
  const [draftInicioMes, setDraftInicioMes] = useState<string>('');
  const [draftFinMes, setDraftFinMes] = useState<string>('');
  const [appliedInicioMes, setAppliedInicioMes] = useState<string | null>(null);
  const [appliedFinMes, setAppliedFinMes] = useState<string | null>(null);

  const [showMainProfiles, setShowMainProfiles] = useState(false);
  const [showAssociatedLiquids, setShowAssociatedLiquids] = useState(false);
  const [rateMode, setRateMode] = useState<RateMode>('Volumen mensual');
  const [stackCategories, setStackCategories] = useState(false);
  const [showPostFcProfiles, setShowPostFcProfiles] = useState(false);
  const [showFullData, setShowFullData] = useState(false);

  const [tecnicosData, setTecnicosData] = useState<TecnicosResponseDto | null>(liveTecnicos ?? null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const queryDto: TecnicosQueryRequestDto | null = useMemo(() => {
    if (!activeFilterDto) return null;
    return {
      ...activeFilterDto,
      tecnicos_archivos: archivosSel,
      sistema_unidades: sistemaUnidades,
      horizonte_tecnico: horizonteTecnico,
      tecnicos_documentos: documentosSel,
      tecnicos_categorias: categoriasSel,
      inicio_mes: appliedInicioMes,
      fin_mes: appliedFinMes,
      profile_rate_mode: rateMode,
      include_post_fc_profiles: showPostFcProfiles,
      include_full_data: showFullData,
    };
  }, [
    activeFilterDto,
    archivosSel,
    sistemaUnidades,
    horizonteTecnico,
    documentosSel,
    categoriasSel,
    appliedInicioMes,
    appliedFinMes,
    rateMode,
    showPostFcProfiles,
    showFullData,
  ]);

  useEffect(() => {
    if (!queryDto) {
      setTecnicosData(liveTecnicos ?? null);
      return;
    }
    let mounted = true;
    const controller = new AbortController();
    setLoading(true);
    setErrorMsg(null);
    mastersApi
      .getTecnicos(queryDto, controller.signal)
      .then((res) => {
        if (!mounted || controller.signal.aborted) return;
        setTecnicosData(res);
        const minM = res.applied_range?.min_month ?? '';
        const maxM = res.applied_range?.max_month ?? '';
        setDraftInicioMes((prev) => (res.options?.months?.includes(prev) ? prev : minM));
        setDraftFinMes((prev) => (res.options?.months?.includes(prev) ? prev : maxM));
        setLoading(false);
      })
      .catch((err) => {
        if (!mounted || controller.signal.aborted || (err instanceof Error && err.name === 'AbortError')) return;
        setLoading(false);
        setErrorMsg(err instanceof Error ? err.message : 'Error consultando Volúmenes Técnicos');
      });
    return () => {
      mounted = false;
      controller.abort();
    };
  }, [queryDto]);

  const data = tecnicosData;
  const horizonteShort = horizonteTecnico === 'FIN DE CONCESION' ? 'FC' : 'FVU';
  const contextTitle = `Volúmenes TÉCNICOS | ${marco} | ${horizonteShort} | ${sistemaUnidades}`;

  const archivoOptions = data?.options?.archivos ?? [];
  const docOptions = data?.options?.documentos ?? [];
  const catOptions = data?.options?.categorias ?? [];
  const monthOptions = data?.options?.months ?? [];
  const volumeColumns = data?.volume_columns ?? [];
  const unitMeta = data?.unit_meta;

  const liquidUnitLabel =
    rateMode === 'Producción diaria' && unitMeta?.token === 'METRIC'
      ? 'm3/d'
      : (unitMeta?.liquid_unit ?? 'Km3');
  const gasUnitLabel =
    rateMode === 'Producción diaria' && unitMeta?.token === 'METRIC'
      ? 'Km3/d'
      : (unitMeta?.gas_unit ?? 'Mm3');

  const handleExport = async (fmt: 'txt' | 'xlsx') => {
    if (!queryDto) return;
    try {
      setErrorMsg(null);
      const blob = await mastersApi.exportTecnicos(queryDto, fmt);
      const suffix = `${marco}_${horizonteShort}_${sistemaUnidades.replace(/\s+/g, '_')}`;
      downloadBlob(blob, `volumenes_tecnicos_${suffix}.${fmt}`);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : `Error exportando archivo ${fmt.toUpperCase()}`);
    }
  };

  const fullDataRows = data?.full_data ?? [];
  const fullDataCols = fullDataRows.length ? Object.keys(fullDataRows[0]) : [];

  return (
    <div>
      <h2 style={{ fontSize: '1.45rem', margin: '0.2rem 0 0.75rem 0' }}>{contextTitle}</h2>

      <KpiRow
        items={[
          { label: 'Pozos Inventario', value: String(wells.length) },
          { label: 'UMR IDs Activos', value: String(data?.active_umr_count ?? 0) },
          { label: 'Registros Técnicos', value: String(data?.total_records_aggregated ?? 0) },
        ]}
      />

      {errorMsg && <div className="st-alert error">{errorMsg}</div>}
      {loading && <div className="st-alert info">Calculando Volúmenes TÉCNICOS...</div>}

      <SectionTitleBanner
        icon="🎛️"
        title="Filtros de Volumenes TÉCNICOS"
        subtitle="Sistema, horizonte, Pozo/Perfil, categoría y rango mensual"
      />

      <div style={{ marginBottom: '0.9rem' }}>
        <MultiSelect
          label="Archivo fuente Agrupa Pozos"
          options={archivoOptions}
          selected={archivosSel}
          onChange={setArchivosSel}
          placeholder="Todos los archivos"
        />

        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(0, 1fr) minmax(0, 1.35fr)',
            gap: '1.5rem',
            marginTop: '0.65rem',
            marginBottom: '0.65rem',
          }}
        >
          <div>
            <div className="st-label" style={{ marginBottom: '0.35rem' }}>Sistema de unidades</div>
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
              {(['Volumen Métrico', 'Volumen Imperial', 'Volumen BOE'] as UnitSystem[]).map((u) => (
                <label
                  key={u}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '0.38rem',
                    fontSize: '0.92rem',
                    color: '#111827',
                    cursor: 'pointer',
                  }}
                >
                  <input
                    type="radio"
                    name="tecnicos_sistema_unidades_radio"
                    checked={sistemaUnidades === u}
                    onChange={() => setSistemaUnidades(u)}
                    style={{ accentColor: '#0065BD', width: 16, height: 16, cursor: 'pointer' }}
                  />
                  <span>{u}</span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <div className="st-label" style={{ marginBottom: '0.35rem' }}>Ver Volumenes TÉCNICOS a:</div>
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
              {(['FIN DE VIDA UTIL', 'FIN DE CONCESION'] as HorizonType[]).map((h) => (
                <label
                  key={h}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '0.38rem',
                    fontSize: '0.92rem',
                    color: '#111827',
                    cursor: 'pointer',
                  }}
                >
                  <input
                    type="radio"
                    name="tecnicos_horizonte_radio"
                    checked={horizonteTecnico === h}
                    onChange={() => setHorizonteTecnico(h)}
                    style={{ accentColor: '#0065BD', width: 16, height: 16, cursor: 'pointer' }}
                  />
                  <span>{h}</span>
                </label>
              ))}
            </div>
          </div>
        </div>

        <div className="st-cols-2">
          <MultiSelect
            label="Pozo/Perfil"
            options={docOptions}
            selected={documentosSel}
            onChange={setDocumentosSel}
            placeholder="Todos los pozos/perfiles"
          />
          <MultiSelect
            label="Cat_Actual"
            options={catOptions}
            selected={categoriasSel}
            onChange={setCategoriasSel}
            placeholder="Todas las categorías"
          />
        </div>

        {monthOptions.length > 0 && (
          <div style={{ marginTop: '0.6rem' }}>
            <div style={{ fontSize: '0.78rem', color: '#475569', marginBottom: '0.35rem' }}>
              Rango disponible del contexto actual: <strong>{data?.applied_range?.min_month}</strong> a{' '}
              <strong>{data?.applied_range?.max_month}</strong>
            </div>
            <div className="st-cols-2">
              <div className="st-field">
                <label className="st-label">Inicio: Mes-Año</label>
                <select
                  className="st-select"
                  value={draftInicioMes}
                  onChange={(e) => setDraftInicioMes(e.target.value)}
                >
                  {monthOptions.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              </div>
              <div className="st-field">
                <label className="st-label">Fin: Mes-Año</label>
                <select
                  className="st-select"
                  value={draftFinMes}
                  onChange={(e) => setDraftFinMes(e.target.value)}
                >
                  {monthOptions.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <button
              type="button"
              className="st-btn full"
              style={{ marginTop: '0.35rem' }}
              onClick={() => {
                setAppliedInicioMes(draftInicioMes || null);
                setAppliedFinMes(draftFinMes || null);
              }}
            >
              Aplicar rango de fechas
            </button>
            {data?.applied_range?.invalid ? (
              <div className="st-alert error" style={{ marginTop: '0.4rem' }}>
                El mes Inicio no puede ser posterior al mes Fin.
              </div>
            ) : (
              <div style={{ fontSize: '0.78rem', color: '#475569', marginTop: '0.3rem' }}>
                Rango aplicado: <strong>{data?.applied_range?.inicio_mes}</strong> a{' '}
                <strong>{data?.applied_range?.fin_mes}</strong>
              </div>
            )}
          </div>
        )}
      </div>

      <TecnicosSummaryTable
        title={`Resumen Volumenes TÉCNICOS | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
        rows={data?.summary_principal ?? []}
        volumeColumns={volumeColumns}
        showSectionBanner
      />

      {horizonteTecnico === 'FIN DE CONCESION' && (
        <Expander
          title={`Resumen Volumen TÉCNICO POST FC | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
          defaultExpanded={false}
        >
          <TecnicosSummaryTable
            title={`Resumen Volumen TÉCNICO POST FC | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
            rows={data?.summary_post_fc ?? []}
            volumeColumns={volumeColumns}
          />
        </Expander>
      )}

      <SectionTitleBanner
        icon="📈"
        title="Perfiles mensuales"
        subtitle="Primaria y Gas se muestran juntos; líquidos asociados son opcionales"
      />

      <div style={{ marginBottom: '0.9rem' }}>
        <Checkbox
          label="MOSTRAR GRÁFICOS DE PETRÓLEO / GAS"
          checked={showMainProfiles}
          onChange={setShowMainProfiles}
        />
        <Checkbox
          label="MOSTRAR GRÁFICOS DE SUBPRODUCTOS (COND / NGL / GASO)"
          checked={showAssociatedLiquids}
          onChange={setShowAssociatedLiquids}
          disabled={!showMainProfiles}
        />

        <div className="st-cols-2" style={{ marginTop: '0.45rem', marginBottom: '0.55rem', alignItems: 'center' }}>
          <div>
            <div className="st-label" style={{ marginBottom: '0.35rem' }}>Magnitud del perfil</div>
            <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
              {(['Volumen mensual', 'Producción diaria'] as RateMode[]).map((rm) => (
                <label
                  key={rm}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '0.38rem',
                    fontSize: '0.92rem',
                    color: showMainProfiles ? '#111827' : '#94A3B8',
                    cursor: showMainProfiles ? 'pointer' : 'not-allowed',
                  }}
                >
                  <input
                    type="radio"
                    name="tecnicos_profile_rate_mode"
                    checked={rateMode === rm}
                    disabled={!showMainProfiles}
                    onChange={() => setRateMode(rm)}
                    style={{ accentColor: '#0065BD', width: 16, height: 16, cursor: showMainProfiles ? 'pointer' : 'not-allowed' }}
                  />
                  <span>{rm}</span>
                </label>
              ))}
            </div>
          </div>
          <div>
            <Toggle
              label="Desglosar por categoría de reservas"
              checked={stackCategories}
              onChange={setStackCategories}
              disabled={!showMainProfiles}
            />
          </div>
        </div>

        {showMainProfiles && (
          <>
            <MonthlyProfileChart
              title={`Perfil Primaria | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
              points={data?.monthly_profiles ?? []}
              fluids={['Primaria']}
              unitLabel={liquidUnitLabel}
              rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
              stackByCategory={stackCategories}
              chartType="line"
            />
            <MonthlyProfileChart
              title={`Perfil Gas | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
              points={data?.monthly_profiles ?? []}
              fluids={['Gas Libre', 'Gas Disuelto']}
              unitLabel={gasUnitLabel}
              rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
              stackByCategory={stackCategories}
              chartType="line"
            />
            {showAssociatedLiquids && (
              <MonthlyProfileChart
                title={`Perfil Condensado / NGL / Gasolina | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
                points={data?.monthly_profiles ?? []}
                fluids={['Condensado', 'NGL', 'Gasolina']}
                unitLabel={liquidUnitLabel}
                rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
                stackByCategory={stackCategories}
                chartType="line"
              />
            )}
            {horizonteTecnico === 'FIN DE CONCESION' && (
              <Expander title="Perfiles mensuales POST FC" defaultExpanded={false}>
                <Checkbox
                  label="CALCULAR PERFILES POST FC"
                  checked={showPostFcProfiles}
                  onChange={setShowPostFcProfiles}
                />
                {showPostFcProfiles && (
                  <>
                    <MonthlyProfileChart
                      title={`Perfil POST FC - Primaria | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
                      points={data?.post_fc_profiles ?? []}
                      fluids={['Primaria']}
                      unitLabel={liquidUnitLabel}
                      rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
                      stackByCategory={stackCategories}
                      chartType="line"
                    />
                    <MonthlyProfileChart
                      title={`Perfil POST FC - Gas | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
                      points={data?.post_fc_profiles ?? []}
                      fluids={['Gas Libre', 'Gas Disuelto']}
                      unitLabel={gasUnitLabel}
                      rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
                      stackByCategory={stackCategories}
                      chartType="line"
                    />
                    {showAssociatedLiquids && (
                      <MonthlyProfileChart
                        title={`Perfil POST FC - Condensado / NGL / Gasolina | ${marco} | ${horizonteShort} | ${sistemaUnidades}`}
                        points={data?.post_fc_profiles ?? []}
                        fluids={['Condensado', 'NGL', 'Gasolina']}
                        unitLabel={liquidUnitLabel}
                        rateModeLabel={rateMode === 'Producción diaria' ? 'Producción diaria promedio' : 'Volumen mensual'}
                        stackByCategory={stackCategories}
                        chartType="line"
                      />
                    )}
                  </>
                )}
              </Expander>
            )}
          </>
        )}
      </div>

      <SectionTitleBanner
        icon="📦"
        title="Datos completos"
        subtitle="Visualización y exportación del escenario filtrado"
      />

      <div>
        <Checkbox
          label="MOSTRAR DATOS TÉCNICOS COMPLETOS"
          checked={showFullData}
          onChange={setShowFullData}
        />
        {showFullData && (
          <>
            <div style={{ fontSize: '0.8rem', color: '#475569', margin: '0.35rem 0' }}>
              Registros disponibles: {(data?.full_data_total ?? 0).toLocaleString('es-AR')}
            </div>
            <DataTable columns={fullDataCols} rows={fullDataRows} />
            <div className="st-cols-2" style={{ marginTop: '0.6rem' }}>
              <button type="button" className="st-btn full" onClick={() => handleExport('txt')}>
                Descargar TXT tabulado
              </button>
              <button type="button" className="st-btn full" onClick={() => handleExport('xlsx')}>
                Descargar Excel
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
};
