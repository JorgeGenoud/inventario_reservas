import React, { useEffect, useMemo, useState } from 'react';
import {
  CategoryMode,
  ColorMode,
  LabelMode,
  MOCK_WELLS,
  MarcoType,
  WellRecord,
  getWellCategory,
} from './data/mockData';
import {
  InventoryKpisDto,
  PaCompareResponseDto,
  QaqcResponseDto,
  ResRecResponseDto,
  TecnicosResponseDto,
  TypeWellCurveDto,
  buildMultiFilterDto,
  mapEnrichedDtoToWellRecords,
  mastersApi,
} from './api/mastersApi';
import {
  EMPTY_FILTERS,
  FilterState,
  MapConfigState,
  Sidebar,
} from './components/Sidebar';
import { MapeoTab } from './components/tabs/MapeoTab';
import { PozosTipoTab } from './components/tabs/PozosTipoTab';
import { ResRecTab } from './components/tabs/ResRecTab';
import { TecnicosTab } from './components/tabs/TecnicosTab';
import { LoadingProgressBar } from './components/ui/LoadingProgressBar';
import MapIcon from '@mui/icons-material/Map';
import ShowChartIcon from '@mui/icons-material/ShowChart';
import AssessmentIcon from '@mui/icons-material/Assessment';
import EngineeringIcon from '@mui/icons-material/Engineering';

type MainTab =
  | 'Mapeo de Inventario'
  | 'Pozos Tipo'
  | 'Volumenes RES-REC'
  | 'Volumenes TÉCNICOS';

function getInitialMarco(): MarcoType {
  try {
    if (typeof window !== 'undefined' && window.location) {
      const params = new URLSearchParams(window.location.search);
      const urlMarco = params.get('marco')?.trim().toUpperCase();
      if (urlMarco === 'SEC' || urlMarco === 'PRMS') {
        return urlMarco as MarcoType;
      }
    }
  } catch {
    // Ignore URL errors
  }
  return 'PRMS';
}

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [advancedVersions, setAdvancedVersions] = useState(false);

  const [marco, setMarcoState] = useState<MarcoType>(getInitialMarco);
  const [categoryMode, setCategoryMode] = useState<CategoryMode>('NUEVA');
  const [colorMode, setColorMode] = useState<ColorMode>('CAT_RES');
  const [labelMode, setLabelMode] = useState<LabelMode>('NINGUNA');

  const handleMarcoChange = (next: MarcoType) => {
    setMarcoState(next);
    try {
      if (typeof window !== 'undefined' && window.location) {
        const url = new URL(window.location.href);
        if (url.searchParams.get('marco') !== next) {
          url.searchParams.set('marco', next);
          window.history.replaceState({}, '', url.toString());
        }
      }
    } catch {
      // Ignore URL errors
    }
  };

  useEffect(() => {
    const onPopState = () => {
      setMarcoState(getInitialMarco());
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  const [draftFilters, setDraftFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState<FilterState>(EMPTY_FILTERS);
  const [soloConCambio, setSoloConCambio] = useState(false);
  const [resaltarCambios, setResaltarCambios] = useState(false);

  const [qaqcResaltarMapa, setQaqcResaltarMapa] = useState(false);
  const [qaqcSoloMapa, setQaqcSoloMapa] = useState(false);
  const [activityLabelMode, setActivityLabelMode] = useState('Total por año');
  const [activityLabelPosition, setActivityLabelPosition] = useState('Dentro');
  const [activityLabelOrientation, setActivityLabelOrientation] = useState('Horizontal');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  // Loading Progress Bar State
  const [loadingData, setLoadingData] = useState<boolean>(true);
  const [loadProgress, setLoadProgress] = useState<number>(15);
  const [loadingStage, setLoadingStage] = useState<string>('Consultando inventario de pozos...');

  const [mainTab, setMainTab] = useState<MainTab>('Mapeo de Inventario');

  // Live Backend State (Hexagonal + Polars API)
  const [backendConnected, setBackendConnected] = useState(false);
  const [liveWells, setLiveWells] = useState<WellRecord[] | null>(null);
  const [liveKpis, setLiveKpis] = useState<InventoryKpisDto | null>(null);
  const [liveOptions, setLiveOptions] = useState<Record<keyof FilterState, string[]> | null>(null);
  const [liveCurves, setLiveCurves] = useState<TypeWellCurveDto[] | null>(null);
  const [liveResRec, setLiveResRec] = useState<ResRecResponseDto | null>(null);
  const [liveTecnicos, setLiveTecnicos] = useState<TecnicosResponseDto | null>(null);
  const [liveQaqc, setLiveQaqc] = useState<QaqcResponseDto | null>(null);
  const [livePaCompare, setLivePaCompare] = useState<PaCompareResponseDto | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  const [mapConfig, setMapConfig] = useState<MapConfigState>({
    labelSize: 10,
    labelDensity: 4,
    labelOrientation: 'Horizontal',
    labelPosition: 'Arriba',
    showSideLegend: true,
    legendTableMode: 'Simple',
    showPolygon: true,
    showGrid: true,
    geometryMode: 'Todo completo',
    lineWidthMultiplier: 1.5,
    paddingMeters: 1000,
    showAreaPolygonsKmz: false,
    showNeighborAdrNames: false,
    showFluidosPolygonsKmz: false,
    showRpGsZonaAKmz: false,
    showRpGsZonaBKmz: false,
    showRpGsZonaCKmz: false,
    showRpOilCoiZonaAKmz: false,
    showRpOilCoiZonaBKmz: false,
    showRpOilCoiZonaCKmz: false,
    showRpOilRestoZonaAKmz: false,
    showRpOilRestoZonaBKmz: false,
    showRpOilRestoZonaCKmz: false,
    showLandingPoints: false,
    groupLabelMode: 'Ninguna',
    groupLabelPosition: 'Centro',
    groupLabelDistance: 220,
    highlightGroupLabel: false,
    groupLabelStyle: 'Destacado (nuevo)',
    kmzDetail: 1000,
    kmzLineWidth: 1.0,
    kmzEpsg: 'EPSG:22182',
  });

  const activeFilterDto = useMemo(
    () => buildMultiFilterDto(appliedFilters, marco, categoryMode, soloConCambio),
    [appliedFilters, marco, categoryMode, soloConCambio]
  );

  useEffect(() => {
    let mounted = true;
    mastersApi
      .getFilterOptions(marco, categoryMode)
      .then((res) => {
        if (!mounted) return;
        setBackendConnected(true);
        setLiveOptions({
          hub: res.options.hub,
          tipoArea: res.options.tipo_area,
          adr: res.options.adr,
          area: res.options.area,
          fluido: res.options.fluido,
          archivoFuente: res.options.archivo_fuente,
          tipoInventario: res.options.tipo_inventario,
          umrId: res.options.umr_id,
          trimestre: res.options.trimestre,
          nivel: res.options.nivel,
          poti: res.options.poti,
          categoria: res.options.categoria,
          pad: res.options.pad,
          pozo: res.options.pozo,
          anio: res.options.anio,
          zona: res.options.zona,
          cambio: res.options.cambio,
        });
      })
      .catch(() => {
        if (!mounted) return;
        setBackendConnected(false);
      });
    return () => {
      mounted = false;
    };
  }, [marco, categoryMode, refreshTick]);

  useEffect(() => {
    let mounted = true;
    setLoadingData(true);
    setLoadProgress(15);
    setLoadingStage('Consultando inventario de pozos...');

    const totalEndpoints = 6;
    let completed = 0;
    const notifyStep = (stepName: string) => {
      if (!mounted) return;
      completed += 1;
      const pct = Math.min(95, Math.round(15 + (completed / totalEndpoints) * 80));
      setLoadProgress(pct);
      setLoadingStage(stepName);
      if (completed >= totalEndpoints) {
        setLoadProgress(100);
        setLoadingStage('Datos listos para visualización');
        setTimeout(() => {
          if (mounted) setLoadingData(false);
        }, 350);
      }
    };

    mastersApi
      .getEnrichedInventory(activeFilterDto)
      .then((res) => {
        if (!mounted) return;
        setBackendConnected(true);
        setLiveKpis(res.kpis);
        const mapped = mapEnrichedDtoToWellRecords(res.wells);
        setLiveWells(mapped.wells);
        notifyStep('Inventario cargado');
      })
      .catch(() => {
        if (!mounted) return;
        setLiveWells(null);
        setLiveKpis(null);
        notifyStep('Inventario offline');
      });

    mastersApi
      .getQaqc(activeFilterDto)
      .then((r) => mounted && setLiveQaqc(r))
      .catch(() => {})
      .finally(() => notifyStep('QA/QC listo'));

    mastersApi
      .getPaCompare(activeFilterDto)
      .then((r) => mounted && setLivePaCompare(r))
      .catch(() => {})
      .finally(() => notifyStep('Comparativa PA lista'));

    mastersApi
      .getTypeWellCurves(activeFilterDto)
      .then((r) => mounted && setLiveCurves(r.curves))
      .catch(() => {})
      .finally(() => notifyStep('Curvas tipo listas'));

    mastersApi
      .getResRec(activeFilterDto)
      .then((r) => mounted && setLiveResRec(r))
      .catch(() => {})
      .finally(() => notifyStep('Volúmenes RES-REC listos'));

    mastersApi
      .getTecnicos(activeFilterDto)
      .then((r) => mounted && setLiveTecnicos(r))
      .catch(() => {})
      .finally(() => notifyStep('Volúmenes Técnicos listos'));

    return () => {
      mounted = false;
    };
  }, [activeFilterDto, refreshTick]);

  const filterOptions = useMemo<Record<keyof FilterState, string[]>>(() => {
    if (liveOptions) return liveOptions;
    const uniq = (arr: string[]) => Array.from(new Set(arr)).sort();
    return {
      hub: uniq(MOCK_WELLS.map((w) => w.hub)),
      tipoArea: uniq(MOCK_WELLS.map((w) => w.tipoArea)),
      adr: uniq(MOCK_WELLS.map((w) => w.adr)),
      area: uniq(MOCK_WELLS.map((w) => w.area)),
      fluido: uniq(MOCK_WELLS.map((w) => w.fluido)),
      archivoFuente: uniq(MOCK_WELLS.map((w) => w.archivoFuente)),
      tipoInventario: uniq(MOCK_WELLS.map((w) => w.tipoInventario)),
      umrId: uniq(MOCK_WELLS.map((w) => w.umrId)),
      trimestre: uniq(MOCK_WELLS.map((w) => w.trimestre)),
      nivel: uniq(MOCK_WELLS.map((w) => w.nivel)),
      poti: uniq(MOCK_WELLS.map((w) => w.poti)),
      categoria: uniq(MOCK_WELLS.map((w) => getWellCategory(w, marco, categoryMode))),
      pad: uniq(MOCK_WELLS.map((w) => w.pad)),
      pozo: uniq(MOCK_WELLS.map((w) => w.pozoDbu)),
      anio: uniq(MOCK_WELLS.map((w) => String(w.anio))),
      zona: uniq(MOCK_WELLS.map((w) => w.zona)),
      cambio: uniq(MOCK_WELLS.map((w) => w.cambioCategoria)),
    };
  }, [marco, categoryMode, liveOptions]);

  const filteredWells = useMemo(() => {
    if (liveWells) return liveWells;
    const match = (selected: string[], value: string) =>
      selected.length === 0 || selected.includes(value);

    return MOCK_WELLS.filter((w) => {
      if (soloConCambio && w.cambioCategoria === 'Sin cambio') return false;
      return (
        match(appliedFilters.hub, w.hub) &&
        match(appliedFilters.tipoArea, w.tipoArea) &&
        match(appliedFilters.adr, w.adr) &&
        match(appliedFilters.area, w.area) &&
        match(appliedFilters.fluido, w.fluido) &&
        match(appliedFilters.archivoFuente, w.archivoFuente) &&
        match(appliedFilters.tipoInventario, w.tipoInventario) &&
        match(appliedFilters.umrId, w.umrId) &&
        match(appliedFilters.trimestre, w.trimestre) &&
        match(appliedFilters.nivel, w.nivel) &&
        match(appliedFilters.poti, w.poti) &&
        match(appliedFilters.categoria, getWellCategory(w, marco, categoryMode)) &&
        match(appliedFilters.pad, w.pad) &&
        match(appliedFilters.pozo, w.pozoDbu) &&
        match(appliedFilters.anio, String(w.anio)) &&
        match(appliedFilters.zona, w.zona) &&
        match(appliedFilters.cambio, w.cambioCategoria)
      );
    });
  }, [appliedFilters, soloConCambio, marco, categoryMode, liveWells]);

  const handleClearFilters = () => {
    setDraftFilters(EMPTY_FILTERS);
    setAppliedFilters(EMPTY_FILTERS);
    setSoloConCambio(false);
    setResaltarCambios(false);
  };

  const handleApplyFilters = () => {
    setAppliedFilters(draftFilters);
  };

  const notify = (msg: string) => {
    setStatusMessage(msg);
    setTimeout(() => setStatusMessage(null), 3200);
  };

  const handleUploadInventoryFile = async (file: File) => {
    try {
      notify(`Subiendo y procesando ${file.name} con Polars + Parquet...`);
      const res = await mastersApi.uploadInventoryExcel(file);
      notify(`Cargado ${res.filename}: ${res.rows_loaded} pozos (Long Prom: ${res.kpis_polars.longitud_promedio_ponderada} m)`);
      setRefreshTick((t) => t + 1);
    } catch {
      notify(`Backend offline: no se pudo subir ${file.name}`);
    }
  };

  return (
    <div className="st-app">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        advancedVersions={advancedVersions}
        onToggleAdvancedVersions={setAdvancedVersions}
        marco={marco}
        onChangeMarco={handleMarcoChange}
        categoryMode={categoryMode}
        onChangeCategoryMode={setCategoryMode}
        colorMode={colorMode}
        onChangeColorMode={setColorMode}
        labelMode={labelMode}
        onChangeLabelMode={setLabelMode}
        filters={draftFilters}
        onChangeFilters={setDraftFilters}
        onClearFilters={handleClearFilters}
        onApplyFilters={handleApplyFilters}
        filterOptions={filterOptions}
        soloConCambio={soloConCambio}
        onChangeSoloConCambio={setSoloConCambio}
        resaltarCambios={resaltarCambios}
        onChangeResaltarCambios={setResaltarCambios}
        mapConfig={mapConfig}
        onChangeMapConfig={setMapConfig}
        activityLabelMode={activityLabelMode}
        onChangeActivityLabelMode={setActivityLabelMode}
        activityLabelPosition={activityLabelPosition}
        onChangeActivityLabelPosition={setActivityLabelPosition}
        activityLabelOrientation={activityLabelOrientation}
        onChangeActivityLabelOrientation={setActivityLabelOrientation}
        qaqcResaltarMapa={qaqcResaltarMapa}
        onChangeQaqcResaltarMapa={setQaqcResaltarMapa}
        qaqcSoloMapa={qaqcSoloMapa}
        onChangeQaqcSoloMapa={setQaqcSoloMapa}
        onNotifyAction={notify}
        onUploadInventoryFile={handleUploadInventoryFile}
      />

      <main className="st-main">
        {statusMessage && (
          <div className="st-header-bar">
            <div className="st-status-widget">✓ {statusMessage}</div>
          </div>
        )}

        {/* Barra de progreso de carga de datos para vistas */}
        <LoadingProgressBar
          loading={loadingData}
          progress={loadProgress}
          stage={loadingStage}
        />

        <div className="ypf-brand-header">
          <div className="ypf-brand-title-wrap">
            <img
              src="/brand/YPF-sin-fondo.svg"
              alt="YPF"
              style={{ height: 32, width: 'auto', display: 'block' }}
            />
            <div style={{ borderLeft: '2px solid #7FD4FA', paddingLeft: '0.85rem' }}>
              <h1 className="st-title">🗺️ Mapa de Inventario ({marco})</h1>
              <p className="st-caption" style={{ margin: '0.15rem 0 0 0' }}>
                Frontend React · Paleta YPF Celeste &amp; DIN/Open Sans ·{' '}
                {backendConnected ? '🟢 Conectado a FastAPI Hexagonal + Polars (/api/v1/masters/*)' : '⚪ Modo Demo Offline (mockData.ts)'}
              </p>
            </div>
          </div>
          <img
            src="/brand/Perforacion.svg"
            alt="Operaciones YPF"
            style={{ height: 34, width: 'auto', opacity: 0.85 }}
          />
        </div>

        {advancedVersions && (
          <div className="st-alert warning-historical">
            ⚠️ <b>MODO HISTÓRICO / SE ESTÁN VISUALIZANDO DATOS DE TRIMESTRES O AÑOS ANTERIORES</b>
            <br />
            <b>Inventario:</b> 2025 / 3Q25 · <b>Agrupa Pozos:</b> ACTUAL · <b>RES-REC:</b> ACTUAL
            <br />
            <span style={{ fontSize: '0.84rem', fontWeight: 500 }}>
              Verificá las versiones antes de interpretar o exportar resultados.
            </span>
          </div>
        )}

        {/* 4 Main Tabs */}
        <div className="st-tabs-list">
          {(
            [
              { id: 'Mapeo de Inventario' as MainTab, label: 'Mapeo de Inventario', icon: <MapIcon sx={{ fontSize: '1.15rem' }} /> },
              { id: 'Pozos Tipo' as MainTab, label: 'Pozos Tipo', icon: <ShowChartIcon sx={{ fontSize: '1.15rem' }} /> },
              { id: 'Volumenes RES-REC' as MainTab, label: 'Volumenes RES-REC', icon: <AssessmentIcon sx={{ fontSize: '1.15rem' }} /> },
              { id: 'Volumenes TÉCNICOS' as MainTab, label: 'Volumenes TÉCNICOS', icon: <EngineeringIcon sx={{ fontSize: '1.15rem' }} /> },
            ]
          ).map((t) => (
            <button
              key={t.id}
              type="button"
              className={`st-tab-btn ${mainTab === t.id ? 'active' : ''}`}
              onClick={() => setMainTab(t.id)}
            >
              {t.icon}
              <span>{t.label}</span>
            </button>
          ))}
        </div>

        {mainTab === 'Mapeo de Inventario' && (
          <MapeoTab
            wells={filteredWells}
            marco={marco}
            categoryMode={categoryMode}
            colorMode={colorMode}
            labelMode={labelMode}
            mapConfig={mapConfig}
            onChangeMapConfig={setMapConfig}
            qaqcResaltarMapa={qaqcResaltarMapa}
            qaqcSoloMapa={qaqcSoloMapa}
            activityLabelMode={activityLabelMode}
            activityLabelPosition={activityLabelPosition}
            activityLabelOrientation={activityLabelOrientation}
            activeFilterDto={activeFilterDto}
            liveKpis={liveKpis}
            liveQaqc={liveQaqc}
            livePaCompare={livePaCompare}
            onNotifyAction={notify}
          />
        )}

        {mainTab === 'Pozos Tipo' && <PozosTipoTab wells={filteredWells} liveCurves={liveCurves} />}
        {mainTab === 'Volumenes RES-REC' && <ResRecTab wells={filteredWells} marco={marco} liveResRec={liveResRec} />}
        {mainTab === 'Volumenes TÉCNICOS' && <TecnicosTab wells={filteredWells} marco={marco} liveTecnicos={liveTecnicos} />}
      </main>
    </div>
  );
}
