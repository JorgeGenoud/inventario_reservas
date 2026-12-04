import React from 'react';
import {
  FluidActivityDataset,
  formatIntComma,
} from '../../domain/activityByYear';
import { CHART_BASE_COLORS } from '../../theme/chartPalettes';

interface ActivityDetailTableProps {
  dataset: FluidActivityDataset;
}

/**
 * Tabla de doble entrada: Detalle Oil / Gas por Año y Categoría.
 * Paridad 1:1 con _build_double_entry_legend_html (app.py:L4917-5058 y L16446-16494).
 */
export const ActivityDetailTable: React.FC<ActivityDetailTableProps> = ({
  dataset,
}) => {
  const { fluid, categories, rows, categoryTotals, grandTotal, colorByCategory } =
    dataset;
  const anchorId =
    fluid === 'Oil'
      ? 'detalle-oil-por-ano-y-categoria'
      : 'detalle-gas-por-ano-y-categoria';

  const totalRowCount = rows.length + 1;
  const maxPanelHeight = Math.min(620, 90 + totalRowCount * 34);

  return (
    <div style={{ marginTop: '0.75rem' }}>
      <h4
        id={anchorId}
        style={{
          margin: '0 0 0.55rem 0',
          fontSize: '1.05rem',
          fontWeight: 700,
          color: '#111827',
          scrollMarginTop: '1rem',
        }}
      >
        📋 Detalle {fluid} por Año y Categoría
      </h4>

      {rows.length === 0 || categories.length === 0 ? (
        <div
          style={{
            background: '#EFF6FF',
            border: '1px solid #BFDBFE',
            color: '#1E40AF',
            borderRadius: '0.375rem',
            padding: '0.65rem 0.9rem',
            fontSize: '0.86rem',
          }}
        >
          Sin datos para mostrar la tabla de detalle de {fluid}.
        </div>
      ) : (
        <div
          role="region"
          aria-label={`Detalle de actividad ${fluid}`}
          style={{
            maxHeight: `${maxPanelHeight}px`,
            overflow: 'auto',
            background: '#FFFFFF',
            fontFamily: 'Arial, sans-serif',
            color: '#1f2937',
          }}
        >
          <table
            style={{
              borderCollapse: 'collapse',
              width: '100%',
              fontSize: '0.75rem',
              fontFamily: 'Arial, sans-serif',
              color: '#1f2937',
            }}
          >
            <thead>
              <tr>
                <th
                  style={{
                    border: '1px solid #D8DDE3',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'left',
                    whiteSpace: 'nowrap',
                    background: '#EAF3F6',
                    color: '#000000',
                    fontWeight: 800,
                  }}
                >
                  Año
                </th>
                {categories.map((cat) => {
                  const color = colorByCategory[cat] ?? CHART_BASE_COLORS.unknown;
                  return (
                    <th
                      key={cat}
                      style={{
                        border: '1px solid #D8DDE3',
                        padding: '0.375rem 0.4375rem',
                        textAlign: 'right',
                        whiteSpace: 'nowrap',
                        background: '#EAF3F6',
                        color: '#000000',
                        fontWeight: 800,
                      }}
                    >
                      <span
                        style={{
                          width: '0.8125rem',
                          height: '0.8125rem',
                          display: 'inline-block',
                          border: '1px solid #444444',
                          marginRight: '0.3125rem',
                          verticalAlign: 'middle',
                          background: color,
                        }}
                      />
                      {cat}
                    </th>
                  );
                })}
                <th
                  style={{
                    border: '1px solid #D8DDE3',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'right',
                    whiteSpace: 'nowrap',
                    background: '#EAF3F6',
                    color: '#000000',
                    fontWeight: 900,
                  }}
                >
                  Total
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => {
                const rowBg = rowIdx % 2 === 1 ? '#F6F7F9' : '#FFFFFF';
                return (
                  <tr key={row.year}>
                    <td
                      style={{
                        border: '1px solid #D8DDE3',
                        padding: '0.375rem 0.4375rem',
                        textAlign: 'left',
                        whiteSpace: 'nowrap',
                        fontWeight: 800,
                        background: rowBg,
                      }}
                    >
                      {row.year}
                    </td>
                    {categories.map((cat) => {
                      const val = row.counts[cat] ?? 0;
                      return (
                        <td
                          key={cat}
                          style={{
                            border: '1px solid #D8DDE3',
                            padding: '0.375rem 0.4375rem',
                            textAlign: 'right',
                            whiteSpace: 'nowrap',
                            background: rowBg,
                          }}
                        >
                          {val > 0 ? formatIntComma(val) : '-'}
                        </td>
                      );
                    })}
                    <td
                      style={{
                        border: '1px solid #D8DDE3',
                        padding: '0.375rem 0.4375rem',
                        textAlign: 'right',
                        whiteSpace: 'nowrap',
                        fontWeight: 900,
                        background: '#EAF3F6',
                        color: '#000000',
                      }}
                    >
                      {row.total > 0 ? formatIntComma(row.total) : '-'}
                    </td>
                  </tr>
                );
              })}

              {/* Fila Total (app.py:L4995-5000) */}
              <tr>
                <td
                  style={{
                    border: '1px solid #D8DDE3',
                    borderTop: '2px solid #156082',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'left',
                    whiteSpace: 'nowrap',
                    fontWeight: 900,
                    background: '#DDEBF0',
                    color: '#000000',
                  }}
                >
                  Total
                </td>
                {categories.map((cat) => {
                  const colSum = categoryTotals[cat] ?? 0;
                  return (
                    <td
                      key={cat}
                      style={{
                        border: '1px solid #D8DDE3',
                        borderTop: '2px solid #156082',
                        padding: '0.375rem 0.4375rem',
                        textAlign: 'right',
                        whiteSpace: 'nowrap',
                        fontWeight: 900,
                        background: '#DDEBF0',
                        color: '#000000',
                      }}
                    >
                      {colSum > 0 ? formatIntComma(colSum) : '-'}
                    </td>
                  );
                })}
                <td
                  style={{
                    border: '1px solid #D8DDE3',
                    borderTop: '2px solid #156082',
                    padding: '0.375rem 0.4375rem',
                    textAlign: 'right',
                    whiteSpace: 'nowrap',
                    fontWeight: 900,
                    background: '#DDEBF0',
                    color: '#000000',
                  }}
                >
                  {grandTotal > 0 ? formatIntComma(grandTotal) : '-'}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
