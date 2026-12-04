import React, { useMemo, useState } from 'react';
import { CategoryMode, ColorMode, LabelMode, MarcoType, WellRecord } from '../../data/mockData';
import { GunBarrelResponseDto } from '../../api/mastersApi';
import { getWellMapColorKey } from '../../utils/catResColors';

interface GunBarrelChartProps {
  gunBarrel: GunBarrelResponseDto | null;
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
  colorMap: Record<string, string>;
}

const W = 880;
const H = 400;
const PAD_L = 115;
const PAD_R = 28;
const PAD_T = 26;
const PAD_B = 42;

export const GunBarrelChart: React.FC<GunBarrelChartProps> = ({
  gunBarrel,
  wells,
  marco,
  categoryMode,
  colorMode,
  labelMode,
  colorMap,
}) => {
  const [hovered, setHovered] = useState<{
    pozo: string;
    pad: string;
    nivel: string;
    fluido: string;
    x: number;
    cat: string;
  } | null>(null);

  const wellMap = useMemo(() => {
    const m = new Map<string, WellRecord>();
    for (const w of wells) m.set(w.pozoDbu, w);
    return m;
  }, [wells]);

  if (!gunBarrel || gunBarrel.wells.length === 0) {
    return (
      <div className="st-container-border">
        <p className="st-caption" style={{ margin: '0.75rem' }}>
          Sin datos de Gun Barrel para los filtros actuales (verifique que el backend esté activo).
        </p>
      </div>
    );
  }

  const bands = [...gunBarrel.bands].sort((a, b) => a.nivel_orden - b.nivel_orden);
  const xs = gunBarrel.wells.map((w) => w.gun_x);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const padX = Math.max((maxX - minX) * 0.04, 80);
  const x0 = minX - padX;
  const x1 = maxX + padX;
  const spanX = Math.max(1, x1 - x0);

  const ys = bands.map((b) => b.gun_y);
  const minY = Math.min(...ys, 0) - 15;
  const maxY = Math.max(...ys, 30) + 15;
  const spanY = Math.max(1, maxY - minY);

  const toSvgX = (gx: number) => PAD_L + ((gx - x0) / spanX) * (W - PAD_L - PAD_R);
  const toSvgY = (gy: number) => PAD_T + ((gy - minY) / spanY) * (H - PAD_T - PAD_B);

  const xTicks = Array.from({ length: 6 }, (_, i) => x0 + (spanX * i) / 5);

  return (
    <div className="st-container-border" style={{ position: 'relative' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.45rem', flexWrap: 'wrap', gap: '0.4rem' }}>
        <span style={{ fontWeight: 700, fontSize: '0.9rem', color: '#156082' }}>
          Corte Transversal Estratigráfico (Gun Barrel · {gunBarrel.kpis.eje_efectivo})
        </span>
        <span style={{ fontSize: '0.74rem', color: '#6B7280' }}>
          Guía: {gunBarrel.guide_info.guide_mode}
          {gunBarrel.guide_info.line_value !== null ? ` (${Math.round(gunBarrel.guide_info.line_value).toLocaleString('es-AR')} m ± ${gunBarrel.guide_info.tolerance_m} m)` : ''}
        </span>
      </div>

      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: '23.75rem', background: '#FFFFFF', borderRadius: '0.375rem', border: '1px solid #E5E7EB' }}>
        {/* X Grid & Ticks */}
        {xTicks.map((tv, idx) => {
          const sx = toSvgX(tv);
          return (
            <g key={`xt-${idx}`}>
              <line x1={sx} y1={PAD_T} x2={sx} y2={H - PAD_B} stroke="rgba(180,180,180,0.3)" strokeDasharray="3,3" />
              <text x={sx} y={H - PAD_B + 16} textAnchor="middle" fontSize="11" fill="#4B5563">
                {Math.round(tv).toLocaleString('es-AR')}
              </text>
            </g>
          );
        })}
        <text x={(PAD_L + W - PAD_R) / 2} y={H - 6} textAnchor="middle" fontSize="12" fontWeight="700" fill="#374151">
          Coordenada {gunBarrel.kpis.eje_efectivo} [m]
        </text>

        {/* Horizontal Landing Bands */}
        {bands.map((b) => {
          const sy = toSvgY(b.gun_y);
          return (
            <g key={b.nivel}>
              <line x1={PAD_L} y1={sy} x2={W - PAD_R} y2={sy} stroke="#CBD5E1" strokeDasharray="4,3" strokeWidth="1" />
              <text x={PAD_L - 8} y={sy + 4} textAnchor="end" fontSize="11.5" fontWeight="700" fill="#334155">
                {b.nivel}
              </text>
            </g>
          );
        })}

        {/* Well Points */}
        {gunBarrel.wells.map((gw) => {
          const sx = toSvgX(gw.gun_x);
          const sy = toSvgY(gw.gun_y);
          const matched = wellMap.get(gw.pozo_dbu);
          const colorKey = matched ? getWellMapColorKey(matched, colorMode, marco, categoryMode) : gw.nivel;
          const fill = colorMap[colorKey] ?? gw.color_hexa ?? '#156082';
          const hasChange = matched ? matched.cambioCategoria !== 'Sin cambio' : false;
          const label = labelMode === 'POZO' ? gw.pozo_dbu : labelMode === 'PAD' ? gw.pad : '';

          return (
            <g
              key={gw.pozo_dbu}
              style={{ cursor: 'pointer' }}
              onMouseEnter={() =>
                setHovered({
                  pozo: gw.pozo_dbu,
                  pad: gw.pad,
                  nivel: gw.nivel,
                  fluido: gw.fluido,
                  x: gw.gun_x,
                  cat: colorKey,
                })
              }
              onMouseLeave={() => setHovered(null)}
            >
              {hasChange && (
                <circle cx={sx} cy={sy} r={8.2} fill="none" stroke="#111111" strokeWidth="2.2" />
              )}
              <circle cx={sx} cy={sy} r={5.5} fill={fill} stroke="#FFFFFF" strokeWidth="1" />
              {label && (
                <text x={sx} y={sy - 9} textAnchor="middle" fontSize="8.5" fontWeight="600" fill="#1F2937">
                  {label}
                </text>
              )}
            </g>
          );
        })}
      </svg>

      {hovered && (
        <div style={{ position: 'absolute', top: '2.625rem', right: '1.125rem', background: 'rgba(17,24,39,0.93)', color: '#FFF', padding: '0.45rem 0.7rem', borderRadius: '0.375rem', fontSize: '0.76rem', pointerEvents: 'none' }}>
          <div style={{ fontWeight: 700, color: '#7DD3FC' }}>{hovered.pozo}</div>
          <div>Pad: {hovered.pad} · Landing: {hovered.nivel}</div>
          <div>{hovered.cat} · Posición: {Math.round(hovered.x).toLocaleString('es-AR')} m</div>
        </div>
      )}
    </div>
  );
};
