import React, { useEffect, useRef, useState } from 'react';
import {
  FluidActivityDataset,
  formatIntComma,
} from '../../domain/activityByYear';
import { CHART_BASE_COLORS } from '../../theme/chartPalettes';

interface ActivityFluidBarChartProps {
  dataset: FluidActivityDataset;
}

interface HoverState {
  x: number;
  y: number;
  year: number;
  category: string;
  count: number;
  color: string;
}

const CHART_HEIGHT = 500;
const PAD_L = 72;
const PAD_R = 28;
const PAD_T = 42;
const PAD_B = 120;

export const ActivityFluidBarChart: React.FC<ActivityFluidBarChartProps> = ({
  dataset,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgWidth, setSvgWidth] = useState<number>(960);
  const [hover, setHover] = useState<HoverState | null>(null);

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

  const { fluid, marco, years, categories, rows, maxYearTotal, colorByCategory } =
    dataset;

  if (rows.length === 0 || maxYearTotal <= 0) {
    return (
      <div
        style={{
          background: '#EFF6FF',
          border: '1px solid #BFDBFE',
          color: '#1E40AF',
          borderRadius: '0.375rem',
          padding: '0.65rem 0.9rem',
          fontSize: '0.86rem',
        }}
      >
        Sin datos válidos de Año/Categoría para construir el gráfico.
      </div>
    );
  }

  const plotW = Math.max(220, svgWidth - PAD_L - PAD_R);
  const plotH = Math.max(200, CHART_HEIGHT - PAD_T - PAD_B);

  // Rango lineal X idéntico a app.py:L5682
  const xMin = years.length > 1 ? -0.6 : -0.8;
  const xMax = years.length > 1 ? years.length - 0.4 : 0.8;
  const xSpan = xMax - xMin;

  const toX = (idx: number) => PAD_L + ((idx - xMin) / xSpan) * plotW;
  const barW = Math.max(8, (0.72 / xSpan) * plotW);

  // Offset y rango superior Y idénticos a app.py:L5575-5623
  const yOffset = Math.min(Math.max(maxYearTotal * 0.035, 0.8), 18);
  const topRange = (maxYearTotal + yOffset) * 1.08;
  const toY = (val: number) =>
    PAD_T + plotH - (Math.max(0, val) / Math.max(1e-6, topRange)) * plotH;

  const rotateX = years.length > 6;
  const titleLeft = `Categoría Nueva ${marco}`;

  const handleSegmentMove = (
    e: React.MouseEvent<SVGRectElement>,
    year: number,
    category: string,
    count: number,
    color: string
  ) => {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    setHover({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
      year,
      category,
      count,
      color,
    });
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        background: CHART_BASE_COLORS.plotBg,
      }}
    >
      <svg
        width={svgWidth}
        height={CHART_HEIGHT}
        viewBox={`0 0 ${svgWidth} ${CHART_HEIGHT}`}
        style={{
          width: '100%',
          height: `${CHART_HEIGHT}px`,
          display: 'block',
          background: '#FFFFFF',
        }}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label={`Gráfico de Actividad por Año - ${fluid}`}
      >
        {/* Título Eje Y: N° Pozos (sin ticks ni grilla, app.py:L5661-5675) */}
        <text
          x={26}
          y={PAD_T + plotH / 2}
          textAnchor="middle"
          fontSize="17"
          fontFamily="Arial, sans-serif"
          fill="#111827"
          transform={`rotate(-90, 26, ${PAD_T + plotH / 2})`}
        >
          N° Pozos
        </text>

        {/* Barras apiladas por año y categoría */}
        {rows.map((row, idx) => {
          const cx = toX(idx);
          const xLeft = cx - barW / 2;
          let acc = 0;

          return (
            <g key={row.year}>
              {categories.map((cat) => {
                const cnt = row.counts[cat] ?? 0;
                if (cnt <= 0) return null;
                const yBottom = toY(acc);
                acc += cnt;
                const yTop = toY(acc);
                const segH = Math.max(0.8, yBottom - yTop);
                const fill = colorByCategory[cat] ?? CHART_BASE_COLORS.unknown;

                return (
                  <rect
                    key={`${row.year}-${cat}`}
                    x={xLeft}
                    y={yTop}
                    width={barW}
                    height={segH}
                    fill={fill}
                    stroke="rgba(255,255,255,0.65)"
                    strokeWidth={0.7}
                    style={{ cursor: 'pointer' }}
                    onMouseMove={(e) =>
                      handleSegmentMove(e, row.year, cat, cnt, fill)
                    }
                    onMouseEnter={(e) =>
                      handleSegmentMove(e, row.year, cat, cnt, fill)
                    }
                    onMouseLeave={() => setHover(null)}
                  />
                );
              })}

              {/* Total por año arriba de cada barra (app.py:L5589-5607) */}
              {row.total > 0 && (
                <text
                  x={cx}
                  y={toY(row.total + yOffset)}
                  textAnchor="middle"
                  dominantBaseline="central"
                  fontSize="15"
                  fontWeight={700}
                  fontFamily="Arial, sans-serif"
                  fill="#111827"
                  style={{ pointerEvents: 'none' }}
                >
                  {formatIntComma(row.total)}
                </text>
              )}
            </g>
          );
        })}

        {/* Línea Eje X y ticks exteriores (app.py:L5677-5697) */}
        <line
          x1={PAD_L}
          y1={PAD_T + plotH}
          x2={PAD_L + plotW}
          y2={PAD_T + plotH}
          stroke="rgba(80,80,80,0.55)"
          strokeWidth={1}
        />

        {rows.map((row, idx) => {
          const cx = toX(idx);
          const axisY = PAD_T + plotH;
          return (
            <g key={`tick-${row.year}`}>
              <line
                x1={cx}
                y1={axisY}
                x2={cx}
                y2={axisY + 6}
                stroke="rgba(80,80,80,0.55)"
                strokeWidth={1}
              />
              {rotateX ? (
                <text
                  x={cx}
                  y={axisY + 14}
                  textAnchor="end"
                  fontSize="14"
                  fontFamily="Arial, sans-serif"
                  fill="#374151"
                  transform={`rotate(-45, ${cx}, ${axisY + 14})`}
                >
                  {row.year}
                </text>
              ) : (
                <text
                  x={cx}
                  y={axisY + 22}
                  textAnchor="middle"
                  fontSize="14"
                  fontFamily="Arial, sans-serif"
                  fill="#374151"
                >
                  {row.year}
                </text>
              )}
            </g>
          );
        })}

        {/* Título Eje X: Año */}
        <text
          x={PAD_L + plotW / 2}
          y={CHART_HEIGHT - (rotateX ? 18 : 34)}
          textAnchor="middle"
          fontSize="17"
          fontFamily="Arial, sans-serif"
          fill="#111827"
        >
          Año
        </text>
      </svg>

      {/* Tooltip flotante con el formato exacto de hovertemplate (app.py:L5552-5556) */}
      {hover && (
        <div
          style={{
            position: 'absolute',
            left: `${Math.min(Math.max(12, hover.x + 14), Math.max(12, svgWidth - 230))}px`,
            top: `${Math.max(10, hover.y - 68)}px`,
            background: '#FFFFFF',
            color: '#111827',
            border: `2px solid ${hover.color}`,
            borderRadius: '0.25rem',
            boxShadow: '0 2px 8px rgba(17,24,39,0.16)',
            padding: '0.375rem 0.625rem',
            fontSize: '0.75rem',
            lineHeight: 1.45,
            fontFamily: 'Arial, sans-serif',
            pointerEvents: 'none',
            zIndex: 20,
            whiteSpace: 'nowrap',
          }}
        >
          <div>
            <b>Año:</b> {hover.year}
          </div>
          <div>
            <b>{titleLeft}:</b> {fluid} | {hover.category}
          </div>
          <div>
            <b>Pozos:</b> {formatIntComma(hover.count)}
          </div>
        </div>
      )}
    </div>
  );
};
