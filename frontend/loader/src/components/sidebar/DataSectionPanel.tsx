import React, { useEffect, useMemo, useState } from 'react';
import { Box, Button, Divider, Stack, Typography } from '@mui/material';
import UploadFileIcon from '@mui/icons-material/UploadFile';
import { AsyncIngestionJob, MasterFolderType } from '../../domain/asyncJob';
import { Expander } from '../ui/StreamlitWidgets';
import { DataUploadModal, MasterButtonOption } from './DataUploadModal';

const QUARTER_OPTIONS = ['Q1', 'Q2', 'Q3', 'Q4'] as const;
const YEAR_OPTIONS = [2025, 2026] as const;

const NEXT_QUARTER_MAP: Record<string, string> = {
  Q1: 'Q2',
  Q2: 'Q3',
  Q3: 'Q4',
  Q4: 'Q1',
};

function computeDraftPeriodFromActual(
  qActual: string | null | undefined,
  anioActual: number = new Date().getFullYear()
): { draftYear: number; draftQuarter: string } {
  const actualUpper = (qActual || 'Q3').trim().toUpperCase();
  const nextQ = NEXT_QUARTER_MAP[actualUpper] || 'Q4';
  const nextYear = actualUpper === 'Q4' && nextQ === 'Q1' ? anioActual + 1 : anioActual;
  return { draftYear: nextYear, draftQuarter: nextQ };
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
  asyncJobs: _asyncJobs,
  onDismissAsyncJob: _onDismissAsyncJob,
  onSubmitMasterFile,
  onSubmitMasterBatch,
}) => {
  const [selectedQuarter, setSelectedQuarter] = useState<string>('Q3');
  const [selectedYear, setSelectedYear] = useState<number>(2026);
  const [qActual, setQActual] = useState<string>('Q3');

  useEffect(() => {
    let mounted = true;
    fetch('/api/v1/config')
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!mounted || !data?.q_actual) return;
        setQActual(String(data.q_actual).trim().toUpperCase());
      })
      .catch(() => {
        // fallback a Q3 si el backend no responde al montar
      });
    return () => {
      mounted = false;
    };
  }, []);

  const { draftYear, draftQuarter } = useMemo(
    () => computeDraftPeriodFromActual(qActual, new Date().getFullYear()),
    [qActual]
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
    <Expander title="📦 Datos" defaultExpanded={true}>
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
      <Box sx={{ mb: 0.75 }}>
        <Typography variant="caption" sx={{ fontWeight: 700, display: 'block', mb: 0.5 }}>
          Trimestre
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 0.45 }}>
          {QUARTER_OPTIONS.map((q) => {
            const isSelected = selectedQuarter === q;
            return (
              <Button
                key={q}
                size="small"
                variant={isSelected ? 'contained' : 'outlined'}
                color="primary"
                onClick={() => setSelectedQuarter(q)}
                sx={{ minWidth: 0, fontWeight: 700 }}
              >
                {q}
              </Button>
            );
          })}
        </Box>
      </Box>

      <Box sx={{ mb: 0.25 }}>
        <Typography variant="caption" sx={{ fontWeight: 700, display: 'block', mb: 0.5 }}>
          Año
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 0.45 }}>
          {YEAR_OPTIONS.map((yr) => {
            const isSelected = selectedYear === yr;
            return (
              <Button
                key={yr}
                size="small"
                variant={isSelected ? 'contained' : 'outlined'}
                color="primary"
                onClick={() => setSelectedYear(yr)}
                sx={{ fontWeight: 700 }}
              >
                {yr}
              </Button>
            );
          })}
        </Box>
      </Box>

      <DataUploadModal
        target={modalTarget}
        year={modalTarget?.requiresPeriod ? selectedYear : null}
        quarter={modalTarget?.requiresPeriod ? selectedQuarter : null}
        draftYear={modalTarget?.requiresPeriod ? draftYear : null}
        draftQuarter={modalTarget?.requiresPeriod ? draftQuarter : null}
        marco={modalMarco}
        onClose={() => {
          setModalTarget(null);
          setModalMarco(null);
        }}
        onSubmit={(file, folder, chosenMarco, onProgress, draft) => {
          if (modalTarget?.requiresPeriod) {
            const targetYear = draft === 'TRUE' ? draftYear : selectedYear;
            const targetQuarter = draft === 'TRUE' ? draftQuarter : selectedQuarter;
            return onSubmitMasterFile(file, folder, targetYear, targetQuarter, chosenMarco, onProgress, draft);
          }
          return onSubmitMasterFile(file, folder, undefined, undefined, chosenMarco, onProgress, draft);
        }}
        onSubmitBatch={(files, folder, chosenMarco, onFileProgress, onAllCompleted, draft) => {
          if (modalTarget?.requiresPeriod) {
            const targetYear = draft === 'TRUE' ? draftYear : selectedYear;
            const targetQuarter = draft === 'TRUE' ? draftQuarter : selectedQuarter;
            onSubmitMasterBatch?.(files, folder, targetYear, targetQuarter, chosenMarco, onFileProgress, onAllCompleted, draft);
          } else {
            onSubmitMasterBatch?.(files, folder, undefined, undefined, chosenMarco, onFileProgress, onAllCompleted, draft);
          }
        }}
      />
    </Expander>
  );
};
