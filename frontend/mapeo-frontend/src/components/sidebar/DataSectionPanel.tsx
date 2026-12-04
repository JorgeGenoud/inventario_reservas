import React, { useMemo, useState } from 'react';
import { Box, Button, Divider, Stack, Typography } from '@mui/material';
import UploadFileIcon from '@mui/icons-material/UploadFile';
import { AsyncIngestionJob, MasterFolderType } from '../../domain/asyncJob';
import { Expander } from '../ui/StreamlitWidgets';
import { DataUploadModal, MasterButtonOption } from './DataUploadModal';
import { ActualQuarterModal } from './ActualQuarterModal';
import { useAppConfig } from '../../hooks/useAppConfig';

const QUARTER_OPTIONS = ['Q1', 'Q2', 'Q3', 'Q4'] as const;

const NEXT_QUARTER_MAP: Record<string, string> = {
  Q1: 'Q2',
  Q2: 'Q3',
  Q3: 'Q4',
  Q4: 'Q1',
};

/**
 * Retorna los dos trimestres habilitados según la regla:
 * Siempre el trimestre actual (q_actual) y el inmediatamente siguiente.
 */
export function getEnabledQuarters(qActual: string | null): string[] {
  const actual = (qActual || 'Q1').toUpperCase();
  const next = NEXT_QUARTER_MAP[actual] || 'Q2';
  return [actual, next];
}

/**
 * Calcula el año de carga (anio_upload) según la regla:
 * - Durante Q1, Q2 o Q3: anio_upload = anio_actual
 * - Durante Q4:
 *   - Si se selecciona Q4 -> anio_upload = anio_actual
 *   - Si se selecciona Q1 -> anio_upload = anio_actual + 1
 */
export function computeAnioUpload(
  qActual: string | null,
  selectedQ: string,
  anioActual: number = new Date().getFullYear()
): number {
  const actualUpper = (qActual || 'Q1').toUpperCase();
  const selectedUpper = selectedQ.toUpperCase();
  if (actualUpper === 'Q4' && selectedUpper === 'Q1') {
    return anioActual + 1;
  }
  return anioActual;
}

const PERIOD_MASTER_BUTTONS: readonly MasterButtonOption[] = [
  { label: 'Inventarios', masterFolder: '01-Inventarios', accept: '.xlsx,.xlsm', requiresPeriod: true },
  { label: 'Agrupa Pozos', masterFolder: '02-Agrupa Pozos', accept: '.xlsx,.xlsm', requiresFramework: true, requiresPeriod: true },
  { label: 'RES-REC', masterFolder: '03-RES-REC', accept: '.xlsx,.xlsm,.xlsb', requiresFramework: true, requiresPeriod: true },
];

const GLOBAL_MASTER_BUTTONS: readonly MasterButtonOption[] = [
  { label: 'Poligonos KMZ', masterFolder: '04-Poligonos KMZ', accept: '.kmz,.kml', requiresPeriod: false },
  { label: 'PA', masterFolder: '05-PA', accept: '.xlsx,.xlsm', requiresPeriod: false },
  { label: 'Archivos_Pivot', masterFolder: '00-Archivos_Pivot', accept: '.xlsx,.xlsm', requiresPeriod: false },
];

export interface DataSectionPanelProps {
  asyncJobs: AsyncIngestionJob[];
  onDismissAsyncJob: (localId: string) => void;
  onSubmitMasterFile: (
    file: File,
    masterFolder: MasterFolderType,
    ejercicioAnio?: number,
    quarterCode?: string,
    marcoOverride?: 'SEC' | 'PRMS',
    onProgress?: (progress: any) => void,
    draft?: 'TRUE' | 'FALSE'
  ) => Promise<any> | void;
  onSubmitMasterBatch?: (
    files: File[],
    masterFolder: MasterFolderType,
    ejercicioAnio?: number,
    quarterCode?: string,
    marcoOverride?: 'SEC' | 'PRMS',
    onFileProgress?: (fileIndex: number, progress: any) => void,
    onAllCompleted?: (allSuccess: boolean) => void,
    draft?: 'TRUE' | 'FALSE'
  ) => void;
}

export const DataSectionPanel: React.FC<DataSectionPanelProps> = ({
  asyncJobs,
  onDismissAsyncJob,
  onSubmitMasterFile,
  onSubmitMasterBatch,
}) => {
  const anioActual = new Date().getFullYear();
  const { q_actual, rolloverQuarter } = useAppConfig();

  // Modal para seleccionar y cambiar el Trimestre Actual
  const [isActualModalOpen, setIsActualModalOpen] = useState(false);

  const anioUpload = useMemo(
    () => computeAnioUpload(q_actual, q_actual, anioActual),
    [q_actual, anioActual]
  );

  const draftQuarter = useMemo(() => {
    const actualUpper = (q_actual || 'Q1').toUpperCase();
    return NEXT_QUARTER_MAP[actualUpper] || 'Q2';
  }, [q_actual]);

  const draftYear = useMemo(
    () => computeAnioUpload(q_actual, draftQuarter, anioActual),
    [q_actual, draftQuarter, anioActual]
  );

  const [selectedMaster, setSelectedMaster] = useState<MasterFolderType | null>(null);
  const [expandedFrameworkMaster, setExpandedFrameworkMaster] = useState<MasterFolderType | null>(null);
  const [selectedFrameworkByMaster, setSelectedFrameworkByMaster] = useState<Partial<Record<MasterFolderType, 'SEC' | 'PRMS'>>>({});
  const [modalTarget, setModalTarget] = useState<MasterButtonOption | null>(null);
  const [modalMarco, setModalMarco] = useState<'SEC' | 'PRMS' | null>(null);

  const openDirectModal = (btn: MasterButtonOption) => {
    setSelectedMaster(btn.masterFolder);
    setExpandedFrameworkMaster(null);
    setModalMarco(null);
    setModalTarget(btn);
  };

  return (
    <Expander title="📦 Datos" defaultExpanded={false}>
      <Box sx={{ mb: 1.1 }}>
        <Typography variant="caption" sx={{ fontWeight: 700, display: 'block', mb: 0.5 }}>
          Maestros Trimestrales
        </Typography>
        <Stack spacing={0.55}>
          {PERIOD_MASTER_BUTTONS.map((btn) => {
            const isExpanded = expandedFrameworkMaster === btn.masterFolder;
            const isSelectedMaster = selectedMaster === btn.masterFolder || isExpanded;
            return (
              <Stack key={btn.masterFolder} spacing={0.4}>
                <Button
                  fullWidth
                  startIcon={<UploadFileIcon fontSize="small" />}
                  variant={isSelectedMaster ? 'contained' : 'outlined'}
                  color="primary"
                  onClick={() => {
                    setSelectedMaster(btn.masterFolder);
                    if (btn.requiresFramework) {
                      setExpandedFrameworkMaster((prev) =>
                        prev === btn.masterFolder ? null : btn.masterFolder
                      );
                    } else {
                      openDirectModal(btn);
                    }
                  }}
                >
                  {btn.label}
                </Button>
                {btn.requiresFramework && isExpanded && (
                  <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 0.45, pl: 0.75 }}>
                    {(['PRMS', 'SEC'] as const).map((fw) => {
                      const isFwSelected = selectedFrameworkByMaster[btn.masterFolder] === fw;
                      return (
                        <Button
                          key={fw}
                          variant={isFwSelected ? 'contained' : 'outlined'}
                          color="primary"
                          onClick={() => {
                            setSelectedFrameworkByMaster((prev) => ({
                              ...prev,
                              [btn.masterFolder]: fw,
                            }));
                            setModalMarco(fw);
                            setModalTarget(btn);
                          }}
                        >
                          {fw}
                        </Button>
                      );
                    })}
                  </Box>
                )}
              </Stack>
            );
          })}
        </Stack>
      </Box>

      <Divider sx={{ my: 1 }} />
      <Box sx={{ mb: 0.25 }}>
        <Typography variant="caption" sx={{ fontWeight: 700, display: 'block', mb: 0.5 }}>
          Maestros sin Año ni Q
        </Typography>
        <Stack spacing={0.55}>
          {GLOBAL_MASTER_BUTTONS.map((btn) => {
            const isSelectedMaster = selectedMaster === btn.masterFolder;
            return (
              <Button
                key={btn.masterFolder}
                fullWidth
                startIcon={<UploadFileIcon fontSize="small" />}
                variant={isSelectedMaster ? 'contained' : 'outlined'}
                color="primary"
                onClick={() => openDirectModal(btn)}
              >
                {btn.label}
              </Button>
            );
          })}
        </Stack>
      </Box>

      <Divider sx={{ my: 1 }} />
      <Box sx={{ mb: 0.25 }}>
        <Typography variant="caption" sx={{ fontWeight: 700, display: 'block', mb: 0.5 }}>
          Actual
        </Typography>
        <Button
          fullWidth
          variant="contained"
          color="primary"
          onClick={() => setIsActualModalOpen(true)}
          sx={{ textTransform: 'none', fontWeight: 600 }}
        >
          {q_actual ? `Actual: ${q_actual}` : 'Actual'}
        </Button>
      </Box>

      <ActualQuarterModal
        open={isActualModalOpen}
        actualQuarter={q_actual}
        selectedQuarter={q_actual}
        onClose={() => setIsActualModalOpen(false)}
        onSelectQuarter={async (q) => {
          const upperQ = q.toUpperCase();
          await rolloverQuarter(upperQ);
          setIsActualModalOpen(false);
        }}
      />

      <DataUploadModal
        target={modalTarget}
        year={modalTarget?.requiresPeriod ? anioUpload : null}
        quarter={modalTarget?.requiresPeriod ? q_actual : null}
        draftYear={modalTarget?.requiresPeriod ? draftYear : null}
        draftQuarter={modalTarget?.requiresPeriod ? draftQuarter : null}
        marco={modalMarco}
        onClose={() => {
          setModalTarget(null);
          setModalMarco(null);
        }}
        onSubmit={(file, folder, chosenMarco, onProgress, draft) => {
          if (modalTarget?.requiresPeriod) {
            const targetYear = draft === 'TRUE' ? draftYear : anioUpload;
            const targetQuarter = draft === 'TRUE' ? draftQuarter : q_actual;
            if (targetYear === null || !targetQuarter) {
              return Promise.reject(new Error('Año o trimestre no seleccionado'));
            }
            return onSubmitMasterFile(file, folder, targetYear, targetQuarter, chosenMarco, onProgress, draft);
          } else {
            return onSubmitMasterFile(file, folder, undefined, undefined, chosenMarco, onProgress, draft);
          }
        }}
        onSubmitBatch={(files, folder, chosenMarco, onFileProgress, onAllCompleted, draft) => {
          if (modalTarget?.requiresPeriod) {
            const targetYear = draft === 'TRUE' ? draftYear : anioUpload;
            const targetQuarter = draft === 'TRUE' ? draftQuarter : q_actual;
            if (targetYear === null || !targetQuarter) return;
            onSubmitMasterBatch?.(files, folder, targetYear, targetQuarter, chosenMarco, onFileProgress, onAllCompleted, draft);
          } else {
            onSubmitMasterBatch?.(files, folder, undefined, undefined, chosenMarco, onFileProgress, onAllCompleted, draft);
          }
        }}
      />
    </Expander>
  );
};
