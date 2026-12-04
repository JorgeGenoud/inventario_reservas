import React, { useMemo, useRef } from 'react';
import { WellRecord } from '../../data/mockData';
import {
  computeIsotropicBounds,
  createIsotropicProjector,
  getWellMetricCoords,
  hasValidWellGeometry,
} from '../../domain/geo/mapGeometry';

interface GunBarrelGuideMapProps {
  wells: WellRecord[];
  guideMode: 'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y';
  lineValue: number | null;
  toleranceM: number;
  onSelectLineValue: (val: number) => void;
}

const W = 420;
const H = 260;
const PAD = 20;

export const GunBarrelGuideMap: React.FC<GunBarrelGuideMapProps> = ({
  wells,
  guideMode,
  lineValue,
  toleranceM,
  onSelectLineValue,
}) => {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const validWells = useMemo(() => wells.filter(hasValidWellGeometry), [wells]);
  const isMetric = useMemo(() => validWells.some((w) => Boolean(w.rawBoca)), [validWells]);
  const bounds = useMemo(() => computeIsotropicBounds(validWells, 600, isMetric), [validWells, isMetric]);
  const { toSvg, toWorldWithPanZoom } = useMemo(() => createIsotropicProjector(bounds, W, H, PAD), [bounds]);

  if (validWells.length === 0) return null;

  const handleClick: React.MouseEventHandler<SVGSVGElement> = (e) => {
    if (guideMode === 'Ninguna' || !svgRef.current) return;
    const rect = svgRef.current.getBoundingClientRect();
    const sx = ((e.clientX - rect.left) / Math.max(1, rect.width)) * W;
    const sy = ((e.clientY - rect.top) / Math.max(1, rect.height)) * H;
    const [wx, wy] = toWorldWithPanZoom(sx, sy, 1, 0, 0);
    onSelectLineValue(Math.round(guideMode === 'Línea vertical X' ? wx : wy));
  };

  let bandRect: { x: number; y: number; w: number; h: number } | null = null;
  let lineSeg: { x1: number; y1: number; x2: number; y2: number } | null = null;

  if (guideMode !== 'Ninguna' && lineValue !== null) {
    if (guideMode === 'Línea vertical X') {
      const [sx0] = toSvg(lineValue - toleranceM, bounds.minY);
      const [sx1] = toSvg(lineValue + toleranceM, bounds.minY);
      const [sxc] = toSvg(lineValue, bounds.minY);
      bandRect = { x: Math.min(sx0, sx1), y: 0, w: Math.max(2, Math.abs(sx1 - sx0)), h: H };
      lineSeg = { x1: sxc, y1: 0, x2: sxc, y2: H };
    } else {
      const [, sy0] = toSvg(bounds.minX, lineValue - toleranceM);
      const [, sy1] = toSvg(bounds.minX, lineValue + toleranceM);
      const [, syc] = toSvg(bounds.minX, lineValue);
      bandRect = { x: 0, y: Math.min(sy0, sy1), w: W, h: Math.max(2, Math.abs(sy1 - sy0)) };
      lineSeg = { x1: 0, y1: syc, x2: W, y2: syc };
    }
  }

  return (
    <div className="st-container-border" style={{ marginBottom: '0.75rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.3rem' }}>
        <span style={{ fontSize: '0.82rem', fontWeight: 700, color: '#156082' }}>
          Mapa guía de selección ({guideMode})
        </span>
        <span className="st-caption" style={{ margin: 0, fontSize: '0.75rem' }}>
          {guideMode === 'Ninguna' ? 'Seleccione una línea guía X o Y para cortar.' : 'Haga clic en el mapa para mover la línea guía.'}
        </span>
      </div>
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} ${H}`}
        onClick={handleClick}
        style={{
          width: '100%',
          height: '13.75rem',
          background: '#FAFBFD',
          border: '1px solid #E5E7EB',
          borderRadius: '0.375rem',
          cursor: guideMode === 'Ninguna' ? 'default' : 'crosshair',
        }}
      >
        {bandRect && (
          <rect x={bandRect.x} y={bandRect.y} width={bandRect.w} height={bandRect.h} fill="rgba(21, 96, 130, 0.14)" />
        )}
        {validWells.map((w) => {
          const mc = getWellMetricCoords(w);
          const [bx, by] = toSvg(mc.boca[0], mc.boca[1]);
          const [ex, ey] = toSvg(mc.ep[0], mc.ep[1]);
          return (
            <line
              key={w.pozoDbu}
              x1={bx}
              y1={by}
              x2={ex}
              y2={ey}
              stroke="#64748B"
              strokeWidth="1.4"
              opacity="0.7"
            />
          );
        })}
        {lineSeg && (
          <line
            x1={lineSeg.x1}
            y1={lineSeg.y1}
            x2={lineSeg.x2}
            y2={lineSeg.y2}
            stroke="#DC2626"
            strokeWidth="2"
            strokeDasharray="5,3"
          />
        )}
      </svg>
    </div>
  );
};
