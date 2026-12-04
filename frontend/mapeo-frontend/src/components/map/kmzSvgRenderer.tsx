import React from 'react';
import { KmzPlacemarkDto } from '../../api/mastersApi';

export interface RenderKmzOptions {
  strokeOverride?: string;
  fillOverride?: string;
  widthOverride?: number;
  strokeDasharray?: string;
}

/**
 * Construye el atributo SVG `d` para un polígono KMZ incluyendo su anillo exterior
 * y todos sus huecos internos (`holes_xy`), para renderizar con `fillRule="evenodd"`.
 */
export function buildKmzSvgPath(
  pm: KmzPlacemarkDto,
  toSvg: (wx: number, wy: number) => [number, number]
): string {
  if (!pm || !Array.isArray(pm.coordinates_xy) || pm.coordinates_xy.length < 3) {
    return '';
  }
  const outer = pm.coordinates_xy.map((pt) => toSvg(pt[0], pt[1]));
  const dParts = [`M ${outer.map((p) => p.join(' ')).join(' L ')} Z`];
  for (const hole of pm.holes_xy || []) {
    if (!Array.isArray(hole) || hole.length < 3) continue;
    const hPts = hole.map((pt) => toSvg(pt[0], pt[1]));
    dParts.push(`M ${hPts.map((p) => p.join(' ')).join(' L ')} Z`);
  }
  return dParts.join(' ');
}

export interface FluidosLegacyStyle {
  lineColor: string;
  lineWidth: number;
}

/**
 * Paleta semántica de líneas de Fluidos KMZ idéntica a `_fluidos_color_by_name`
 * en la app legacy (`C:\proyectos\Inventario_Reservas\app.py:7193-7213`).
 */
export function resolveFluidosLegacyStyle(name?: string | null): FluidosLegacyStyle {
  const txt = String(name || '')
    .replace(/&#38;|&amp;/gi, '&')
    .toUpperCase();

  if (txt.includes('FAJA') || txt.includes('PLEGADA')) {
    return { lineColor: '#E31A1C', lineWidth: 2.2 };
  }
  if (txt.includes('GAS & COND') || txt.includes('GAS Y COND') || txt.includes('COND')) {
    return { lineColor: '#FF7F00', lineWidth: 2.2 };
  }
  if (txt.includes('GAS')) {
    return { lineColor: '#D62728', lineWidth: 2.0 };
  }
  if (txt.includes('OIL') || txt.includes('PETROLEO') || txt.includes('PETRÓLEO')) {
    return { lineColor: '#2CA02C', lineWidth: 2.0 };
  }
  return { lineColor: '#D55E00', lineWidth: 1.8 };
}

/**
 * Renderiza un placemark KMZ (Polygon con `holes_xy` o LineString) como nodo SVG.
 */
export function renderKmzPlacemark(
  pm: KmzPlacemarkDto,
  toSvg: (wx: number, wy: number) => [number, number],
  key: string,
  strokeOverride?: string,
  fillOverride?: string,
  widthOverride?: number,
  strokeDasharray?: string,
  pointerEvents?: React.CSSProperties['pointerEvents']
): React.ReactElement | null {
  if (!pm || !Array.isArray(pm.coordinates_xy) || pm.coordinates_xy.length < 2) {
    return null;
  }
  const isPolygon = (pm.geometry_type || 'Polygon').toLowerCase() === 'polygon';

  if (!isPolygon) {
    const outer = pm.coordinates_xy.map((pt) => toSvg(pt[0], pt[1]));
    return (
      <polyline
        key={key}
        points={outer.map((p) => p.join(',')).join(' ')}
        fill="none"
        stroke={strokeOverride ?? pm.line_color ?? '#808080'}
        strokeWidth={widthOverride ?? pm.line_width ?? 1.2}
        strokeDasharray={strokeDasharray}
        vectorEffect="non-scaling-stroke"
        style={pointerEvents ? { pointerEvents } : undefined}
      />
    );
  }

  const d = buildKmzSvgPath(pm, toSvg);
  if (!d) return null;

  return (
    <path
      key={key}
      d={d}
      fill={fillOverride ?? pm.fill_color ?? 'rgba(0,0,0,0)'}
      fillRule="evenodd"
      stroke={strokeOverride ?? pm.line_color ?? '#808080'}
      strokeWidth={widthOverride ?? pm.line_width ?? 1.0}
      strokeDasharray={strokeDasharray}
      vectorEffect="non-scaling-stroke"
      style={pointerEvents ? { pointerEvents } : undefined}
    />
  );
}
