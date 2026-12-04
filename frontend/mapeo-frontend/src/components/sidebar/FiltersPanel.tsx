import React from 'react';
import { Box, Button } from '@mui/material';
import ClearAllIcon from '@mui/icons-material/ClearAll';
import FilterAltIcon from '@mui/icons-material/FilterAlt';
import { FILTER_FIELD_SPECS, FilterState } from '../../domain/selectorAndFilters';
import { Checkbox, Expander, MultiSelect } from '../ui/StreamlitWidgets';

export interface FiltersPanelProps {
  filters: FilterState;
  filterOptions: Record<keyof FilterState, string[]>;
  onChangeFilters: (next: FilterState) => void;
  onApplyFilters: () => void;
  onClearFilters: () => void;
  soloConCambio: boolean;
  onChangeSoloConCambio: (next: boolean) => void;
  resaltarCambios: boolean;
  onChangeResaltarCambios: (next: boolean) => void;
}

export const FiltersPanel: React.FC<FiltersPanelProps> = ({
  filters,
  filterOptions,
  onChangeFilters,
  onApplyFilters,
  onClearFilters,
  soloConCambio,
  onChangeSoloConCambio,
  resaltarCambios,
  onChangeResaltarCambios,
}) => {
  const setFilter = (key: keyof FilterState, value: string[]) => {
    onChangeFilters({ ...filters, [key]: value });
  };

  return (
    <Expander title="🧰 Filtros" defaultExpanded={false}>
      <Box sx={{ mb: '0.45rem' }}>
        <Button
          fullWidth
          variant="outlined"
          color="primary"
          startIcon={<ClearAllIcon fontSize="small" />}
          onClick={onClearFilters}
        >
          Limpiar filtros
        </Button>
      </Box>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          onApplyFilters();
        }}
      >
        <Box sx={{ mb: '0.7rem' }}>
          <Button
            type="submit"
            fullWidth
            variant="contained"
            color="primary"
            startIcon={<FilterAltIcon fontSize="small" />}
          >
            Aplicar filtros
          </Button>
        </Box>

        {FILTER_FIELD_SPECS.map((spec) => (
          <MultiSelect
            key={spec.key}
            label={spec.label}
            options={filterOptions[spec.key]}
            selected={filters[spec.key]}
            formatOption={spec.formatOption}
            onChange={(val) => setFilter(spec.key, val)}
          />
        ))}
      </form>

      <div style={{ marginTop: '0.5rem' }}>
        <Checkbox
          label="Solo cambios"
          checked={soloConCambio}
          onChange={onChangeSoloConCambio}
        />
        <Checkbox
          label="Resaltar cambios"
          checked={resaltarCambios}
          onChange={onChangeResaltarCambios}
        />
      </div>
    </Expander>
  );
};
