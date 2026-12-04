import React, { useState } from 'react';
import { CategoryMode, MarcoType, WellRecord } from '../../data/mockData';
import { Checkbox, Expander, KpiRow } from '../ui/StreamlitWidgets';

export interface ClassificationSummaryResponseDto {
  reserves_cumulative?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
  reserves_detail?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
  unclassified_categories?: Array<{ categoria: string; count: number }>;
  prms_resources?: {
    contingent_detail?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
    contingent_cumulative?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
    prospective?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
    outside_project?: Array<{ categoria: string; total: number; oil: number; gas: number }>;
  };
}

interface ClassificationSummarySectionProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  liveClassification?: ClassificationSummaryResponseDto | null;
}

export function normalizeCategory(value: string | null | undefined): string {
  if (!value) return '';
  let text = String(value).trim().toUpperCase();
  if (text.includes('|')) {
    text = text.split('|').pop()!.trim();
  }
  return text.replace(/\s+/g, '').replace(/_/g, '-');
}

export const ClassificationSummarySection: React.FC<ClassificationSummarySectionProps> = ({
  wells,
  marco,
  categoryMode,
  liveClassification,
}) => {
  const [calcEnabled, setCalcEnabled] = useState(false);
  const [includeProvedDeveloped, setIncludeProvedDeveloped] = useState(true);
  const [showProvedBreakdown, setShowProvedBreakdown] = useState(false);

  // Normalización de pozos con categorías según el marco y modo
  const normalizedWells = wells.map((w) => {
    const rawCat =
      marco === 'SEC'
        ? categoryMode === 'NUEVA'
          ? w.catSecNueva
          : w.catSecPrevia
        : categoryMode === 'NUEVA'
        ? w.catPrmsNueva
        : w.catPrmsPrevia;
    return {
      ...w,
      normCat: normalizeCategory(rawCat),
    };
  });

  // Excluir UPS si existiera
  const activeWells = normalizedWells.filter((w) => w.normCat !== 'UPS');
  const upsCount = normalizedWells.length - activeWells.length;

  // Fluidos presentes
  const hasOil = activeWells.some((w) => w.fluido === 'Oil');
  const hasGas = activeWells.some((w) => w.fluido === 'Gas');
  const visibleFluids: ('Oil' | 'Gas')[] = [];
  if (hasOil) visibleFluids.push('Oil');
  if (hasGas) visibleFluids.push('Gas');

  // Categorías de reservas acordadas en Streamlit
  const provedDevelopedCats = new Set(['CDEP', 'CDNP', 'PD', 'PDNP']);
  const provedUndevelopedCats = new Set(['CND', 'PND', 'PND_J']);
  const probableCats = new Set(['PRO', 'PRO_J']);
  const possibleCats = new Set(['POS', 'POS_J']);

  const countForCats = (cats: Set<string>, fluid?: 'Oil' | 'Gas') => {
    return activeWells.filter(
      (w) => cats.has(w.normCat) && (fluid ? w.fluido === fluid : true)
    ).length;
  };

  // Conteos
  const devCount = countForCats(provedDevelopedCats);
  const devOil = countForCats(provedDevelopedCats, 'Oil');
  const devGas = countForCats(provedDevelopedCats, 'Gas');

  const undevCount = countForCats(provedUndevelopedCats);
  const undevOil = countForCats(provedUndevelopedCats, 'Oil');
  const undevGas = countForCats(provedUndevelopedCats, 'Gas');

  const provedTotalCount = (includeProvedDeveloped ? devCount : 0) + undevCount;
  const provedTotalOil = (includeProvedDeveloped ? devOil : 0) + undevOil;
  const provedTotalGas = (includeProvedDeveloped ? devGas : 0) + undevGas;

  const probCount = countForCats(probableCats);
  const probOil = countForCats(probableCats, 'Oil');
  const probGas = countForCats(probableCats, 'Gas');

  const possCount = countForCats(possibleCats);
  const possOil = countForCats(possibleCats, 'Oil');
  const possGas = countForCats(possibleCats, 'Gas');

  // Acumulados 1P, 2P, 3P
  const p1Count = provedTotalCount;
  const p1Oil = provedTotalOil;
  const p1Gas = provedTotalGas;

  const p2Count = provedTotalCount + probCount;
  const p2Oil = provedTotalOil + probOil;
  const p2Gas = provedTotalGas + probGas;

  const p3Count = provedTotalCount + probCount + possCount;
  const p3Oil = provedTotalOil + probOil + possOil;
  const p3Gas = provedTotalGas + probGas + possGas;

  // Recursos contingentes PRMS
  const c1Cats = new Set(['C1', 'C1-P', 'C1_P', 'C1-E', 'C1-NV', 'C1-SD']);
  const c2Cats = new Set(['C2', 'C2-P', 'C2_P', 'C2-E', 'C2-NV', 'C2-SD']);
  const c3Cats = new Set(['C3', 'C3-P', 'C3_P', 'C3-E', 'C3-NV', 'C3-SD']);

  const c1Count = countForCats(c1Cats);
  const c2Count = countForCats(c2Cats);
  const c3Count = countForCats(c3Cats);

  const cum1C = c1Count;
  const cum2C = c1Count + c2Count;
  const cum3C = c1Count + c2Count + c3Count;

  // Paneles de gráficos (Total, Oil, Gas)
  const panels: { label: string; fluid?: 'Oil' | 'Gas' }[] = [];
  if (visibleFluids.length > 1) {
    panels.push({ label: 'Total' });
    visibleFluids.forEach((f) => panels.push({ label: f, fluid: f }));
  } else if (visibleFluids.length === 1) {
    panels.push({ label: visibleFluids[0], fluid: visibleFluids[0] });
  } else {
    panels.push({ label: 'Total' });
  }

  // Helper para renderizar gráfico de barras verticales
  const renderVerticalBars = (
    panelTitle: string,
    fluidFilter?: 'Oil' | 'Gas',
    isCumulative: boolean = false
  ) => {
    const curDev = countForCats(provedDevelopedCats, fluidFilter);
    const curUndev = countForCats(provedUndevelopedCats, fluidFilter);
    const curProvedTotal = (includeProvedDeveloped ? curDev : 0) + curUndev;
    const curProb = countForCats(probableCats, fluidFilter);
    const curPoss = countForCats(possibleCats, fluidFilter);

    const cur1P = curProvedTotal;
    const cur2P = curProvedTotal + curProb;
    const cur3P = curProvedTotal + curProb + curPoss;

    const dataItems = isCumulative
      ? [
          { label: '1P', value: cur1P, color: '#0065BD' },
          { label: '2P', value: cur2P, color: '#03BFFE' },
          { label: '3P', value: cur3P, color: '#0451DD' },
        ]
      : [
          {
            label: 'Probadas',
            isStacked: showProvedBreakdown,
            devVal: includeProvedDeveloped ? curDev : 0,
            undevVal: curUndev,
            totalVal: curProvedTotal,
            color: '#0065BD',
          },
          { label: 'Probables', totalVal: curProb, color: '#03BFFE' },
          { label: 'Posibles', totalVal: curPoss, color: '#0451DD' },
        ];

    const maxVal = Math.max(
      1,
      ...dataItems.map((d) => (isCumulative ? (d as any).value : (d as any).totalVal))
    );
    const topYRange = Math.ceil(maxVal * 1.25);

    const chartW = 320;
    const chartH = 260;
    const padL = 48;
    const padR = 20;
    const padT = 32;
    const padB = 40;
    const plotW = chartW - padL - padR;
    const plotH = chartH - padT - padB;

    const yTicks = [0, Math.round(topYRange / 2), topYRange];

    return (
      <div
        key={panelTitle}
        style={{
          flex: 1,
          minWidth: '260px',
          background: '#FFFFFF',
          border: '1px solid #E5E7EB',
          borderRadius: '6px',
          padding: '0.6rem',
        }}
      >
        <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#111827', marginBottom: '0.4rem', textAlign: 'center' }}>
          {panelTitle}
        </div>

        <svg viewBox={`0 0 ${chartW} ${chartH}`} style={{ width: '100%', height: 'auto', display: 'block' }}>
          {/* Guías horizontales */}
          {yTicks.map((tv) => {
            const yp = padT + plotH - (tv / topYRange) * plotH;
            return (
              <g key={tv}>
                <line x1={padL} y1={yp} x2={padL + plotW} y2={yp} stroke="#F1F5F9" strokeWidth={1} strokeDasharray={tv === 0 ? undefined : '2 2'} />
                <text x={padL - 8} y={yp + 4} textAnchor="end" fontSize="10" fill="#6B7280" fontFamily="Arial">
                  {tv}
                </text>
              </g>
            );
          })}

          <line x1={padL} y1={padT + plotH} x2={padL + plotW} y2={padT + plotH} stroke="#9CA3AF" strokeWidth={1.2} />

          {/* Barras */}
          {dataItems.map((item, idx) => {
            const colW = plotW / dataItems.length;
            const barW = Math.min(48, colW * 0.6);
            const cx = padL + idx * colW + colW / 2;
            const bx = cx - barW / 2;

            if (isCumulative) {
              const cumItem = item as { label: string; value: number; color: string };
              const bh = (cumItem.value / topYRange) * plotH;
              const by = padT + plotH - bh;

              return (
                <g key={cumItem.label}>
                  <rect
                    x={bx}
                    y={by}
                    width={barW}
                    height={bh}
                    fill={cumItem.color}
                    rx={3}
                    ry={3}
                    stroke="#374151"
                    strokeWidth={1}
                  />
                  {cumItem.value > 0 && (
                    <text x={cx} y={by - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#111827" fontFamily="Arial">
                      {cumItem.value.toLocaleString('es-AR')}
                    </text>
                  )}
                  <text x={cx} y={padT + plotH + 16} textAnchor="middle" fontSize="11" fontWeight="700" fill="#374151" fontFamily="Arial">
                    {cumItem.label}
                  </text>
                </g>
              );
            }

            // Caso no acumulativo
            const nonCum = item as {
              label: string;
              isStacked?: boolean;
              devVal?: number;
              undevVal?: number;
              totalVal: number;
              color: string;
            };

            if (nonCum.isStacked) {
              // Barra apilada de Probadas
              const devH = ((nonCum.devVal ?? 0) / topYRange) * plotH;
              const undevH = ((nonCum.undevVal ?? 0) / topYRange) * plotH;
              const totalH = devH + undevH;

              const devY = padT + plotH - devH;
              const undevY = devY - undevH;

              return (
                <g key={nonCum.label}>
                  {/* Desarrolladas */}
                  {devH > 0 && (
                    <rect
                      x={bx}
                      y={devY}
                      width={barW}
                      height={devH}
                      fill="#7FD4FA"
                      stroke="#0288D1"
                      strokeWidth={1}
                    />
                  )}
                  {/* No Desarrolladas */}
                  {undevH > 0 && (
                    <rect
                      x={bx}
                      y={undevY}
                      width={barW}
                      height={undevH}
                      fill="#0065BD"
                      rx={3}
                      ry={3}
                      stroke="#004A8F"
                      strokeWidth={1}
                    />
                  )}
                  {/* Número total arriba */}
                  {nonCum.totalVal > 0 && (
                    <text x={cx} y={undevY - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#111827" fontFamily="Arial">
                      {nonCum.totalVal.toLocaleString('es-AR')}
                    </text>
                  )}
                  <text x={cx} y={padT + plotH + 16} textAnchor="middle" fontSize="11" fontWeight="700" fill="#374151" fontFamily="Arial">
                    {nonCum.label}
                  </text>
                </g>
              );
            }

            // Barra simple
            const bh = (nonCum.totalVal / topYRange) * plotH;
            const by = padT + plotH - bh;

            return (
              <g key={nonCum.label}>
                <rect
                  x={bx}
                  y={by}
                  width={barW}
                  height={bh}
                  fill={nonCum.color}
                  rx={3}
                  ry={3}
                  stroke="#374151"
                  strokeWidth={1}
                />
                {nonCum.totalVal > 0 && (
                  <text x={cx} y={by - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#111827" fontFamily="Arial">
                    {nonCum.totalVal.toLocaleString('es-AR')}
                  </text>
                )}
                <text x={cx} y={padT + plotH + 16} textAnchor="middle" fontSize="11" fontWeight="700" fill="#374151" fontFamily="Arial">
                  {nonCum.label}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Leyenda si está desglosado */}
        {!isCumulative && showProvedBreakdown && (
          <div style={{ display: 'flex', justifyContent: 'center', gap: '0.8rem', marginTop: '0.4rem', fontSize: '0.72rem' }}>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
              <span style={{ width: '10px', height: '10px', background: '#7FD4FA', borderRadius: '2px', border: '1px solid #0288D1' }} />
              Prob. Desarrolladas
            </span>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '3px' }}>
              <span style={{ width: '10px', height: '10px', background: '#0065BD', borderRadius: '2px', border: '1px solid #004A8F' }} />
              Prob. No Desarrolladas
            </span>
          </div>
        )}
      </div>
    );
  };

  return (
    <Expander title="📋 Resumen de clasificación de pozos SEC / PRMS" defaultExpanded={false}>
      {/* Switch de cálculo oficial */}
      <label className="st-toggle-row" onClick={() => setCalcEnabled((v) => !v)} style={{ cursor: 'pointer' }}>
        <span className={`st-toggle-switch ${calcEnabled ? 'on' : ''}`}>
          <span className="st-toggle-knob" />
        </span>
        <span style={{ fontWeight: 600 }}>Calcular y mostrar resumen ({marco})</span>
      </label>

      {!calcEnabled ? (
        <p className="st-caption" style={{ marginTop: '0.4rem', marginBottom: 0 }}>
          Resumen desactivado por defecto para acelerar la carga del mapa. Activá el switch para visualizar las tablas y gráficos {marco}.
        </p>
      ) : (
        <div style={{ marginTop: '0.75rem' }}>
          {/* Título de sección */}
          <div style={{ marginBottom: '0.75rem' }}>
            <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)', fontFamily: 'var(--st-font-display)' }}>
              📋 Resumen {marco} de pozos por clasificación
            </h4>
            <p style={{ margin: '2px 0', fontSize: '0.78rem', color: '#6B7280' }}>
              Conteo de pozos. Respeta Nueva/Previa, filtros y Fluido Principal.
            </p>
            <p style={{ margin: '2px 0', fontSize: '0.74rem', color: '#4B5563' }}>
              Categoría: <b>{categoryMode}</b> | Fluidos visibles: <b>{visibleFluids.join(', ') || 'Sin informar'}</b> | Base: <b>{activeWells.length.toLocaleString('es-AR')}</b> pozos | UPS excluidos: <b>{upsCount}</b>.
            </p>
          </div>

          <div className="st-alert info" style={{ padding: '0.55rem 0.8rem', fontSize: '0.8rem', marginBottom: '0.8rem' }}>
            ℹ️ Todos los valores de esta sección representan cantidad de pozos o posiciones. No representan volúmenes de reservas ni de recursos.
          </div>

          {/* Opciones oficiales de checkboxes */}
          <div style={{ display: 'flex', gap: '1.5rem', marginBottom: '0.85rem', flexWrap: 'wrap' }}>
            <Checkbox
              label="Incluir Probadas desarrolladas"
              checked={includeProvedDeveloped}
              onChange={setIncludeProvedDeveloped}
            />
            <Checkbox
              label="Mostrar desglose de Probadas"
              checked={showProvedBreakdown}
              onChange={setShowProvedBreakdown}
            />
          </div>

          {/* KPI Row compacto */}
          <KpiRow
            items={[
              { label: '1P (Probadas)', value: p1Count.toLocaleString('es-AR') },
              { label: '2P (1P + Probables)', value: p2Count.toLocaleString('es-AR') },
              { label: '3P (2P + Posibles)', value: p3Count.toLocaleString('es-AR') },
            ]}
          />

          {/* TABLA PRINCIPAL DE RESERVAS */}
          <div style={{ marginTop: '0.9rem', marginBottom: '0.6rem' }}>
            <div style={{ overflowX: 'auto', border: '1px solid #CBD5E1', borderRadius: '6px' }}>
              <table style={{ width: '100%', fontSize: '0.82rem', borderCollapse: 'collapse', textAlign: 'right', fontFamily: 'var(--st-font, "Open Sans", sans-serif)' }}>
                <thead>
                  <tr style={{ background: 'var(--mapeo-primary, #0065BD)', color: '#FFFFFF', fontFamily: 'var(--st-font-display, "DIN", sans-serif)' }}>
                    <th style={{ padding: '7px 12px', textAlign: 'left', fontWeight: 700 }}>Clasificación</th>
                    <th style={{ padding: '7px 12px', fontWeight: 700 }}>N° de Pozos</th>
                    {visibleFluids.map((f) => (
                      <th key={f} style={{ padding: '7px 12px', fontWeight: 700 }}>{f} · N° de Pozos</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {showProvedBreakdown ? (
                    <>
                      {includeProvedDeveloped && (
                        <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                          <td style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 600 }}>Probadas desarrolladas</td>
                          <td style={{ padding: '6px 12px', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>{devCount.toLocaleString('es-AR')}</td>
                          {hasOil && <td style={{ padding: '6px 12px' }}>{devOil.toLocaleString('es-AR')}</td>}
                          {hasGas && <td style={{ padding: '6px 12px' }}>{devGas.toLocaleString('es-AR')}</td>}
                        </tr>
                      )}
                      <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#F8FAFC' }}>
                        <td style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 600 }}>Probadas no desarrolladas</td>
                        <td style={{ padding: '6px 12px', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>{undevCount.toLocaleString('es-AR')}</td>
                        {hasOil && <td style={{ padding: '6px 12px' }}>{undevOil.toLocaleString('es-AR')}</td>}
                        {hasGas && <td style={{ padding: '6px 12px' }}>{undevGas.toLocaleString('es-AR')}</td>}
                      </tr>
                    </>
                  ) : (
                    <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                      <td style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 600 }}>Probadas</td>
                      <td style={{ padding: '6px 12px', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>{provedTotalCount.toLocaleString('es-AR')}</td>
                      {hasOil && <td style={{ padding: '6px 12px' }}>{provedTotalOil.toLocaleString('es-AR')}</td>}
                      {hasGas && <td style={{ padding: '6px 12px' }}>{provedTotalGas.toLocaleString('es-AR')}</td>}
                    </tr>
                  )}
                  <tr style={{ borderBottom: '1px solid #E2E8F0', background: showProvedBreakdown ? '#FFFFFF' : '#F8FAFC' }}>
                    <td style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 600 }}>Probables</td>
                    <td style={{ padding: '6px 12px', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>{probCount.toLocaleString('es-AR')}</td>
                    {hasOil && <td style={{ padding: '6px 12px' }}>{probOil.toLocaleString('es-AR')}</td>}
                    {hasGas && <td style={{ padding: '6px 12px' }}>{probGas.toLocaleString('es-AR')}</td>}
                  </tr>
                  <tr style={{ borderBottom: '1px solid #E2E8F0', background: showProvedBreakdown ? '#F8FAFC' : '#FFFFFF' }}>
                    <td style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 600 }}>Posibles</td>
                    <td style={{ padding: '6px 12px', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>{possCount.toLocaleString('es-AR')}</td>
                    {hasOil && <td style={{ padding: '6px 12px' }}>{possOil.toLocaleString('es-AR')}</td>}
                    {hasGas && <td style={{ padding: '6px 12px' }}>{possGas.toLocaleString('es-AR')}</td>}
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* NOTA DESTACADA (LA QUE CITÓ EL USUARIO) */}
          <div
            style={{
              margin: '0.65rem 0 1.1rem 0',
              padding: '0.75rem 0.95rem',
              background: '#EAF3F6',
              borderLeft: '5px solid #156082',
              borderRadius: '6px',
              color: '#1F2937',
              fontSize: '0.92rem',
              lineHeight: 1.6,
              fontWeight: 600,
              boxShadow: '0 1px 3px rgba(0,0,0,0.04)',
            }}
          >
            <span style={{ marginRight: '0.4rem', fontSize: '1rem' }}>ℹ️</span>
            <strong>Nota:</strong>&nbsp;
            {showProvedBreakdown ? (
              <span>
                <b>Probadas desarrolladas</b> = CDEP + CDNP &nbsp;//&nbsp; <b>Probadas no desarrolladas</b> = CND
              </span>
            ) : includeProvedDeveloped ? (
              <span>
                <b>Probadas</b> = CDEP + CDNP + CND
              </span>
            ) : (
              <span>
                <b>Probadas</b> = CND &nbsp;//&nbsp; CDEP y CDNP están excluidas del análisis
              </span>
            )}
          </div>

          {/* EL GRÁFICO QUE FALTABA EN REACT: "Cantidad de pozos por clasificación" */}
          <div style={{ marginBottom: '1.25rem' }}>
            <div style={{ fontWeight: 700, fontSize: '0.92rem', color: '#1E293B', marginBottom: '0.5rem' }}>
              📊 Cantidad de pozos por clasificación
            </div>
            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              {panels.map((p) => renderVerticalBars(p.label, p.fluid, false))}
            </div>
          </div>

          {/* EXPANDER RESUMEN ACUMULATIVO 1P / 2P / 3P */}
          <Expander title="Resumen acumulativo 1P / 2P / 3P" defaultExpanded={true}>
            <div style={{ overflowX: 'auto', border: '1px solid #CBD5E1', borderRadius: '6px', marginBottom: '0.6rem' }}>
              <table style={{ width: '100%', fontSize: '0.82rem', borderCollapse: 'collapse', textAlign: 'right' }}>
                <thead>
                  <tr style={{ background: '#0F766E', color: '#FFFFFF' }}>
                    <th style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 700 }}>Categoría</th>
                    <th style={{ padding: '6px 12px', fontWeight: 700 }}>Total</th>
                    {hasOil && <th style={{ padding: '6px 12px', fontWeight: 700 }}>Oil</th>}
                    {hasGas && <th style={{ padding: '6px 12px', fontWeight: 700 }}>Gas</th>}
                  </tr>
                </thead>
                <tbody>
                  <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                    <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>1P</td>
                    <td style={{ padding: '5px 12px', fontWeight: 700, color: '#0F766E' }}>{p1Count.toLocaleString('es-AR')}</td>
                    {hasOil && <td style={{ padding: '5px 12px' }}>{p1Oil.toLocaleString('es-AR')}</td>}
                    {hasGas && <td style={{ padding: '5px 12px' }}>{p1Gas.toLocaleString('es-AR')}</td>}
                  </tr>
                  <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#F8FAFC' }}>
                    <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>2P</td>
                    <td style={{ padding: '5px 12px', fontWeight: 700, color: '#0F766E' }}>{p2Count.toLocaleString('es-AR')}</td>
                    {hasOil && <td style={{ padding: '5px 12px' }}>{p2Oil.toLocaleString('es-AR')}</td>}
                    {hasGas && <td style={{ padding: '5px 12px' }}>{p2Gas.toLocaleString('es-AR')}</td>}
                  </tr>
                  <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                    <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>3P</td>
                    <td style={{ padding: '5px 12px', fontWeight: 700, color: '#0F766E' }}>{p3Count.toLocaleString('es-AR')}</td>
                    {hasOil && <td style={{ padding: '5px 12px' }}>{p3Oil.toLocaleString('es-AR')}</td>}
                    {hasGas && <td style={{ padding: '5px 12px' }}>{p3Gas.toLocaleString('es-AR')}</td>}
                  </tr>
                </tbody>
              </table>
            </div>

            <div style={{ fontSize: '0.82rem', color: '#4B5563', marginBottom: '0.8rem' }}>
              <b>1P</b> = Probadas &nbsp;&nbsp;//&nbsp;&nbsp; <b>2P</b> = 1P + Probables &nbsp;&nbsp;//&nbsp;&nbsp; <b>3P</b> = 2P + Posibles
            </div>

            {/* Gráficos acumulativos */}
            <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#1E293B', marginBottom: '0.4rem' }}>
              Cantidad de pozos acumulada: 1P / 2P / 3P
            </div>
            <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
              {panels.map((p) => renderVerticalBars(`Acumulado ${p.label}`, p.fluid, true))}
            </div>
          </Expander>

          {/* RECURSOS CONTINGENTES (PRMS) */}
          {marco === 'PRMS' && (
            <div style={{ marginTop: '0.8rem' }}>
              <Expander title="🟤 Recursos contingentes (PRMS)" defaultExpanded={false}>
                <KpiRow
                  items={[
                    { label: '1C', value: cum1C.toLocaleString('es-AR') },
                    { label: '2C (1C + 2C)', value: cum2C.toLocaleString('es-AR') },
                    { label: '3C (2C + 3C)', value: cum3C.toLocaleString('es-AR') },
                  ]}
                />
                <div style={{ overflowX: 'auto', border: '1px solid #CBD5E1', borderRadius: '6px', marginTop: '0.6rem' }}>
                  <table style={{ width: '100%', fontSize: '0.82rem', borderCollapse: 'collapse', textAlign: 'right' }}>
                    <thead>
                      <tr style={{ background: '#78350F', color: '#FFFFFF' }}>
                        <th style={{ padding: '6px 12px', textAlign: 'left', fontWeight: 700 }}>Categoría</th>
                        <th style={{ padding: '6px 12px', fontWeight: 700 }}>Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                        <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>C1-P</td>
                        <td style={{ padding: '5px 12px', fontWeight: 700 }}>{c1Count.toLocaleString('es-AR')}</td>
                      </tr>
                      <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#F8FAFC' }}>
                        <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>C2-P</td>
                        <td style={{ padding: '5px 12px', fontWeight: 700 }}>{c2Count.toLocaleString('es-AR')}</td>
                      </tr>
                      <tr style={{ borderBottom: '1px solid #E2E8F0', background: '#FFFFFF' }}>
                        <td style={{ padding: '5px 12px', textAlign: 'left', fontWeight: 600 }}>C3-P</td>
                        <td style={{ padding: '5px 12px', fontWeight: 700 }}>{c3Count.toLocaleString('es-AR')}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </Expander>
            </div>
          )}
        </div>
      )}
    </Expander>
  );
};
