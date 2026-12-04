import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  CHART_BASE_COLORS,
  WATERFALL_COLORS,
} from '../../theme/chartPalettes';
import {
  computeNiceScale,
  formatAxisTick,
  getResRecProductUnit,
} from './resRecChartUtils';

export interface ResRecWaterfallChartProps {
  title: string;
  volumeLabel: string;
  selectedProduct: string;
  xLabels: string[];
  yValues: number[];
  measures: string[];
  textValues: string[];
  height?: number;
}

export const ResRecWaterfallChart: React.FC<ResRecWaterfallChartProps> = ({
  title,
  volumeLabel,
  selectedProduct,
  xLabels,
  yValues,
  measures,
  textValues,
  height = 470,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [svgWidth, setSvgWidth] = useState<number>(980);
  const [hoverInfo, setHoverInfo] = useState<{
    x: number;
    y: number;
    label: string;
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

  // Calcular geometría escalonada real de go.Waterfall (Plotly)
  const { steps, yMax, yTicks } = useMemo(() => {
    let running = 0;
    let peak = 0;
    const computed: Array<{
      label: string;
      val: number;
      text: string;
      measure: 'relative' | 'total';
      yStart: number;
      yEnd: number;
      connectorY: number;
      color: string;
    }> = [];

    for (let i = 0; i < xLabels.length; i++) {
      const val = Number(yValues[i] ?? 0);
      const measure = measures[i] === 'total' ? 'total' : 'relative';
      const label = xLabels[i];
      const text = textValues[i] ?? val.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

      if (measure === 'total') {
        // En Plotly go.Waterfall, measure="total" dibuja desde 0 hasta el acumulado actual
        const totalTop = running > 0 ? running : val;
        if (totalTop > peak) peak = totalTop;
        computed.push({
          label,
          val: totalTop,
          text,
          measure,
          yStart: 0,
          yEnd: totalTop,
          connectorY: totalTop,
          color: WATERFALL_COLORS.resrec.total, // #111827
        });
      } else {
        const yStart = running;
        const yEnd = running + val;
        running = yEnd;
        peak = Math.max(peak, yStart, yEnd);
        computed.push({
          label,
          val,
          text,
          measure,
          yStart,
          yEnd,
          connectorY: yEnd,
          color: val >= 0 ? WATERFALL_COLORS.resrec.increasing : WATERFALL_COLORS.resrec.decreasing,
        });
      }
    }

    const scale = computeNiceScale(peak, 5);
    return { steps: computed, yMax: scale.axisMax, yTicks: scale.ticks };
  }, [xLabels, yValues, measures, textValues]);

  // Márgenes exactos a app.py:L16199-L16200 (height=470, l=60+automargin, r=24, t=58, b=115)
  const padL = 74;
  const padR = 24;
  const padT = 58;
  const padB = 115;
  const plotW = Math.max(200, svgWidth - padL - padR);
  const plotH = Math.max(180, height - padT - padB);

  const toY = (v: number) => padT + plotH - (Math.max(0, v) / Math.max(1e-6, yMax)) * plotH;

  const unit = getResRecProductUnit(volumeLabel, selectedProduct);
  const yAxisTitle = unit ? `Volumen [${unit}]` : volumeLabel;

  if (steps.length === 0) {
    return (
      <div style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF', borderRadius: '0.375rem', padding: '0.75rem 1rem', fontSize: '0.86rem' }}>
        No hay datos distintos de cero para el gráfico Waterfall.
      </div>
    );
  }

  const slotW = plotW / steps.length;
  const barW = Math.max(10, slotW * 0.72);

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        background: CHART_BASE_COLORS.plotBg,
        border: '1px solid #E2E8F0',
        borderRadius: '0.375rem',
        padding: '0.25rem 0',
      }}
    >
      <svg
        width={svgWidth}
        height={height}
        viewBox={`0 0 ${svgWidth} ${height}`}
        style={{ width: '100%', height: `${height}px`, display: 'block', background: '#FFFFFF' }}
        onMouseLeave={() => setHoverInfo(null)}
      >
        {/* Título alineado a la izquierda: 16px #156082 (app.py:L16189-L16197) */}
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

        {/* Gridlines horizontales Y */}
        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`wf-yg-${tv}`}>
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

        {/* Línea Eje X */}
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
          {yAxisTitle}
        </text>

        {/* Líneas conectoras entre barras (connector.line: rgba(80,80,80,0.45), width=1) */}
        {steps.map((st, idx) => {
          if (idx >= steps.length - 1) return null;
          const xRight = padL + idx * slotW + slotW / 2 + barW / 2;
          const xNextLeft = padL + (idx + 1) * slotW + slotW / 2 - barW / 2;
          const cy = toY(st.connectorY);
          return (
            <line
              key={`conn-${idx}`}
              x1={xRight}
              y1={cy}
              x2={xNextLeft}
              y2={cy}
              stroke={WATERFALL_COLORS.resrec.connector}
              strokeWidth="1"
            />
          );
        })}

        {/* Barras Waterfall escalonadas + etiquetas outside */}
        {steps.map((st, idx) => {
          const cx = padL + idx * slotW + slotW / 2;
          const bx = cx - barW / 2;
          const yTop = toY(Math.max(st.yStart, st.yEnd));
          const yBot = toY(Math.min(st.yStart, st.yEnd));
          const h = Math.max(1.5, yBot - yTop);

          return (
            <g key={`wf-bar-${st.label}-${idx}`}>
              <rect
                x={bx}
                y={yTop}
                width={barW}
                height={h}
                fill={st.color}
                style={{ cursor: 'pointer' }}
                onMouseEnter={() =>
                  setHoverInfo({
                    x: cx,
                    y: yTop,
                    label: st.label,
                    val: st.val,
                    color: st.color,
                  })
                }
              />
              {/* textposition="outside" */}
              <text
                x={cx}
                y={Math.max(padT + 10, yTop - 5)}
                textAnchor="middle"
                fontSize="10"
                fontWeight={st.measure === 'total' ? 700 : 500}
                fill="#2A3F5F"
                fontFamily="Arial, sans-serif"
              >
                {st.text}
              </text>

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
                fontWeight={st.measure === 'total' ? 700 : 400}
                fill={st.measure === 'total' ? '#111827' : '#2A3F5F'}
                fontFamily="Arial, sans-serif"
              >
                {st.label}
              </text>
            </g>
          );
        })}

        {/* Título Eje X (app.py:L16202) */}
        <text
          x={padL + plotW / 2}
          y={height - 12}
          textAnchor="middle"
          fontSize="13"
          fill="#2A3F5F"
          fontFamily="Arial, sans-serif"
        >
          Res / Rec y Categoría Reservas
        </text>
      </svg>

      {/* Hover Tooltip exacto (app.py:L16181-L16184) */}
      {hoverInfo && (
        <div
          style={{
            position: 'absolute',
            left: Math.min(svgWidth - 200, Math.max(14, hoverInfo.x + 12)),
            top: Math.max(12, hoverInfo.y - 38),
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
          <div><b>{hoverInfo.label}</b></div>
          <div><b>Volumen:</b> {hoverInfo.val.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</div>
        </div>
      )}
    </div>
  );
};
