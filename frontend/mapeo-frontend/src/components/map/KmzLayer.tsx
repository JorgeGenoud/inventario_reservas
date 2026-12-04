import React from 'react';
import { KmzPlacemarkDto } from '../../api/mastersApi';

export interface KmzLayerProps {
  placemarks: KmzPlacemarkDto[] | null | undefined;
  toSvg: (x: number, y: number) => [number, number];
  defaultStroke?: string;
  defaultStrokeWidth?: number;
  fillOpacity?: number;
  keyPrefix?: string;
}

/**
 * Componente compartido para renderizar capas vectoriales KMZ (polígonos con huecos y líneas)
 * en `ContinuousGeoMap` e `InteractiveWellMap`.
 */
export const KmzLayer: React.FC<KmzLayerProps> = React.memo(
  ({
    placemarks,
    toSvg,
    defaultStroke = '#64748B',
    defaultStrokeWidth = 1.2,
    fillOpacity = 0.14,
    keyPrefix = 'kmz',
  }) => {
    if (!placemarks || placemarks.length === 0) return null;

    return (
      <g className="kmz-layer" pointerEvents="none">
        {placemarks.map((pm, idx) => {
          const coords = pm.coordinates_xy;
          if (!coords || coords.length < 2) return null;

          const ringToPath = (ring: [number, number][], close: boolean) => {
            const parts = ring.map(([x, y], i) => {
              const [sx, sy] = toSvg(x, y);
              return `${i === 0 ? 'M' : 'L'}${sx.toFixed(1)},${sy.toFixed(1)}`;
            });
            return close ? `${parts.join(' ')} Z` : parts.join(' ');
          };

          const isPoly = pm.geometry_type === 'Polygon';
          let d = ringToPath(coords, isPoly);
          if (isPoly && Array.isArray(pm.holes_xy)) {
            for (const hole of pm.holes_xy) {
              if (hole && hole.length >= 3) {
                d += ` ${ringToPath(hole, true)}`;
              }
            }
          }

          return (
            <path
              key={`${keyPrefix}-${idx}-${pm.name}`}
              d={d}
              fill={isPoly && pm.fill_color ? pm.fill_color : 'none'}
              fillOpacity={isPoly && pm.fill_color ? fillOpacity : 0}
              fillRule="evenodd"
              stroke={pm.line_color || defaultStroke}
              strokeWidth={pm.line_width || defaultStrokeWidth}
            />
          );
        })}
      </g>
    );
  }
);
