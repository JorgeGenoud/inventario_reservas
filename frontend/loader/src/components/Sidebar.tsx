import React from 'react';
import { Box, IconButton, Typography } from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import FolderOpenIcon from '@mui/icons-material/FolderOpen';
import { AsyncIngestionJob, MasterFolderType } from '../domain/asyncJob';
import { DataSectionPanel } from './sidebar/DataSectionPanel';

export interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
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

export const Sidebar: React.FC<SidebarProps> = ({
  collapsed,
  onToggleCollapse,
  asyncJobs,
  onDismissAsyncJob,
  onSubmitMasterFile,
  onSubmitMasterBatch,
}) => {
  if (collapsed) {
    return (
      <Box className="st-sidebar collapsed">
        <IconButton
          size="small"
          onClick={onToggleCollapse}
          title="Expandir barra de datos"
          aria-label="Expandir barra de datos"
        >
          <FolderOpenIcon fontSize="small" color="primary" />
        </IconButton>
      </Box>
    );
  }

  return (
    <aside className="st-sidebar">
      <div className="st-sidebar-header">
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
          <img
            src="/brand/YPF-con-fondo.svg"
            alt="YPF"
            style={{ height: '1.375rem', width: 'auto', display: 'block', borderRadius: '0.25rem' }}
          />
          <Typography
            variant="subtitle2"
            sx={{ fontWeight: 700, color: '#156082', fontSize: '0.88rem' }}
          >
            Datos
          </Typography>
        </Box>
        <IconButton
          size="small"
          onClick={onToggleCollapse}
          title="Ocultar barra lateral"
          aria-label="Ocultar barra lateral"
        >
          <CloseIcon fontSize="small" />
        </IconButton>
      </div>

      <DataSectionPanel
        asyncJobs={asyncJobs}
        onDismissAsyncJob={onDismissAsyncJob}
        onSubmitMasterFile={onSubmitMasterFile}
        onSubmitMasterBatch={onSubmitMasterBatch}
      />
    </aside>
  );
};
