import React, { useEffect, useMemo, useRef, useState } from 'react';
import { CHART_BASE_COLORS, ENHANCED_FALLBACK_COLORS } from '../../theme/chartPalettes';

export interface TypeWellCurvePoint {
  Periodo: number;
  value: number;
}

export interface TypeWellCurveSeries {
  name: string;
  points: TypeWellCurvePoint[];
}

export interface TypeWellCurveChartProps {
  title: string;
  titleColor: string;
  yaxisTitle: string;
  rateUnit: string;
  series: TypeWellCurveSeries[];
  legendTitle?: string;
  height?: number;
  attachedToHeader?: boolean;
  maxPointsPerCurve?: number | null;
}

function thinCurvePoints(points: TypeWellCurvePoint[], maxPoints: number | null | undefined): TypeWellCurvePoint[] {
  if (!maxPoints || maxPoints <= 0 || points.length <= maxPoints) return points;
  const indices = new Set<number>([0, points.length - 1]);
  for (let i = 0; i < maxPoints; i++) {
    const idx = Math.round((i * (points.length - 1)) / Math.max(1, maxPoints - 1));
    indices.add(idx);
  }
  return Array.from(indices)
    .sort((a, b) => a - b)
    .map((idx) => points[idx]);
}

function computeNiceTicks(maxVal: number, targetSteps = 5): { axisMax: number; ticks: number[] } {
  const safeMax = maxVal > 0 ? maxVal : 1;
  const rawStep = safeMax / Math.max(1, targetSteps);
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const norm = rawStep / mag;
  const niceFactor = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
  const step = niceFactor * mag;
  const axisMax = Math.ceil((safeMax * 1.05) / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= axisMax + step * 1e-6; v += step) {
    ticks.push(Number(v.toPrecision(10)));
  }
  return { axisMax: ticks[ticks.length - 1] || axisMax, ticks };
}

export const TypeWellCurveChart: React.FC<TypeWellCurveChartProps> = ({
  title,
  titleColor,
  yaxisTitle,
  rateUnit,
  series,
  legendTitle = 'Curva visible',
  height = 455,
  attachedToHeader = false,
  maxPointsPerCurve = null,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgWidth, setSvgWidth] = useState<number>(560);
  const [hiddenCurves, setHiddenCurves] = useState<Record<string, boolean>>({});
  const [hoverInfo, setHoverInfo] = useState<{
    x: number;
    y: number;
    curveName: string;
    periodo: number;
    value: number;
    color: string;
  } | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const syncWidth = () => {
      const w = Math.floor(el.getBoundingClientRect().width);
      if (w > 220) setSvgWidth(w);
    };
    syncWidth();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(syncWidth);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const visibleSeries = useMemo(
    () => series.filter((s) => !hiddenCurves[s.name]),
    [series, hiddenCurves],
  );

  const { xMax, xTicks, yMax, yTicks } = useMemo(() => {
    const active = visibleSeries.length > 0 ? visibleSeries : series;
    let maxP = 1;
    let maxV = 1;
    for (const s of active) {
      for (const pt of s.points) {
        if (Number.isFinite(pt.Periodo) && pt.Periodo > maxP) maxP = pt.Periodo;
        if (Number.isFinite(pt.value) && pt.value > maxV) maxV = pt.value;
      }
    }
    const xScale = computeNiceTicks(maxP, 5);
    const yScale = computeNiceTicks(maxV, 5);
    return {
      xMax: xScale.axisMax,
      xTicks: xScale.ticks,
      yMax: yScale.axisMax,
      yTicks: yScale.ticks,
    };
  }, [series, visibleSeries]);

  // Márgenes idénticos a _build_pt_curve_fig en app.py:L30384-L30465
  const padL = 82;
  const padR = 28;
  const padT = 64;
  const padB = 58;
  const plotW = Math.max(120, svgWidth - padL - padR);
  const plotH = Math.max(180, height - padT - padB);

  const toX = (periodo: number) => padL + (Math.max(0, periodo) / Math.max(1e-6, xMax)) * plotW;
  const toY = (val: number) => padT + plotH - (Math.max(0, val) / Math.max(1e-6, yMax)) * plotH;

  const toggleCurve = (name: string) => {
    setHiddenCurves((prev) => ({ ...prev, [name]: !prev[name] }));
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        background: CHART_BASE_COLORS.plotBg,
        padding: '0.25rem 0.25rem 0.75rem 0.25rem',
        borderRadius: attachedToHeader ? '0 0 4px 4px' : '6px',
        border: attachedToHeader ? '2px solid #156082' : '1px solid #E2E8F0',
        borderTop: attachedToHeader ? 'none' : undefined,
      }}
    >
      <svg
        width={svgWidth}
        height={height}
        viewBox={`0 0 ${svgWidth} ${height}`}
        style={{ width: '100%', height: `${height}px`, display: 'block', background: '#FFFFFF' }}
        onMouseLeave={() => setHoverInfo(null)}
      >
        {/* Título centrado: 20px Arial Black bold, color green/red (app.py:L30385-L30394) */}
        <text
          x={svgWidth / 2}
          y={34}
          textAnchor="middle"
          fontSize="20"
          fontWeight={900}
          fill={titleColor}
          fontFamily="'Arial Black', Arial, sans-serif"
        >
          {title}
        </text>

        {/* Grilla vertical X (app.py:L30428-L30429) */}
        {xTicks.map((tv) => {
          const x = toX(tv);
          return (
            <g key={`xg-${tv}`}>
              <line
                x1={x}
                y1={padT}
                x2={x}
                y2={padT + plotH}
                stroke="rgba(120,120,120,0.24)"
                strokeWidth="1"
              />
              {/* Tick exterior X (app.py:L30435-L30437) */}
              <line
                x1={x}
                y1={padT + plotH}
                x2={x}
                y2={padT + plotH + 5}
                stroke="rgba(40,40,40,0.75)"
                strokeWidth="1"
              />
              <text
                x={x}
                y={padT + plotH + 18}
                textAnchor="middle"
                fontSize="11"
                fill="#1F2937"
                fontFamily="Arial, sans-serif"
              >
                {tv.toLocaleString('es-AR')}
              </text>
            </g>
          );
        })}

        {/* Grilla horizontal Y (app.py:L30454-L30455) */}
        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`yg-${tv}`}>
              <line
                x1={padL}
                y1={y}
                x2={padL + plotW}
                y2={y}
                stroke="rgba(120,120,120,0.24)"
                strokeWidth="1"
              />
              {/* Tick exterior Y (app.py:L30461-L30463) */}
              <line
                x1={padL - 5}
                y1={y}
                x2={padL}
                y2={y}
                stroke="rgba(40,40,40,0.75)"
                strokeWidth="1"
              />
              <text
                x={padL - 9}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#1F2937"
                fontFamily="Arial, sans-serif"
              >
                {tv.toLocaleString('es-AR')}
              </text>
            </g>
          );
        })}

        {/* Marco cerrado mirror=True (app.py:L30431-L30434 & L30457-L30460) */}
        <rect
          x={padL}
          y={padT}
          width={plotW}
          height={plotH}
          fill="none"
          stroke="rgba(40,40,40,0.75)"
          strokeWidth="1.2"
        />

        {/* Título eje X: 13px Arial Black #111827 (app.py:L30416-L30422) */}
        <text
          x={padL + plotW / 2}
          y={height - 14}
          textAnchor="middle"
          fontSize="13"
          fontWeight={900}
          fill="#111827"
          fontFamily="'Arial Black', Arial, sans-serif"
        >
          Periodo
        </text>

        {/* Título eje Y: 13px Arial Black #111827 (app.py:L30442-L30448) */}
        <text
          x={-(padT + plotH / 2)}
          y={20}
          transform="rotate(-90)"
          textAnchor="middle"
          fontSize="13"
          fontWeight={900}
          fill="#111827"
          fontFamily="'Arial Black', Arial, sans-serif"
        >
          {yaxisTitle}
        </text>

        {/* Curvas (mode="lines", width=2.0, opacity=0.90, ENHANCED_FALLBACK_COLORS) */}
        {series.map((curve, idx) => {
          if (hiddenCurves[curve.name] || curve.points.length === 0) return null;
          const color = ENHANCED_FALLBACK_COLORS[idx % ENHANCED_FALLBACK_COLORS.length];
          const plotPoints = thinCurvePoints(curve.points, maxPointsPerCurve);
          const pts = plotPoints
            .map((p) => `${toX(p.Periodo).toFixed(1)},${toY(p.value).toFixed(1)}`)
            .join(' ');
          return (
            <g key={`curve-${curve.name}`}>
              <polyline
                points={pts}
                fill="none"
                stroke={color}
                strokeWidth="2.0"
                strokeOpacity="0.90"
                strokeLinejoin="round"
                strokeLinecap="round"
              />
              {plotPoints.map((p, pIdx) => {
                const cx = toX(p.Periodo);
                const cy = toY(p.value);
                return (
                  <circle
                    key={`pt-${idx}-${pIdx}`}
                    cx={cx}
                    cy={cy}
                    r={4}
                    fill="transparent"
                    style={{ cursor: 'crosshair' }}
                    onMouseEnter={() =>
                      setHoverInfo({
                        x: cx,
                        y: cy,
                        curveName: curve.name,
                        periodo: p.Periodo,
                        value: p.value,
                        color,
                      })
                    }
                  />
                );
              })}
            </g>
          );
        })}

        {/* Indicador de punto activo */}
        {hoverInfo && (
          <circle
            cx={hoverInfo.x}
            cy={hoverInfo.y}
            r={4.2}
            fill={hoverInfo.color}
            stroke="#FFFFFF"
            strokeWidth="1.5"
            pointerEvents="none"
          />
        )}
      </svg>

      {/* Tooltip estilo Plotly hovertemplate (app.py:L30373-L30378) */}
      {hoverInfo && (
        <div
          style={{
            position: 'absolute',
            left: Math.min(svgWidth - 220, Math.max(12, hoverInfo.x + 12)),
            top: Math.max(10, hoverInfo.y - 46),
            background: '#FFFFFF',
            border: `1.5px solid ${hoverInfo.color}`,
            borderRadius: '0.25rem',
            padding: '0.3125rem 0.5rem',
            fontSize: '0.6875rem',
            fontFamily: 'Arial, sans-serif',
            color: '#111827',
            boxShadow: '0 2px 8px rgba(0,0,0,0.12)',
            pointerEvents: 'none',
            zIndex: 20,
            maxWidth: '13.4375rem',
          }}
        >
          <div style={{ fontWeight: 700, marginBottom: '0.125rem', wordBreak: 'break-word' }}>
            {hoverInfo.curveName}
          </div>
          <div>Periodo: {hoverInfo.periodo}</div>
          <div>
            Caudal: {hoverInfo.value.toLocaleString('es-AR', { minimumFractionDigits: 3, maximumFractionDigits: 3 })}{' '}
            {rateUnit}
          </div>
        </div>
      )}

      {/* Leyenda horizontal abajo (app.py:L30396-L30410) */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          alignItems: 'center',
          gap: '0.375rem 0.875rem',
          padding: '0.375rem 0.75rem 0.125rem 0.75rem',
          fontFamily: 'Arial, sans-serif',
          fontSize: '0.625rem',
          color: '#111827',
        }}
      >
        <span style={{ fontWeight: 700, color: '#111827', marginRight: '0.25rem' }}>{legendTitle}</span>
        {series.map((c, idx) => {
          const color = ENHANCED_FALLBACK_COLORS[idx % ENHANCED_FALLBACK_COLORS.length];
          const isHidden = !!hiddenCurves[c.name];
          return (
            <button
              key={`leg-${c.name}`}
              type="button"
              onClick={() => toggleCurve(c.name)}
              title="Click para mostrar/ocultar curva"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.3125rem',
                background: 'transparent',
                border: 'none',
                padding: '0.0625rem 0.125rem',
                cursor: 'pointer',
                fontSize: '0.625rem',
                fontFamily: 'Arial, sans-serif',
                color: '#111827',
                opacity: isHidden ? 0.35 : 1,
                textDecoration: isHidden ? 'line-through' : 'none',
              }}
            >
              <span
                style={{
                  width: '1.125rem',
                  height: '0.1562rem',
                  background: color,
                  display: 'inline-block',
                  flexShrink: 0,
                }}
              />
              <span>{c.name}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
