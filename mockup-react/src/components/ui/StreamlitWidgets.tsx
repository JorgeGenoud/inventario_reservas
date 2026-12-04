import React, { useState, useRef, useEffect } from 'react';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import CheckIcon from '@mui/icons-material/Check';
import CloseIcon from '@mui/icons-material/Close';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';

export const Expander: React.FC<{
  title: string | React.ReactNode;
  defaultExpanded?: boolean;
  expanded?: boolean;
  onToggle?: (next: boolean) => void;
  children: React.ReactNode;
}> = ({ title, defaultExpanded = false, expanded, onToggle, children }) => {
  const [internalOpen, setInternalOpen] = useState(defaultExpanded);
  const isOpen = expanded !== undefined ? expanded : internalOpen;

  const handleToggle = () => {
    const next = !isOpen;
    if (onToggle) onToggle(next);
    else setInternalOpen(next);
  };

  return (
    <div className={`st-expander ${isOpen ? 'open' : ''}`}>
      <button type="button" className="st-expander-summary" onClick={handleToggle}>
        <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>{title}</span>
        <ExpandMoreIcon
          sx={{
            fontSize: '1.25rem',
            color: 'var(--mapeo-primary, #0065BD)',
            transform: isOpen ? 'rotate(180deg)' : 'rotate(0deg)',
            transition: 'transform 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
          }}
        />
      </button>
      {isOpen && <div className="st-expander-body">{children}</div>}
    </div>
  );
};

export interface KpiItem {
  label: string;
  value: string;
  help?: string;
}

export const KpiRow: React.FC<{ items: KpiItem[]; columns?: number }> = ({ items, columns }) => {
  const cols = columns ?? items.length;
  return (
    <div className="st-kpi-grid" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
      {items.map((item) => (
        <div key={item.label} className="st-kpi-card">
          <div className="st-kpi-top-bar" />
          <div className="st-kpi-label">
            <span>{item.label}</span>
            {item.help && (
              <span className="st-kpi-info" title={item.help}>
                <InfoOutlinedIcon sx={{ fontSize: '0.78rem' }} />
              </span>
            )}
          </div>
          <div className="st-kpi-value">{item.value}</div>
        </div>
      ))}
    </div>
  );
};

export const ChoiceButtonsVertical: React.FC<{
  label: string;
  options: string[];
  value: string;
  onChange: (val: string) => void;
}> = ({ label, options, value, onChange }) => (
  <div className="st-container-border">
    <div className="selector-card-title">{label}</div>
    <div className="selector-btn-stack">
      {options.map((opt) => (
        <button
          key={opt}
          type="button"
          className={`st-btn full ${value === opt ? 'primary' : ''}`}
          onClick={() => onChange(opt)}
        >
          {opt}
        </button>
      ))}
    </div>
  </div>
);

export const MultiSelect: React.FC<{
  label: string;
  options: string[];
  selected: string[];
  onChange: (next: string[]) => void;
  placeholder?: string;
  formatOption?: (value: string) => string;
}> = ({ label, options, selected, onChange, placeholder = 'Seleccionar...', formatOption }) => {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener('mousedown', onDocClick);
    return () => document.removeEventListener('mousedown', onDocClick);
  }, []);

  const toggleOpt = (opt: string) => {
    if (selected.includes(opt)) {
      onChange(selected.filter((s) => s !== opt));
    } else {
      onChange([...selected, opt]);
    }
  };

  return (
    <div className="st-field st-multiselect-box" ref={ref}>
      <label className="st-label">{label}</label>
      <div
        className={`st-multiselect-control ${open ? 'open' : ''}`}
        onClick={() => setOpen((o) => !o)}
      >
          {selected.length === 0 ? (
          <span className="st-multiselect-placeholder">{placeholder}</span>
        ) : (
          selected.map((val) => (
            <span key={val} className="st-chip" onClick={(e) => e.stopPropagation()}>
              <span>{formatOption ? formatOption(val) : val}</span>
              <button
                type="button"
                onClick={() => toggleOpt(val)}
                title="Quitar opción"
                aria-label={`Quitar ${val}`}
              >
                <CloseIcon sx={{ fontSize: '0.72rem' }} />
              </button>
            </span>
          ))
        )}
      </div>
      {open && (
        <div className="st-multiselect-dropdown">
          {options.length === 0 ? (
            <div className="st-multiselect-option" style={{ color: '#9CA3AF' }}>
              Sin opciones
            </div>
          ) : (
            options.map((opt) => {
              const isSel = selected.includes(opt);
              return (
                <div
                  key={opt}
                  className={`st-multiselect-option ${isSel ? 'selected' : ''}`}
                  onClick={() => toggleOpt(opt)}
                >
                  <span>{formatOption ? formatOption(opt) : opt}</span>
                  {isSel && <CheckIcon sx={{ fontSize: '0.95rem', color: 'var(--mapeo-primary, #0065BD)' }} />}
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
};

export const Toggle: React.FC<{
  label: string;
  checked: boolean;
  onChange: (next: boolean) => void;
  disabled?: boolean;
  help?: string;
}> = ({ label, checked, onChange, disabled = false, help }) => (
  <label
    className="st-toggle-row"
    title={help}
    onClick={(e) => {
      e.preventDefault();
      if (!disabled) onChange(!checked);
    }}
  >
    <span className={`st-toggle-switch ${checked ? 'on' : ''} ${disabled ? 'disabled' : ''}`}>
      <span className="st-toggle-knob" />
    </span>
    <span style={{ opacity: disabled ? 0.5 : 1 }}>{label}</span>
  </label>
);

export const Checkbox: React.FC<{
  label: string;
  checked: boolean;
  onChange: (next: boolean) => void;
  disabled?: boolean;
  help?: string;
}> = ({ label, checked, onChange, disabled = false, help }) => (
  <label className="st-checkbox-row" title={help}>
    <input
      type="checkbox"
      checked={checked}
      disabled={disabled}
      onChange={(e) => onChange(e.target.checked)}
    />
    <span style={{ opacity: disabled ? 0.5 : 1 }}>{label}</span>
  </label>
);

export const DataTable: React.FC<{
  columns: string[];
  rows: Record<string, string | number>[];
}> = ({ columns, rows }) => (
  <div className="st-dataframe-wrap">
    <table className="st-dataframe">
      <thead>
        <tr>
          {columns.map((col) => (
            <th key={col}>{col}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row, idx) => (
          <tr key={idx}>
            {columns.map((col) => (
              <td key={col}>{row[col]}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);
