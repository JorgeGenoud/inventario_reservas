import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  CHART_BASE_COLORS,
  resolveResRecProductColor,
} from '../../theme/chartPalettes';
import {
  computeNiceScale,
  formatAxisTick,
  getResRecProductUnit,
} from './resRecChartUtils';

/* ============================================================================
 * 1) Barras apiladas por fluido y categoría (app.py:L15837-L16032)
 * ========================================================================== */
export interface ResRecStackedBarChartProps {
  title: string;
  volumeLabel: string;
  categories: string[];
  fluids: string[];
  matrix: Record<string, number[]>;
  height?: number;
}

export const ResRecStackedBarChart: React.FC<ResRecStackedBarChartProps> = ({
  title,
  volumeLabel,
  categories,
  fluids,
  matrix,
  height = 500,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgWidth, setSvgWidth] = useState<number>(980);
  const [hiddenFluids, setHiddenFluids] = useState<Record<string, boolean>>({});
  const [hoverInfo, setHoverInfo] = useState<{
    x: number;
    y: number;
    cat: string;
    fluid: string;
    val: number;
    color: string;
  } | null>(null);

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

  // Filtrar categorías con volumen total distinto de cero (app.py:L15889-L15891)
  const { visibleCats, activeFluids, yMax, yTicks } = useMemo(() => {
    const visFluids = fluids.filter((f) => !hiddenFluids[f]);
    const validCatIndices: number[] = [];
    let peak = 0;

    categories.forEach((_, idx) => {
      let sumAbs = 0;
      let sumPos = 0;
      for (const f of visFluids) {
        const v = Number(matrix[f]?.[idx] ?? 0);
        if (Math.abs(v) >= 1e-9) {
          sumAbs += Math.abs(v);
          if (v > 0) sumPos += v;
        }
      }
      if (sumAbs >= 1e-9) {
        validCatIndices.push(idx);
        if (sumPos > peak) peak = sumPos;
      }
    });

    const scale = computeNiceScale(peak, 5);
    return {
      visibleCats: validCatIndices.map((idx) => ({ idx, label: categories[idx] })),
      activeFluids: visFluids,
      yMax: scale.axisMax,
      yTicks: scale.ticks,
    };
  }, [categories, fluids, matrix, hiddenFluids]);

  // Márgenes exactos a app.py:L15996-L15997 (height=500, l=62+automargin, r=24, t=58, b=135)
  const padL = 74;
  const padR = 24;
  const padT = 58;
  const padB = 115;
  const plotW = Math.max(200, svgWidth - padL - padR);
  const plotH = Math.max(180, height - padT - padB);

  const toY = (v: number) => padT + plotH - (Math.max(0, v) / Math.max(1e-6, yMax)) * plotH;

  if (visibleCats.length === 0) {
    return (
      <div style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF', borderRadius: '0.375rem', padding: '0.75rem 1rem', fontSize: '0.86rem' }}>
        No hay datos distintos de cero para el gráfico de barras apiladas.
      </div>
    );
  }

  const slotW = plotW / visibleCats.length;
  const barW = Math.max(8, slotW * 0.75); // bargap=0.25 exacto (app.py:L16010)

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
      }}
    >
      <svg
        width={svgWidth}
        height={height}
        viewBox={`0 0 ${svgWidth} ${height}`}
        style={{ width: '100%', height: `${height}px`, display: 'block', background: '#FFFFFF' }}
        onMouseLeave={() => setHoverInfo(null)}
      >
        {/* Título alineado a la izquierda: 16px #156082 (app.py:L15985-L15993) */}
        <text
          x={18}
          y={32}
          textAnchor="start"
          fontSize="16"
          fontWeight={700}
          fill="#156082"
          fontFamily="Arial, sans-serif"
        >
          {title}
        </text>

        {/* Gridlines horizontales Y (rgba(210,220,225,0.55)) */}
        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`yg-${tv}`}>
              <line
                x1={padL}
                y1={y}
                x2={padL + plotW}
                y2={y}
                stroke={CHART_BASE_COLORS.gridResRec}
                strokeWidth="1"
              />
              <text
                x={padL - 10}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#2A3F5F"
                fontFamily="Arial, sans-serif"
              >
                {formatAxisTick(tv)}
              </text>
            </g>
          );
        })}

        {/* Línea Eje X (rgba(80,80,80,0.55)) */}
        <line
          x1={padL}
          y1={padT + plotH}
          x2={padL + plotW}
          y2={padT + plotH}
          stroke="rgba(80,80,80,0.55)"
          strokeWidth="1.2"
        />

        {/* Título Eje Y */}
        <text
          x={-(padT + plotH / 2)}
          y={20}
          transform="rotate(-90)"
          textAnchor="middle"
          fontSize="13"
          fill="#2A3F5F"
          fontFamily="Arial, sans-serif"
        >
          {volumeLabel}
        </text>

        {/* Barras apiladas */}
        {visibleCats.map(({ idx, label }, posIdx) => {
          const cx = padL + posIdx * slotW + slotW / 2;
          const bx = cx - barW / 2;
          let acc = 0;

          return (
            <g key={`cat-${label}`}>
              {activeFluids.map((flu, fIdx) => {
                const val = Number(matrix[flu]?.[idx] ?? 0);
                if (val <= 1e-9) return null;
                const yBottom = toY(acc);
                acc += val;
                const yTop = toY(acc);
                const segH = Math.max(0.8, yBottom - yTop);
                const color = resolveResRecProductColor(flu, fIdx);

                return (
                  <rect
                    key={`seg-${label}-${flu}`}
                    x={bx}
                    y={yTop}
                    width={barW}
                    height={segH}
                    fill={color}
                    stroke="rgba(255,255,255,0.75)"
                    strokeWidth="0.7"
                    style={{ cursor: 'pointer' }}
                    onMouseEnter={() =>
                      setHoverInfo({
                        x: cx,
                        y: yTop,
                        cat: label,
                        fluid: flu,
                        val,
                        color,
                      })
                    }
                  />
                );
              })}

              {/* Tick exterior X + label rotada -45° */}
              <line
                x1={cx}
                y1={padT + plotH}
                x2={cx}
                y2={padT + plotH + 5}
                stroke="rgba(80,80,80,0.55)"
                strokeWidth="1"
              />
              <text
                x={cx}
                y={padT + plotH + 14}
                transform={`rotate(-45, ${cx}, ${padT + plotH + 14})`}
                textAnchor="end"
                fontSize="11"
                fill="#2A3F5F"
                fontFamily="Arial, sans-serif"
              >
                {label}
              </text>
            </g>
          );
        })}

        {/* Título Eje X */}
        <text
          x={padL + plotW / 2}
          y={height - 14}
          textAnchor="middle"
          fontSize="13"
          fill="#2A3F5F"
          fontFamily="Arial, sans-serif"
        >
          Categoría Reservas
        </text>
      </svg>

      {/* Hover Tooltip exacto (app.py:L15973-L15977) */}
      {hoverInfo && (
        <div
          style={{
            position: 'absolute',
            left: Math.min(svgWidth - 200, Math.max(14, hoverInfo.x + 12)),
            top: Math.max(12, hoverInfo.y - 44),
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
          }}
        >
          <div><b>Categoría:</b> {hoverInfo.cat}</div>
          <div><b>Volumen:</b> {hoverInfo.val.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
          <div><b>Fluido:</b> {hoverInfo.fluid}</div>
        </div>
      )}

      {/* Leyenda horizontal centrada abajo con unidades (app.py:L15952-L15956 & L15998-L16007) */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '0.5rem 1rem',
          padding: '0.25rem 1rem 0 1rem',
          fontFamily: 'Arial, sans-serif',
          fontSize: '0.625rem',
          color: '#111827',
        }}
      >
        {fluids.map((flu, fIdx) => {
          const color = resolveResRecProductColor(flu, fIdx);
          const unit = getResRecProductUnit(volumeLabel, flu);
          const label = unit ? `${flu} [${unit}]` : flu;
          const isHidden = !!hiddenFluids[flu];
          return (
            <button
              key={`leg-${flu}`}
              type="button"
              onClick={() => setHiddenFluids((prev) => ({ ...prev, [flu]: !prev[flu] }))}
              title="Click para mostrar/ocultar fluido"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.3125rem',
                background: 'transparent',
                border: 'none',
                padding: '0.125rem 0.25rem',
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
                  width: '0.75rem',
                  height: '0.75rem',
                  background: color,
                  borderRadius: '0.125rem',
                  display: 'inline-block',
                }}
              />
              <span>{label}</span>
            </button>
          );
        })}
      </div>
    </div>
  );
};
