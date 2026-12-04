import React, { useState } from 'react';
import { formatIntComma } from '../../../domain/activityByYear';
import type { SummaryTableData } from '../../../domain/classificationSummary';

interface ClassificationSummaryTableProps {
  table: SummaryTableData;
}

/**
 * Tabla HTML corporativa alineada 1:1 con _render_summary_table
 * (src/ui/sections/classification_summary.py:L23-113).
 */
export const ClassificationSummaryTable: React.FC<
  ClassificationSummaryTableProps
> = ({ table }) => {
  const [hoveredRow, setHoveredRow] = useState<number | null>(null);

  if (!table || table.rows.length === 0) {
    return (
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
        Sin datos para mostrar.
      </div>
    );
  }

  return (
    <div
      style={{
        width: '100%',
        margin: '0.35rem 0 0.55rem 0',
        border: '1px solid #C9D8DE',
        borderRadius: '0.625rem',
        overflowX: 'auto',
        background: '#FFFFFF',
        boxShadow: '0 1px 3px rgba(21,96,130,0.08)',
      }}
    >
      <table
        style={{
          width: '100%',
          borderCollapse: 'collapse',
          fontFamily: 'Arial, sans-serif',
          fontSize: '0.94rem',
          color: '#1F2937',
        }}
      >
        <thead>
          <tr>
            {table.columns.map((col, idx) => (
              <th
                key={col}
                style={{
                  padding: '0.72rem 0.78rem',
                  background: '#156082',
                  color: '#FFFFFF',
                  fontWeight: 800,
                  textAlign: idx === 0 ? 'left' : 'right',
                  borderRight:
                    idx === table.columns.length - 1
                      ? 'none'
                      : '1px solid rgba(255,255,255,0.20)',
                  whiteSpace: 'nowrap',
                }}
              >
                {col}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row, rowIdx) => {
            const isHovered = hoveredRow === rowIdx;
            const bg = isHovered
              ? '#E7F1F5'
              : rowIdx % 2 === 1
                ? '#F3F8FA'
                : '#FFFFFF';
            return (
              <tr
                key={`${row.label}-${rowIdx}`}
                onMouseEnter={() => setHoveredRow(rowIdx)}
                onMouseLeave={() => setHoveredRow(null)}
              >
                <td
                  style={{
                    padding: '0.66rem 0.78rem',
                    borderTop: '1px solid #E1E8EC',
                    borderRight: '1px solid #E8EEF1',
                    textAlign: 'left',
                    fontWeight: 700,
                    color: '#1F2937',
                    background: bg,
                  }}
                >
                  {row.label}
                </td>
                {row.values.map((val, colIdx) => {
                  const isLast = colIdx === row.values.length - 1;
                  return (
                    <td
                      key={`${row.label}-${colIdx}`}
                      style={{
                        padding: '0.66rem 0.78rem',
                        borderTop: '1px solid #E1E8EC',
                        borderRight: isLast ? 'none' : '1px solid #E8EEF1',
                        textAlign: 'right',
                        fontWeight: 800,
                        color: '#156082',
                        fontVariantNumeric: 'tabular-nums',
                        background: bg,
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {formatIntComma(val)}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
