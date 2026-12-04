import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  CategoryMode,
  ColorMode,
  LabelMode,
  MarcoType,
  WellRecord,
} from '../../data/mockData';
import { KmzPlacemarkDto, PaOnlyItemDto } from '../../api/mastersApi';
import { MapConfigState } from '../Sidebar';
import { getWellMapColorKey } from '../../utils/catResColors';
import {
  computeConvexHull,
  computeIsotropicBounds,
  computePolygonCentroid,
  countInvalidWellGeometries,
  createIsotropicProjector,
  darkenHex,
  getWellMetricCoords,
  hasValidWellGeometry,
  partitionWellsByZOrder,
  pointInRing,
} from '../../domain/geo/mapGeometry';
import { useMapViewport } from '../../hooks/useMapViewport';
import { renderKmzPlacemark, resolveFluidosLegacyStyle } from './kmzSvgRenderer';
import { WellHoverTooltip } from './WellHoverTooltip';

export interface InteractiveWellMapProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
  colorMap: Record<string, string>;
  mapConfig: MapConfigState;
  resaltarCambios: boolean;
  qaqcResaltarMapa: boolean;
  qaqcAnomalousSet: Set<string>;
  locatorWells: string[];
  locatorPads: string[];
  zoomOnLocate: boolean;
  paOverlayActive?: boolean;
  paWellSet?: Set<string>;
  paOnlyWells?: PaOnlyItemDto[];
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  uncertaintyKmzMap?: Record<string, KmzPlacemarkDto[]>;
  selectedAdrs?: string[];
}

const SVG_W = 960;
const SVG_H = 640;
const PAD_PX = 36;

const UNCERTAINTY_LAYERS_ORDERED: Array<{
  flag: keyof MapConfigState;
  file: string;
  lineColor: string;
  fillColor: string;
}> = [
  { flag: 'showRpGsZonaAKmz', file: 'RP_GS_ZonaA.kmz', lineColor: '#D9789B', fillColor: 'rgba(244,166,193,0.42)' },
  { flag: 'showRpGsZonaCKmz', file: 'RP_GS_ZonaC.kmz', lineColor: '#D6C85A', fillColor: 'rgba(255,249,176,0.48)' },
  { flag: 'showRpGsZonaBKmz', file: 'RP_GS_ZonaB.kmz', lineColor: '#6674C9', fillColor: 'rgba(145,156,235,0.42)' },
  { flag: 'showRpOilCoiZonaAKmz', file: 'RP_OIL_C+OI_ZonaA.kmz', lineColor: '#55A86A', fillColor: 'rgba(171,255,174,0.58)' },
  { flag: 'showRpOilCoiZonaBKmz', file: 'RP_OIL_C+OI_ZonaB.kmz', lineColor: '#7776B8', fillColor: 'rgba(199,198,246,0.58)' },
  { flag: 'showRpOilCoiZonaCKmz', file: 'RP_OIL_C+OI_ZonaC.kmz', lineColor: '#C98568', fillColor: 'rgba(255,198,169,0.58)' },
  { flag: 'showRpOilRestoZonaAKmz', file: 'RP_OIL_RESTO_ZonaA.kmz', lineColor: '#55A86A', fillColor: 'rgba(171,255,174,0.58)' },
  { flag: 'showRpOilRestoZonaBKmz', file: 'RP_OIL_RESTO_ZonaB.kmz', lineColor: '#7776B8', fillColor: 'rgba(199,198,246,0.58)' },
  { flag: 'showRpOilRestoZonaCKmz', file: 'RP_OIL_RESTO_ZonaC.kmz', lineColor: '#C98568', fillColor: 'rgba(255,198,169,0.58)' },
];

function getLabelAnchor(pos: string, isVert: boolean): { dx: number; dy: number; anchor: 'start' | 'middle' | 'end' } {
  const p = (pos || 'Arriba').trim().toLowerCase();
  if (isVert) {
    if (p === 'abajo') return { dx: 0, dy: 16, anchor: 'start' };
    if (p === 'arriba') return { dx: 0, dy: -16, anchor: 'end' };
    if (p === 'izquierda') return { dx: -18, dy: 0, anchor: 'middle' };
    if (p === 'derecha') return { dx: 18, dy: 0, anchor: 'middle' };
    if (p === 'arriba izquierda') return { dx: -18, dy: -14, anchor: 'end' };
    if (p === 'arriba derecha') return { dx: 18, dy: -14, anchor: 'end' };
    if (p === 'abajo izquierda') return { dx: -18, dy: 14, anchor: 'start' };
    if (p === 'abajo derecha') return { dx: 18, dy: 14, anchor: 'start' };
    return { dx: 0, dy: 0, anchor: 'middle' };
  }
  if (p === 'abajo') return { dx: 0, dy: 16, anchor: 'middle' };
  if (p === 'arriba') return { dx: 0, dy: -14, anchor: 'middle' };
  if (p === 'izquierda') return { dx: -20, dy: 4, anchor: 'end' };
  if (p === 'derecha') return { dx: 20, dy: 4, anchor: 'start' };
  if (p === 'arriba izquierda') return { dx: -18, dy: -14, anchor: 'end' };
  if (p === 'arriba derecha') return { dx: 18, dy: -14, anchor: 'start' };
  if (p === 'abajo izquierda') return { dx: -18, dy: 16, anchor: 'end' };
  if (p === 'abajo derecha') return { dx: 18, dy: 16, anchor: 'start' };
  return { dx: 0, dy: 4, anchor: 'middle' };
}

function getGroupLabelShiftMeters(pos: string, offset: number): [number, number] {
  const p = (pos || 'Centro').trim().toLowerCase();
  const off = Number(offset) || 220;
  const diag = Math.round(off * 0.707);
  switch (p) {
    case 'arriba':
      return [0, off];
    case 'abajo':
      return [0, -off];
    case 'izquierda':
      return [-off, 0];
    case 'derecha':
      return [off, 0];
    case 'arriba izquierda':
      return [-diag, diag];
    case 'arriba derecha':
      return [diag, diag];
    case 'abajo izquierda':
      return [-diag, -diag];
    case 'abajo derecha':
      return [diag, -diag];
    default:
      return [0, 0];
  }
}

export const InteractiveWellMap: React.FC<InteractiveWellMapProps> = ({
  wells,
  marco,
  categoryMode,
  colorMode,
  labelMode,
  colorMap,
  mapConfig,
  resaltarCambios,
  qaqcResaltarMapa,
  qaqcAnomalousSet,
  locatorWells,
  locatorPads,
  zoomOnLocate,
  paOverlayActive = false,
  paWellSet,
  paOnlyWells = [],
  liveKmzPolygons,
  liveFluidosPolygons,
  uncertaintyKmzMap = {},
  selectedAdrs = [],
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const tooltipWrapperRef = useRef<HTMLDivElement | null>(null);
  const hoverPosRef = useRef<{ x: number; y: number }>({ x: 16, y: 54 });
  const [hoveredWell, setHoveredWell] = useState<WellRecord | null>(null);
  const [hoveredGroup, setHoveredGroup] = useState<{ name: string; count: number } | null>(null);

  const {
    zoomFactor,
    panOffset,
    isDragging,
    layerTransform,
    resetViewport,
    zoomIn,
    zoomOut,
    handleWheelAtCursor,
    handleMouseDown,
    handleMouseMove,
    handleMouseUp,
  } = useMapViewport(SVG_W, SVG_H);

  // Filtrado equivalente a dropna(subset=COORD_X_COLS + COORD_Y_COLS) de map_plot.py
  const validWells = useMemo(() => wells.filter(hasValidWellGeometry), [wells]);
  const orderedWells = useMemo(() => partitionWellsByZOrder(validWells, resaltarCambios), [validWells, resaltarCambios]);

  const locatorWellSet = useMemo(() => new Set(locatorWells), [locatorWells]);
  const locatorPadSet = useMemo(() => new Set(locatorPads), [locatorPads]);
  const hasLocator = locatorWellSet.size > 0 || locatorPadSet.size > 0;
  const isMetricData = useMemo(() => validWells.some((w) => Boolean(w.rawBoca)), [validWells]);

  const baseBounds = useMemo(() => {
    const target =
      zoomOnLocate && hasLocator
        ? validWells.filter((w) => locatorWellSet.has(w.pozoDbu) || locatorPadSet.has(w.pad))
        : validWells;
    return computeIsotropicBounds(target.length > 0 ? target : validWells, mapConfig.paddingMeters, isMetricData);
  }, [validWells, zoomOnLocate, hasLocator, locatorWellSet, locatorPadSet, isMetricData, mapConfig.paddingMeters]);

  useEffect(() => {
    resetViewport();
  }, [zoomOnLocate, locatorWells.length, locatorPads.length, validWells.length, resetViewport]);

  const baseProj = useMemo(
    () => createIsotropicProjector(baseBounds, SVG_W, SVG_H, PAD_PX),
    [baseBounds]
  );

  const envelopeSvgPoints = useMemo(() => {
    if (!mapConfig.showPolygon || validWells.length < 3) return '';
    const pts = validWells.map((w) => getWellMetricCoords(w).ep);
    return computeConvexHull(pts)
      .map((p) => baseProj.toSvg(p[0], p[1]).join(','))
      .join(' ');
  }, [mapConfig.showPolygon, validWells, baseProj]);

  const labelWellSet = useMemo(() => {
    if (labelMode === 'NINGUNA') return new Set<string>();
    // Lógica idéntica a _label_density_ui_to_step en app.py:
    // 8 = muchas etiquetas (step 1); 1 = pocas etiquetas (step 8)
    const densityUi = Math.max(1, Math.min(8, Math.round(mapConfig.labelDensity || 4)));
    const step = Math.max(1, 9 - densityUi);
    const sorted = [...validWells].sort((a, b) => {
      const ca = getWellMetricCoords(a).ep;
      const cb = getWellMetricCoords(b).ep;
      return cb[1] !== ca[1] ? cb[1] - ca[1] : ca[0] - cb[0];
    });
    const out = new Set<string>();
    let kept = 0;
    for (let i = 0; i < sorted.length; i++) {
      const w = sorted[i];
      if (resaltarCambios && w.cambioCategoria === 'Sin cambio') continue;
      if (step <= 1 || i % step === 0) {
        out.add(w.pozoDbu);
        kept += 1;
        if (kept >= 2500) break;
      }
    }
    return out;
  }, [validWells, labelMode, mapConfig.labelDensity, resaltarCambios]);

  const groupCentroids = useMemo(() => {
    if (mapConfig.groupLabelMode === 'Ninguna') return [];
    const grouped = new Map<string, { xs: number[]; ys: number[]; count: number }>();
    for (const w of validWells) {
      const k = mapConfig.groupLabelMode === 'AdR' ? w.adr : w.area;
      if (!k || k === 'Sin AdR' || k === 'Sin Área') continue;
      const lp = getWellMetricCoords(w).lp;
      const entry = grouped.get(k) ?? { xs: [], ys: [], count: 0 };
      entry.xs.push(lp[0]);
      entry.ys.push(lp[1]);
      entry.count += 1;
      grouped.set(k, entry);
    }
    const [dxMeters, dyMeters] = getGroupLabelShiftMeters(
      mapConfig.groupLabelPosition || 'Centro',
      mapConfig.groupLabelDistance ?? 220
    );
    return Array.from(grouped.entries()).map(([name, g]) => {
      const sxs = [...g.xs].sort((a, b) => a - b);
      const sys = [...g.ys].sort((a, b) => a - b);
      const medX = sxs[Math.floor(sxs.length / 2)];
      const medY = sys[Math.floor(sys.length / 2)];
      const [centerX, centerY] = baseProj.toSvg(medX, medY);
      const [sx, sy] = baseProj.toSvg(medX + dxMeters, medY + dyMeters);
      return { name, count: g.count, sx, sy, centerX, centerY };
    });
  }, [
    validWells,
    mapConfig.groupLabelMode,
    mapConfig.groupLabelPosition,
    mapConfig.groupLabelDistance,
    baseProj,
  ]);

  const selectedAdrSet = useMemo(() => new Set(selectedAdrs.map((a) => a.trim().toUpperCase())), [selectedAdrs]);

  const neighborAdrLabels = useMemo(() => {
    if (!mapConfig.showAreaPolygonsKmz || !mapConfig.showNeighborAdrNames || !liveKmzPolygons) return [];
    const labels: Array<{ key: string; name: string; lx: number; ly: number }> = [];
    const wellPts = validWells.map((w) => ({ adr: w.adr, pt: getWellMetricCoords(w).lp }));

    liveKmzPolygons.forEach((pm, idx) => {
      const isPoly = (pm.geometry_type || 'Polygon').toLowerCase() === 'polygon';
      if (!isPoly || pm.coordinates_xy.length < 3) return;

      const counts = new Map<string, number>();
      for (const wp of wellPts) {
        if (!wp.adr || wp.adr === 'Sin AdR') continue;
        if (pointInRing(wp.pt[0], wp.pt[1], pm.coordinates_xy)) {
          const inHole = (pm.holes_xy || []).some((h) => pointInRing(wp.pt[0], wp.pt[1], h));
          if (!inHole) counts.set(wp.adr, (counts.get(wp.adr) ?? 0) + 1);
        }
      }

      let resolvedAdr = pm.predominant_adr || '';
      if (counts.size > 0) {
        resolvedAdr = Array.from(counts.entries()).sort((a, b) => b[1] - a[1])[0][0];
      }
      if (!resolvedAdr || selectedAdrSet.has(resolvedAdr.trim().toUpperCase())) return;

      const outerSvg = pm.coordinates_xy.map((pt) => baseProj.toSvg(pt[0], pt[1]));
      const [lx, ly] = computePolygonCentroid(outerSvg);
      labels.push({ key: `nadr-${idx}-${resolvedAdr}`, name: resolvedAdr, lx, ly });
    });

    return labels;
  }, [mapConfig.showAreaPolygonsKmz, mapConfig.showNeighborAdrNames, liveKmzPolygons, validWells, selectedAdrSet, baseProj]);

  const updateCursorHoverPos = (e: React.MouseEvent) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = Math.min(rect.width - 280, Math.max(8, e.clientX - rect.left));
    const y = Math.min(rect.height - 170, Math.max(46, e.clientY - rect.top));
    hoverPosRef.current = { x, y };
    if (tooltipWrapperRef.current) {
      tooltipWrapperRef.current.style.transform = `translate3d(${x}px, ${y}px, 0)`;
    }
  };

  const handleDownloadPng = () => {
    if (!svgRef.current) return;
    const serializer = new XMLSerializer();
    const svgStr = serializer.serializeToString(svgRef.current);
    const blob = new Blob([svgStr], { type: 'image/svg+xml;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const img = new Image();
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = SVG_W * 2;
      canvas.height = SVG_H * 2;
      const ctx = canvas.getContext('2d');
      if (ctx) {
        ctx.fillStyle = '#FFFFFF';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const a = document.createElement('a');
        a.href = canvas.toDataURL('image/png');
        a.download = `mapa_inventario_${marco.toLowerCase()}_${colorMode.toLowerCase()}.png`;
        a.click();
      }
      URL.revokeObjectURL(url);
    };
    img.src = url;
  };

  const gridTicksX = [120, 240, 360, 480, 600, 720, 840];
  const gridTicksY = [80, 170, 260, 350, 440, 530];
  const isVertLabel = mapConfig.labelOrientation === 'Vertical';
  const labelAnchor = getLabelAnchor(mapConfig.labelPosition, isVertLabel);
  const invZoom = 1 / zoomFactor;
  const qaqcVisibleCount = qaqcResaltarMapa ? validWells.filter((w) => qaqcAnomalousSet.has(w.pozoDbu)).length : 0;
  const invalidGeometryCount = useMemo(() => countInvalidWellGeometries(wells), [wells]);

  return (
    <div ref={containerRef} className="st-container-border" style={{ position: 'relative', padding: '0.5rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem', flexWrap: 'wrap', gap: '0.4rem' }}>
        <span style={{ fontSize: '0.88rem', fontWeight: 700, color: '#156082' }}>
          Mapa de Inventario {marco} · Color por {colorMode}
        </span>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
          {invalidGeometryCount > 0 && (
            <span
              style={{
                fontSize: '0.73rem',
                fontWeight: 600,
                color: '#92400E',
                background: '#FEF3C7',
                border: '1px solid #FCD34D',
                borderRadius: '0.25rem',
                padding: '0.1rem 0.4rem',
              }}
              title="Pozos excluidos del trazado por tener coordenadas en (0, 0) o no finitas"
            >
              ⚠ {invalidGeometryCount} sin coord. válidas
            </span>
          )}
          {qaqcResaltarMapa && (
            <span style={{ fontSize: '0.73rem', fontWeight: 700, color: '#B91C1C', background: '#FEE2E2', border: '1px solid #FCA5A5', borderRadius: '0.25rem', padding: '0.1rem 0.4rem' }}>
              ● QA/QC: {qaqcVisibleCount}
            </span>
          )}
          <span style={{ fontSize: '0.73rem', color: '#6B7280', marginRight: '0.25rem' }}>
            {isMetricData ? 'Gauss-Krüger Faja 2 (1:1)' : 'Vista (1:1)'} · {validWells.length} pozos · Zoom {zoomFactor.toFixed(1)}x
          </span>
          <button type="button" className="st-btn" style={{ padding: '0.15rem 0.45rem', fontSize: '0.75rem' }} onClick={zoomIn} title="Acercar">+</button>
          <button type="button" className="st-btn" style={{ padding: '0.15rem 0.45rem', fontSize: '0.75rem' }} onClick={zoomOut} title="Alejar">-</button>
          <button type="button" className="st-btn" style={{ padding: '0.15rem 0.45rem', fontSize: '0.73rem' }} onClick={resetViewport} title="Restablecer vista">Reset</button>
          <button type="button" className="st-btn" style={{ padding: '0.15rem 0.45rem', fontSize: '0.73rem' }} onClick={handleDownloadPng} title="Descargar PNG">PNG</button>
        </div>
      </div>

      <svg
        ref={svgRef}
        viewBox={`0 0 ${SVG_W} ${SVG_H}`}
        onWheel={(e) => handleWheelAtCursor(e, svgRef.current)}
        onMouseDown={handleMouseDown}
        onMouseMove={(e) => handleMouseMove(e, svgRef.current)}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onDoubleClick={resetViewport}
        style={{
          width: '100%',
          height: '47.5rem',
          background: '#FFFFFF',
          borderRadius: '0.375rem',
          border: '1px solid #E5E7EB',
          cursor: isDragging ? 'grabbing' : 'grab',
          userSelect: 'none',
          fontFamily: 'Arial, sans-serif',
        }}
      >
        {mapConfig.showGrid && (
          <g>
            {gridTicksX.map((gx) => {
              const [wx] = baseProj.toWorldWithPanZoom(gx, SVG_H / 2, zoomFactor, panOffset.dx, panOffset.dy);
              return (
                <g key={`gx-${gx}`}>
                  <line x1={gx} y1={16} x2={gx} y2={SVG_H - 24} stroke="rgba(180,180,180,0.32)" strokeWidth="1" strokeDasharray="3,3" />
                  <text x={gx} y={SVG_H - 7} textAnchor="middle" fontSize="11" fill="#4B5563">
                    {isMetricData ? Math.round(wx).toLocaleString('es-AR') : Math.round(wx)}
                  </text>
                </g>
              );
            })}
            {gridTicksY.map((gy) => {
              const [, wy] = baseProj.toWorldWithPanZoom(SVG_W / 2, gy, zoomFactor, panOffset.dx, panOffset.dy);
              return (
                <g key={`gy-${gy}`}>
                  <line x1={58} y1={gy} x2={SVG_W - 12} y2={gy} stroke="rgba(180,180,180,0.32)" strokeWidth="1" strokeDasharray="3,3" />
                  <text x={54} y={gy + 4} textAnchor="end" fontSize="11" fill="#4B5563">
                    {isMetricData ? Math.round(wy).toLocaleString('es-AR') : Math.round(wy)}
                  </text>
                </g>
              );
            })}
          </g>
        )}

        <g transform={layerTransform}>
          {/* 9 Uncertainty KMZ Layers (Z-order: RP_GS A->C->B, RP_OIL A->B->C) */}
          {UNCERTAINTY_LAYERS_ORDERED.map((layer) => {
            if (!mapConfig[layer.flag]) return null;
            const pms = uncertaintyKmzMap[layer.file];
            if (!pms || pms.length === 0) return null;
            return pms.map((pm, idx) =>
              renderKmzPlacemark(pm, baseProj.toSvg, `${layer.file}-${idx}`, layer.lineColor, layer.fillColor, 1.2)
            );
          })}

          {/* Envelope Polygon */}
          {mapConfig.showPolygon && envelopeSvgPoints && (
            <polygon points={envelopeSvgPoints} fill="none" stroke="#111827" strokeWidth="1.4" strokeDasharray="6,4" opacity="0.7" vectorEffect="non-scaling-stroke" />
          )}

          {/* Áreas KMZ Real Polygons (paridad Streamlit: relleno transparente forzado y grosor configurable) */}
          {mapConfig.showAreaPolygonsKmz &&
            liveKmzPolygons &&
            liveKmzPolygons.map((pm, idx) =>
              renderKmzPlacemark(
                pm,
                baseProj.toSvg,
                `kmz-${pm.name}-${idx}`,
                '#808080',
                'rgba(0,0,0,0)',
                mapConfig.kmzLineWidth ?? pm.line_width ?? 1.0
              )
            )}

          {/* Base Well Trajectories (Z-ordered: unchanged first, changed on top) */}
          {orderedWells.map((w) => {
            const mc = getWellMetricCoords(w);
            const [bx, by] = baseProj.toSvg(mc.boca[0], mc.boca[1]);
            const [lx, ly] = baseProj.toSvg(mc.lp[0], mc.lp[1]);
            const [ex, ey] = baseProj.toSvg(mc.ep[0], mc.ep[1]);

            const colorKey = getWellMapColorKey(w, colorMode, marco, categoryMode);
            const strokeColor = colorMap[colorKey] ?? '#64748B';
            const hasCatChange = w.cambioCategoria !== 'Sin cambio';

            let width = 2.2 * mapConfig.lineWidthMultiplier;
            let opacity = 1.0;

            if (resaltarCambios) {
              if (hasCatChange) {
                width = Math.max(width * 2.0, 2.5);
              } else {
                width = Math.max(width * 0.55, 0.9);
                opacity = 0.28;
              }
            }

            const inPa = paWellSet ? paWellSet.has(w.pozoDbu.toUpperCase()) : false;
            if (paOverlayActive && !inPa) opacity = Math.min(opacity, 0.22);

            const gMode = mapConfig.geometryMode;
            const isDegenerate = bx === lx && by === ly && lx === ex && ly === ey;
            const pts =
              gMode === 'Rama Landing → Ending'
                ? `${lx},${ly} ${ex},${ey}`
                : gMode === 'Curva Boca → Landing'
                  ? `${bx},${by} ${lx},${ly}`
                  : `${bx},${by} ${lx},${ly} ${ex},${ey}`;

            return (
              <g
                key={w.pozoDbu}
                opacity={opacity}
                style={{ cursor: 'pointer' }}
                onMouseEnter={(e) => {
                  setHoveredWell(w);
                  updateCursorHoverPos(e);
                }}
                onMouseMove={updateCursorHoverPos}
                onMouseLeave={() => setHoveredWell(null)}
              >
                {paOverlayActive && inPa && gMode !== 'Sólo Boca de Pozo' && (
                  <polyline points={pts} fill="none" stroke="#FF00A8" strokeWidth={width + 2.6} vectorEffect="non-scaling-stroke" strokeLinecap="round" strokeLinejoin="round" />
                )}
                {gMode === 'Sólo Boca de Pozo' || isDegenerate ? (
                  <circle cx={bx} cy={by} r={(gMode === 'Sólo Boca de Pozo' ? 4.5 : 4) * invZoom} fill={strokeColor} stroke={paOverlayActive && inPa ? '#FF00A8' : '#1F2937'} strokeWidth={(paOverlayActive && inPa ? 1.8 : 0.8) * invZoom} />
                ) : (
                  <>
                    <polyline points={pts} fill="none" stroke={strokeColor} strokeWidth={width} vectorEffect="non-scaling-stroke" strokeLinecap="round" strokeLinejoin="round" />
                    {gMode !== 'Rama Landing → Ending' && (
                      <circle cx={bx} cy={by} r={2.5 * invZoom} fill="#1F2937" stroke="#FFFFFF" strokeWidth={0.8 * invZoom} />
                    )}
                  </>
                )}
              </g>
            );
          })}

          {/* Dedicated Top Layer for Landing Points (above trajectories, matching add_landing_points) */}
          {mapConfig.showLandingPoints &&
            mapConfig.geometryMode !== 'Sólo Boca de Pozo' &&
            orderedWells.map((w) => {
              const mc = getWellMetricCoords(w);
              const [lx, ly] = baseProj.toSvg(mc.lp[0], mc.lp[1]);
              const strokeColor = colorMap[getWellMapColorKey(w, colorMode, marco, categoryMode)] ?? '#64748B';
              return (
                <circle
                  key={`lp-${w.pozoDbu}`}
                  cx={lx}
                  cy={ly}
                  r={3.5 * invZoom}
                  fill={strokeColor}
                  stroke={darkenHex(strokeColor)}
                  strokeWidth={0.9 * invZoom}
                  style={{ cursor: 'pointer' }}
                  onMouseEnter={(e) => {
                    setHoveredWell(w);
                    updateCursorHoverPos(e);
                  }}
                  onMouseLeave={() => setHoveredWell(null)}
                />
              );
            })}

          {/* Solo PA (fuera de inventario) en línea negra punteada */}
          {paOverlayActive &&
            paOnlyWells
              .filter((p) => p.tiene_coordenadas_pa && p.boca && p.lp && p.ep)
              .map((p) => {
                const [bx, by] = baseProj.toSvg(p.boca![0], p.boca![1]);
                const [lx, ly] = baseProj.toSvg(p.lp![0], p.lp![1]);
                const [ex, ey] = baseProj.toSvg(p.ep![0], p.ep![1]);
                return (
                  <polyline
                    key={`pa-only-${p.pozo_pa}`}
                    points={`${bx},${by} ${lx},${ly} ${ex},${ey}`}
                    fill="none"
                    stroke="#111827"
                    strokeWidth="2.0"
                    strokeDasharray="5,3"
                    vectorEffect="non-scaling-stroke"
                  />
                );
              })}

          {/* Locator Overlay */}
          {hasLocator &&
            validWells
              .filter((w) => locatorWellSet.has(w.pozoDbu) || locatorPadSet.has(w.pad))
              .map((w) => {
                const mc = getWellMetricCoords(w);
                const [bx, by] = baseProj.toSvg(mc.boca[0], mc.boca[1]);
                const [lx, ly] = baseProj.toSvg(mc.lp[0], mc.lp[1]);
                const [ex, ey] = baseProj.toSvg(mc.ep[0], mc.ep[1]);
                const isDirect = locatorWellSet.has(w.pozoDbu);
                const hiColor = isDirect ? '#FF00A8' : '#FF7A00';
                const pts = `${bx},${by} ${lx},${ly} ${ex},${ey}`;
                return (
                  <g
                    key={`loc-${w.pozoDbu}`}
                    style={{ cursor: 'pointer' }}
                    onMouseEnter={(e) => {
                      setHoveredWell(w);
                      updateCursorHoverPos(e);
                    }}
                    onMouseLeave={() => setHoveredWell(null)}
                  >
                    <polyline points={pts} fill="none" stroke="#111827" strokeWidth="8.5" vectorEffect="non-scaling-stroke" strokeLinecap="round" strokeLinejoin="round" />
                    <polyline points={pts} fill="none" stroke={hiColor} strokeWidth="4.8" vectorEffect="non-scaling-stroke" strokeLinecap="round" strokeLinejoin="round" />
                    <circle cx={bx} cy={by} r={4.5 * invZoom} fill={hiColor} stroke="#111827" strokeWidth={1.4 * invZoom} />
                  </g>
                );
              })}

          {/* QA/QC Red Circle Overlay */}
          {qaqcResaltarMapa &&
            validWells
              .filter((w) => qaqcAnomalousSet.has(w.pozoDbu))
              .map((w) => {
                const mc = getWellMetricCoords(w);
                const [lx, ly] = baseProj.toSvg(mc.lp[0], mc.lp[1]);
                return (
                  <circle
                    key={`qaqc-${w.pozoDbu}`}
                    cx={lx}
                    cy={ly}
                    r={5.5 * invZoom}
                    fill="#EF4444"
                    stroke="#111827"
                    strokeWidth={1.2 * invZoom}
                    style={{ cursor: 'pointer' }}
                    onMouseEnter={(e) => {
                      setHoveredWell(w);
                      updateCursorHoverPos(e);
                    }}
                    onMouseLeave={() => setHoveredWell(null)}
                  />
                );
              })}

          {/* Fluidos KMZ: por encima de todas las geometrías/pozos y debajo de todas las etiquetas */}
          {mapConfig.showFluidosPolygonsKmz &&
            liveFluidosPolygons &&
            liveFluidosPolygons.map((pm, idx) => {
              const flStyle = resolveFluidosLegacyStyle(pm.name);
              return renderKmzPlacemark(
                pm,
                baseProj.toSvg,
                `fl-${pm.name}-${idx}`,
                flStyle.lineColor,
                'rgba(0,0,0,0)',
                flStyle.lineWidth,
                undefined,
                'none'
              );
            })}

          {/* Well Labels (por encima de Fluidos KMZ) */}
          {labelMode !== 'NINGUNA' &&
            orderedWells.map((w) => {
              if (!labelWellSet.has(w.pozoDbu)) return null;
              const mc = getWellMetricCoords(w);
              const [ex, ey] = baseProj.toSvg(mc.ep[0], mc.ep[1]);
              const labelTxt = labelMode === 'POZO' ? w.pozoDbu : w.pad;
              return (
                <g
                  key={`lbl-${w.pozoDbu}`}
                  transform={`translate(${ex}, ${ey}) scale(${invZoom})`}
                  style={{ pointerEvents: 'none' }}
                >
                  <text
                    x={labelAnchor.dx}
                    y={labelAnchor.dy}
                    textAnchor={labelAnchor.anchor}
                    fontSize={resaltarCambios ? mapConfig.labelSize + 1.5 : mapConfig.labelSize}
                    fill="#111827"
                    fontWeight="600"
                    transform={isVertLabel ? `rotate(-90 ${labelAnchor.dx} ${labelAnchor.dy})` : undefined}
                  >
                    {labelTxt}
                  </text>
                </g>
              );
            })}

          {/* Neighbor AdR Labels (por encima de Fluidos KMZ) */}
          {neighborAdrLabels.map((lbl) => (
            <g key={lbl.key} transform={`translate(${lbl.lx}, ${lbl.ly}) scale(${invZoom})`} style={{ pointerEvents: 'none' }}>
              <rect x={-lbl.name.length * 3.8 - 7} y={-10} width={lbl.name.length * 7.6 + 14} height={19} rx={3} fill="rgba(255,255,255,0.85)" stroke="#156082" strokeWidth="1" />
              <text x={0} y={3.5} textAnchor="middle" fontSize="10.5" fill="#1F2937" fontWeight="700">{lbl.name}</text>
            </g>
          ))}

          {/* Group Labels (AdR / Área) */}
          {groupCentroids.map((g) => {
            const isHighlightStyle = mapConfig.groupLabelStyle === 'Destacado (nuevo)';
            if (!isHighlightStyle) {
              // Estilo Clásico: usa posición (offset), distancia y opción resaltar
              const isPill = mapConfig.highlightGroupLabel;
              const wBox = Math.max(76, g.name.length * 7.2 + 16);
              return (
                <g
                  key={`grp-${g.name}`}
                  transform={`translate(${g.sx}, ${g.sy}) scale(${invZoom})`}
                  style={{ cursor: 'pointer' }}
                  onMouseEnter={() => setHoveredGroup({ name: g.name, count: g.count })}
                  onMouseLeave={() => setHoveredGroup(null)}
                >
                  {isPill ? (
                    <>
                      <rect
                        x={-wBox / 2}
                        y={-12}
                        width={wBox}
                        height={22}
                        rx={4}
                        fill="rgba(21,96,130,0.85)"
                        stroke="rgba(255,255,255,0.95)"
                        strokeWidth={1}
                      />
                      <text x={0} y={3} textAnchor="middle" fontSize="11" fontWeight="700" fill="#FFFFFF">
                        {g.name}
                      </text>
                    </>
                  ) : (
                    <>
                      <rect
                        x={-wBox / 2}
                        y={-11}
                        width={wBox}
                        height={20}
                        rx={3}
                        fill="rgba(255,255,255,0.70)"
                        stroke="rgba(21,96,130,0.35)"
                        strokeWidth={1}
                      />
                      <text x={0} y={3} textAnchor="middle" fontSize="10.5" fontWeight="600" fill="#156082">
                        {g.name}
                      </text>
                    </>
                  )}
                </g>
              );
            }

            // Estilo Destacado (nuevo): fondo azul, flecha al centro y hover con pozos
            const wBox = Math.max(92, g.name.length * 7.8 + 20);
            return (
              <g
                key={`grp-${g.name}`}
                transform={`translate(${g.sx}, ${g.sy}) scale(${invZoom}) translate(0, -32)`}
                style={{ cursor: 'pointer' }}
                onMouseEnter={() => setHoveredGroup({ name: g.name, count: g.count })}
                onMouseLeave={() => setHoveredGroup(null)}
              >
                <line x1="0" y1="12" x2="0" y2="32" stroke="#156082" strokeWidth="1.6" />
                <polygon points="-4,26 4,26 0,32" fill="#156082" />
                <rect
                  x={-wBox / 2}
                  y="-13"
                  width={wBox}
                  height="25"
                  rx="4"
                  fill="#156082"
                  stroke="#FFFFFF"
                  strokeWidth="1.5"
                  opacity="0.96"
                />
                <text x="0" y="4" textAnchor="middle" fontSize="12" fontWeight="700" fill="#FFFFFF">
                  {g.name}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      {hoveredWell && (
        <div
          ref={tooltipWrapperRef}
          style={{
            position: 'absolute',
            left: 0,
            top: 0,
            transform: `translate3d(${hoverPosRef.current.x}px, ${hoverPosRef.current.y}px, 0)`,
            pointerEvents: 'none',
            zIndex: 1000,
          }}
        >
          <WellHoverTooltip well={hoveredWell} marco={marco} categoryMode={categoryMode} pos={{ x: 0, y: 0 }} />
        </div>
      )}

      {!hoveredWell && hoveredGroup && (
        <div style={{ position: 'absolute', top: '3.125rem', left: '1.25rem', background: '#FFFFFF', color: '#111827', border: '1px solid #CBD5E1', padding: '0.4rem 0.65rem', borderRadius: '0.375rem', fontSize: '0.78rem', pointerEvents: 'none', boxShadow: '0 2px 8px rgba(0,0,0,0.12)' }}>
          <div><b>{mapConfig.groupLabelMode}:</b> {hoveredGroup.name}</div>
          <div>Pozos visibles: <b>{hoveredGroup.count.toLocaleString('es-AR')}</b></div>
        </div>
      )}
    </div>
  );
};
