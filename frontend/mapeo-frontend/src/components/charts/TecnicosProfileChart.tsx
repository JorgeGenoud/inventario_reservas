import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  CAT_RES_COLORS_GAS_LEGACY,
  CAT_RES_COLORS_OIL_LEGACY,
  CHART_BASE_COLORS,
  TECNICOS_PROFILE_COLORS,
} from '../../theme/chartPalettes';

export interface TecnicosProfileSeries {
  id: string;
  label: string;
  color: string;
  values: number[];
}

export interface TecnicosProfileChartProps {
  title: string;
  xLabels: string[];
  yAxisTitle: string;
  series: TecnicosProfileSeries[];
  stackedArea?: boolean;
  legendTitle?: string;
  height?: number;
}

function computeNiceScale(maxVal: number, targetSteps = 5): { axisMax: number; ticks: number[] } {
  const safeMax = maxVal > 0 ? maxVal : 1;
  const rawStep = safeMax / Math.max(1, targetSteps);
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const norm = rawStep / mag;
  const niceFactor = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
  const step = niceFactor * mag;
  const axisMax = Math.ceil((safeMax * 1.08) / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= axisMax + step * 1e-6; v += step) {
    ticks.push(Number(v.toPrecision(10)));
  }
  return { axisMax: ticks[ticks.length - 1] || axisMax, ticks };
}

function formatTick(val: number): string {
  if (val === 0) return '0';
  if (Math.abs(val) >= 1_000_000) return `${Number((val / 1_000_000).toFixed(1))}M`;
  if (Math.abs(val) >= 10_000) return `${Number((val / 1_000).toFixed(1))}k`;
  return val.toLocaleString('es-AR', { maximumFractionDigits: 2 });
}

export function resolveTecnicosCategoryColor(category: string, isGas: boolean): string {
  const key = String(category || '').trim();
  const palette = isGas ? CAT_RES_COLORS_GAS_LEGACY : CAT_RES_COLORS_OIL_LEGACY;
  return palette[key] ?? palette[key.replace(/-/g, '_')] ?? CHART_BASE_COLORS.unknown;
}

export function resolveTecnicosFluidColor(fluid: string): string {
  return TECNICOS_PROFILE_COLORS[fluid] ?? CHART_BASE_COLORS.primary;
}

export const TecnicosProfileChart: React.FC<TecnicosProfileChartProps> = ({
  title,
  xLabels,
  yAxisTitle,
  series,
  stackedArea = false,
  legendTitle,
  height = 450,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgWidth, setSvgWidth] = useState<number>(980);
  const [hiddenIds, setHiddenIds] = useState<Record<string, boolean>>({});
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const syncWidth = () => {
      const w = Math.floor(el.getBoundingClientRect().width);
      if (w > 280) setSvgWidth(w);
    };
    syncWidth();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(syncWidth);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const visibleSeries = useMemo(
    () => series.filter((s) => !hiddenIds[s.id]),
    [series, hiddenIds],
  );

  const { yMax, yTicks, stackedBands } = useMemo(() => {
    const n = xLabels.length;
    const active = visibleSeries.length > 0 ? visibleSeries : series;

    if (stackedArea) {
      const acc = new Array<number>(n).fill(0);
      const bands = active.map((s) => {
        const y0 = new Array<number>(n);
        const y1 = new Array<number>(n);
        for (let i = 0; i < n; i++) {
          const v = Math.max(0, Number(s.values[i] ?? 0));
          y0[i] = acc[i];
          y1[i] = acc[i] + v;
          acc[i] = y1[i];
        }
        return { series: s, y0, y1 };
      });
      const peak = Math.max(1, ...acc);
      const scale = computeNiceScale(peak, 5);
      return { yMax: scale.axisMax, yTicks: scale.ticks, stackedBands: bands };
    }

    let peak = 1;
    for (const s of active) {
      for (const v of s.values) {
        if (Number.isFinite(v) && v > peak) peak = v;
      }
    }
    const scale = computeNiceScale(peak, 5);
    return { yMax: scale.axisMax, yTicks: scale.ticks, stackedBands: [] };
  }, [xLabels, series, visibleSeries, stackedArea]);

  // Márgenes exactos de _build_single_tecnicos_profile (app.py:L13698-L13705: height=450, l=72, r=30, t=70, b=115)
  const padL = 74;
  const padR = 30;
  const padT = 62;
  const padB = 64;
  const plotW = Math.max(200, svgWidth - padL - padR);
  const plotH = Math.max(180, height - padT - padB);

  const toX = (i: number) =>
    xLabels.length <= 1 ? padL + plotW / 2 : padL + (i / (xLabels.length - 1)) * plotW;
  const toY = (v: number) => padT + plotH - (Math.max(0, v) / Math.max(1e-6, yMax)) * plotH;

  const xTickIndices = useMemo(() => {
    const n = xLabels.length;
    if (n === 0) return [];
    if (n <= 8) return Array.from({ length: n }, (_, i) => i);
    const maxTicks = Math.max(5, Math.min(10, Math.floor(plotW / 95)));
    const step = (n - 1) / (maxTicks - 1);
    const set = new Set<number>([0, n - 1]);
    for (let k = 1; k < maxTicks - 1; k++) set.add(Math.round(k * step));
    return Array.from(set).sort((a, b) => a - b);
  }, [xLabels.length, plotW]);

  const handleMouseMove = (e: React.MouseEvent<SVGSVGElement>) => {
    if (xLabels.length === 0) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = e.clientX - rect.left - padL;
    if (relX < 0 || relX > plotW) {
      setHoverIdx(null);
      return;
    }
    const idx = Math.round((relX / Math.max(1, plotW)) * Math.max(0, xLabels.length - 1));
    setHoverIdx(Math.max(0, Math.min(xLabels.length - 1, idx)));
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        background: CHART_BASE_COLORS.plotBg,
        border: '1px solid #E2E8F0',
        borderRadius: '0.375rem',
        padding: '0.25rem 0 0.75rem 0',
        marginBottom: '1rem',
      }}
    >
      <svg
        width={svgWidth}
        height={height}
        viewBox={`0 0 ${svgWidth} ${height}`}
        style={{ width: '100%', height: `${height}px`, display: 'block', background: '#FFFFFF' }}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setHoverIdx(null)}
      >
        {/* Título estilo plotly_white (app.py:L13699) */}
        <text
          x={20}
          y={32}
          textAnchor="start"
          fontSize="16"
          fontWeight={700}
          fill="#1F2937"
          fontFamily="Arial, sans-serif"
        >
          {title}
        </text>

        {/* Gridlines horizontales Y */}
        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`yg-${tv}`}>
              <line
                x1={padL}
                y1={y}
                x2={padL + plotW}
                y2={y}
                stroke={tv === 0 ? '#C8D4E3' : '#EBF0F8'}
                strokeWidth={tv === 0 ? 1.2 : 1}
              />
              <text
                x={padL - 10}
                y={y + 4}
                textAnchor="end"
                fontSize="12"
                fill="#1F2937"
                fontFamily="Arial, sans-serif"
              >
                {formatTick(tv)}
              </text>
            </g>
          );
        })}

        {/* Gridlines verticales X */}
        {xTickIndices.map((idx) => {
          const x = toX(idx);
          return (
            <g key={`xg-${idx}`}>
              <line x1={x} y1={padT} x2={x} y2={padT + plotH} stroke="#EBF0F8" strokeWidth="1" />
              <text
                x={x}
                y={padT + plotH + 20}
                textAnchor="middle"
                fontSize="12"
                fill="#1F2937"
                fontFamily="Arial, sans-serif"
              >
                {xLabels[idx]}
              </text>
            </g>
          );
        })}

        {/* Títulos de ejes */}
        <text
          x={padL + plotW / 2}
          y={height - 14}
          textAnchor="middle"
          fontSize="13"
          fill="#1F2937"
          fontFamily="Arial, sans-serif"
        >
          Fecha
        </text>
        <text
          x={-(padT + plotH / 2)}
          y={20}
          transform="rotate(-90)"
          textAnchor="middle"
          fontSize="13"
          fill="#1F2937"
          fontFamily="Arial, sans-serif"
        >
          {yAxisTitle}
        </text>

        {/* Trazas: Área apilada (stackgroup="categoria") o Líneas (width=2.2) */}
        {stackedArea
          ? stackedBands.map(({ series: s, y0, y1 }) => {
              if (xLabels.length === 0) return null;
              const topPts = y1.map((v, i) => `${toX(i).toFixed(1)},${toY(v).toFixed(1)}`);
              const botPts = y0
                .map((v, i) => `${toX(i).toFixed(1)},${toY(v).toFixed(1)}`)
                .reverse();
              const polyPts = [...topPts, ...botPts].join(' ');
              return (
                <g key={`band-${s.id}`}>
                  <polygon points={polyPts} fill={s.color} fillOpacity="0.88" stroke="none" />
                  <polyline
                    points={topPts.join(' ')}
                    fill="none"
                    stroke={s.color}
                    strokeWidth="1.1"
                  />
                </g>
              );
            })
          : visibleSeries.map((s) => {
              const pts = s.values
                .map((v, i) => `${toX(i).toFixed(1)},${toY(v).toFixed(1)}`)
                .join(' ');
              return (
                <polyline
                  key={`line-${s.id}`}
                  points={pts}
                  fill="none"
                  stroke={s.color}
                  strokeWidth="2.2"
                  strokeLinejoin="round"
                  strokeLinecap="round"
                />
              );
            })}

        {/* Crosshair vertical hovermode="x unified" */}
        {hoverIdx !== null && (
          <line
            x1={toX(hoverIdx)}
            y1={padT}
            x2={toX(hoverIdx)}
            y2={padT + plotH}
            stroke="rgba(31,41,55,0.45)"
            strokeWidth="1"
            strokeDasharray="3,3"
            pointerEvents="none"
          />
        )}
      </svg>

      {/* Tooltip unificado hovermode="x unified" */}
      {hoverIdx !== null && (
        <div
          style={{
            position: 'absolute',
            left: Math.min(svgWidth - 230, Math.max(padL + 8, toX(hoverIdx) + 12)),
            top: padT + 10,
            background: 'rgba(255,255,255,0.97)',
            border: '1px solid #CBD5E1',
            borderRadius: '0.375rem',
            padding: '0.375rem 0.625rem',
            fontSize: '0.7188rem',
            fontFamily: 'Arial, sans-serif',
            color: '#1F2937',
            boxShadow: '0 2px 10px rgba(0,0,0,0.12)',
            pointerEvents: 'none',
            zIndex: 20,
            minWidth: '10.625rem',
          }}
        >
          <div style={{ fontWeight: 800, marginBottom: '0.25rem', borderBottom: '1px solid #E2E8F0', paddingBottom: '0.125rem' }}>
            {xLabels[hoverIdx]}
          </div>
          {visibleSeries.map((s) => {
            const val = Number(s.values[hoverIdx] ?? 0);
            if (Math.abs(val) <= 1e-9) return null;
            return (
              <div key={`tt-${s.id}`} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '0.625rem', lineHeight: 1.4 }}>
                <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3125rem' }}>
                  <span style={{ width: '0.5625rem', height: '0.5625rem', background: s.color, borderRadius: '0.125rem', display: 'inline-block' }} />
                  <b>{s.label}:</b>
                </span>
                <span>
                  {val.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} {yAxisTitle}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {/* Leyenda horizontal centrada abajo (app.py:L13702-L13703) */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '0.375rem 0.875rem',
          padding: '0.25rem 1rem 0 1rem',
          fontFamily: 'Arial, sans-serif',
          fontSize: '0.75rem',
          color: '#1F2937',
        }}
      >
        {legendTitle && <span style={{ fontWeight: 700, marginRight: '0.25rem' }}>{legendTitle}</span>}
        {series.map((s) => {
          const isHidden = !!hiddenIds[s.id];
          return (
            <button
              key={`leg-${s.id}`}
              type="button"
              onClick={() => setHiddenIds((prev) => ({ ...prev, [s.id]: !prev[s.id] }))}
              title="Click para mostrar/ocultar serie"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.3125rem',
                background: 'transparent',
                border: 'none',
                padding: '0.125rem 0.25rem',
                cursor: 'pointer',
                fontSize: '0.75rem',
                fontFamily: 'Arial, sans-serif',
                color: '#1F2937',
                opacity: isHidden ? 0.35 : 1,
                textDecoration: isHidden ? 'line-through' : 'none',
              }}
            >
              <span
                style={{
                  width: stackedArea ? '12px' : '18px',
                  height: stackedArea ? '12px' : '2.5px',
                  background: s.color,
                  borderRadius: stackedArea ? '2px' : '0',
                  display: 'inline-block',
                }}
              />
              <span>{s.label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
