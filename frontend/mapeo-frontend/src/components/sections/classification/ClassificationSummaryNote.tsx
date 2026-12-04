import React from 'react';

interface ClassificationSummaryNoteProps {
  tone?: 'info' | 'warning';
  children: React.ReactNode;
}

const NOTE_STYLES = {
  info: {
    background: '#EAF3F6',
    border: '#156082',
    color: '#1F2937',
    icon: 'ℹ️',
  },
  warning: {
    background: '#FFF4E5',
    border: '#E67E22',
    color: '#7C2D12',
    icon: '⚠️',
  },
} as const;

/**
 * Nota destacada 1:1 con _render_summary_note
 * (src/ui/sections/classification_summary.py:L116-143).
 */
export const ClassificationSummaryNote: React.FC<
  ClassificationSummaryNoteProps
> = ({ tone = 'info', children }) => {
  const s = NOTE_STYLES[tone];
  return (
    <div
      style={{
        margin: '0.55rem 0 1.00rem 0',
        padding: '0.78rem 0.95rem',
        background: s.background,
        borderLeft: `5px solid ${s.border}`,
        borderRadius: '0.5rem',
        color: s.color,
        fontFamily: 'Arial, sans-serif',
        fontSize: '1rem',
        lineHeight: 1.65,
        fontWeight: 600,
        boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
      }}
    >
      <span style={{ fontSize: '1.05rem', marginRight: '0.25rem' }}>
        {s.icon}
      </span>
      <strong>Nota:</strong>&nbsp; {children}
    </div>
  );
};
