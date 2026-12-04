import { WellRecord } from '../../data/mockData';

export interface ViewBounds {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
}

export interface WellMetricCoords {
  boca: [number, number];
  lp: [number, number];
  ep: [number, number];
  isMetric: boolean;
}

export function isValidCoord2D(pt: readonly [number, number] | undefined | null): pt is [number, number] {
  if (!pt || pt.length < 2) return false;
  const [x, y] = pt;
  return Number.isFinite(x) && Number.isFinite(y) && !(x === 0 && y === 0);
}

export function hasValidWellGeometry(w: WellRecord): boolean {
  if (w.rawBoca && w.rawLp && w.rawEp) {
    return isValidCoord2D(w.rawBoca) && isValidCoord2D(w.rawLp) && isValidCoord2D(w.rawEp);
  }
  return (
    isValidCoord2D([w.xBoca, w.yBoca]) &&
    isValidCoord2D([w.xLp, w.yLp]) &&
    isValidCoord2D([w.xEp, w.yEp])
  );
}

export function countInvalidWellGeometries(wells: WellRecord[]): number {
  let invalid = 0;
  for (const w of wells) {
    if (!hasValidWellGeometry(w)) invalid += 1;
  }
  return invalid;
}

export function getWellMetricCoords(w: WellRecord): WellMetricCoords {
  if (w.rawBoca && w.rawLp && w.rawEp) {
    return { boca: w.rawBoca, lp: w.rawLp, ep: w.rawEp, isMetric: true };
  }
  return {
    boca: [w.xBoca, 500 - w.yBoca],
    lp: [w.xLp, 500 - w.yLp],
    ep: [w.xEp, 500 - w.yEp],
    isMetric: false,
  };
}

export function computeIsotropicBounds(
  wells: WellRecord[],
  paddingMeters: number,
  isMetric: boolean
): ViewBounds {
  const valid = wells.filter(hasValidWellGeometry);
  if (valid.length === 0) {
    return { minX: 2500000, maxX: 2530000, minY: 5750000, maxY: 5780000 };
  }
  let minX = Infinity;
  let maxX = -Infinity;
  let minY = Infinity;
  let maxY = -Infinity;
  for (const w of valid) {
    const c = getWellMetricCoords(w);
    for (const pt of [c.boca, c.lp, c.ep]) {
      if (pt[0] < minX) minX = pt[0];
      if (pt[0] > maxX) maxX = pt[0];
      if (pt[1] < minY) minY = pt[1];
      if (pt[1] > maxY) maxY = pt[1];
    }
  }
  const pad = isMetric ? Math.max(200, paddingMeters) : 25;
  return { minX: minX - pad, maxX: maxX + pad, minY: minY - pad, maxY: maxY + pad };
}

export function createIsotropicProjector(
  bounds: ViewBounds,
  svgW: number,
  svgH: number,
  padPx: number
) {
  const spanX = Math.max(1, bounds.maxX - bounds.minX);
  const spanY = Math.max(1, bounds.maxY - bounds.minY);
  const scale = Math.min((svgW - padPx * 2) / spanX, (svgH - padPx * 2) / spanY);
  const cxWorld = (bounds.minX + bounds.maxX) / 2;
  const cyWorld = (bounds.minY + bounds.maxY) / 2;

  const toSvg = (wx: number, wy: number): [number, number] => [
    Number((svgW / 2 + (wx - cxWorld) * scale).toFixed(1)),
    Number((svgH / 2 - (wy - cyWorld) * scale).toFixed(1)),
  ];

  const toWorldWithPanZoom = (
    sx: number,
    sy: number,
    z: number,
    dx: number,
    dy: number
  ): [number, number] => {
    const bx = (sx - (svgW / 2 + dx)) / z + svgW / 2;
    const by = (sy - (svgH / 2 + dy)) / z + svgH / 2;
    return [cxWorld + (bx - svgW / 2) / scale, cyWorld - (by - svgH / 2) / scale];
  };

  return { toSvg, toWorldWithPanZoom };
}

/**
 * Ordena pozos por Z-order de visualización:
 * cuando resaltarCambios está activo, primero los sin cambio (atenuados) y encima los cambiados.
 */
export function partitionWellsByZOrder(wells: WellRecord[], resaltarCambios: boolean): WellRecord[] {
  if (!resaltarCambios) return wells;
  const unchanged: WellRecord[] = [];
  const changed: WellRecord[] = [];
  for (const w of wells) {
    if (w.cambioCategoria !== 'Sin cambio') {
      changed.push(w);
    } else {
      unchanged.push(w);
    }
  }
  return unchanged.concat(changed);
}

export function darkenHex(hex: string, factor = 0.55): string {
  const clean = hex.replace('#', '');
  if (clean.length !== 6) return '#374151';
  const r = Math.round(parseInt(clean.slice(0, 2), 16) * factor);
  const g = Math.round(parseInt(clean.slice(2, 4), 16) * factor);
  const b = Math.round(parseInt(clean.slice(4, 6), 16) * factor);
  if (Number.isNaN(r) || Number.isNaN(g) || Number.isNaN(b)) return '#374151';
  return `rgb(${r}, ${g}, ${b})`;
}

export function pointInRing(x: number, y: number, ring: [number, number][]): boolean {
  if (ring.length < 3) return false;
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    const intersect = yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi + 1e-12) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

/** Centroide ponderado por área (fórmula de Gauss / Shoelace). */
export function computePolygonCentroid(pts: [number, number][]): [number, number] {
  if (pts.length === 0) return [0, 0];
  if (pts.length < 3) {
    return [
      pts.reduce((a, b) => a + b[0], 0) / pts.length,
      pts.reduce((a, b) => a + b[1], 0) / pts.length,
    ];
  }
  let area2 = 0;
  let cx = 0;
  let cy = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x0, y0] = pts[i];
    const [x1, y1] = pts[(i + 1) % pts.length];
    const cross = x0 * y1 - x1 * y0;
    area2 += cross;
    cx += (x0 + x1) * cross;
    cy += (y0 + y1) * cross;
  }
  if (Math.abs(area2) < 1e-6) {
    return [
      pts.reduce((a, b) => a + b[0], 0) / pts.length,
      pts.reduce((a, b) => a + b[1], 0) / pts.length,
    ];
  }
  return [cx / (3 * area2), cy / (3 * area2)];
}

export function computeConvexHull(points: [number, number][]): [number, number][] {
  if (points.length < 3) return points;
  const pts = [...points].sort((a, b) => (a[0] !== b[0] ? a[0] - b[0] : a[1] - b[1]));
  const cross = (o: [number, number], a: [number, number], b: [number, number]) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: [number, number][] = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper: [number, number][] = [];
  for (let i = pts.length - 1; i >= 0; i--) {
    const p = pts[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  upper.pop();
  lower.pop();
  return lower.concat(upper);
}
