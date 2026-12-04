import React, { useEffect, useId, useRef, useState } from 'react';
import { formatIntComma } from '../../../domain/activityByYear';
import {
  NormalizedSummaryWell,
  SummaryDefinition,
  SummaryFluid,
  summaryUniqueCount,
} from '../../../domain/classificationSummary';
import {
  CAT_RES_COLORS_GAS_LEGACY,
  CAT_RES_COLORS_OIL_LEGACY,
  CHART_BASE_COLORS,
} from '../../../theme/chartPalettes';
import { computeNiceScale } from '../../charts/resRecChartUtils';

export interface ProvedBreakdownConfig {
  developed: ReadonlySet<string>;
  undeveloped: ReadonlySet<string>;
}

interface VerticalTotalChartProps {
  work: readonly NormalizedSummaryWell[];
  definitions: readonly SummaryDefinition[];
  title: string;
  provedBreakdown?: ProvedBreakdownConfig | null;
  fluid?: 'Oil' | 'Gas' | null;
}

interface HoverTip {
  x: number;
  y: number;
  title: string;
  detail: string;
}

const PRIMARY_COLOR = '#156082';
const PRIMARY_DARK = '#000000';
const SMALL_RATIO = 0.18;

function getSummaryPalette(fluid?: 'Oil' | 'Gas' | null): Record<string, string> | null {
  if (fluid === 'Oil') return CAT_RES_COLORS_OIL_LEGACY;
  if (fluid === 'Gas') return CAT_RES_COLORS_GAS_LEGACY;
  return null;
}

function useContainerWidth(
  defaultWidth = 320
): [React.RefObject<HTMLDivElement | null>, number] {
  const ref = useRef<HTMLDivElement | null>(null);
  const [width, setWidth] = useState<number>(defaultWidth);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const sync = () => {
      const w = Math.floor(el.getBoundingClientRect().width);
      if (w >= 140) setWidth(w);
    };
    sync();
    const rafId =
      typeof requestAnimationFrame !== 'undefined'
        ? requestAnimationFrame(sync)
        : 0;
    if (typeof ResizeObserver === 'undefined') {
      return () => {
        if (rafId && typeof cancelAnimationFrame !== 'undefined') {
          cancelAnimationFrame(rafId);
        }
      };
    }
    const ro = new ResizeObserver(sync);
    ro.observe(el);
    return () => {
      if (rafId && typeof cancelAnimationFrame !== 'undefined') {
        cancelAnimationFrame(rafId);
      }
      ro.disconnect();
    };
  }, []);

  return [ref, width];
}

/**
 * Gráfico vertical total / por fluido (470px) con paridad 1:1 con
 * _render_vertical_total_chart (src/ui/sections/classification_summary.py:L150-367).
 */
export const ClassificationVerticalTotalChart: React.FC<VerticalTotalChartProps> = ({
  work,
  definitions,
  title,
  provedBreakdown = null,
  fluid = null,
}) => {
  const [containerRef, svgWidth] = useContainerWidth(320);
  const [hover, setHover] = useState<HoverTip | null>(null);
  const rawMarkerId = useId();
  const arrowMarkerId = `arrow-${rawMarkerId.replace(/[^a-zA-Z0-9_-]/g, '')}`;

  const palette = getSummaryPalette(fluid);
  const pdColor = palette ? (palette.PD ?? '#8FB6C3') : '#8FB6C3';
  const pndColor = palette ? (palette.PND ?? PRIMARY_COLOR) : PRIMARY_COLOR;

  const fluidFilter: SummaryFluid | undefined = fluid ?? undefined;

  let developedVal = 0;
  let undevelopedVal = 0;
  let valuesForRange: number[] = [];

  if (provedBreakdown) {
    developedVal = summaryUniqueCount(work, provedBreakdown.developed, fluidFilter);
    undevelopedVal = summaryUniqueCount(work, provedBreakdown.undeveloped, fluidFilter);
    valuesForRange = definitions.map((def, idx) =>
      idx === 0
        ? developedVal + undevelopedVal
        : summaryUniqueCount(work, def.categories, fluidFilter)
    );
  } else {
    valuesForRange = definitions.map((def) =>
      summaryUniqueCount(work, def.categories, fluidFilter)
    );
  }

  const maxValue = Math.max(0, ...valuesForRange);
  const yCeiling = maxValue > 0 ? maxValue * 1.25 : 1;
  const nice = computeNiceScale(yCeiling, 5);
  const yTicks = nice.ticks.filter((t) => t <= yCeiling * 1.001);

  const maxTickChars = Math.max(
    1,
    ...yTicks.map((t) => formatIntComma(t).length)
  );
  const chartH = 470;
  const padL = Math.min(78, Math.max(52, Math.round(maxTickChars * 7.5 + 30)));
  const padR = provedBreakdown ? 42 : 18;
  const padT = provedBreakdown ? 110 : 78;
  const padB = 64;
  const plotW = Math.max(96, svgWidth - padL - padR);
  const viewBoxW = Math.max(svgWidth, padL + plotW + padR);
  const plotH = Math.max(180, chartH - padT - padB);

  const toY = (v: number) =>
    padT + plotH - (Math.max(0, v) / Math.max(1e-6, yCeiling)) * plotH;

  const slotW = plotW / Math.max(1, definitions.length);
  const barW = Math.max(14, slotW * 0.72); // bargap=0.28 exacto
  const valFontSize = slotW < 54 ? 12 : slotW < 72 ? 13.5 : 15.5;
  const xTickFontSize = slotW < 54 ? 13 : 15.5;

  const provedTotalVal = developedVal + undevelopedVal;
  const developedIsSmall =
    Boolean(provedBreakdown) &&
    developedVal > 0 &&
    provedTotalVal > 0 &&
    developedVal / provedTotalVal < SMALL_RATIO;
  const undevelopedIsSmall =
    Boolean(provedBreakdown) &&
    undevelopedVal > 0 &&
    provedTotalVal > 0 &&
    undevelopedVal / provedTotalVal < SMALL_RATIO;

  const updateHover = (
    e: React.MouseEvent<SVGRectElement>,
    tipTitle: string,
    detail: string
  ) => {
    const rect = containerRef.current?.getBoundingClientRect();
    if (!rect) return;
    setHover({
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
      title: tipTitle,
      detail,
    });
  };

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        minWidth: 0,
        background: CHART_BASE_COLORS.plotBg,
      }}
    >
      <svg
        width="100%"
        height={chartH}
        viewBox={`0 0 ${viewBoxW} ${chartH}`}
        preserveAspectRatio="xMidYMid meet"
        style={{
          width: '100%',
          height: `${chartH}px`,
          display: 'block',
          background: '#FFFFFF',
        }}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label={title}
      >
        <defs>
          <marker
            id={arrowMarkerId}
            markerWidth="8"
            markerHeight="8"
            refX="6"
            refY="3"
            orient="auto"
          >
            <path d="M0,0 L0,6 L7,3 z" fill="#374151" />
          </marker>
        </defs>

        {/* Título alineado a la izquierda (x=0.02, 18px Arial #111827) */}
        <text
          x={Math.round(viewBoxW * 0.02) + 8}
          y={34}
          textAnchor="start"
          fontSize="18"
          fontWeight={700}
          fill="#111827"
          fontFamily="Arial, sans-serif"
        >
          {title}
        </text>

        {/* Leyenda horizontal superior cuando provedBreakdown está activo */}
        {provedBreakdown && (
          <g transform={`translate(${padL}, 58)`}>
            <rect
              x={0}
              y={0}
              width={14}
              height={14}
              fill={pdColor}
              stroke="#374151"
              strokeWidth={1}
            />
            <text
              x={20}
              y={11}
              fontSize="12.5"
              fill="#111827"
              fontFamily="Arial, sans-serif"
            >
              Probadas Desarrolladas
            </text>
            <rect
              x={172}
              y={0}
              width={14}
              height={14}
              fill={pndColor}
              stroke="#374151"
              strokeWidth={1}
            />
            <text
              x={192}
              y={11}
              fontSize="12.5"
              fill="#111827"
              fontFamily="Arial, sans-serif"
            >
              Probadas No Desarrolladas
            </text>
          </g>
        )}

        {/* Grilla horizontal Y (#E5E7EB) y ticks */}
        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`yt-${tv}`}>
              <line
                x1={padL}
                y1={y}
                x2={padL + plotW}
                y2={y}
                stroke="#E5E7EB"
                strokeWidth={1}
              />
              <text
                x={padL - 10}
                y={y + 4}
                textAnchor="end"
                fontSize="13"
                fill="#374151"
                fontFamily="Arial, sans-serif"
              >
                {formatIntComma(tv)}
              </text>
            </g>
          );
        })}

        {/* Título Eje Y: N° de Pozos */}
        <text
          x={22}
          y={padT + plotH / 2}
          textAnchor="middle"
          fontSize="15"
          fill="#374151"
          fontFamily="Arial, sans-serif"
          transform={`rotate(-90, 22, ${padT + plotH / 2})`}
        >
          N° de Pozos
        </text>

        {/* Barras */}
        {definitions.map((def, idx) => {
          const cx = padL + idx * slotW + slotW / 2;
          const bx = cx - barW / 2;

          if (provedBreakdown && idx === 0) {
            const yBase = toY(0);
            const yDevTop = toY(developedVal);
            const yUndevTop = toY(developedVal + undevelopedVal);
            const devH = Math.max(0, yBase - yDevTop);
            const undevH = Math.max(0, yDevTop - yUndevTop);
            const arrowId = `url(#${arrowMarkerId})`;

            return (
              <g key={def.label}>
                {developedVal > 0 && (
                  <rect
                    x={bx}
                    y={yDevTop}
                    width={barW}
                    height={Math.max(1.5, devH)}
                    fill={pdColor}
                    stroke="#374151"
                    strokeWidth={1}
                    style={{ cursor: 'pointer' }}
                    onMouseMove={(e) =>
                      updateHover(
                        e,
                        'Probadas desarrolladas',
                        `CDEP + CDNP: ${formatIntComma(developedVal)} pozos`
                      )
                    }
                    onMouseLeave={() => setHover(null)}
                  />
                )}
                {undevelopedVal > 0 && (
                  <rect
                    x={bx}
                    y={yUndevTop}
                    width={barW}
                    height={Math.max(1.5, undevH)}
                    fill={pndColor}
                    stroke="#374151"
                    strokeWidth={1}
                    style={{ cursor: 'pointer' }}
                    onMouseMove={(e) =>
                      updateHover(
                        e,
                        'Probadas no desarrolladas',
                        `CND: ${formatIntComma(undevelopedVal)} pozos`
                      )
                    }
                    onMouseLeave={() => setHover(null)}
                  />
                )}

                {/* Texto interno para segmentos grandes */}
                {developedVal > 0 && !developedIsSmall && devH >= 18 && (
                  <text
                    x={cx}
                    y={yDevTop + devH / 2}
                    textAnchor="middle"
                    dominantBaseline="central"
                    fontSize="15"
                    fontWeight={700}
                    fill="#111827"
                    fontFamily="Arial, sans-serif"
                    style={{ pointerEvents: 'none' }}
                  >
                    {formatIntComma(developedVal)}
                  </text>
                )}
                {undevelopedVal > 0 && !undevelopedIsSmall && undevH >= 18 && (
                  <text
                    x={cx}
                    y={yUndevTop + undevH / 2}
                    textAnchor="middle"
                    dominantBaseline="central"
                    fontSize="15"
                    fontWeight={700}
                    fill="#FFFFFF"
                    fontFamily="Arial, sans-serif"
                    style={{ pointerEvents: 'none' }}
                  >
                    {formatIntComma(undevelopedVal)}
                  </text>
                )}

                {/* Callouts con flecha cuando segmento < 18% (app.py:L258-294) */}
                {developedIsSmall && (() => {
                  const targetY = toY(Math.max(developedVal / 2, 0.25));
                  const labelX = Math.max(padL + 26, cx - 42);
                  const labelY = Math.max(padT + 14, targetY - 28);
                  const txt = formatIntComma(developedVal);
                  const boxW = Math.max(34, txt.length * 9 + 12);
                  return (
                    <g style={{ pointerEvents: 'none' }}>
                      <line
                        x1={labelX}
                        y1={labelY + 10}
                        x2={cx - 4}
                        y2={targetY}
                        stroke="#374151"
                        strokeWidth={1.3}
                        markerEnd={arrowId}
                      />
                      <rect
                        x={labelX - boxW / 2}
                        y={labelY - 12}
                        width={boxW}
                        height={22}
                        rx={3}
                        fill="rgba(255,255,255,0.98)"
                        stroke="#8FB6C3"
                        strokeWidth={1}
                      />
                      <text
                        x={labelX}
                        y={labelY}
                        textAnchor="middle"
                        dominantBaseline="central"
                        fontSize="13.5"
                        fontWeight={700}
                        fill="#111827"
                        fontFamily="Arial, sans-serif"
                      >
                        {txt}
                      </text>
                    </g>
                  );
                })()}

                {undevelopedIsSmall && (() => {
                  const targetY = toY(
                    developedVal + Math.max(undevelopedVal / 2, 0.25)
                  );
                  const labelX = Math.min(padL + plotW - 24, cx + 42);
                  const labelY = Math.max(padT + 14, targetY - 28);
                  const txt = formatIntComma(undevelopedVal);
                  const boxW = Math.max(34, txt.length * 9 + 12);
                  return (
                    <g style={{ pointerEvents: 'none' }}>
                      <line
                        x1={labelX}
                        y1={labelY + 10}
                        x2={cx + 4}
                        y2={targetY}
                        stroke="#374151"
                        strokeWidth={1.3}
                        markerEnd={arrowId}
                      />
                      <rect
                        x={labelX - boxW / 2}
                        y={labelY - 12}
                        width={boxW}
                        height={22}
                        rx={3}
                        fill="rgba(255,255,255,0.98)"
                        stroke="#156082"
                        strokeWidth={1}
                      />
                      <text
                        x={labelX}
                        y={labelY}
                        textAnchor="middle"
                        dominantBaseline="central"
                        fontSize="13.5"
                        fontWeight={700}
                        fill="#111827"
                        fontFamily="Arial, sans-serif"
                      >
                        {txt}
                      </text>
                    </g>
                  );
                })()}

                <text
                  x={cx}
                  y={padT + plotH + 24}
                  textAnchor="middle"
                  fontSize="15.5"
                  fill="#111827"
                  fontFamily="Arial, sans-serif"
                >
                  {def.label}
                </text>
              </g>
            );
          }

          const val = valuesForRange[idx] ?? 0;
          const yTop = toY(val);
          const barH = Math.max(0, padT + plotH - yTop);
          const fill = provedBreakdown
            ? (palette?.[def.colorKey] ?? PRIMARY_COLOR)
            : PRIMARY_COLOR;
          const stroke = provedBreakdown ? '#374151' : PRIMARY_DARK;

          return (
            <g key={def.label}>
              {val > 0 && (
                <rect
                  x={bx}
                  y={yTop}
                  width={barW}
                  height={Math.max(1.5, barH)}
                  fill={fill}
                  stroke={stroke}
                  strokeWidth={1}
                  style={{ cursor: 'pointer' }}
                  onMouseMove={(e) =>
                    updateHover(e, def.label, `${formatIntComma(val)} pozos`)
                  }
                  onMouseLeave={() => setHover(null)}
                />
              )}
              {val > 0 && (
                <text
                  x={cx}
                  y={yTop - 8}
                  textAnchor="middle"
                  fontSize={valFontSize}
                  fontWeight={700}
                  fill="#111827"
                  fontFamily="Arial, sans-serif"
                  style={{ pointerEvents: 'none' }}
                >
                  {formatIntComma(val)}
                </text>
              )}
              <text
                x={cx}
                y={padT + plotH + 24}
                textAnchor="middle"
                fontSize={xTickFontSize}
                fill="#111827"
                fontFamily="Arial, sans-serif"
              >
                {def.label}
              </text>
            </g>
          );
        })}

        {/* Línea Eje X (#9CA3AF) */}
        <line
          x1={padL}
          y1={padT + plotH}
          x2={padL + plotW}
          y2={padT + plotH}
          stroke="#9CA3AF"
          strokeWidth={1.2}
        />
      </svg>

      {hover && (
        <div
          style={{
            position: 'absolute',
            left: `${Math.min(Math.max(10, hover.x + 12), Math.max(10, svgWidth - 210))}px`,
            top: `${Math.max(10, hover.y - 54)}px`,
            background: '#FFFFFF',
            border: '1.5px solid #156082',
            borderRadius: '0.25rem',
            boxShadow: '0 2px 8px rgba(17,24,39,0.16)',
            padding: '0.375rem 0.625rem',
            fontFamily: 'Arial, sans-serif',
            fontSize: '0.8125rem',
            color: '#111827',
            pointerEvents: 'none',
            zIndex: 20,
            whiteSpace: 'nowrap',
          }}
        >
          <div style={{ fontWeight: 700 }}>{hover.title}</div>
          <div>{hover.detail}</div>
        </div>
      )}
    </div>
  );
};

interface TotalAndFluidChartsProps {
  work: readonly NormalizedSummaryWell[];
  definitions: readonly SummaryDefinition[];
  visibleFluids: readonly SummaryFluid[];
  title: string;
  provedBreakdown?: ProvedBreakdownConfig | null;
}

/**
 * Muestra Total y, cuando coexisten Oil y Gas, los 3 paneles en fila (Total, Oil, Gas).
 * Paridad 1:1 con _render_total_and_fluid_charts (L370-406).
 */
export const ClassificationTotalAndFluidCharts: React.FC<
  TotalAndFluidChartsProps
> = ({ work, definitions, visibleFluids, title, provedBreakdown = null }) => {
  const presentFluids = (['Oil', 'Gas'] as const).filter((f) =>
    visibleFluids.includes(f)
  );

  let panels: Array<{ panelName: string; fluid: 'Oil' | 'Gas' | null }>;
  if (presentFluids.length > 1) {
    panels = [
      { panelName: 'Total', fluid: null },
      ...presentFluids.map((f) => ({ panelName: f, fluid: f })),
    ];
  } else if (presentFluids.length === 1) {
    panels = [{ panelName: presentFluids[0], fluid: presentFluids[0] }];
  } else {
    panels = [{ panelName: 'Total', fluid: null }];
  }

  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: `repeat(${panels.length}, minmax(0, 1fr))`,
        gap: '1rem',
        width: '100%',
        marginBottom: '0.85rem',
      }}
    >
      {panels.map(({ panelName, fluid }) => (
        <div key={panelName} style={{ minWidth: 0 }}>
          <ClassificationVerticalTotalChart
            work={work}
            definitions={definitions}
            title={panels.length > 1 ? panelName : title}
            provedBreakdown={provedBreakdown}
            fluid={fluid}
          />
        </div>
      ))}
    </div>
  );
};

interface FluidMiniChartsProps {
  work: readonly NormalizedSummaryWell[];
  definitions: readonly SummaryDefinition[];
  visibleFluids: readonly SummaryFluid[];
}

const SingleFluidMiniChart: React.FC<{
  work: readonly NormalizedSummaryWell[];
  definitions: readonly SummaryDefinition[];
  fluid: 'Oil' | 'Gas';
}> = ({ work, definitions, fluid }) => {
  const [containerRef, svgWidth] = useContainerWidth(420);
  const [hover, setHover] = useState<HoverTip | null>(null);

  const chartH = 350;
  const padL = 64;
  const padR = 18;
  const padT = 48;
  const padB = 75;
  const plotW = Math.max(140, svgWidth - padL - padR);
  const plotH = Math.max(140, chartH - padT - padB);

  const palette = getSummaryPalette(fluid)!;
  const values = definitions.map((d) =>
    summaryUniqueCount(work, d.categories, fluid)
  );
  const maxVal = Math.max(0, ...values);
  const yCeiling = maxVal > 0 ? maxVal * 1.2 : 1;
  const nice = computeNiceScale(yCeiling, 4);
  const yTicks = nice.ticks.filter((t) => t <= yCeiling * 1.001);
  const toY = (v: number) =>
    padT + plotH - (Math.max(0, v) / Math.max(1e-6, yCeiling)) * plotH;

  const slotW = plotW / Math.max(1, definitions.length);
  const barW = Math.max(16, slotW * 0.68); // bargap=0.32 exacto

  return (
    <div ref={containerRef} style={{ position: 'relative', width: '100%' }}>
      <svg
        width={svgWidth}
        height={chartH}
        viewBox={`0 0 ${svgWidth} ${chartH}`}
        style={{
          width: '100%',
          height: `${chartH}px`,
          display: 'block',
          background: '#FFFFFF',
        }}
        onMouseLeave={() => setHover(null)}
        role="img"
        aria-label={`Pozos únicos ${fluid}`}
      >
        <text
          x={Math.round(svgWidth * 0.02) + 8}
          y={26}
          fontSize="15"
          fontWeight={700}
          fill="#111827"
          fontFamily="Arial, sans-serif"
        >
          {fluid}
        </text>

        {yTicks.map((tv) => {
          const y = toY(tv);
          return (
            <g key={`m-${tv}`}>
              <line
                x1={padL}
                y1={y}
                x2={padL + plotW}
                y2={y}
                stroke="#E5E7EB"
                strokeWidth={1}
              />
              <text
                x={padL - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="12"
                fill="#374151"
                fontFamily="Arial, sans-serif"
              >
                {formatIntComma(tv)}
              </text>
            </g>
          );
        })}

        <text
          x={18}
          y={padT + plotH / 2}
          textAnchor="middle"
          fontSize="13"
          fill="#374151"
          fontFamily="Arial, sans-serif"
          transform={`rotate(-90, 18, ${padT + plotH / 2})`}
        >
          Pozos únicos
        </text>

        {definitions.map((def, idx) => {
          const val = values[idx] ?? 0;
          const cx = padL + idx * slotW + slotW / 2;
          const bx = cx - barW / 2;
          const yTop = toY(val);
          const bh = Math.max(0, padT + plotH - yTop);
          const color = palette[def.colorKey] ?? '#A5A5A5';

          return (
            <g key={def.label}>
              {val > 0 && (
                <rect
                  x={bx}
                  y={yTop}
                  width={barW}
                  height={Math.max(1.5, bh)}
                  fill={color}
                  stroke="#4B5563"
                  strokeWidth={0.8}
                  style={{ cursor: 'pointer' }}
                  onMouseMove={(e) => {
                    const rect = containerRef.current?.getBoundingClientRect();
                    if (!rect) return;
                    setHover({
                      x: e.clientX - rect.left,
                      y: e.clientY - rect.top,
                      title: fluid,
                      detail: `${def.label}: ${formatIntComma(val)} pozos`,
                    });
                  }}
                  onMouseLeave={() => setHover(null)}
                />
              )}
              <text
                x={cx}
                y={yTop - 6}
                textAnchor="middle"
                fontSize="13"
                fill="#111827"
                fontFamily="Arial, sans-serif"
                style={{ pointerEvents: 'none' }}
              >
                {formatIntComma(val)}
              </text>
              <text
                x={cx}
                y={padT + plotH + 16}
                textAnchor="end"
                fontSize="12.5"
                fill="#374151"
                fontFamily="Arial, sans-serif"
                transform={`rotate(-25, ${cx}, ${padT + plotH + 16})`}
              >
                {def.label}
              </text>
            </g>
          );
        })}

        <line
          x1={padL}
          y1={padT + plotH}
          x2={padL + plotW}
          y2={padT + plotH}
          stroke="#9CA3AF"
          strokeWidth={1}
        />
      </svg>

      {hover && (
        <div
          style={{
            position: 'absolute',
            left: `${Math.min(Math.max(10, hover.x + 10), Math.max(10, svgWidth - 190))}px`,
            top: `${Math.max(10, hover.y - 48)}px`,
            background: '#FFFFFF',
            border: '1.5px solid #156082',
            borderRadius: '0.25rem',
            boxShadow: '0 2px 8px rgba(17,24,39,0.16)',
            padding: '0.3125rem 0.5rem',
            fontFamily: 'Arial, sans-serif',
            fontSize: '0.75rem',
            color: '#111827',
            pointerEvents: 'none',
            zIndex: 20,
            whiteSpace: 'nowrap',
          }}
        >
          <div style={{ fontWeight: 700 }}>{hover.title}</div>
          <div>{hover.detail}</div>
        </div>
      )}
    </div>
  );
};

/**
 * Gráficos verticales por fluido (350px) debajo de las tablas PRMS.
 * Paridad 1:1 con _render_vertical_fluid_charts (L409-453).
 */
export const ClassificationFluidMiniCharts: React.FC<FluidMiniChartsProps> = ({
  work,
  definitions,
  visibleFluids,
}) => {
  const fluids = (['Oil', 'Gas'] as const).filter((f) =>
    visibleFluids.includes(f)
  );
  if (fluids.length === 0) return null;

  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: `repeat(${fluids.length}, minmax(0, 1fr))`,
        gap: '1rem',
        width: '100%',
      }}
    >
      {fluids.map((fluid) => (
        <SingleFluidMiniChart
          key={fluid}
          work={work}
          definitions={definitions}
          fluid={fluid}
        />
      ))}
    </div>
  );
};
