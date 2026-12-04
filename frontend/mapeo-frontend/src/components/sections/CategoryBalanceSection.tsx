import React, { useState } from 'react';
import { Button } from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import {
  LegendsAndBalanceResponseDto,
  MultiFilterInventoryRequestDto,
  mastersApi,
} from '../../api/mastersApi';
import { Checkbox, DataTable, Expander, KpiRow } from '../ui/StreamlitWidgets';

interface CategoryBalanceSectionProps {
  data: LegendsAndBalanceResponseDto | null | undefined;
  activeFilterDto?: MultiFilterInventoryRequestDto;
  onNotifyAction?: (msg: string) => void;
}

export const CategoryBalanceSection: React.FC<CategoryBalanceSectionProps> = ({
  data,
  activeFilterDto,
  onNotifyAction,
}) => {
  const [onlyChanges, setOnlyChanges] = useState(true);

  if (!data) {
    return (
      <Expander title="📉 Balance de Categorías - Previa vs Nueva" defaultExpanded={false}>
        <p className="st-caption">Cargando balance de categorías desde el backend...</p>
      </Expander>
    );
  }

  const bal = data?.category_balance;
  if (!bal) {
    return (
      <Expander title="📉 Balance de Categorías - Previa vs Nueva" defaultExpanded={false}>
        <p className="st-caption">Cargando balance de categorías desde el backend...</p>
      </Expander>
    );
  }

  const transitions = Array.isArray(bal.transitions) ? bal.transitions : [];
  const rows = transitions
    .filter((t) => (!onlyChanges ? true : t.es_cambio))
    .map((t) => ({
      'Categoría Previa': t.categoria_previa,
      'Categoría Nueva': t.categoria_nueva,
      Estado: t.es_cambio ? 'Cambio' : 'Sin cambio',
      Pozos: t.pozos,
    }));

  return (
    <Expander title="📉 Balance de Categorías - Previa vs Nueva" defaultExpanded={false}>
      <KpiRow
        items={[
          { label: 'Total Registros', value: (bal.total_records ?? 0).toLocaleString('es-AR') },
          { label: 'Con Cambio', value: (bal.changed_records ?? 0).toLocaleString('es-AR') },
          { label: 'Sin Cambio', value: (bal.unchanged_records ?? 0).toLocaleString('es-AR') },
        ]}
      />
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem', flexWrap: 'wrap', gap: '0.5rem' }}>
        <Checkbox
          label="Mostrar solo transiciones con cambio"
          checked={onlyChanges}
          onChange={setOnlyChanges}
        />
        {activeFilterDto && (
          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <Button
              variant="outlined"
              color="primary"
              startIcon={<DownloadIcon fontSize="small" />}
              onClick={async () => {
                try {
                  const fn = await mastersApi.downloadExcelReport(activeFilterDto, 'balance');
                  onNotifyAction?.(`Balance descargado: ${fn}`);
                } catch {
                  onNotifyAction?.('Error al descargar balance Excel');
                }
              }}
            >
              Descargar Balance (.xlsx)
            </Button>
          </div>
        )}
      </div>
      <DataTable columns={['Categoría Previa', 'Categoría Nueva', 'Estado', 'Pozos']} rows={rows} />
    </Expander>
  );
};
