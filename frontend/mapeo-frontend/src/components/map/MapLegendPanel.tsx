import React from 'react';
import { CategoryMode, ColorMode, MarcoType, WellRecord } from '../../data/mockData';
import {
  getWellMapColorKey,
  sortCatResKeys,
} from '../../utils/catResColors';

export interface MapLegendPanelProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  legendTableMode: 'Simple' | 'Doble entrada (Año & Color por)';
  colorMap: Record<string, string>;
  resaltarCambios: boolean;
  paOverlayActive?: boolean;
  paWellSet?: Set<string>;
}

function formatYearLabel(w: WellRecord): string {
  if (w.anioReal === null || w.anio === 0) return 'Sin Año';
  return String(w.anio);
}

function sortKeys(keys: string[], colorMode: ColorMode): string[] {
  if (colorMode === 'CAT_RES') return sortCatResKeys(keys);
  return [...keys].sort((a, b) => a.localeCompare(b, 'es'));
}

export const MapLegendPanel: React.FC<MapLegendPanelProps> = ({
  wells,
  marco,
  categoryMode,
  colorMode,
  legendTableMode,
  colorMap,
  resaltarCambios,
  paOverlayActive = false,
  paWellSet,
}) => {
  const sourceWells = resaltarCambios
    ? wells.filter((w) => w.cambioCategoria !== 'Sin cambio')
    : wells;

  if (sourceWells.length === 0) {
    return (
      <div>
        <h4 className="legend-panel-title">Leyenda</h4>
        <p className="st-caption">
          {resaltarCambios ? 'No hay pozos con cambio para la leyenda.' : 'Sin datos para leyenda.'}
        </p>
      </div>
    );
  }

  const blocks: Array<{ title: string | null; subset: WellRecord[] }> =
    colorMode === 'CAT_RES'
      ? (['Oil', 'Gas'] as const)
        .map((fluid) => ({
          title: fluid,
          subset: sourceWells.filter((w) => w.fluido === fluid),
        }))
        .filter((b) => b.subset.length > 0)
      : [{ title: null, subset: sourceWells }];

  let totalLegendSum = 0;

  return (
    <div>
      <h4 className="legend-panel-title">Leyenda</h4>
      {blocks.map((block) => {
        const keySet = new Set<string>();
        const countsSet = new Map<string, Set<string>>();
        const paCountsSet = new Map<string, Set<string>>();

        for (const w of block.subset) {
          const k = getWellMapColorKey(w, colorMode, marco, categoryMode);
          const id = w.pozoDbu.trim().toUpperCase();
          keySet.add(k);
          if (!countsSet.has(k)) countsSet.set(k, new Set());
          countsSet.get(k)!.add(id);
          if (paOverlayActive && paWellSet?.has(id)) {
            if (!paCountsSet.has(k)) paCountsSet.set(k, new Set());
            paCountsSet.get(k)!.add(id);
          }
        }

        const counts = new Map<string, number>();
        countsSet.forEach((s, k) => counts.set(k, s.size));
        const paCounts = new Map<string, number>();
        paCountsSet.forEach((s, k) => paCounts.set(k, s.size));

        const orderedKeys = sortKeys(Array.from(keySet), colorMode);
        const blockTotal = Array.from(counts.values()).reduce((a, b) => a + b, 0);
        const blockPaTotal = Array.from(paCounts.values()).reduce((a, b) => a + b, 0);
        totalLegendSum += blockTotal;

        if (legendTableMode === 'Doble entrada (Año & Color por)') {
          const yearSet = new Set<string>();
          const matrixSets = new Map<string, Map<string, Set<string>>>();
          for (const w of block.subset) {
            const yr = formatYearLabel(w);
            const k = getWellMapColorKey(w, colorMode, marco, categoryMode);
            const id = w.pozoDbu.trim().toUpperCase();
            yearSet.add(yr);
            if (!matrixSets.has(yr)) matrixSets.set(yr, new Map());
            const row = matrixSets.get(yr)!;
            if (!row.has(k)) row.set(k, new Set());
            row.get(k)!.add(id);
          }
          const matrix = new Map<string, Map<string, number>>();
          matrixSets.forEach((rowMap, yr) => {
            const numRow = new Map<string, number>();
            rowMap.forEach((s, k) => numRow.set(k, s.size));
            matrix.set(yr, numRow);
          });
          const orderedYears = Array.from(yearSet).sort((a, b) => {
            if (a === 'Sin Año') return 1;
            if (b === 'Sin Año') return -1;
            return a.localeCompare(b);
          });

          return (
            <div key={block.title ?? 'all'} style={{ marginBottom: '0.65rem' }}>
              {block.title && (
                <div
                  className={`legend-fluid-header ${block.title === 'Oil' ? 'oil' : block.title === 'Gas' ? 'gas' : ''}`}
                  style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}
                >
                  {block.title === 'Oil' ? (
                    <img src="/brand/Petroleo.svg" alt="Oil" style={{ width: 14, height: 18, objectFit: 'contain' }} />
                  ) : block.title === 'Gas' ? (
                    <img src="/brand/Gas.svg" alt="Gas" style={{ width: 15, height: 18, objectFit: 'contain' }} />
                  ) : (
                    '◼'
                  )}
                  <span>
                    {block.title} ({block.subset.length.toLocaleString('es-AR')} pozos)
                  </span>
                </div>
              )}
              <div style={{ overflowX: 'auto', maxHeight: '21.25rem', overflowY: 'auto' }}>
                <table className="legend-table" style={{ fontSize: '0.73rem' }}>
                  <thead>
                    <tr>
                      <th>Año</th>
                      {orderedKeys.map((k) => {
                        const shortLabel = colorMode === 'CAT_RES' && k.includes('|') ? k.split('|')[1].trim() : k;
                        return (
                          <th key={k} style={{ textAlign: 'right', whiteSpace: 'nowrap' }} title={k}>
                            <span className="legend-swatch" style={{ background: colorMap[k] ?? '#A5A5A5' }} />
                            {shortLabel}
                          </th>
                        );
                      })}
                      <th style={{ textAlign: 'right' }}>Total</th>
                    </tr>
                  </thead>
                  <tbody>
                    {orderedYears.map((yr) => {
                      const rowMap = matrix.get(yr)!;
                      const rowTotal = orderedKeys.reduce((acc, k) => acc + (rowMap.get(k) ?? 0), 0);
                      return (
                        <tr key={yr}>
                          <td style={{ fontWeight: 600 }}>{yr}</td>
                          {orderedKeys.map((k) => (
                            <td key={k} style={{ textAlign: 'right' }}>
                              {rowMap.get(k) ?? 0}
                            </td>
                          ))}
                          <td style={{ textAlign: 'right', fontWeight: 700 }}>{rowTotal}</td>
                        </tr>
                      );
                    })}
                    <tr className="legend-total-row">
                      <td>Total</td>
                      {orderedKeys.map((k) => (
                        <td key={k} style={{ textAlign: 'right' }}>
                          {counts.get(k) ?? 0}
                        </td>
                      ))}
                      <td style={{ textAlign: 'right' }}>{blockTotal}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          );
        }

        return (
          <div key={block.title ?? 'all'} style={{ marginBottom: '0.65rem' }}>
            {block.title && (
              <div
                className={`legend-fluid-header ${block.title === 'Oil' ? 'oil' : block.title === 'Gas' ? 'gas' : ''}`}
                style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}
              >
                {block.title === 'Oil' ? (
                  <img src="/brand/Petroleo.svg" alt="Oil" style={{ width: 14, height: 18, objectFit: 'contain' }} />
                ) : block.title === 'Gas' ? (
                  <img src="/brand/Gas.svg" alt="Gas" style={{ width: 15, height: 18, objectFit: 'contain' }} />
                ) : (
                  '◼'
                )}
                <span>
                  {block.title} ({block.subset.length.toLocaleString('es-AR')} pozos)
                </span>
              </div>
            )}
            <table className="legend-table">
              <thead>
                <tr>
                  <th>
                    {colorMode === 'CAT_RES'
                      ? `Categoría ${categoryMode === 'PREVIA' ? 'Previa' : 'Nueva'} ${marco}`
                      : colorMode}
                  </th>
                  <th style={{ textAlign: 'right' }}>N° Pozos</th>
                  {paOverlayActive && <th style={{ textAlign: 'right' }} className="legend-pa-col">PA</th>}
                </tr>
              </thead>
              <tbody>
                {orderedKeys.map((k) => (
                  <tr key={k}>
                    <td>
                      <span className="legend-swatch" style={{ background: colorMap[k] ?? '#A5A5A5' }} />
                      {k}
                    </td>
                    <td style={{ textAlign: 'right', fontWeight: 600 }}>
                      {(counts.get(k) ?? 0).toLocaleString('es-AR')}
                    </td>
                    {paOverlayActive && (
                      <td style={{ textAlign: 'right' }} className="legend-pa-col">
                        {(paCounts.get(k) ?? 0).toLocaleString('es-AR')}
                      </td>
                    )}
                  </tr>
                ))}
                <tr className="legend-total-row">
                  <td>Total</td>
                  <td style={{ textAlign: 'right' }}>{blockTotal.toLocaleString('es-AR')}</td>
                  {paOverlayActive && (
                    <td style={{ textAlign: 'right' }} className="legend-pa-col">
                      {blockPaTotal.toLocaleString('es-AR')}
                    </td>
                  )}
                </tr>
              </tbody>
            </table>
          </div>
        );
      })}

      {totalLegendSum !== sourceWells.length && (
        <div className="legend-diff-alert">
          ⚠️ Total por categoría: <b>{totalLegendSum.toLocaleString('es-AR')}</b> | Pozos visibles: <b>{sourceWells.length.toLocaleString('es-AR')}</b> | Diferencia: <b>{totalLegendSum - sourceWells.length}</b>
        </div>
      )}
    </div>
  );
};
