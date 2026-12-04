import React, { useMemo, useRef, useState, useCallback } from 'react';
import { WellRecord } from '../../data/mockData';
import { KmzPlacemarkDto } from '../../api/mastersApi';
import { MapConfigState } from '../Sidebar';
import {
  computeIsotropicBounds,
  createIsotropicProjector,
  getWellMetricCoords,
  hasValidWellGeometry,
} from '../../domain/geo/mapGeometry';
import { useMapViewport } from '../../hooks/useMapViewport';
import { renderKmzPlacemark, resolveFluidosLegacyStyle } from './kmzSvgRenderer';
import { EUR_CLIMA_COLORSCALE } from '../../theme/chartPalettes';

export type ContinuousPalette = 'Clima' | 'Viridis' | 'Turbo' | 'Plasma' | 'Cividis' | 'Blues' | 'RdYlGn_r';

interface ContinuousGeoMapProps {
  title: string;
  metricLabel: string;
  unit: string;
  wells: WellRecord[];
  getValue: (w: WellRecord) => number;
  palette: ContinuousPalette;
  scalePosition?: 'Derecha' | 'Izquierda' | 'Arriba' | 'Debajo';
  mapStyle?: 'Color por GOR' | 'Burbujas GOR' | 'Color por EUR' | 'Burbujas EUR';
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  showAreaPolygonsKmz?: boolean;
  showFluidosPolygonsKmz?: boolean;
  geometryMode?: MapConfigState['geometryMode'];
  markersOnly?: boolean;
}

// Dimensiones ampliadas para maximizar el área del gráfico
const SVG_W = 1200;
const SVG_H = 820;
const MARGIN_LEFT = 65;
const MARGIN_TOP = 18;
const MARGIN_BOTTOM = 46;

function interpolateColor(t: number, palette: ContinuousPalette): string {
  const clamped = Math.max(0, Math.min(1, t));
  if (palette === 'Clima') {
    // Paridad 1:1 con PALETTE_OPTIONS["Clima"] en app.py (transición nítida en 0.50)
    const segs = EUR_CLIMA_COLORSCALE;
    if (clamped < 0.5) {
      for (let i = 0; i < 2; i++) {
        const [p0, c0] = segs[i];
        const [p1, c1] = segs[i + 1];
        if (clamped <= p1) {
          const f = (clamped - p0) / Math.max(1e-6, p1 - p0);
          return `rgb(${Math.round(c0[0] + (c1[0] - c0[0]) * f)},${Math.round(c0[1] + (c1[1] - c0[1]) * f)},${Math.round(c0[2] + (c1[2] - c0[2]) * f)})`;
        }
      }
    }
    for (let i = 3; i < segs.length - 1; i++) {
      const [p0, c0] = segs[i];
      const [p1, c1] = segs[i + 1];
      if (clamped <= p1 || i === segs.length - 2) {
        const f = Math.max(0, Math.min(1, (clamped - p0) / Math.max(1e-6, p1 - p0)));
        return `rgb(${Math.round(c0[0] + (c1[0] - c0[0]) * f)},${Math.round(c0[1] + (c1[1] - c0[1]) * f)},${Math.round(c0[2] + (c1[2] - c0[2]) * f)})`;
      }
    }
  }
  const stops: Record<Exclude<ContinuousPalette, 'Clima'>, Array<[number, number, number]>> = {
    Viridis: [
      [68, 1, 84],
      [49, 104, 142],
      [53, 183, 121],
      [253, 231, 37],
    ],
    Turbo: [
      [48, 18, 59],
      [40, 188, 235],
      [162, 252, 60],
      [251, 128, 34],
      [122, 4, 3],
    ],
    Plasma: [
      [13, 8, 135],
      [156, 23, 158],
      [237, 121, 83],
      [240, 249, 33],
    ],
    Cividis: [
      [0, 32, 76],
      [65, 77, 107],
      [124, 123, 120],
      [188, 175, 111],
      [253, 234, 69],
    ],
    Blues: [
      [247, 251, 255],
      [198, 219, 239],
      [107, 174, 214],
      [33, 113, 181],
      [8, 48, 107],
    ],
    RdYlGn_r: [
      [0, 104, 55],
      [102, 189, 99],
      [255, 255, 191],
      [244, 109, 67],
      [165, 0, 38],
    ],
  };
  const arr = stops[palette === 'Clima' ? 'Viridis' : palette] || stops.Viridis;
  const scaled = clamped * (arr.length - 1);
  const idx = Math.min(arr.length - 2, Math.floor(scaled));
  const f = scaled - idx;
  const c0 = arr[idx];
  const c1 = arr[idx + 1];
  const r = Math.round(c0[0] + (c1[0] - c0[0]) * f);
  const g = Math.round(c0[1] + (c1[1] - c0[1]) * f);
  const b = Math.round(c0[2] + (c1[2] - c0[2]) * f);
  return `rgb(${r},${g},${b})`;
}

export const ContinuousGeoMap: React.FC<ContinuousGeoMapProps> = ({
  title,
  metricLabel,
  unit,
  wells,
  getValue,
  palette,
  scalePosition = 'Derecha',
  mapStyle = 'Color por GOR',
  liveKmzPolygons,
  liveFluidosPolygons,
  showAreaPolygonsKmz = true,
  showFluidosPolygonsKmz = false,
  geometryMode = 'Todo completo',
  markersOnly = false,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);

  const [hovered, setHovered] = useState<{
    x: number;
    y: number;
    pozo: string;
    area: string;
    adr: string;
    pad: string;
    poti: string;
    zona: string;
    val: number;
  } | null>(null);

  const isScaleRight = scalePosition === 'Derecha';
  const isScaleLeft = scalePosition === 'Izquierda';
  const isScaleBottom = scalePosition === 'Debajo';
  const isScaleTop = scalePosition === 'Arriba';

  const marginRight = isScaleRight ? 105 : 30;
  const marginLeft = isScaleLeft ? 110 : MARGIN_LEFT;
  const marginTop = isScaleTop ? 55 : MARGIN_TOP;
  const marginBottom = isScaleBottom ? 75 : MARGIN_BOTTOM;

  const plotW = SVG_W - marginLeft - marginRight;
  const plotH = SVG_H - marginTop - marginBottom;

  const {
    zoomFactor,
    isDragging,
    layerTransform,
    resetViewport,
    zoomIn,
    zoomOut,
    handleWheelAtCursor,
    handleMouseDown,
    handleMouseMove,
    handleMouseUp,
  } = useMapViewport(plotW, plotH);

  const validWells = useMemo(() => wells.filter(hasValidWellGeometry), [wells]);
  const isMetric = useMemo(() => validWells.some((w) => Boolean(w.rawBoca)), [validWells]);
  const bounds = useMemo(() => computeIsotropicBounds(validWells, 800, isMetric), [validWells, isMetric]);
  const { toSvg } = useMemo(() => createIsotropicProjector(bounds, plotW, plotH, 20), [bounds, plotW, plotH]);

  const rawUid = React.useId();
  const uid = rawUid.replace(/:/g, '');
  const clipId = `${uid}-clip`;
  const gradVId = `${uid}-grad-v`;
  const gradHId = `${uid}-grad-h`;

  const { minVal, maxVal, spanVal } = useMemo(() => {
    let min = Infinity;
    let max = -Infinity;
    for (let i = 0; i < validWells.length; i += 1) {
      const v = getValue(validWells[i]);
      if (Number.isFinite(v)) {
        if (v < min) min = v;
        if (v > max) max = v;
      }
    }
    if (!Number.isFinite(min) || !Number.isFinite(max)) {
      return { minVal: 0, maxVal: 1, spanVal: 1 };
    }
    return { minVal: min, maxVal: max, spanVal: Math.max(1e-6, max - min) };
  }, [validWells, getValue]);

  const tooltipRef = useRef<HTMLDivElement | null>(null);

  const handlePointerEnter = useCallback(
    (w: WellRecord, val: number, e: React.MouseEvent) => {
      const rect = containerRef.current?.getBoundingClientRect();
      if (!rect) return;
      setHovered({
        x: e.clientX - rect.left,
        y: e.clientY - rect.top,
        pozo: w.pozoDbu || (w as any).pozo || 'Pozo',
        area: w.area || '-',
        adr: w.adr || '-',
        pad: w.pad || '-',
        poti: w.poti || '-',
        zona: w.zona || '-',
        val,
      });
    },
    []
  );

  const handlePointerMove = useCallback((e: React.MouseEvent) => {
    const tooltipEl = tooltipRef.current;
    const containerEl = containerRef.current;
    if (!tooltipEl || !containerEl) return;
    const rect = containerEl.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    tooltipEl.style.left = `${Math.min(x + 14, (containerEl.clientWidth || 1200) - 260)}px`;
    tooltipEl.style.top = `${Math.max(12, y - 100)}px`;
  }, []);

  const downloadPng = useCallback(() => {
    if (!svgRef.current) return;
    const svgData = new XMLSerializer().serializeToString(svgRef.current);
    const canvas = document.createElement('canvas');
    canvas.width = SVG_W * 2;
    canvas.height = SVG_H * 2;
    const ctx = canvas.getContext('2d');
    const img = new Image();
    const svgBlob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' });
    const svgUrl = URL.createObjectURL(svgBlob);
    img.onload = () => {
      try {
        if (ctx) {
          ctx.fillStyle = '#FFFFFF';
          ctx.fillRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          const a = document.createElement('a');
          a.download = `${title.replace(/[^a-zA-Z0-9_-]/g, '_')}.png`;
          a.href = canvas.toDataURL('image/png');
          a.click();
        }
      } finally {
        URL.revokeObjectURL(svgUrl);
      }
    };
    img.onerror = () => {
      URL.revokeObjectURL(svgUrl);
    };
    img.src = svgUrl;
  }, [title]);

  // Ejes X Ticks (Coordenada X en metros)
  const xTicks = useMemo(() => {
    const minX = bounds.minX || 2440000;
    const maxX = bounds.maxX || 2520000;
    const count = 6;
    return Array.from({ length: count }, (_, i) => {
      const frac = i / (count - 1);
      const val = minX + frac * (maxX - minX);
      return {
        xPos: marginLeft + frac * plotW,
        label: `${(val / 1000000).toFixed(2)}M`,
      };
    });
  }, [bounds, marginLeft, plotW]);

  // Ejes Y Ticks (Coordenada Y en metros)
  const yTicks = useMemo(() => {
    const minY = bounds.minY || 5710000;
    const maxY = bounds.maxY || 5770000;
    const count = 6;
    return Array.from({ length: count }, (_, i) => {
      const frac = i / (count - 1);
      const val = minY + frac * (maxY - minY);
      return {
        yPos: marginTop + (1 - frac) * plotH,
        label: `${(val / 1000000).toFixed(2)}M`,
      };
    });
  }, [bounds, marginTop, plotH]);

  // Ticks dinámicos de la escala continua (interpolados entre minVal y maxVal)
  const colorbarTicks = useMemo(() => {
    const steps = 10;
    return Array.from({ length: steps + 1 }, (_, i) => {
      const frac = (steps - i) / steps;
      const val = minVal + frac * (maxVal - minVal);
      const absVal = Math.abs(val);
      let label: string;
      if (absVal >= 1000) {
        const kVal = val / 1000;
        label = `${Number.isInteger(kVal) ? kVal.toFixed(0) : kVal.toFixed(1)}k`;
      } else if (spanVal < 10) {
        label = val.toFixed(1);
      } else {
        label = Math.round(val).toString();
      }
      return { frac, label };
    });
  }, [minVal, maxVal, spanVal]);

  return (
    <div
      ref={containerRef}
      style={{
        position: 'relative',
        width: '100%',
        background: '#FFFFFF',
        border: '1px solid #CBD5E1',
        borderRadius: '0.5rem',
        boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
        marginBottom: '1.25rem',
        overflow: 'hidden',
        userSelect: 'none',
      }}
    >
      {/* =====================================================
          CABECERA SUPERIOR: TÍTULO Y CONTROLES DE PAN/ZOOM AL LADO
      ===================================================== */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          padding: '0.65rem 1rem',
          borderBottom: '1px solid #E2E8F0',
          background: '#FFFFFF',
          flexWrap: 'wrap',
          gap: '0.5rem',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.875rem', flexWrap: 'wrap' }}>
          <span
            style={{
              color: '#156082',
              fontSize: '1.18rem',
              fontWeight: 800,
              fontFamily: 'Arial, sans-serif',
              letterSpacing: '-0.01em',
            }}
          >
            {title}
          </span>

          {/* CONTROLES DE PAN Y ZOOM DIRECTAMENTE AL LADO DEL TÍTULO */}
          <div
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '0.25rem',
              background: '#F8FAFC',
              border: '1.2px solid #CBD5E1',
              borderRadius: '0.375rem',
              padding: '0.1875rem 0.375rem',
              boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
            }}
          >
            <button
              type="button"
              onClick={zoomIn}
              title="Acercar (Zoom In +)"
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                padding: '0.25rem 0.375rem',
                borderRadius: '0.25rem',
                color: '#156082',
                display: 'flex',
                alignItems: 'center',
                fontWeight: 700,
                fontSize: '0.82rem',
                gap: '0.1875rem',
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>
            </button>

            <button
              type="button"
              onClick={zoomOut}
              title="Alejar (Zoom Out -)"
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                padding: '0.25rem 0.375rem',
                borderRadius: '0.25rem',
                color: '#156082',
                display: 'flex',
                alignItems: 'center',
                fontWeight: 700,
                fontSize: '0.82rem',
                gap: '0.1875rem',
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="8" y1="11" x2="14" y2="11"/></svg>
            </button>

            <div style={{ width: '0.0625rem', height: '1.125rem', background: '#CBD5E1', margin: '0 0.125rem' }} />

            <button
              type="button"
              onClick={resetViewport}
              title="Restablecer ejes / vista original (Doble Click)"
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                padding: '0.25rem 0.375rem',
                borderRadius: '0.25rem',
                color: '#475569',
                display: 'flex',
                alignItems: 'center',
                fontSize: '0.82rem',
                fontWeight: 600,
                gap: '0.25rem',
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>
              <span>Reset</span>
            </button>

            <div style={{ width: '0.0625rem', height: '1.125rem', background: '#CBD5E1', margin: '0 0.125rem' }} />

            <button
              type="button"
              onClick={downloadPng}
              title="Descargar imagen como PNG"
              style={{
                background: 'transparent',
                border: 'none',
                cursor: 'pointer',
                padding: '0.25rem 0.375rem',
                borderRadius: '0.25rem',
                color: '#475569',
                display: 'flex',
                alignItems: 'center',
                fontSize: '0.82rem',
                fontWeight: 600,
                gap: '0.25rem',
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
              <span>PNG</span>
            </button>
          </div>
        </div>

        <div style={{ fontSize: '0.78rem', color: '#64748B', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span>Arrastrar para desplazar • Rueda para zoom • Doble clic para restablecer</span>
          <span style={{ fontWeight: 700, color: '#156082', background: '#EAF3F6', padding: '0.125rem 0.4375rem', borderRadius: '0.25rem' }}>
            {Math.round(zoomFactor * 100)}%
          </span>
        </div>
      </div>

      {/* =====================================================
          CANVAS SVG AMPLIO Y MAXIMIZADO (HEIGHT: 820PX)
      ===================================================== */}
      <svg
        ref={svgRef}
        viewBox={`0 0 ${SVG_W} ${SVG_H}`}
        onWheel={(e) => handleWheelAtCursor(e, svgRef.current)}
        onMouseDown={handleMouseDown}
        onMouseMove={(e) => {
          handleMouseMove(e, svgRef.current);
          handlePointerMove(e);
        }}
        onMouseUp={handleMouseUp}
        onMouseLeave={() => {
          handleMouseUp();
          setHovered(null);
        }}
        onDoubleClick={resetViewport}
        style={{
          width: '100%',
          height: '51.25rem',
          background: '#FFFFFF',
          cursor: isDragging ? 'grabbing' : 'grab',
          display: 'block',
        }}
      >
        <defs>
          {/* Recorte exacto para que el mapa quede dentro del área de los ejes */}
          <clipPath id={clipId}>
            <rect x={marginLeft} y={marginTop} width={plotW} height={plotH} />
          </clipPath>

          {/* Gradiente continuo para escala vertical a la derecha */}
          <linearGradient id={gradVId} x1="0" y1="0" x2="0" y2="1">
            {[0, 0.2, 0.4, 0.6, 0.8, 1].map((f) => (
              <stop key={`gstop-${f}`} offset={`${f * 100}%`} stopColor={interpolateColor(1 - f, palette)} />
            ))}
          </linearGradient>

          {/* Gradiente continuo para escala horizontal abajo */}
          <linearGradient id={gradHId} x1="0" y1="0" x2="1" y2="0">
            {[0, 0.2, 0.4, 0.6, 0.8, 1].map((f) => (
              <stop key={`hstop-${f}`} offset={`${f * 100}%`} stopColor={interpolateColor(f, palette)} />
            ))}
          </linearGradient>
        </defs>

        {/* Cuadrícula de fondo Eje X & Eje Y estilo Plotly */}
        <g>
          {/* Rectángulo del canvas del gráfico */}
          <rect
            x={marginLeft}
            y={marginTop}
            width={plotW}
            height={plotH}
            fill="#FFFFFF"
            stroke="#CBD5E1"
            strokeWidth="1"
          />

          {/* Líneas verticales de cuadrícula (Eje X) */}
          {xTicks.map((t, idx) => (
            <g key={`xgrid-${idx}`}>
              <line x1={t.xPos} y1={marginTop} x2={t.xPos} y2={marginTop + plotH} stroke="rgba(180, 180, 180, 0.30)" strokeWidth="1" strokeDasharray="3,3" />
              <line x1={t.xPos} y1={marginTop + plotH} x2={t.xPos} y2={marginTop + plotH + 5} stroke="#64748B" strokeWidth="1" />
              <text x={t.xPos} y={marginTop + plotH + 17} textAnchor="middle" fontSize="11" fill="#475569" fontFamily="Arial, sans-serif">
                {t.label}
              </text>
            </g>
          ))}

          {/* Título Eje X */}
          <text
            x={marginLeft + plotW / 2}
            y={marginTop + plotH + 36}
            textAnchor="middle"
            fontSize="12"
            fontWeight="700"
            fontFamily="Arial, sans-serif"
            fill="#334155"
          >
            Coordenada X
          </text>

          {/* Líneas horizontales de cuadrícula (Eje Y) */}
          {yTicks.map((t, idx) => (
            <g key={`ygrid-${idx}`}>
              <line x1={marginLeft} y1={t.yPos} x2={marginLeft + plotW} y2={t.yPos} stroke="rgba(180, 180, 180, 0.30)" strokeWidth="1" strokeDasharray="3,3" />
              <line x1={marginLeft - 5} y1={t.yPos} x2={marginLeft} y2={t.yPos} stroke="#64748B" strokeWidth="1" />
              <text x={marginLeft - 8} y={t.yPos + 4} textAnchor="end" fontSize="11" fill="#475569" fontFamily="Arial, sans-serif">
                {t.label}
              </text>
            </g>
          ))}

          {/* Título Eje Y */}
          <text
            x={-(marginTop + plotH / 2)}
            y={22}
            transform="rotate(-90)"
            textAnchor="middle"
            fontSize="12"
            fontWeight="700"
            fontFamily="Arial, sans-serif"
            fill="#334155"
          >
            Coordenada Y
          </text>
        </g>

        {/* =====================================================
            CAPA DE MAPA INTERACTIVO (CON CLIP Y PAN/ZOOM)
        ===================================================== */}
        <g clipPath={`url(#${clipId})`}>
          <g transform={`translate(${marginLeft}, ${marginTop})`}>
            <g transform={layerTransform}>
              {/* Capas de polígonos KMZ con soporte completo de huecos (holes_xy) y relleno transparente */}
              {showAreaPolygonsKmz &&
                liveKmzPolygons?.map((pm, idx) =>
                  renderKmzPlacemark(
                    pm,
                    toSvg,
                    `area-kmz-${idx}`,
                    '#808080',
                    'rgba(0,0,0,0)',
                    pm.line_width || 1.2,
                    '4,4'
                  )
                )}

              {/* Render de Pozos */}
              {validWells.map((w) => {
                const val = getValue(w);
                const color = interpolateColor((val - minVal) / spanVal, palette);
                const mc = getWellMetricCoords(w);
                const [bx, by] = toSvg(mc.boca[0], mc.boca[1]);
                const [lx, ly] = toSvg(mc.lp[0], mc.lp[1]);
                const [ex, ey] = toSvg(mc.ep[0], mc.ep[1]);

                // Radio del círculo según modo (paridad 1:1 _build_eur_map_figure: size=10 -> r=5, opacity=0.9)
                const isBubble = mapStyle.includes('Burbujas');
                const isEurStyle = markersOnly || mapStyle.includes('EUR');
                let r = isEurStyle ? 5 : 5.5;
                if (isBubble) {
                  const norm = (val - minVal) / spanVal;
                  r = 6 + norm * 18;
                }

                if (isEurStyle || geometryMode === 'Sólo Boca de Pozo') {
                  return (
                    <circle
                      key={w.pozoDbu}
                      cx={bx}
                      cy={by}
                      r={r}
                      fill={color}
                      stroke={isBubble ? 'rgba(20,20,20,0.65)' : 'rgba(40,40,40,0.45)'}
                      strokeWidth={isBubble ? '0.8' : '0.4'}
                      opacity={isBubble ? '0.82' : '0.9'}
                      style={{ cursor: 'pointer' }}
                      onMouseEnter={(e) => handlePointerEnter(w, val, e)}
                    />
                  );
                }

                const pts =
                  geometryMode === 'Rama Landing → Ending'
                    ? `${lx},${ly} ${ex},${ey}`
                    : geometryMode === 'Curva Boca → Landing'
                      ? `${bx},${by} ${lx},${ly}`
                      : `${bx},${by} ${lx},${ly} ${ex},${ey}`;

                return (
                  <g key={w.pozoDbu}>
                    <polyline
                      points={pts}
                      fill="none"
                      stroke={color}
                      strokeWidth="2.2"
                      vectorEffect="non-scaling-stroke"
                      strokeLinecap="round"
                      opacity="0.82"
                      style={{ cursor: 'pointer' }}
                      onMouseEnter={(e) => handlePointerEnter(w, val, e)}
                    />
                    <circle
                      cx={bx}
                      cy={by}
                      r={r}
                      fill={color}
                      stroke="rgba(20,20,20,0.65)"
                      strokeWidth="0.8"
                      opacity="0.85"
                      style={{ cursor: 'pointer' }}
                      onMouseEnter={(e) => handlePointerEnter(w, val, e)}
                    />
                  </g>
                );
              })}

              {/* Fluidos KMZ: por encima de todas las geometrías/pozos y con paleta legacy */}
              {showFluidosPolygonsKmz &&
                liveFluidosPolygons?.map((pm, idx) => {
                  const flStyle = resolveFluidosLegacyStyle(pm.name);
                  return renderKmzPlacemark(
                    pm,
                    toSvg,
                    `fluidos-kmz-${idx}`,
                    flStyle.lineColor,
                    'rgba(0,0,0,0)',
                    flStyle.lineWidth,
                    undefined,
                    'none'
                  );
                })}
            </g>
          </g>
        </g>

        {/* =====================================================
            BARRA DE ESCALA (COLORBAR) SEGÚN UBICACIÓN
        ===================================================== */}
        {isScaleRight && (
          <g transform={`translate(${SVG_W - 75}, ${marginTop + 15})`}>
            {/* Barra vertical de color */}
            <rect
              x={0}
              y={0}
              width={16}
              height={plotH - 30}
              fill={`url(#${gradVId})`}
              stroke="#CBD5E1"
              strokeWidth="0.8"
              rx="2"
            />

            {/* Ticks y etiquetas verticales de la escala */}
            {colorbarTicks.map((t, idx) => {
              const y = (1 - t.frac) * (plotH - 30);
              return (
                <g key={`cbtick-${idx}`}>
                  <line x1={16} y1={y} x2={21} y2={y} stroke="#64748B" strokeWidth="1" />
                  <text x={24} y={y + 3.5} fontSize="10" fill="#475569" fontFamily="Arial, sans-serif">
                    {t.label}
                  </text>
                </g>
              );
            })}

            {/* Título del Colorbar rotado a 90° */}
            <text
              x={(plotH - 30) / 2}
              y={-30}
              transform="rotate(90)"
              textAnchor="middle"
              fontSize="12"
              fontWeight="700"
              fontFamily="Arial, sans-serif"
              fill="#156082"
            >
              {title.includes('GOR') ? 'GOR_PoTi [m3/m3]' : metricLabel.includes('[') ? metricLabel : `${metricLabel} [${unit}]`}
            </text>
          </g>
        )}

        {isScaleBottom && (
          <g transform={`translate(${marginLeft + (plotW - 320) / 2}, ${marginTop + plotH + 42})`}>
            <rect
              x={0}
              y={0}
              width={320}
              height={12}
              fill={`url(#${gradHId})`}
              stroke="#CBD5E1"
              strokeWidth="0.8"
              rx="2"
            />
            {colorbarTicks.filter((_, i) => i % 2 === 0).map((t, idx) => {
              const x = t.frac * 320;
              return (
                <g key={`hcb-${idx}`}>
                  <line x1={x} y1={12} x2={x} y2={16} stroke="#64748B" strokeWidth="1" />
                  <text x={x} y={26} textAnchor="middle" fontSize="10" fill="#475569" fontFamily="Arial, sans-serif">
                    {t.label}
                  </text>
                </g>
              );
            })}
          </g>
        )}
      </svg>

      {/* =====================================================
          TOOLTIP FLOTANTE DIRECTAMENTE SOBRE EL PUNTO
      ===================================================== */}
      {hovered && (
        <div
          ref={tooltipRef}
          style={{
            position: 'absolute',
            left: `${Math.min(hovered.x + 14, (containerRef.current?.clientWidth || 1200) - 260)}px`,
            top: `${Math.max(12, hovered.y - 100)}px`,
            background: 'rgba(255, 255, 255, 0.98)',
            border: '1.5px solid #8FB6C3',
            borderRadius: '0.375rem',
            boxShadow: '0 6px 20px rgba(21, 96, 130, 0.22)',
            padding: '0.65rem 0.85rem',
            fontSize: '0.78rem',
            fontFamily: 'Arial, sans-serif',
            color: '#1E293B',
            pointerEvents: 'none',
            zIndex: 1000,
            lineHeight: 1.45,
            whiteSpace: 'nowrap',
            backdropFilter: 'blur(3px)',
          }}
        >
          <div style={{ color: '#156082', fontWeight: 800, fontSize: '0.85rem', borderBottom: '1px solid #E2E8F0', paddingBottom: '0.1875rem', marginBottom: '0.25rem' }}>
            <b>{metricLabel}:</b>{' '}
            <span style={{ color: '#0F4C66', fontWeight: 900 }}>
              {hovered.val.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              {metricLabel.includes('[') ? '' : ` ${unit}`}
            </span>
          </div>
          <div><b>Pozo:</b> {hovered.pozo}</div>
          <div><b>P Tipo:</b> {hovered.poti}</div>
          <div><b>Área:</b> {hovered.area}</div>
          <div><b>AdR:</b> {hovered.adr}</div>
          <div><b>Pad:</b> {hovered.pad}</div>
          <div><b>Zona:</b> {hovered.zona}</div>
        </div>
      )}
    </div>
  );
};
