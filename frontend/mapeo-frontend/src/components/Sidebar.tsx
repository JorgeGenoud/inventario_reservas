import React from 'react';
import {
  Alert,
  Box,
  Button,
  Divider,
  FormControlLabel,
  IconButton,
  MenuItem,
  Radio,
  RadioGroup,
  Select,
  Slider,
  TextField,
  Typography,
} from '@mui/material';
import CloseIcon from '@mui/icons-material/Close';
import FilterListIcon from '@mui/icons-material/FilterList';
import {
  CategoryMode,
  ColorMode,
  LabelMode,
  MarcoType,
} from '../data/mockData';
import {
  VersionsResponseDto,
  parseSelectedVersionOption,
} from '../api/mastersApi';
import {
  EMPTY_FILTERS,
  FilterState,
} from '../domain/selectorAndFilters';
import { AsyncIngestionJob, MasterFolderType } from '../domain/asyncJob';
import { SelectorPanel } from './sidebar/SelectorPanel';
import { FiltersPanel } from './sidebar/FiltersPanel';
import { DataSectionPanel } from './sidebar/DataSectionPanel';
import { VersionSelectorPanel } from './sidebar/VersionSelectorPanel';
import { MapConfigPanel } from './sidebar/MapConfigPanel';
import { ChartConfigPanel } from './sidebar/ChartConfigPanel';
import { QaqcPanel } from './sidebar/QaqcPanel';
import {
  Checkbox,
  Expander,
  MultiSelect,
  Toggle,
} from './ui/StreamlitWidgets';

export {
  EMPTY_FILTERS,
  CAT_RES_ORDER,
  NIVEL_ORDER_MAP,
  formatNivelDisplay,
  hasActiveFilters,
  matchesWellFilters,
  extractOptionsForDimension,
  computeAllDynamicFilterOptions,
  syncFiltersWithOptions,
  sortCategorias,
  sortNiveles,
  sortAnios,
  sortAlphabetical,
  sortOptionsForKey,
} from '../domain/selectorAndFilters';
export type { FilterState } from '../domain/selectorAndFilters';

export interface MapConfigState {
  labelSize: number;
  labelDensity: number;
  labelOrientation: 'Horizontal' | 'Vertical';
  labelPosition: string;
  showSideLegend: boolean;
  legendTableMode: 'Simple' | 'Doble entrada (Año & Color por)';
  showPolygon: boolean;
  showGrid: boolean;
  geometryMode: 'Todo completo' | 'Sólo Boca de Pozo' | 'Curva Boca → Landing' | 'Rama Landing → Ending';
  lineWidthMultiplier: number;
  paddingMeters: number;
  showAreaPolygonsKmz: boolean;
  showNeighborAdrNames: boolean;
  showFluidosPolygonsKmz: boolean;
  showRpGsZonaAKmz: boolean;
  showRpGsZonaBKmz: boolean;
  showRpGsZonaCKmz: boolean;
  showRpOilCoiZonaAKmz: boolean;
  showRpOilCoiZonaBKmz: boolean;
  showRpOilCoiZonaCKmz: boolean;
  showRpOilRestoZonaAKmz: boolean;
  showRpOilRestoZonaBKmz: boolean;
  showRpOilRestoZonaCKmz: boolean;
  showLandingPoints: boolean;
  groupLabelMode: 'Ninguna' | 'AdR' | 'Área';
  groupLabelPosition?: string;
  groupLabelDistance?: number;
  highlightGroupLabel?: boolean;
  groupLabelStyle: 'Destacado (nuevo)' | 'Clásico';
  kmzDetail?: number;
  kmzLineWidth?: number;
  kmzEpsg?: string;
}

export interface SidebarProps {
  collapsed: boolean;
  onToggleCollapse: () => void;
  advancedVersions: boolean;
  onToggleAdvancedVersions: (v: boolean) => void;
  marco: MarcoType;
  onChangeMarco: (m: MarcoType) => void;
  categoryMode: CategoryMode;
  onChangeCategoryMode: (c: CategoryMode) => void;
  colorMode: ColorMode;
  onChangeColorMode: (c: ColorMode) => void;
  labelMode: LabelMode;
  onChangeLabelMode: (l: LabelMode) => void;
  filters: FilterState;
  onChangeFilters: (next: FilterState) => void;
  onClearFilters: () => void;
  onApplyFilters: () => void;
  filterOptions: Record<keyof FilterState, string[]>;
  soloConCambio: boolean;
  onChangeSoloConCambio: (v: boolean) => void;
  resaltarCambios: boolean;
  onChangeResaltarCambios: (v: boolean) => void;
  mapConfig: MapConfigState;
  onChangeMapConfig: (next: MapConfigState) => void;
  activityLabelMode: string;
  onChangeActivityLabelMode: (v: string) => void;
  activityLabelPosition: string;
  onChangeActivityLabelPosition: (v: string) => void;
  activityLabelDirection: string;
  onChangeActivityLabelDirection: (v: string) => void;
  versionsData?: VersionsResponseDto | null;
  selectedVersions?: Record<string, string>;
  onChangeSelectedVersions?: (next: Record<string, string>) => void;
  draftMode?: boolean;
  onToggleDraftMode?: (v: boolean) => void;
  qaqcResaltarMapa: boolean;
  onChangeQaqcResaltarMapa: (v: boolean) => void;
  qaqcSoloMapa: boolean;
  onChangeQaqcSoloMapa: (v: boolean) => void;
  qaqcTiposMapa: string[];
  onChangeQaqcTiposMapa: (v: string[]) => void;
  onNotifyAction: (msg: string) => void;
  asyncJobs?: AsyncIngestionJob[];
  onDismissAsyncJob?: (localId: string) => void;
  onSubmitMasterFile?: (
    file: File,
    masterFolder: MasterFolderType,
    ejercicioAnio?: number,
    quarterCode?: string,
    marcoOverride?: 'SEC' | 'PRMS',
    onProgress?: (progress: any) => void,
    draft?: 'TRUE' | 'FALSE'
  ) => Promise<any>;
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

export const Sidebar: React.FC<SidebarProps> = (props) => {
  const {
    collapsed,
    onToggleCollapse,
    advancedVersions,
    onToggleAdvancedVersions,
    marco,
    onChangeMarco,
    categoryMode,
    onChangeCategoryMode,
    colorMode,
    onChangeColorMode,
    labelMode,
    onChangeLabelMode,
    filters,
    onChangeFilters,
    onClearFilters,
    onApplyFilters,
    filterOptions,
    soloConCambio,
    onChangeSoloConCambio,
    resaltarCambios,
    onChangeResaltarCambios,
    mapConfig,
    onChangeMapConfig,
    activityLabelMode,
    onChangeActivityLabelMode,
    activityLabelPosition,
    onChangeActivityLabelPosition,
    activityLabelDirection,
    onChangeActivityLabelDirection,
    versionsData,
    selectedVersions = {},
    onChangeSelectedVersions,
    draftMode = false,
    onToggleDraftMode,
    qaqcResaltarMapa,
    onChangeQaqcResaltarMapa,
    qaqcSoloMapa,
    onChangeQaqcSoloMapa,
    qaqcTiposMapa,
    onChangeQaqcTiposMapa,
    onNotifyAction,
    asyncJobs = [],
    onDismissAsyncJob = () => { },
    onSubmitMasterFile = () => { },
    onSubmitMasterBatch = () => { },
  } = props;

  return (
    <>
      {collapsed && (
        <Button
          variant="contained"
          color="secondary"
          size="small"
          startIcon={<FilterListIcon fontSize="small" />}
          onClick={onToggleCollapse}
          title="Abrir barra lateral"
          sx={{
            position: 'fixed',
            top: '0.75rem',
            left: '0.75rem',
            zIndex: 50,
            border: '1px solid rgba(49, 51, 63, 0.2)',
            backgroundColor: '#F0F2F6',
            color: '#31333F',
            '&:hover': { backgroundColor: '#E2E8F0' },
          }}
        >
          Filtros
        </Button>
      )}
      <aside className={`st-sidebar ${collapsed ? 'collapsed' : ''}`}>
        <div className="ypf-sidebar-brand">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <img
              src="/brand/YPF-con-fondo.svg"
              alt="YPF"
              style={{ height: '1.5rem', width: 'auto', borderRadius: '0.25rem', background: '#0063BD' }}
            />
            <div>
              <div style={{ fontFamily: 'var(--st-font-display)', fontWeight: 700, fontSize: '0.88rem', lineHeight: 1.1 }}>
                INVENTARIO &amp; RESERVAS
              </div>
              <div className="ypf-sidebar-brand-sub">Exploración &amp; Desarrollo</div>
            </div>
          </div>
          <IconButton
            size="small"
            onClick={onToggleCollapse}
            title="Ocultar barra lateral"
            aria-label="Ocultar barra lateral"
            sx={{ color: '#FFFFFF', '&:hover': { backgroundColor: 'rgba(255,255,255,0.16)' } }}
          >
            <CloseIcon fontSize="small" />
          </IconButton>
        </div>


        {/* 1. Versiones de datos */}
        <VersionSelectorPanel
          advancedVersions={advancedVersions}
          onToggleAdvancedVersions={onToggleAdvancedVersions}
          versionsData={versionsData}
          selectedVersions={selectedVersions}
          onChangeSelectedVersions={onChangeSelectedVersions}
          draftMode={draftMode}
          onToggleDraftMode={onToggleDraftMode}
          onNotifyAction={onNotifyAction}
        />

        {/* 2. Selector 2x2 */}
        <SelectorPanel
          marco={marco}
          onChangeMarco={onChangeMarco}
          categoryMode={categoryMode}
          onChangeCategoryMode={onChangeCategoryMode}
          colorMode={colorMode}
          onChangeColorMode={onChangeColorMode}
          labelMode={labelMode}
          onChangeLabelMode={onChangeLabelMode}
        />

        {/* 3. Filtros */}
        <FiltersPanel
          filters={filters}
          filterOptions={filterOptions}
          onChangeFilters={onChangeFilters}
          onApplyFilters={onApplyFilters}
          onClearFilters={onClearFilters}
          soloConCambio={soloConCambio}
          onChangeSoloConCambio={onChangeSoloConCambio}
          resaltarCambios={resaltarCambios}
          onChangeResaltarCambios={onChangeResaltarCambios}
        />

        {/* 4. Datos */}
        <DataSectionPanel
          asyncJobs={asyncJobs}
          onDismissAsyncJob={onDismissAsyncJob}
          onSubmitMasterFile={onSubmitMasterFile}
          onSubmitMasterBatch={onSubmitMasterBatch}
        />

        {/* 5. Configuración MAPA */}
        <MapConfigPanel mapConfig={mapConfig} onChangeMapConfig={onChangeMapConfig} />

        {/* 6. Configuración GRÁFICO */}
        <ChartConfigPanel
          activityLabelMode={activityLabelMode}
          onChangeActivityLabelMode={onChangeActivityLabelMode}
          activityLabelPosition={activityLabelPosition}
          onChangeActivityLabelPosition={onChangeActivityLabelPosition}
          activityLabelDirection={activityLabelDirection}
          onChangeActivityLabelDirection={onChangeActivityLabelDirection}
        />

        {/* 7. QA/QC */}
        <QaqcPanel
          qaqcResaltarMapa={qaqcResaltarMapa}
          onChangeQaqcResaltarMapa={onChangeQaqcResaltarMapa}
          qaqcSoloMapa={qaqcSoloMapa}
          onChangeQaqcSoloMapa={onChangeQaqcSoloMapa}
          qaqcTiposMapa={qaqcTiposMapa}
          onChangeQaqcTiposMapa={onChangeQaqcTiposMapa}
        />
      </aside>
    </>
  );
};
