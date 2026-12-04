import React from 'react';
import { Alert, Button, MenuItem, Select } from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import type { WellRecord } from '../../../domain/models/well';
import type { CategoryMode, MarcoType } from '../../../domain/selectorAndFilters';
import { getWellCategory } from '../../../data/mockData';
import { mastersApi, MultiFilterInventoryRequestDto } from '../../../api/mastersApi';
import { downloadTextFile } from '../../../utils/download';
import { Checkbox, DataTable, Expander } from '../../ui/StreamlitWidgets';

export interface InventoryDataSubTabProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  showFullDataTable: boolean;
  onChangeShowFullDataTable: (v: boolean) => void;
  fullDataTableRows: Record<string, string | number>[];
  downloadReportType: 'inventory' | 'qaqc' | 'classification' | 'balance' | 'pa_compare';
  onChangeDownloadReportType: (v: 'inventory' | 'qaqc' | 'classification' | 'balance' | 'pa_compare') => void;
  activeFilterDto?: MultiFilterInventoryRequestDto | null;
  onNotifyAction?: (msg: string) => void;
}

export const InventoryDataSubTab: React.FC<InventoryDataSubTabProps> = ({
  wells,
  marco,
  categoryMode,
  showFullDataTable,
  onChangeShowFullDataTable,
  fullDataTableRows,
  downloadReportType,
  onChangeDownloadReportType,
  activeFilterDto,
  onNotifyAction,
}) => (
  <div>
    <h3 style={{ margin: '0 0 0.45rem 0', fontWeight: 700, color: '#111827' }}>Datos</h3>
    <Checkbox
      label="Ver tabla completa"
      checked={showFullDataTable}
      onChange={onChangeShowFullDataTable}
    />

    {!showFullDataTable ? (
      <Alert severity="info" sx={{ mb: 1, fontSize: '0.84rem' }}>
        La tabla de datos está oculta para mantener rápida la visualización ({wells.length.toLocaleString('es-AR')} pozos disponibles). Activá <b>Ver tabla completa</b> para inspeccionarla.
      </Alert>
    ) : (
      <DataTable
        columns={['Pozo DBU', 'Pad', 'AdR', 'Área', 'Fluido', 'Nivel', `Cat ${marco}`, 'Año', 'Long (m)', 'Pozo Tipo']}
        rows={fullDataTableRows}
      />
    )}
    <div style={{ marginTop: '0.75rem' }}>
      <Expander title="⬇️ Descargas de datos filtrados" defaultExpanded={false}>
        <div className="st-field" style={{ maxWidth: '17.5rem', marginBottom: '0.6rem' }}>
          <label className="st-label">Tipo de reporte a exportar</label>
          <Select
            fullWidth
            value={downloadReportType}
            onChange={(e) => onChangeDownloadReportType(e.target.value as 'inventory' | 'qaqc' | 'classification' | 'balance' | 'pa_compare')}
          >
            <MenuItem value="inventory">Inventario filtrado</MenuItem>
            <MenuItem value="qaqc">Auditoría QA/QC</MenuItem>
            <MenuItem value="classification">Resumen Clasificación</MenuItem>
            <MenuItem value="balance">Balance de Categorías</MenuItem>
            <MenuItem value="pa_compare">Comparativa Reservas vs PA</MenuItem>
          </Select>
        </div>
        <div style={{ display: 'flex', gap: '0.75rem' }}>
          <Button
            variant="outlined"
            color="primary"
            startIcon={<DownloadIcon fontSize="small" />}
            onClick={async () => {
              if (activeFilterDto) {
                try {
                  const fn = await mastersApi.downloadTxtReport(activeFilterDto, downloadReportType);
                  onNotifyAction?.(`Descargado: ${fn}`);
                  return;
                } catch {
                  // fallback local TSV
                }
              }
              const headers = ['Pozo DBU', 'Pad', 'AdR', 'Area', 'Fluido', 'Nivel', 'Categoria', 'Anio', 'Long_m', 'Pozo_Tipo'];
              const lines = [
                headers.join('\t'),
                ...wells.map((w) =>
                  [w.pozoDbu, w.pad, w.adr, w.area, w.fluido, w.nivel, getWellCategory(w, marco, categoryMode), w.anio, w.long, w.poti].join('\t')
                ),
              ];
              downloadTextFile(
                lines.join('\n'),
                `datos_filtrados_${marco.toLowerCase()}_tabulado.txt`,
                'text/tab-separated-values;charset=utf-8'
              );
              onNotifyAction?.('TXT tabulado descargado');
            }}
          >
            Descargar TXT tabulado ({wells.length} filas)
          </Button>
          <Button
            variant="contained"
            color="primary"
            startIcon={<DownloadIcon fontSize="small" />}
            onClick={async () => {
              if (!activeFilterDto) return;
              try {
                onNotifyAction?.('Exportando Excel (.xlsx) con Polars + XlsxWriter...');
                const fn = await mastersApi.downloadExcelReport(activeFilterDto, downloadReportType);
                onNotifyAction?.(`Excel descargado: ${fn}`);
              } catch {
                onNotifyAction?.('Inicie FastAPI para exportar .xlsx nativo con Polars + XlsxWriter');
              }
            }}
          >
            Descargar Excel (.xlsx)
          </Button>
        </div>
      </Expander>
    </div>
  </div>
);
