import React, { useState } from 'react';
import { CategoryMode, ColorMode, MarcoType, WellRecord } from '../../data/mockData';
import { CAT_RES_ORDER } from '../Sidebar';

export const CAT_RES_COLORS_OIL: Record<string, string> = {
  PD: '#6DF000',
  CDEP: '#6DF000',
  PDNP: '#00B050',
  CDNP: '#00B050',
  PND: '#7030A0',
  CND: '#7030A0',
  PRO: '#FFC000',
  POS: '#5B9BD5',
  PND_J: '#7030A0',
  PRO_J: '#FFC000',
  POS_J: '#5B9BD5',
  C1: '#A5A5A5',
  C2: '#7F6000',
  C3: '#4472C4',
  C1_P: '#A5A5A5',
  'C1-P': '#A5A5A5',
  C2_P: '#7F6000',
  'C2-P': '#7F6000',
  C3_P: '#4472C4',
  'C3-P': '#4472C4',
  C1_E: '#A5A5A5',
  C2_E: '#7F6000',
  C3_E: '#4472C4',
  C1_NV: '#A5A5A5',
  U1: '#A5A5A5',
  C2_NV: '#7F6000',
  U2: '#7F6000',
  C3_NV: '#4472C4',
  U3: '#4472C4',
  C1_SD: '#393939',
  'C1-SD': '#393939',
  C2_SD: '#808080',
  'C2-SD': '#808080',
  C3_SD: '#E1E1E1',
  'C3-SD': '#E1E1E1',
  UPS: '#FFFFFF',
  RecProsp: '#E1E1E1',
};

export const CAT_RES_COLORS_GAS: Record<string, string> = {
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
  RecProsp: '#E1E1E1',
};

export function getCatResColor(cat: string, fluid: 'Oil' | 'Gas'): string {
  const c = String(cat).trim();
  const palette = fluid === 'Gas' ? CAT_RES_COLORS_GAS : CAT_RES_COLORS_OIL;
  return palette[c] || (fluid === 'Gas' ? '#DC2626' : '#16A34A');
}

export function getContrastTextColor(hexColor: string): string {
  const hex = hexColor.replace('#', '');
  if (hex.length !== 6) return '#111827';
  const r = parseInt(hex.substring(0, 2), 16);
  const g = parseInt(hex.substring(2, 4), 16);
  const b = parseInt(hex.substring(4, 6), 16);
  const yiq = (r * 299 + g * 587 + b * 114) / 1000;
  return yiq >= 140 ? '#111827' : '#FFFFFF';
}

export function sortCatResKeys(cats: string[]): string[] {
  const map = new Map(CAT_RES_ORDER.map((c, i) => [c, i]));
  return [...cats].sort((a, b) => {
    const ia = map.has(a) ? map.get(a)! : 999;
    const ib = map.has(b) ? map.get(b)! : 999;
    if (ia !== ib) return ia - ib;
    return a.localeCompare(b);
  });
}

export function getWellCategory(w: WellRecord, marco: MarcoType, categoryMode: CategoryMode): string {
  if (marco === 'SEC') {
    return categoryMode === 'NUEVA' ? w.catSecNueva : w.catSecPrevia;
  }
  return categoryMode === 'NUEVA' ? w.catPrmsNueva : w.catPrmsPrevia;
}

interface ActivityStackedChartProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  activityLabelMode: string;
  activityLabelPosition?: string;
  activityLabelOrientation?: string;
}

export const ActivityStackedChart: React.FC<ActivityStackedChartProps> = ({
  wells,
  marco,
  categoryMode,
  colorMode,
  activityLabelMode,
  activityLabelPosition = 'Dentro',
  activityLabelOrientation = 'Horizontal',
}) => {
  const [activeFluidTab, setActiveFluidTab] = useState<'AMBOS' | 'Oil' | 'Gas'>('AMBOS');
  const [hovered, setHovered] = useState<{
    fluid: string;
    year: number;
    cat: string;
    count: number;
    pct: number;
    x: number;
    y: number;
  } | null>(null);

  // Años únicos presentes
  const years = Array.from(
    new Set(
      wells
        .map((w) => w.anio)
        .filter((y): y is number => typeof y === 'number' && y > 0)
    )
  ).sort((a, b) => a - b);

  const effectiveYears = years.length > 0 ? years : [2024, 2025, 2026, 2027, 2028];

  const fluidsToRender: ('Oil' | 'Gas')[] =
    activeFluidTab === 'AMBOS' ? ['Oil', 'Gas'] : [activeFluidTab];

  return (
    <div style={{ position: 'relative', width: '100%', fontFamily: 'Arial, sans-serif' }}>
      {/* Título de Sección oficial de Streamlit */}
      <div style={{ marginBottom: '1rem', borderBottom: '1px solid #E5E7EB', paddingBottom: '0.6rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.5rem' }}>
          <div>
            <h3 style={{ margin: 0, fontSize: '1.05rem', fontWeight: 700, color: '#156082' }}>
              📊 Actividad por Año y Categoría Nueva {marco}
            </h3>
            <p style={{ margin: '0.2rem 0 0 0', fontSize: '0.8rem', color: '#4B5563' }}>
              La actividad se divide por fluido. Cada fluido tiene su propio gráfico y su propia tabla de detalle por año y categoría.
            </p>
          </div>

          {/* Selector de visualización de fluidos */}
          <div style={{ display: 'flex', background: '#F3F4F6', padding: '2px', borderRadius: '6px', border: '1px solid #E5E7EB' }}>
            {(['AMBOS', 'Oil', 'Gas'] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setActiveFluidTab(tab)}
                style={{
                  border: 'none',
                  background: activeFluidTab === tab ? '#FFFFFF' : 'transparent',
                  color: activeFluidTab === tab ? '#156082' : '#4B5563',
                  fontWeight: activeFluidTab === tab ? 700 : 500,
                  fontSize: '0.78rem',
                  padding: '4px 10px',
                  borderRadius: '4px',
                  cursor: 'pointer',
                  boxShadow: activeFluidTab === tab ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                }}
              >
                {tab === 'AMBOS' ? '📊 Ambos Fluidos' : tab === 'Oil' ? '🛢️ Solo Oil' : '🔥 Solo Gas'}
              </button>
            ))}
          </div>
        </div>

        {colorMode !== 'CAT_RES' && (
          <div className="st-alert info" style={{ marginTop: '0.6rem', marginBottom: 0 }}>
            ℹ️ La vista separada Oil / Gas aplica cuando "Color por" está configurado como CAT_RES. Actualmente está en <b>{colorMode}</b>.
          </div>
        )}
      </div>

      {/* Renderizado de Bloques por Fluido */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: '2rem' }}>
        {fluidsToRender.map((fluid) => {
          const fluidWells = wells.filter((w) => w.fluido === fluid);
          const cats = sortCatResKeys(
            Array.from(new Set(fluidWells.map((w) => getWellCategory(w, marco, categoryMode) || 'SIN_DATO')))
          );

          const yearTotals = effectiveYears.map((yr) => {
            const sub = fluidWells.filter((w) => w.anio === yr);
            const byCat = new Map<string, number>();
            for (const w of sub) {
              const c = getWellCategory(w, marco, categoryMode) || 'SIN_DATO';
              byCat.set(c, (byCat.get(c) ?? 0) + 1);
            }
            return { year: yr, total: sub.length, byCat };
          });

          const maxTotal = Math.max(1, ...yearTotals.map((y) => y.total));
          const topRange = Math.ceil(maxTotal * 1.18);

          // Dimensiones del gráfico SVG
          const svgW = 760;
          const svgH = 340;
          const padL = 60;
          const padR = 25;
          const padT = 38;
          const padB = 45;
          const plotW = svgW - padL - padR;
          const plotH = svgH - padT - padB;

          // Totales por categoría para la fila de totales de la tabla
          const catTotals = new Map<string, number>();
          for (const c of cats) {
            let sum = 0;
            for (const yt of yearTotals) {
              sum += yt.byCat.get(c) ?? 0;
            }
            catTotals.set(c, sum);
          }
          const overallTotal = yearTotals.reduce((acc, yt) => acc + yt.total, 0);

          // Ticks del Eje Y
          const yTickSteps = 4;
          const yTicks = Array.from({ length: yTickSteps + 1 }, (_, i) =>
            Math.round((topRange / yTickSteps) * i)
          );

          const isVertical = activityLabelOrientation === 'Vertical';

          return (
            <div key={fluid} className="st-container-border" style={{ padding: '1rem', background: '#FFFFFF' }}>
              {/* Encabezado del bloque por fluido */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.8rem' }}>
                <div>
                  <h4 style={{ margin: 0, fontSize: '0.98rem', fontWeight: 700, color: fluid === 'Oil' ? '#0F766E' : '#B91C1C' }}>
                    {fluid === 'Oil' ? '🛢️' : '🔥'} Actividad por Año - {fluid}
                  </h4>
                  <span style={{ fontSize: '0.78rem', color: '#6B7280' }}>
                    Gráfico y tabla de detalle para {fluid} ({fluidWells.length.toLocaleString('es-AR')} pozos)
                  </span>
                </div>
              </div>

              {fluidWells.length === 0 ? (
                <div className="st-alert info" style={{ padding: '0.6rem 0.8rem', fontSize: '0.82rem' }}>
                  Sin datos para {fluid}.
                </div>
              ) : (
                <>
                  {/* GRÁFICO SVG PROFESIONAL DE BARRAS APILADAS */}
                  <div
                    style={{
                      width: '100%',
                      background: '#FFFFFF',
                      borderRadius: '6px',
                      border: '1px solid #E5E7EB',
                      padding: '0.5rem',
                      boxShadow: 'inset 0 1px 2px rgba(0,0,0,0.02)',
                    }}
                  >
                    <svg
                      viewBox={`0 0 ${svgW} ${svgH}`}
                      style={{ width: '100%', height: 'auto', display: 'block', overflow: 'visible' }}
                    >
                      {/* Fondo blanco del plot */}
                      <rect x={padL} y={padT} width={plotW} height={plotH} fill="#FFFFFF" />

                      {/* Eje Y: Líneas de guía horizontales y etiquetas */}
                      {yTicks.map((tickVal) => {
                        const yPos = padT + plotH - (tickVal / topRange) * plotH;
                        return (
                          <g key={tickVal}>
                            <line
                              x1={padL}
                              y1={yPos}
                              x2={padL + plotW}
                              y2={yPos}
                              stroke="#F1F5F9"
                              strokeWidth={1}
                              strokeDasharray={tickVal === 0 ? undefined : '3 3'}
                            />
                            <text
                              x={padL - 10}
                              y={yPos + 4}
                              textAnchor="end"
                              fontSize="11"
                              fill="#64748B"
                              fontFamily="Arial, sans-serif"
                            >
                              {tickVal.toLocaleString('es-AR')}
                            </text>
                          </g>
                        );
                      })}

                      {/* Título de Eje Y */}
                      <text
                        x={-(padT + plotH / 2)}
                        y={18}
                        transform="rotate(-90)"
                        textAnchor="middle"
                        fontSize="13"
                        fontWeight="700"
                        fill="#334155"
                        fontFamily="Arial, sans-serif"
                      >
                        N° Pozos
                      </text>

                      {/* Línea base del Eje X */}
                      <line
                        x1={padL}
                        y1={padT + plotH}
                        x2={padL + plotW}
                        y2={padT + plotH}
                        stroke="#94A3B8"
                        strokeWidth={1.5}
                      />

                      {/* Título de Eje X */}
                      <text
                        x={padL + plotW / 2}
                        y={svgH - 6}
                        textAnchor="middle"
                        fontSize="12"
                        fontWeight="700"
                        fill="#475569"
                        fontFamily="Arial, sans-serif"
                      >
                        Año
                      </text>

                      {/* BARRAS APILADAS POR AÑO */}
                      {yearTotals.map((row, colIdx) => {
                        const colW = plotW / yearTotals.length;
                        const barW = Math.min(62, colW * 0.65);
                        const centerX = padL + colIdx * colW + colW / 2;
                        const barX = centerX - barW / 2;

                        let currentY = padT + plotH;
                        const totalBarH = (row.total / topRange) * plotH;
                        const topY = padT + plotH - totalBarH;

                        return (
                          <g key={row.year}>
                            {/* Segmentos de la barra */}
                            {cats.map((c, catIdx) => {
                              const cnt = row.byCat.get(c) ?? 0;
                              if (cnt === 0) return null;

                              const segH = (cnt / topRange) * plotH;
                              const segY = currentY - segH;
                              currentY = segY;

                              const color = getCatResColor(c, fluid);
                              const textColor = getContrastTextColor(color);
                              const segPct = Math.round((cnt / Math.max(1, row.total)) * 100);

                              // Regla de etiquetas de segmento
                              const showSegment =
                                (activityLabelMode === 'Segmentos' || activityLabelMode === 'Segmentos + total') &&
                                (activityLabelPosition === 'Fuera' ? segH >= 10 : segH >= 14);

                              const isTopSegment =
                                catIdx ===
                                cats.slice().reverse().findIndex((cx) => (row.byCat.get(cx) ?? 0) > 0);

                              return (
                                <g key={c}>
                                  <rect
                                    x={barX}
                                    y={segY}
                                    width={barW}
                                    height={segH}
                                    fill={color}
                                    stroke="rgba(255,255,255,0.75)"
                                    strokeWidth={0.8}
                                    rx={isTopSegment ? 3 : 0}
                                    ry={isTopSegment ? 3 : 0}
                                    style={{
                                      cursor: 'pointer',
                                      transition: 'opacity 0.15s ease',
                                    }}
                                    onMouseEnter={(e) => {
                                      const rect = e.currentTarget.getBoundingClientRect();
                                      setHovered({
                                        fluid,
                                        year: row.year,
                                        cat: c,
                                        count: cnt,
                                        pct: segPct,
                                        x: rect.left + rect.width / 2,
                                        y: rect.top - 12,
                                      });
                                    }}
                                    onMouseLeave={() => setHovered(null)}
                                  />

                                  {/* Etiqueta interna de segmento */}
                                  {showSegment && (
                                    <text
                                      x={centerX}
                                      y={segY + segH / 2 + 4}
                                      textAnchor="middle"
                                      fontSize="11"
                                      fontWeight="700"
                                      fill={textColor}
                                      fontFamily="Arial, sans-serif"
                                      pointerEvents="none"
                                      transform={
                                        isVertical
                                          ? `rotate(-90 ${centerX} ${segY + segH / 2})`
                                          : undefined
                                      }
                                    >
                                      {cnt}
                                    </text>
                                  )}
                                </g>
                              );
                            })}

                            {/* TOTAL POR AÑO ARRIBA DE CADA BARRA */}
                            {activityLabelMode !== 'Ocultar' &&
                              (activityLabelMode === 'Total por año' ||
                                activityLabelMode === 'Segmentos + total') &&
                              row.total > 0 && (
                                <text
                                  x={centerX}
                                  y={isVertical ? topY - 14 : topY - 7}
                                  textAnchor="middle"
                                  fontSize="13"
                                  fontWeight="700"
                                  fill="#111827"
                                  fontFamily="Arial, sans-serif"
                                  transform={
                                    isVertical
                                      ? `rotate(-90 ${centerX} ${topY - 10})`
                                      : undefined
                                  }
                                >
                                  {row.total.toLocaleString('es-AR')}
                                </text>
                              )}

                            {/* Etiqueta de Año debajo del Eje X */}
                            <text
                              x={centerX}
                              y={padT + plotH + 18}
                              textAnchor="middle"
                              fontSize="12"
                              fontWeight="600"
                              fill="#1E293B"
                              fontFamily="Arial, sans-serif"
                            >
                              {row.year}
                            </text>
                          </g>
                        );
                      })}
                    </svg>
                  </div>

                  {/* LEYENDA HORIZONTAL DE CATEGORÍAS */}
                  <div
                    style={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      gap: '0.6rem',
                      alignItems: 'center',
                      marginTop: '0.75rem',
                      marginBottom: '1.1rem',
                      padding: '0.45rem 0.75rem',
                      background: '#F8FAFC',
                      borderRadius: '6px',
                      border: '1px solid #E2E8F0',
                    }}
                  >
                    <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#475569', marginRight: '0.4rem' }}>
                      {fluid} =&gt;
                    </span>
                    {cats.map((c) => {
                      const count = catTotals.get(c) ?? 0;
                      return (
                        <span
                          key={c}
                          style={{
                            display: 'inline-flex',
                            alignItems: 'center',
                            gap: '0.35rem',
                            fontSize: '0.75rem',
                            color: '#1E293B',
                            fontWeight: 500,
                          }}
                        >
                          <span
                            style={{
                              display: 'inline-block',
                              width: '12px',
                              height: '12px',
                              borderRadius: '2px',
                              background: getCatResColor(c, fluid),
                              border: '1px solid rgba(0,0,0,0.15)',
                            }}
                          />
                          <b>{c}</b> ({count})
                        </span>
                      );
                    })}
                  </div>

                  {/* TABLA DE DOBLE ENTRADA: DETALLE POR AÑO Y CATEGORÍA */}
                  <div>
                    <h5
                      style={{
                        margin: '0 0 0.45rem 0',
                        fontSize: '0.88rem',
                        fontWeight: 700,
                        color: '#1E293B',
                      }}
                    >
                      📋 Detalle {fluid} por Año y Categoría
                    </h5>

                    <div style={{ overflowX: 'auto', border: '1px solid #CBD5E1', borderRadius: '6px' }}>
                      <table
                        style={{
                          width: '100%',
                          fontSize: '0.78rem',
                          borderCollapse: 'collapse',
                          textAlign: 'right',
                          fontFamily: 'Arial, sans-serif',
                        }}
                      >
                        <thead>
                          <tr style={{ background: '#F1F5F9', borderBottom: '1.5px solid #CBD5E1' }}>
                            <th style={{ padding: '6px 10px', textAlign: 'left', fontWeight: 700, color: '#0F172A' }}>
                              Año
                            </th>
                            {cats.map((c) => (
                              <th
                                key={c}
                                style={{
                                  padding: '6px 10px',
                                  fontWeight: 700,
                                  color: '#0F172A',
                                  whiteSpace: 'nowrap',
                                }}
                              >
                                <span
                                  style={{
                                    display: 'inline-block',
                                    width: '10px',
                                    height: '10px',
                                    borderRadius: '2px',
                                    background: getCatResColor(c, fluid),
                                    marginRight: '5px',
                                    verticalAlign: 'middle',
                                    border: '1px solid rgba(0,0,0,0.15)',
                                  }}
                                />
                                {c}
                              </th>
                            ))}
                            <th
                              style={{
                                padding: '6px 12px',
                                fontWeight: 700,
                                background: '#E2E8F0',
                                color: '#0F172A',
                              }}
                            >
                              Total
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {yearTotals.map((row, idx) => (
                            <tr
                              key={row.year}
                              style={{
                                background: idx % 2 === 0 ? '#FFFFFF' : '#F8FAFC',
                                borderBottom: '1px solid #E2E8F0',
                              }}
                            >
                              <td
                                style={{
                                  padding: '5px 10px',
                                  textAlign: 'left',
                                  fontWeight: 700,
                                  color: '#1E293B',
                                }}
                              >
                                {row.year}
                              </td>
                              {cats.map((c) => {
                                const val = row.byCat.get(c) ?? 0;
                                return (
                                  <td
                                    key={c}
                                    style={{
                                      padding: '5px 10px',
                                      color: val > 0 ? '#0F172A' : '#94A3B8',
                                      fontWeight: val > 0 ? 600 : 400,
                                    }}
                                  >
                                    {val > 0 ? val.toLocaleString('es-AR') : '-'}
                                  </td>
                                );
                              })}
                              <td
                                style={{
                                  padding: '5px 12px',
                                  fontWeight: 700,
                                  background: idx % 2 === 0 ? '#F1F5F9' : '#EAEFF5',
                                  color: '#0F172A',
                                }}
                              >
                                {row.total.toLocaleString('es-AR')}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                        <tfoot>
                          <tr
                            style={{
                              background: '#E2E8F0',
                              fontWeight: 700,
                              borderTop: '2px solid #94A3B8',
                              color: '#0F172A',
                            }}
                          >
                            <td style={{ padding: '6px 10px', textAlign: 'left' }}>Total</td>
                            {cats.map((c) => (
                              <td key={c} style={{ padding: '6px 10px' }}>
                                {(catTotals.get(c) ?? 0).toLocaleString('es-AR')}
                              </td>
                            ))}
                            <td style={{ padding: '6px 12px', background: '#CBD5E1', color: '#0F172A' }}>
                              {overallTotal.toLocaleString('es-AR')}
                            </td>
                          </tr>
                        </tfoot>
                      </table>
                    </div>
                  </div>
                </>
              )}
            </div>
          );
        })}
      </div>

      {/* TOOLTIP FLOTANTE EN TIEMPO REAL */}
      {hovered && (
        <div
          style={{
            position: 'fixed',
            left: `${hovered.x}px`,
            top: `${hovered.y}px`,
            transform: 'translate(-50%, -100%)',
            background: 'rgba(15, 23, 42, 0.94)',
            color: '#FFFFFF',
            padding: '0.45rem 0.75rem',
            borderRadius: '6px',
            fontSize: '0.78rem',
            pointerEvents: 'none',
            zIndex: 9999,
            boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06)',
            lineHeight: 1.4,
            whiteSpace: 'nowrap',
          }}
        >
          <div>
            <b>{hovered.fluid}</b> · Año: <b>{hovered.year}</b>
          </div>
          <div>
            Categoría: <b>{hovered.cat}</b>
          </div>
          <div>
            Pozos: <b>{hovered.count}</b> ({hovered.pct}% del año)
          </div>
        </div>
      )}
    </div>
  );
};
