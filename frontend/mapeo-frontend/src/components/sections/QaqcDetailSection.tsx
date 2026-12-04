import React, { useState } from 'react';
import { Alert, Button } from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import PlayArrowIcon from '@mui/icons-material/PlayArrow';
import VisibilityOffIcon from '@mui/icons-material/VisibilityOff';
import {
  MultiFilterInventoryRequestDto,
  QaqcResponseDto,
  mastersApi,
} from '../../api/mastersApi';
import { DataTable, Expander, KpiRow } from '../ui/StreamlitWidgets';

interface QaqcDetailSectionProps {
  liveQaqc: QaqcResponseDto | null | undefined;
  fallbackWellCount: number;
  fallbackAnomalyCount: number;
  activeFilterDto?: MultiFilterInventoryRequestDto;
  onNotifyAction?: (msg: string) => void;
}

export const QaqcDetailSection: React.FC<QaqcDetailSectionProps> = ({
  liveQaqc,
  fallbackWellCount,
  fallbackAnomalyCount,
  activeFilterDto,
  onNotifyAction,
}) => {
  const [showDetailed, setShowDetailed] = useState(false);

  const rules = Array.isArray(liveQaqc?.rules) ? liveQaqc.rules : [];
  const rulesRows = rules.map((r) => ({
    Regla: r.rule_id,
    Descripción: r.rule_name,
    Severidad: r.severity,
    'Pozos Afectados': r.affected_count ?? (r as { anomaly_count?: number }).anomaly_count ?? 0,
  }));

  const countByKeyword = (kw: string) =>
    rules
      .filter((r) => (r.rule_name || '').toLowerCase().includes(kw))
      .reduce((acc, r) => acc + (r.affected_count ?? (r as { anomaly_count?: number }).anomaly_count ?? 0), 0);

  return (
    <Expander title="📋✅ Control de calidad de datos (QA/QC)" defaultExpanded={false}>
      <Alert severity="info" sx={{ mb: 1, fontSize: '0.84rem' }}>
        Las auditorías excluyen registros sin coordenadas válidas o marcados como no productivos según el marco activo.
      </Alert>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.6rem', marginBottom: '0.6rem' }}>
        <Button
          variant={showDetailed ? 'outlined' : 'contained'}
          color="primary"
          startIcon={showDetailed ? <VisibilityOffIcon fontSize="small" /> : <PlayArrowIcon fontSize="small" />}
          onClick={() => setShowDetailed((v) => !v)}
        >
          {showDetailed ? 'Ocultar QA/QC detallado' : 'Calcular QA/QC detallado'}
        </Button>

        {activeFilterDto && (
          <Button
            variant="outlined"
            color="primary"
            startIcon={<DownloadIcon fontSize="small" />}
            onClick={async () => {
              try {
                const fn = await mastersApi.downloadExcelReport(activeFilterDto, 'qaqc');
                onNotifyAction?.(`Reporte QA/QC descargado: ${fn}`);
              } catch {
                onNotifyAction?.('Error al descargar reporte QA/QC');
              }
            }}
          >
            Descargar Excel QA/QC (.xlsx)
          </Button>
        )}
      </div>

      <KpiRow
        items={[
          { label: 'Total Pozos Evaluados', value: (liveQaqc?.total_wells_evaluated ?? fallbackWellCount).toLocaleString('es-AR') },
          { label: 'Anomalías Detectadas', value: (liveQaqc?.unique_wells_with_anomalies ?? fallbackAnomalyCount).toLocaleString('es-AR') },
          { label: 'Completitud Crítica', value: liveQaqc?.critical_completeness_pct != null ? `${liveQaqc.critical_completeness_pct}%` : 'N/D' },
        ]}
      />

      {!showDetailed ? (
        <Alert severity="warning" sx={{ fontSize: '0.84rem' }}>
          QA/QC detallado desactivado para acelerar la carga del tablero. Presioná <b>Calcular QA/QC detallado</b> para auditar geometría, coordenadas X/Y, EUR y reglas.
        </Alert>
      ) : (
        <>
          <div className="st-cols-2" style={{ marginBottom: '0.6rem' }}>
            <div className="st-container-border">
              <div style={{ fontWeight: 700, color: '#0065BD', fontSize: '0.86rem' }}>Boca de Pozo y Landing</div>
              <div className="st-kpi-value" style={{ marginTop: '0.25rem' }}>{countByKeyword('boca').toLocaleString('es-AR')}</div>
            </div>
            <div className="st-container-border">
              <div style={{ fontWeight: 700, color: '#0065BD', fontSize: '0.86rem' }}>Coordenadas en X / Y</div>
              <div className="st-kpi-value" style={{ marginTop: '0.25rem' }}>{(countByKeyword('coord') + countByKeyword('longitud')).toLocaleString('es-AR')}</div>
            </div>
          </div>

          {rulesRows.length > 0 && (
            <div style={{ marginBottom: '0.6rem' }}>
              <DataTable columns={['Regla', 'Descripción', 'Severidad', 'Pozos Afectados']} rows={rulesRows} />
            </div>
          )}
        </>
      )}
    </Expander>
  );
};
