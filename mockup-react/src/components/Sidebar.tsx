import React from 'react';
import {
  CategoryMode,
  ColorMode,
  LabelMode,
  MarcoType,
} from '../data/mockData';
import {
  Checkbox,
  ChoiceButtonsVertical,
  Expander,
  MultiSelect,
  Toggle,
} from './ui/StreamlitWidgets';
import InventoryIcon from '@mui/icons-material/Inventory';
import TuneIcon from '@mui/icons-material/Tune';
import FilterAltIcon from '@mui/icons-material/FilterAlt';
import FilterAltOffIcon from '@mui/icons-material/FilterAltOff';
import CheckCircleOutlinedIcon from '@mui/icons-material/CheckCircleOutlined';
import StorageIcon from '@mui/icons-material/Storage';
import LayersIcon from '@mui/icons-material/Layers';
import BarChartIcon from '@mui/icons-material/BarChart';
import FactCheckIcon from '@mui/icons-material/FactCheck';

export interface FilterState {
  hub: string[];
  tipoArea: string[];
  adr: string[];
  area: string[];
  fluido: string[];
  archivoFuente: string[];
  tipoInventario: string[];
  umrId: string[];
  trimestre: string[];
  nivel: string[];
  poti: string[];
  categoria: string[];
  pad: string[];
  pozo: string[];
  anio: string[];
  zona: string[];
  cambio: string[];
}

export const EMPTY_FILTERS: FilterState = {
  hub: [],
  tipoArea: [],
  adr: [],
  area: [],
  fluido: [],
  archivoFuente: [],
  tipoInventario: [],
  umrId: [],
  trimestre: [],
  nivel: [],
  poti: [],
  categoria: [],
  pad: [],
  pozo: [],
  anio: [],
  zona: [],
  cambio: [],
};

// =====================================================
// ORDEN OFICIAL CATEGORÍAS (CAT_RES_ORDER de Streamlit)
// =====================================================
export const CAT_RES_ORDER: readonly string[] = [
  'PD',
  'CDEP',
  'PDNP',
  'CDNP',
  'PND',
  'CND',
  'PRO',
  'POS',
  'PND_J',
  'PRO_J',
  'POS_J',
  'C1',
  'C2',
  'C3',
  'C1_P',
  'C1-P',
  'C2_P',
  'C2-P',
  'C3_P',
  'C3-P',
  'C1_E',
  'C2_E',
  'C3_E',
  'C1_NV',
  'U1',
  'C2_NV',
  'U2',
  'C3_NV',
  'U3',
  'C1_SD',
  'C1-SD',
  'C2_SD',
  'C2-SD',
  'C3_SD',
  'C3-SD',
  'UPS',
  'RecProsp',
];

// =====================================================
// EQUIVALENCIAS Y ORDEN CANÓNICO NIVEL (t_Nivel de Streamlit)
// =====================================================
export const NIVEL_ORDER_MAP: Record<string, number> = {
  '2DACOCINA': 1,
  'SEGUNDACOCINA': 1,
  'BERRSUP': 2,
  'BERRIASSUP': 2,
  'BERRIASIANOSUPERIOR': 2,
  'BERRIASSUPERIOR': 2,
  'BERRINF': 3,
  'BERRIASINF': 3,
  'BERRIASIANOINFERIOR': 3,
  'BERRIASINFERIOR': 3,
  'BERRIAS': 4,
  'BERRIASIANO': 4,
  'OSUP3': 5,
  'OSUP2': 6,
  'OSUP1': 7,
  'OSUP': 8,
  'ORGANICOSUPERIOR': 8,
  'OMED1': 9,
  'OMED': 10,
  'ORGANICOMEDIO': 10,
  'OINF': 11,
  'ORGANICOINFERIOR': 11,
  'OINFB': 12,
  'OIB': 12,
  'OSUPA': 13,
  'OSA': 13,
  'OMEDA': 14,
  'OMA': 14,
  'OINFA': 15,
  'OIA': 15,
  'COCINA4': 16,
  'COCINA3': 17,
  'COCINA2': 18,
  'COCINA1': 19,
  'COCINA': 20,
  'CO': 20,
};

const NIVEL_DISPLAY_MAP: Record<string, string> = {
  '2DACOCINA': '2DACOCINA',
  'SEGUNDACOCINA': '2DACOCINA',
  'BERRSUP': 'BERR SUP',
  'BERRIASSUP': 'BERR SUP',
  'BERRIASIANOSUPERIOR': 'BERR SUP',
  'BERRIASSUPERIOR': 'BERR SUP',
  'BERRINF': 'BERR INF',
  'BERRIASINF': 'BERR INF',
  'BERRIASIANOINFERIOR': 'BERR INF',
  'BERRIASINFERIOR': 'BERR INF',
  'BERRIAS': 'BERRIAS',
  'BERRIASIANO': 'BERRIAS',
  'OSUP3': 'OSUP3',
  'OSUP2': 'OSUP2',
  'OSUP1': 'OSUP1',
  'OSUP': 'OSUP',
  'ORGANICOSUPERIOR': 'OSUP',
  'OMED1': 'OMED1',
  'OMED': 'OMED',
  'ORGANICOMEDIO': 'OMED',
  'OINF': 'OINF',
  'ORGANICOINFERIOR': 'OINF',
  'OINFB': 'OINF B',
  'OIB': 'OINF B',
  'OSUPA': 'OSUP A',
  'OSA': 'OSUP A',
  'OMEDA': 'OMED A',
  'OMA': 'OMED A',
  'OINFA': 'OINF A',
  'OIA': 'OINF A',
  'COCINA4': 'COCINA4',
  'COCINA3': 'COCINA3',
  'COCINA2': 'COCINA2',
  'COCINA1': 'COCINA1',
  'COCINA': 'COCINA',
  'CO': 'COCINA',
};

export function normalizeNivelKey(value: string): string {
  if (!value) return '';
  return String(value)
    .trim()
    .toUpperCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[_\-\s\.]/g, '');
}

export function formatNivelDisplay(value: string): string {
  const norm = normalizeNivelKey(value);
  return NIVEL_DISPLAY_MAP[norm] || String(value ?? '').trim();
}

export function sortCategorias(values: string[]): string[] {
  const orderMap = new Map(CAT_RES_ORDER.map((c, i) => [c, i]));
  return [...values].sort((a, b) => {
    const idxA = orderMap.has(a) ? orderMap.get(a)! : 99999;
    const idxB = orderMap.has(b) ? orderMap.get(b)! : 99999;
    if (idxA !== idxB) return idxA - idxB;
    return a.localeCompare(b, undefined, { sensitivity: 'base' });
  });
}

export function sortNiveles(values: string[]): string[] {
  return [...values].sort((a, b) => {
    const ordA = NIVEL_ORDER_MAP[normalizeNivelKey(a)] ?? 999;
    const ordB = NIVEL_ORDER_MAP[normalizeNivelKey(b)] ?? 999;
    if (ordA !== ordB) return ordA - ordB;
    return a.localeCompare(b, undefined, { sensitivity: 'base' });
  });
}

export function sortAnios(values: string[]): string[] {
  return [...values].sort((a, b) => {
    const numA = Number(a);
    const numB = Number(b);
    if (!Number.isNaN(numA) && !Number.isNaN(numB)) {
      return numA - numB;
    }
    return a.localeCompare(b, undefined, { numeric: true });
  });
}

export function sortAlphabetical(values: string[]): string[] {
  return [...values].sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: 'base', numeric: true })
  );
}

export function sortOptionsForKey(key: keyof FilterState, values: string[]): string[] {
  if (key === 'categoria') return sortCategorias(values);
  if (key === 'nivel') return sortNiveles(values);
  if (key === 'anio') return sortAnios(values);
  return sortAlphabetical(values);
}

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
  activityLabelOrientation: string;
  onChangeActivityLabelOrientation: (v: string) => void;
  qaqcResaltarMapa: boolean;
  onChangeQaqcResaltarMapa: (v: boolean) => void;
  qaqcSoloMapa: boolean;
  onChangeQaqcSoloMapa: (v: boolean) => void;
  onNotifyAction: (msg: string) => void;
  onUploadInventoryFile?: (file: File) => void;
}

export const Sidebar: React.FC<SidebarProps> = (props) => {
  const fileInputRef = React.useRef<HTMLInputElement | null>(null);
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
    activityLabelOrientation,
    onChangeActivityLabelOrientation,
    qaqcResaltarMapa,
    onChangeQaqcResaltarMapa,
    qaqcSoloMapa,
    onChangeQaqcSoloMapa,
    onNotifyAction,
    onUploadInventoryFile,
  } = props;

  const setFilter = (key: keyof FilterState, vals: string[]) => {
    onChangeFilters({ ...filters, [key]: vals });
  };

  return (
    <>
      {collapsed && (
        <button
          type="button"
          className="st-sidebar-expand-fab"
          onClick={onToggleCollapse}
          title="Abrir barra lateral"
        >
          ⟩ Filtros
        </button>
      )}
      <aside className={`st-sidebar ${collapsed ? 'collapsed' : ''}`}>
        <div className="ypf-sidebar-brand">
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.65rem' }}>
            <img
              src="/brand/YPF-con-fondo.svg"
              alt="YPF"
              style={{ height: 24, width: 'auto', borderRadius: 4, background: '#0065BD' }}
            />
            <div>
              <div style={{ fontFamily: 'var(--st-font-display)', fontWeight: 700, fontSize: '0.88rem', lineHeight: 1.1 }}>
                INVENTARIO &amp; RESERVAS
              </div>
              <div className="ypf-sidebar-brand-sub">Exploración &amp; Desarrollo</div>
            </div>
          </div>
          <button
            type="button"
            className="st-sidebar-collapse-btn"
            onClick={onToggleCollapse}
            title="Ocultar barra lateral"
            style={{ color: '#FFFFFF', background: 'transparent', border: 'none', cursor: 'pointer', fontSize: '1rem' }}
          >
            ✕
          </button>
        </div>

        {/* 1. Versiones de datos */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <InventoryIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Versiones de datos</span>
            </span>
          }
          defaultExpanded={false}
        >
          <p className="st-caption" style={{ marginBottom: '0.5rem' }}>
            Por defecto se usan las fuentes ACTUALES. Activá la selección avanzada solo para análisis históricos.
          </p>
          <Toggle
            label="Selección avanzada de fuentes"
            checked={advancedVersions}
            onChange={onToggleAdvancedVersions}
          />
          {!advancedVersions ? (
            <div className="st-alert success" style={{ marginTop: '0.45rem', marginBottom: 0 }}>
              Fuentes oficiales ACTUALES
            </div>
          ) : (
            <div style={{ marginTop: '0.5rem', fontSize: '0.82rem' }}>
              <div className="st-field">
                <label className="st-label">Inventario</label>
                <select className="st-select" defaultValue="HISTORICO">
                  <option value="ACTUAL">ACTUAL</option>
                  <option value="HISTORICO">HISTORICO · 2025 / 3Q25</option>
                </select>
              </div>
              <div className="st-field">
                <label className="st-label">Agrupa Pozos</label>
                <select className="st-select" defaultValue="ACTUAL">
                  <option value="ACTUAL">ACTUAL</option>
                  <option value="HISTORICO">HISTORICO · 2025 / 3Q25</option>
                </select>
              </div>
              <div className="st-field">
                <label className="st-label">RES-REC</label>
                <select className="st-select" defaultValue="ACTUAL">
                  <option value="ACTUAL">ACTUAL</option>
                  <option value="HISTORICO">HISTORICO · 2025 / 3Q25</option>
                </select>
              </div>
            </div>
          )}
        </Expander>

        {/* 2. Selector 2x2 */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <TuneIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Selector</span>
            </span>
          }
          defaultExpanded={false}
        >
          <div className="selector-grid-2x2">
            <ChoiceButtonsVertical
              label="Marco"
              options={['SEC', 'PRMS']}
              value={marco}
              onChange={(v) => onChangeMarco(v as MarcoType)}
            />
            <ChoiceButtonsVertical
              label="Ver categoría"
              options={['NUEVA', 'PREVIA']}
              value={categoryMode}
              onChange={(v) => onChangeCategoryMode(v as CategoryMode)}
            />
            <ChoiceButtonsVertical
              label="Color por"
              options={['CAT_RES', 'LANDING', 'AREA', 'POTI', 'AÑO']}
              value={colorMode}
              onChange={(v) => onChangeColorMode(v as ColorMode)}
            />
            <ChoiceButtonsVertical
              label="Etiqueta por"
              options={['PAD', 'POZO', 'NINGUNA']}
              value={labelMode}
              onChange={(v) => onChangeLabelMode(v as LabelMode)}
            />
          </div>
        </Expander>

        {/* 3. Filtros */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <FilterAltIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Filtros</span>
            </span>
          }
          defaultExpanded={false}
        >
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.45rem', marginBottom: '0.7rem' }}>
            <button type="button" className="st-btn full" onClick={onClearFilters}>
              <FilterAltOffIcon sx={{ fontSize: '1rem' }} />
              <span>Limpiar filtros</span>
            </button>
            <button type="button" className="st-btn full primary" onClick={onApplyFilters}>
              <CheckCircleOutlinedIcon sx={{ fontSize: '1rem' }} />
              <span>Aplicar filtros</span>
            </button>
          </div>

          <MultiSelect label="HUB" options={filterOptions.hub} selected={filters.hub} onChange={(v) => setFilter('hub', v)} />
          <MultiSelect label="TIPO DE ÁREA" options={filterOptions.tipoArea} selected={filters.tipoArea} onChange={(v) => setFilter('tipoArea', v)} />
          <MultiSelect label="ADR" options={filterOptions.adr} selected={filters.adr} onChange={(v) => setFilter('adr', v)} />
          <MultiSelect label="ÁREA" options={filterOptions.area} selected={filters.area} onChange={(v) => setFilter('area', v)} />
          <MultiSelect label="FLUIDO PRINCIPAL" options={filterOptions.fluido} selected={filters.fluido} onChange={(v) => setFilter('fluido', v)} />
          <MultiSelect label="ARCHIVO FUENTE" options={filterOptions.archivoFuente} selected={filters.archivoFuente} onChange={(v) => setFilter('archivoFuente', v)} />
          <MultiSelect label="TIPO DE INVENTARIO" options={filterOptions.tipoInventario} selected={filters.tipoInventario} onChange={(v) => setFilter('tipoInventario', v)} />
          <MultiSelect label="UMR ID" options={filterOptions.umrId} selected={filters.umrId} onChange={(v) => setFilter('umrId', v)} />
          <MultiSelect label="TRIMESTRE" options={filterOptions.trimestre} selected={filters.trimestre} onChange={(v) => setFilter('trimestre', v)} />
          <MultiSelect label="NIVEL" options={filterOptions.nivel} selected={filters.nivel} formatOption={formatNivelDisplay} onChange={(v) => setFilter('nivel', v)} />
          <MultiSelect label="POTI" options={filterOptions.poti} selected={filters.poti} onChange={(v) => setFilter('poti', v)} />
          <MultiSelect label="CATEGORÍA" options={filterOptions.categoria} selected={filters.categoria} onChange={(v) => setFilter('categoria', v)} />
          <MultiSelect label="PAD" options={filterOptions.pad} selected={filters.pad} onChange={(v) => setFilter('pad', v)} />
          <MultiSelect label="POZO" options={filterOptions.pozo} selected={filters.pozo} onChange={(v) => setFilter('pozo', v)} />
          <MultiSelect label="AÑO" options={filterOptions.anio} selected={filters.anio} onChange={(v) => setFilter('anio', v)} />
          <MultiSelect label="ZONA" options={filterOptions.zona} selected={filters.zona} onChange={(v) => setFilter('zona', v)} />
          <MultiSelect label="CAMBIO CATEGORÍA" options={filterOptions.cambio} selected={filters.cambio} onChange={(v) => setFilter('cambio', v)} />

          <div style={{ marginTop: '0.5rem' }}>
            <Checkbox label="Solo cambios" checked={soloConCambio} onChange={onChangeSoloConCambio} />
            <Checkbox label="Resaltar cambios" checked={resaltarCambios} onChange={onChangeResaltarCambios} />
          </div>
        </Expander>

        {/* 4. Datos */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <StorageIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Datos</span>
            </span>
          }
          defaultExpanded={false}
        >
          <div style={{ fontSize: '0.84rem', fontWeight: 700, marginBottom: '0.45rem' }}>
            Actualizar fuentes Excel
          </div>
          <input
            ref={fileInputRef}
            type="file"
            accept=".xlsx,.xlsm,.xlsb,.csv"
            style={{ display: 'none' }}
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f && onUploadInventoryFile) {
                onUploadInventoryFile(f);
              }
              e.target.value = '';
            }}
          />
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginBottom: '0.75rem' }}>
            <button
              type="button"
              className="st-btn full"
              onClick={() => {
                if (onUploadInventoryFile && fileInputRef.current) {
                  fileInputRef.current.click();
                } else {
                  onNotifyAction('Inventario recargado');
                }
              }}
            >
              Actualizar Inventario
            </button>
            <button type="button" className="st-btn full" onClick={() => onNotifyAction('Pozos Tipo recargados')}>
              Actualizar Pozos Tipo
            </button>
            <button type="button" className="st-btn full" onClick={() => onNotifyAction('RES-REC recargado')}>
              Actualizar RES-REC
            </button>
            <button type="button" className="st-btn full" onClick={() => onNotifyAction('Agrupa Pozos recargado')}>
              Actualizar Agrupa Pozos
            </button>
          </div>
          <div style={{ fontSize: '0.84rem', fontWeight: 700, marginBottom: '0.45rem' }}>
            Limpiar caches visuales
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
            <button type="button" className="st-btn full" onClick={() => onNotifyAction('Visuales actualizados')}>
              Actualizar visuales
            </button>
            <button type="button" className="st-btn full" onClick={() => onNotifyAction('Cache KMZ limpiado')}>
              Limpiar cache KMZ
            </button>
          </div>
          <p className="st-caption" style={{ marginTop: '0.6rem', marginBottom: 0 }}>
            Entorno React Mockup · Layout fiel a Streamlit
          </p>
        </Expander>

        {/* 5. Configuración MAPA */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <LayersIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Configuración MAPA</span>
            </span>
          }
          defaultExpanded={false}
        >
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>🏷️ Etiquetas PAD/POZO</div>
          <div className="st-field">
            <label className="st-label">Tamaño etiqueta: {mapConfig.labelSize}</label>
            <input
              type="range"
              min={8}
              max={18}
              value={mapConfig.labelSize}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelSize: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <div className="st-field">
            <label className="st-label">Densidad de etiquetas: {mapConfig.labelDensity}</label>
            <input
              type="range"
              min={1}
              max={8}
              value={mapConfig.labelDensity}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelDensity: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <div className="st-field">
            <label className="st-label">Dirección etiqueta PAD/POZO</label>
            <select
              className="st-select"
              value={mapConfig.labelOrientation}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelOrientation: e.target.value as 'Horizontal' | 'Vertical' })}
            >
              <option>Horizontal</option>
              <option>Vertical</option>
            </select>
          </div>

          <div className="st-field">
            <label className="st-label">Posición etiqueta PAD/POZO</label>
            <select
              className="st-select"
              value={mapConfig.labelPosition}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelPosition: e.target.value })}
            >
              {[
                'Arriba',
                'Abajo',
                'Izquierda',
                'Derecha',
                'Arriba izquierda',
                'Arriba derecha',
                'Abajo izquierda',
                'Abajo derecha',
                'Centro',
              ].map((pos) => (
                <option key={pos} value={pos}>
                  {pos}
                </option>
              ))}
            </select>
          </div>

          <hr className="st-divider" />
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>📚 Leyenda</div>
          <Checkbox
            label="Mostrar leyenda lateral"
            checked={mapConfig.showSideLegend}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showSideLegend: v })}
          />
          <div className="st-field">
            <label className="st-label">Tipo de leyenda</label>
            <select
              className="st-select"
              value={mapConfig.legendTableMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, legendTableMode: e.target.value as MapConfigState['legendTableMode'] })}
            >
              <option value="Simple">Simple</option>
              <option value="Doble entrada (Año & Color por)">Doble entrada (Año &amp; Color por)</option>
            </select>
          </div>

          <hr className="st-divider" />
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>🗺️ Mapa y geometría</div>
          <Checkbox
            label="Polígono"
            checked={mapConfig.showPolygon}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showPolygon: v })}
          />
          <Checkbox
            label="Grilla"
            checked={mapConfig.showGrid}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showGrid: v })}
          />
          <Checkbox
            label="Mostrar Landing points"
            checked={mapConfig.showLandingPoints}
            disabled={mapConfig.geometryMode === 'Sólo Boca de Pozo'}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showLandingPoints: v })}
          />
          <div className="st-field">
            <label className="st-label">Geometría a mostrar</label>
            <select
              className="st-select"
              value={mapConfig.geometryMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, geometryMode: e.target.value as MapConfigState['geometryMode'] })}
            >
              <option>Todo completo</option>
              <option>Sólo Boca de Pozo</option>
              <option>Curva Boca → Landing</option>
              <option>Rama Landing → Ending</option>
            </select>
          </div>
          <div className="st-field">
            <label className="st-label">Espesor: {mapConfig.lineWidthMultiplier.toFixed(1)}</label>
            <input
              type="range"
              min={0.5}
              max={3.0}
              step={0.1}
              value={mapConfig.lineWidthMultiplier}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, lineWidthMultiplier: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <div className="st-field">
            <label className="st-label">Padding: {mapConfig.paddingMeters}</label>
            <input
              type="range"
              min={0}
              max={3000}
              step={100}
              value={mapConfig.paddingMeters}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, paddingMeters: Number(e.target.value) })}
              className="st-slider"
            />
          </div>

          <hr className="st-divider" />
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>🧭 Polígonos KMZ</div>
          <Checkbox
            label="Mostrar polígonos de áreas KMZ"
            checked={mapConfig.showAreaPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showAreaPolygonsKmz: v })}
          />
          <Checkbox
            label="Mostrar nombres de AdR vecinas"
            checked={mapConfig.showNeighborAdrNames}
            disabled={!mapConfig.showAreaPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showNeighborAdrNames: v })}
          />
          <Checkbox
            label="Mostrar polígonos de fluidos KMZ"
            checked={mapConfig.showFluidosPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showFluidosPolygonsKmz: v })}
          />

          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#475569', marginTop: '0.6rem', marginBottom: '0.2rem' }}>
            Incertidumbre RP_GS
          </div>
          <Checkbox label="Zona A · Baja incertidumbre" checked={mapConfig.showRpGsZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaAKmz: v })} />
          <Checkbox label="Zona B · Media incertidumbre" checked={mapConfig.showRpGsZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaBKmz: v })} />
          <Checkbox label="Zona C · Alta incertidumbre" checked={mapConfig.showRpGsZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaCKmz: v })} />

          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#475569', marginTop: '0.6rem', marginBottom: '0.2rem' }}>
            Incertidumbre RP OIL · C+OI
          </div>
          <Checkbox label="C+OI · Zona A" checked={mapConfig.showRpOilCoiZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaAKmz: v })} />
          <Checkbox label="C+OI · Zona B" checked={mapConfig.showRpOilCoiZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaBKmz: v })} />
          <Checkbox label="C+OI · Zona C" checked={mapConfig.showRpOilCoiZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaCKmz: v })} />

          <div style={{ fontSize: '0.78rem', fontWeight: 700, color: '#475569', marginTop: '0.6rem', marginBottom: '0.2rem' }}>
            Incertidumbre RP OIL · RESTO
          </div>
          <Checkbox label="RESTO · Zona A" checked={mapConfig.showRpOilRestoZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaAKmz: v })} />
          <Checkbox label="RESTO · Zona B" checked={mapConfig.showRpOilRestoZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaBKmz: v })} />
          <Checkbox label="RESTO · Zona C" checked={mapConfig.showRpOilRestoZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaCKmz: v })} />

          <div className="st-field" style={{ marginTop: '0.4rem' }}>
            <label className="st-label">Detalle polígonos KMZ: {mapConfig.kmzDetail ?? 1000}</label>
            <input
              type="range"
              min={100}
              max={2000}
              step={100}
              value={mapConfig.kmzDetail ?? 1000}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, kmzDetail: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <div className="st-field">
            <label className="st-label">Grosor línea Áreas KMZ: {(mapConfig.kmzLineWidth ?? 1.0).toFixed(2)}</label>
            <input
              type="range"
              min={0.5}
              max={5.0}
              step={0.25}
              value={mapConfig.kmzLineWidth ?? 1.0}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, kmzLineWidth: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <div className="st-field">
            <label className="st-label">EPSG destino para KMZ</label>
            <input
              type="text"
              className="st-input"
              value={mapConfig.kmzEpsg ?? 'EPSG:22182'}
              placeholder="Ej: EPSG:22182 / EPSG:32719 / dejar vacío si ya coincide"
              onChange={(e) => onChangeMapConfig({ ...mapConfig, kmzEpsg: e.target.value })}
            />
          </div>
          <p className="st-caption" style={{ marginTop: '0.2rem', marginBottom: '0.5rem' }}>
            Áreas: AREAS.kmz | Fluidos: FLUIDOS.kmz. Si no aparecen en el mapa, probablemente haya que revisar el EPSG destino.
          </p>

          <hr className="st-divider" />
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>🧩 Etiqueta grupal</div>
          <div className="st-field">
            <label className="st-label">Etiqueta grupal en mapa</label>
            <select
              className="st-select"
              value={mapConfig.groupLabelMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelMode: e.target.value as MapConfigState['groupLabelMode'] })}
            >
              <option>Ninguna</option>
              <option>AdR</option>
              <option>Área</option>
            </select>
          </div>
          <div className="st-field">
            <label className="st-label">Posición etiqueta grupal</label>
            <select
              className="st-select"
              value={mapConfig.groupLabelPosition ?? 'Centro'}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelPosition: e.target.value })}
            >
              {[
                'Centro',
                'Arriba',
                'Abajo',
                'Izquierda',
                'Derecha',
                'Arriba izquierda',
                'Arriba derecha',
                'Abajo izquierda',
                'Abajo derecha',
              ].map((pos) => (
                <option key={pos} value={pos}>
                  {pos}
                </option>
              ))}
            </select>
          </div>
          <div className="st-field">
            <label className="st-label">Distancia etiqueta grupal: {mapConfig.groupLabelDistance ?? 220}</label>
            <input
              type="range"
              min={0}
              max={700}
              step={20}
              value={mapConfig.groupLabelDistance ?? 220}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelDistance: Number(e.target.value) })}
              className="st-slider"
            />
          </div>
          <Checkbox
            label="Resaltar etiqueta grupal"
            checked={mapConfig.highlightGroupLabel ?? false}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, highlightGroupLabel: v })}
          />
          <div className="st-field">
            <label className="st-label">Estilo etiqueta grupal</label>
            <select
              className="st-select"
              value={mapConfig.groupLabelStyle}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelStyle: e.target.value as MapConfigState['groupLabelStyle'] })}
            >
              <option value="Destacado (nuevo)">Destacado (nuevo)</option>
              <option value="Clásico">Clásico</option>
            </select>
          </div>
        </Expander>

        {/* 6. Configuración GRÁFICO */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <BarChartIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>Configuración GRÁFICO</span>
            </span>
          }
          defaultExpanded={false}
        >
          <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.4rem' }}>📊 Gráfico de actividad</div>
          <div className="st-field">
            <label className="st-label" title="Total por año solo se mostrará en años con más de una categoría.">
              Etiquetas actividad
            </label>
            <select
              className="st-select"
              value={activityLabelMode}
              onChange={(e) => onChangeActivityLabelMode(e.target.value)}
            >
              <option>Total por año</option>
              <option>Segmentos</option>
              <option>Segmentos + total</option>
              <option>Ocultar</option>
            </select>
            <span className="st-caption" style={{ fontSize: '0.72rem', color: '#6B7280' }}>
              Total por año solo se mostrará en años con más de una categoría.
            </span>
          </div>
          <div className="st-field">
            <label className="st-label" title="Define dónde se muestran los valores de segmentos cuando están habilitados.">
              Posición etiquetas actividad
            </label>
            <select
              className="st-select"
              value={activityLabelPosition}
              onChange={(e) => onChangeActivityLabelPosition(e.target.value)}
            >
              <option>Dentro</option>
              <option>Fuera</option>
              <option>Auto</option>
            </select>
            <span className="st-caption" style={{ fontSize: '0.72rem', color: '#6B7280' }}>
              Define dónde se muestran los valores de segmentos cuando están habilitados.
            </span>
          </div>
          <div className="st-field">
            <label className="st-label" title="Define la orientación de los valores de segmentos del gráfico de Actividad por Año.">
              Dirección etiquetas actividad
            </label>
            <select
              className="st-select"
              value={activityLabelOrientation}
              onChange={(e) => onChangeActivityLabelOrientation(e.target.value)}
            >
              <option>Horizontal</option>
              <option>Vertical</option>
            </select>
            <span className="st-caption" style={{ fontSize: '0.72rem', color: '#6B7280' }}>
              Define la orientación de los valores de segmentos del gráfico de Actividad por Año.
            </span>
          </div>
        </Expander>

        {/* 7. QA/QC */}
        <Expander
          title={
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.45rem' }}>
              <FactCheckIcon sx={{ fontSize: '1.1rem', color: 'var(--mapeo-primary, #0065BD)' }} />
              <span>QA/QC</span>
            </span>
          }
          defaultExpanded={false}
        >
          <Checkbox
            label="Resaltar anomalías en mapa"
            checked={qaqcResaltarMapa}
            onChange={onChangeQaqcResaltarMapa}
          />
          <Checkbox
            label="Mostrar solo anomalías en mapa"
            checked={qaqcSoloMapa}
            onChange={onChangeQaqcSoloMapa}
          />
          <MultiSelect
            label="Tipo de anomalía QA/QC a mostrar"
            options={[
              'Todas las anomalías QA/QC',
              'Verificación entre coordenada de Boca de Pozo y Landing',
              'Verificación de Coordenadas en Y',
              'Posibles anomalías en EUR',
            ]}
            selected={['Todas las anomalías QA/QC']}
            onChange={() => { }}
          />
        </Expander>
      </aside>
    </>
  );
};
