import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Box, Paper, Typography } from '@mui/material';
import { MAPEO_COLORS, YPF_FONT_BODY, YPF_FONT_DISPLAY } from '../../theme/mapeoTheme';

export interface SimpleLineSeries {
  id: string;
  label: string;
  color: string;
  data: number[];
}

export interface SimpleLineChartProps {
  title: string;
  unitLabel: string;
  xLabels: string[];
  series: SimpleLineSeries[];
  height?: number;
  formatValue?: (val: number) => string;
}

function defaultFormatNumber(val: number): string {
  if (!Number.isFinite(val)) return '0';
  return val.toLocaleString('es-AR', {
    minimumFractionDigits: 0,
    maximumFractionDigits: 2,
  });
}

function computeNiceScale(rawMax: number, tickCount = 5): { max: number; ticks: number[] } {
  const safeMax = rawMax > 0 ? rawMax : 1;
  const roughStep = safeMax / Math.max(1, tickCount - 1);
  const magnitude = Math.pow(10, Math.floor(Math.log10(roughStep)));
  const residual = roughStep / magnitude;

  let niceStepFactor = 1;
  if (residual > 5) niceStepFactor = 10;
  else if (residual > 2.5) niceStepFactor = 5;
  else if (residual > 2) niceStepFactor = 2.5;
  else if (residual > 1) niceStepFactor = 2;

  const step = niceStepFactor * magnitude;
  const niceMax = Math.ceil(safeMax / step) * step;
  const ticks: number[] = [];
  for (let i = 0; i * step <= niceMax + step * 1e-6; i++) {
    ticks.push(Number((i * step).toPrecision(10)));
  }
  return { max: ticks[ticks.length - 1] || niceMax, ticks };
}

export const SimpleLineChart: React.FC<SimpleLineChartProps> = ({
  title,
  unitLabel,
  xLabels,
  series,
  height = 250,
  formatValue = defaultFormatNumber,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [containerWidth, setContainerWidth] = useState<number>(760);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [hiddenSeriesIds, setHiddenSeriesIds] = useState<Record<string, boolean>>({});

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const updateWidth = () => {
      const next = Math.max(320, Math.floor(el.getBoundingClientRect().width));
      setContainerWidth(next);
    };
    updateWidth();
    if (typeof ResizeObserver === 'undefined') return;
    const observer = new ResizeObserver(updateWidth);
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const visibleSeries = useMemo(
    () => series.filter((s) => !hiddenSeriesIds[s.id]),
    [series, hiddenSeriesIds],
  );

  const { maxVal, yTicks } = useMemo(() => {
    let peak = 0;
    const active = visibleSeries.length ? visibleSeries : series;
    for (const s of active) {
      for (const v of s.data) {
        if (Number.isFinite(v) && v > peak) peak = v;
      }
    }
    const { max, ticks } = computeNiceScale(peak, 5);
    return { maxVal: max, yTicks: ticks };
  }, [series, visibleSeries]);

  const margin = useMemo(() => {
    const longestTick = Math.max(...yTicks.map((t) => formatValue(t).length), 3);
    return {
      top: 14,
      right: 18,
      bottom: 30,
      left: Math.min(82, Math.max(46, longestTick * 7 + 16)),
    };
  }, [yTicks, formatValue]);

  const plotWidth = Math.max(120, containerWidth - margin.left - margin.right);
  const plotHeight = Math.max(100, height - margin.top - margin.bottom);

  const getX = (idx: number) => {
    if (xLabels.length <= 1) return margin.left + plotWidth / 2;
    return margin.left + (idx / (xLabels.length - 1)) * plotWidth;
  };

  const getY = (val: number) => {
    const clamped = Math.max(0, Number.isFinite(val) ? val : 0);
    return margin.top + plotHeight - (clamped / maxVal) * plotHeight;
  };

  const xTickIndices = useMemo(() => {
    const n = xLabels.length;
    if (n === 0) return [];
    if (n === 1) return [0];
    const maxTicks = Math.max(2, Math.min(8, Math.floor(plotWidth / 76)));
    if (n <= maxTicks) return Array.from({ length: n }, (_, i) => i);
    const result = new Set<number>([0, n - 1]);
    const step = (n - 1) / (maxTicks - 1);
    for (let k = 1; k < maxTicks - 1; k++) {
      result.add(Math.round(k * step));
    }
    return Array.from(result).sort((a, b) => a - b);
  }, [xLabels, plotWidth]);

  const toggleSeries = (id: string) => {
    setHiddenSeriesIds((prev) => {
      const next = { ...prev, [id]: !prev[id] };
      const remaining = series.filter((s) => !next[s.id]);
      return remaining.length === 0 ? prev : next;
    });
  };

  const handleMouseMove = (e: React.MouseEvent<SVGSVGElement>) => {
    if (!xLabels.length) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const relX = e.clientX - rect.left - margin.left;
    const ratio = xLabels.length <= 1 ? 0 : Math.min(1, Math.max(0, relX / plotWidth));
    const idx = Math.round(ratio * Math.max(0, xLabels.length - 1));
    setHoverIdx(idx);
  };

  const showDots = xLabels.length <= 36;
  const activeHoverX = hoverIdx !== null ? getX(hoverIdx) : null;
  const tooltipOnLeft = activeHoverX !== null && activeHoverX > containerWidth * 0.62;

  return (
    <Paper
      variant="outlined"
      sx={{
        p: '0.85rem 1rem',
        mb: '0.85rem',
        borderRadius: '0.75rem',
        borderColor: MAPEO_COLORS.primaryBorder,
        backgroundColor: '#FFFFFF',
      }}
    >
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '0.5rem 1rem',
          mb: '0.45rem',
        }}
      >
        <Typography
          sx={{
            fontFamily: YPF_FONT_DISPLAY,
            fontWeight: 700,
            fontSize: '0.95rem',
            color: MAPEO_COLORS.primary,
            letterSpacing: '0.01em',
          }}
        >
          {title} ({unitLabel})
        </Typography>

        <Box sx={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center' }}>
          {series.map((s) => {
            const isHidden = Boolean(hiddenSeriesIds[s.id]);
            return (
              <Box
                key={s.id}
                component="button"
                type="button"
                onClick={() => toggleSeries(s.id)}
                title={isHidden ? `Mostrar ${s.label}` : `Ocultar ${s.label}`}
                sx={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.35rem',
                  border: 'none',
                  background: 'transparent',
                  padding: '0.125rem 0.25rem',
                  borderRadius: '0.25rem',
                  cursor: 'pointer',
                  fontFamily: YPF_FONT_BODY,
                  fontSize: '0.78rem',
                  fontWeight: 600,
                  color: isHidden ? '#94A3B8' : MAPEO_COLORS.text,
                  textDecoration: isHidden ? 'line-through' : 'none',
                  opacity: isHidden ? 0.6 : 1,
                  '&:hover': {
                    backgroundColor: MAPEO_COLORS.primaryBg,
                  },
                }}
              >
                <Box
                  component="span"
                  sx={{
                    width: 14,
                    height: 3,
                    borderRadius: 99,
                    backgroundColor: s.color,
                    display: 'inline-block',
                  }}
                />
                {s.label}
              </Box>
            );
          })}
        </Box>
      </Box>

      <Box ref={containerRef} sx={{ position: 'relative', width: '100%', userSelect: 'none' }}>
        <svg
          width={containerWidth}
          height={height}
          viewBox={`0 0 ${containerWidth} ${height}`}
          role="img"
          aria-label={`${title} (${unitLabel})`}
          style={{ display: 'block', overflow: 'visible', cursor: 'crosshair' }}
          onMouseMove={handleMouseMove}
          onMouseLeave={() => setHoverIdx(null)}
        >
          {/* Horizontal grid lines + Y-axis labels */}
          {yTicks.map((tick) => {
            const y = getY(tick);
            const isZero = tick === 0;
            return (
              <g key={tick}>
                <line
                  x1={margin.left}
                  y1={y}
                  x2={margin.left + plotWidth}
                  y2={y}
                  stroke={isZero ? '#94A3B8' : '#E2EDF5'}
                  strokeWidth={isZero ? 1.2 : 1}
                  strokeDasharray={isZero ? undefined : '4 4'}
                />
                <text
                  x={margin.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  style={{
                    fontFamily: YPF_FONT_BODY,
                    fontSize: '0.6875rem',
                    fill: MAPEO_COLORS.textMuted,
                    fontVariantNumeric: 'tabular-nums',
                  }}
                >
                  {formatValue(tick)}
                </text>
              </g>
            );
          })}

          {/* Vertical Y-axis spine */}
          <line
            x1={margin.left}
            y1={margin.top}
            x2={margin.left}
            y2={margin.top + plotHeight}
            stroke="#CBD5E1"
            strokeWidth={1}
          />

          {/* X-axis tick marks & month labels */}
          {xTickIndices.map((idx) => {
            const x = getX(idx);
            const yBottom = margin.top + plotHeight;
            return (
              <g key={`${xLabels[idx]}-${idx}`}>
                <line
                  x1={x}
                  y1={yBottom}
                  x2={x}
                  y2={yBottom + 4}
                  stroke="#94A3B8"
                  strokeWidth={1}
                />
                <text
                  x={x}
                  y={yBottom + 18}
                  textAnchor="middle"
                  style={{
                    fontFamily: YPF_FONT_BODY,
                    fontSize: '0.6875rem',
                    fill: MAPEO_COLORS.textMuted,
                    fontVariantNumeric: 'tabular-nums',
                  }}
                >
                  {xLabels[idx]}
                </text>
              </g>
            );
          })}

          {/* Hover vertical crosshair */}
          {activeHoverX !== null && (
            <line
              x1={activeHoverX}
              y1={margin.top}
              x2={activeHoverX}
              y2={margin.top + plotHeight}
              stroke={MAPEO_COLORS.celeste}
              strokeWidth={1.25}
              strokeDasharray="3 3"
            />
          )}

          {/* Lines for each visible series */}
          {visibleSeries.map((s) => {
            const pathD = s.data
              .map((val, idx) => `${idx === 0 ? 'M' : 'L'} ${getX(idx).toFixed(2)} ${getY(val).toFixed(2)}`)
              .join(' ');
            return (
              <g key={s.id}>
                <path
                  d={pathD}
                  fill="none"
                  stroke={s.color}
                  strokeWidth={2.25}
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
                {showDots &&
                  s.data.map((val, idx) => (
                    <circle
                      key={idx}
                      cx={getX(idx)}
                      cy={getY(val)}
                      r={hoverIdx === idx ? 4.5 : 2.5}
                      fill={s.color}
                      stroke="#FFFFFF"
                      strokeWidth={hoverIdx === idx ? 1.75 : 1}
                    />
                  ))}
                {!showDots && hoverIdx !== null && Number.isFinite(s.data[hoverIdx]) && (
                  <circle
                    cx={getX(hoverIdx)}
                    cy={getY(s.data[hoverIdx])}
                    r={4.5}
                    fill={s.color}
                    stroke="#FFFFFF"
                    strokeWidth={1.75}
                  />
                )}
              </g>
            );
          })}
        </svg>

        {hoverIdx !== null && xLabels[hoverIdx] && (
          <Paper
            elevation={3}
            sx={{
              position: 'absolute',
              top: 10,
              left: tooltipOnLeft ? Math.max(8, (activeHoverX ?? 0) - 210) : Math.min(containerWidth - 200, (activeHoverX ?? 0) + 12),
              minWidth: 175,
              maxWidth: 230,
              p: '0.45rem 0.65rem',
              borderRadius: '0.5rem',
              border: `1px solid ${MAPEO_COLORS.primaryBorder}`,
              backgroundColor: 'rgba(255, 255, 255, 0.97)',
              pointerEvents: 'none',
              zIndex: 4,
            }}
          >
            <Typography
              sx={{
                fontFamily: YPF_FONT_DISPLAY,
                fontWeight: 700,
                fontSize: '0.82rem',
                color: MAPEO_COLORS.primary,
                mb: '0.25rem',
              }}
            >
              {xLabels[hoverIdx]}
            </Typography>
            {visibleSeries.map((s) => (
              <Box
                key={s.id}
                sx={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  gap: '0.6rem',
                  fontFamily: YPF_FONT_BODY,
                  fontSize: '0.76rem',
                  lineHeight: 1.45,
                }}
              >
                <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', color: MAPEO_COLORS.text }}>
                  <Box
                    component="span"
                    sx={{
                      width: 8,
                      height: 8,
                      borderRadius: '50%',
                      backgroundColor: s.color,
                      display: 'inline-block',
                      flexShrink: 0,
                    }}
                  />
                  <span>{s.label}</span>
                </Box>
                <Box
                  component="span"
                  sx={{ fontWeight: 700, color: MAPEO_COLORS.text, fontVariantNumeric: 'tabular-nums' }}
                >
                  {formatValue(s.data[hoverIdx] ?? 0)} {unitLabel}
                </Box>
              </Box>
            ))}
          </Paper>
        )}
      </Box>
    </Paper>
  );
};
