import React, { Suspense, lazy, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Alert, Button } from '@mui/material';
import {
  ApiError,
  createNetworkError,
  isApiError,
} from '@mapeo/shared';
import { WellRecord } from './data/mockData';
import { connectivityMonitor, invalidateMastersHttpCache } from './api/httpClient';
import { HeaderBackendStatus } from './components/ui/HeaderBackendStatus';
import { MapeoTabs } from './components/ui/StreamlitWidgets';
import { SectionErrorBoundary } from './components/ui/SectionErrorBoundary';
import {
  ClassificationSummaryResponseDto,
  GeoBounds,
  InventoryKpisDto,
  KmzPlacemarkDto,
  LegendsAndBalanceResponseDto,
  PaCompareResponseDto,
  QaqcResponseDto,
  ResRecResponseDto,
  TecnicosResponseDto,
  TypeWellCurveDto,
  VersionsResponseDto,
  WellEurGorAnalyticsResponseDto,
  buildMultiFilterDto,
  buildSourceVersionsContext,
  mapEnrichedDtoToWellRecords,
  mastersApi,
  parseSelectedVersionOption,
} from './api/mastersApi';
import {
  EMPTY_FILTERS,
  FilterState,
  MapConfigState,
  Sidebar,
  computeAllDynamicFilterOptions,
  hasActiveFilters,
} from './components/Sidebar';
import { MapeoTab } from './components/tabs/MapeoTab';

const PozosTipoTab = lazy(() =>
  import('./components/tabs/PozosTipoTab').then((m) => ({ default: m.PozosTipoTab }))
);
const ResRecTab = lazy(() =>
  import('./components/tabs/ResRecTab').then((m) => ({ default: m.ResRecTab }))
);
const TecnicosTab = lazy(() =>
  import('./components/tabs/TecnicosTab').then((m) => ({ default: m.TecnicosTab }))
);
import { useSelectorAndFilters } from './hooks/useSelectorAndFilters';
import { useAsyncFileIngestion } from './hooks/useAsyncFileIngestion';
import { AsyncJobsProgressTray } from './components/ui/AsyncJobsProgressTray';
import { LoadingProgressBar } from './components/ui/LoadingProgressBar';

type MainTab =
  | 'Mapeo de Inventario'
  | 'Pozos Tipo'
  | 'Volumenes RES-REC'
  | 'Volumenes TÉCNICOS';

class AppErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { error: Error | null }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error: Error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <div
          style={{
            padding: '2rem',
            fontFamily: 'sans-serif',
            maxWidth: '50rem',
            margin: '2rem auto',
            border: '2px solid #B91C1C',
            borderRadius: '0.5rem',
            background: '#FEF2F2',
            color: '#7F1D1D',
          }}
        >
          <h2 style={{ marginTop: 0 }}>⚠️ Error en tiempo de ejecución (React)</h2>
          <pre
            style={{
              whiteSpace: 'pre-wrap',
              fontSize: '0.85rem',
              background: '#FFFFFF',
              padding: '1rem',
              borderRadius: '0.375rem',
              border: '1px solid #FCA5A5',
            }}
          >
            {this.state.error.message}
            {'\n\n'}
            {this.state.error.stack}
          </pre>
          <button
            type="button"
            onClick={() => this.setState({ error: null })}
            style={{ padding: '0.5rem 1rem', cursor: 'pointer', fontWeight: 700 }}
          >
            Reintentar
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export default function App() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [advancedVersions, setAdvancedVersions] = useState(false);
  const [draftMode, setDraftMode] = useState(false);

  const {
    marco,
    categoryMode,
    colorMode,
    labelMode,
    draftFilters,
    appliedFilters,
    soloConCambio,
    resaltarCambios,
    setMarco,
    setCategoryMode,
    setColorMode,
    setLabelMode,
    setDraftFilters,
    applyFilters: handleApplyFilters,
    clearFilters: handleClearFilters,
    setSoloConCambio,
    setResaltarCambios,
  } = useSelectorAndFilters();

  const [qaqcResaltarMapa, setQaqcResaltarMapa] = useState(false);
  const [qaqcSoloMapa, setQaqcSoloMapa] = useState(false);
  const [qaqcTiposMapa, setQaqcTiposMapa] = useState<string[]>(['Todas las anomalías QA/QC']);
  const [activityLabelMode, setActivityLabelMode] = useState('Total por año');
  const [activityLabelPosition, setActivityLabelPosition] = useState('Dentro');
  const [activityLabelDirection, setActivityLabelDirection] = useState('Horizontal');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [versionsData, setVersionsData] = useState<VersionsResponseDto | null>(null);
  const [selectedVersions, setSelectedVersions] = useState<Record<string, string>>({
    Inventario: 'ACTUAL',
    'Agrupa Pozos': 'ACTUAL',
    'RES-REC': 'ACTUAL',
  });
  const [liveEurAnalytics, setLiveEurAnalytics] = useState<WellEurGorAnalyticsResponseDto | null>(null);

  // Estado persistente entre pestañas (equivalente a st.session_state)
  const [prevGeometryMode, setPrevGeometryMode] = useState<MapConfigState['geometryMode']>('Todo completo');
  const [paOverlayActive, setPaOverlayActive] = useState<boolean>(false);
  const [calcPa, setCalcPa] = useState<boolean>(false);
  const [calcGunBarrel, setCalcGunBarrel] = useState<boolean>(false);
  const [locatorWells, setLocatorWells] = useState<string[]>([]);
  const [locatorPads, setLocatorPads] = useState<string[]>([]);
  const [zoomOnLocate, setZoomOnLocate] = useState<boolean>(false);

  const [mainTab, setMainTab] = useState<MainTab>('Mapeo de Inventario');

  // Live Backend State (Hexagonal + Polars API)
  const [queryError, setQueryError] = useState<ApiError | null>(null);
  const [loadingInventory, setLoadingInventory] = useState(true);
  const [loadProgress, setLoadProgress] = useState<number>(15);
  const [loadingStage, setLoadingStage] = useState<string>('Consultando inventario de pozos...');
  const [liveWells, setLiveWells] = useState<WellRecord[]>([]);
  const [baseWells, setBaseWells] = useState<WellRecord[]>([]);
  const [liveKpis, setLiveKpis] = useState<InventoryKpisDto | null>(null);
  const [liveGeoBounds, setLiveGeoBounds] = useState<GeoBounds | null>(null);
  const [liveKmzPolygons, setLiveKmzPolygons] = useState<KmzPlacemarkDto[] | null>(null);
  const [liveFluidosPolygons, setLiveFluidosPolygons] = useState<KmzPlacemarkDto[] | null>(null);
  const [uncertaintyKmzMap, setUncertaintyKmzMap] = useState<Record<string, KmzPlacemarkDto[]>>({});
  const [liveOptions, setLiveOptions] = useState<Record<keyof FilterState, string[]> | null>(null);
  const [liveCurves, setLiveCurves] = useState<TypeWellCurveDto[] | null>(null);
  const [liveResRec, setLiveResRec] = useState<ResRecResponseDto | null>(null);
  const [liveTecnicos, setLiveTecnicos] = useState<TecnicosResponseDto | null>(null);
  const [liveQaqc, setLiveQaqc] = useState<QaqcResponseDto | null>(null);
  const [livePaCompare, setLivePaCompare] = useState<PaCompareResponseDto | null>(null);
  const [liveClassification, setLiveClassification] = useState<ClassificationSummaryResponseDto | null>(null);
  const [liveBalance, setLiveBalance] = useState<LegendsAndBalanceResponseDto | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);

  const [mapConfig, setMapConfig] = useState<MapConfigState>({
    labelSize: 10,
    labelDensity: 4,
    labelOrientation: 'Horizontal',
    labelPosition: 'Arriba',
    showSideLegend: true,
    legendTableMode: 'Simple',
    showPolygon: false,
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
    groupLabelMode: 'AdR',
    groupLabelStyle: 'Destacado (nuevo)',
    kmzDetail: 1000,
    kmzLineWidth: 1.0,
    kmzEpsg: 'EPSG:22182',
  });

  const versionsContext = useMemo(
    () => buildSourceVersionsContext(selectedVersions, advancedVersions, draftMode),
    [selectedVersions, advancedVersions, draftMode]
  );

  const sourceContextSignature = useMemo(
    () => JSON.stringify(versionsContext ?? 'ACTUAL'),
    [versionsContext]
  );
  const prevSourceContextRef = useRef<string>(sourceContextSignature);

  useEffect(() => {
    if (prevSourceContextRef.current !== sourceContextSignature) {
      prevSourceContextRef.current = sourceContextSignature;
      handleClearFilters();
    }
  }, [sourceContextSignature, handleClearFilters]);

  const handleToggleAdvancedVersions = (next: boolean) => {
    setAdvancedVersions(next);
    if (!next) {
      setDraftMode(false);
      setSelectedVersions({
        Inventario: 'ACTUAL',
        'Agrupa Pozos': 'ACTUAL',
        'RES-REC': 'ACTUAL',
      });
    }
  };

  const activeFilterDto = useMemo(
    () => buildMultiFilterDto(appliedFilters, marco, categoryMode, soloConCambio, 'P50', null, null, versionsContext),
    [appliedFilters, marco, categoryMode, soloConCambio, versionsContext]
  );

  useEffect(() => {
    let mounted = true;
    const invVer = advancedVersions
      ? (draftMode ? { mode: 'DRAFT' as const } : parseSelectedVersionOption(selectedVersions['Inventario']))
      : undefined;
    mastersApi
      .getFilterOptions(marco, categoryMode, invVer)
      .then((res) => {
        if (!mounted) return;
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
      .catch((err) => {
        if (!mounted) return;
        if (err instanceof Error && err.name === 'AbortError') return;
      });
    return () => {
      mounted = false;
    };
  }, [marco, categoryMode, advancedVersions, draftMode, selectedVersions, refreshTick]);

  useEffect(() => {
    let mounted = true;
    const invVer = parseSelectedVersionOption(selectedVersions['Inventario']);
    const agVer = parseSelectedVersionOption(selectedVersions['Agrupa Pozos']);
    const rrVer = parseSelectedVersionOption(selectedVersions['RES-REC']);
    mastersApi
      .getVersions(
        advancedVersions
          ? draftMode
            ? {
                inventory_mode: 'DRAFT',
                agrupa_mode: 'DRAFT',
                resrec_mode: 'DRAFT',
              }
            : {
                inventory_mode: invVer.mode,
                inventory_year: invVer.year ?? undefined,
                inventory_version: invVer.version ?? undefined,
                agrupa_mode: agVer.mode,
                agrupa_year: agVer.year ?? undefined,
                agrupa_version: agVer.version ?? undefined,
                resrec_mode: rrVer.mode,
                resrec_year: rrVer.year ?? undefined,
                resrec_version: rrVer.version ?? undefined,
              }
          : undefined
      )
      .then((v) => mounted && setVersionsData(v))
      .catch((err) => {
        if (mounted) reportPartialError('Versiones de maestros', err);
      });
    return () => {
      mounted = false;
    };
  }, [advancedVersions, draftMode, selectedVersions, refreshTick]);

  const [partialWarnings, setPartialWarnings] = useState<string[]>([]);
  const reportPartialError = useCallback((source: string, err: unknown) => {
    if (err instanceof Error && err.name === 'AbortError') return;
    const msg = err instanceof Error ? err.message : 'Error de red';
    const entry = `${source}: ${msg}`;
    setPartialWarnings((prev) => (prev.includes(entry) ? prev : [...prev, entry]));
  }, []);

  useEffect(() => {
    setPartialWarnings([]);
  }, [activeFilterDto, mainTab, refreshTick]);

  // Carga núcleo desacoplada (ADR-038): renderiza el mapa apenas llega /inventory/enriched
  // sin bloquearse esperando /well-eur-gor-analytics (que se resuelve en segundo plano).
  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();
    setLoadingInventory(true);
    setLoadProgress(20);
    setLoadingStage('Consultando inventario de pozos...');
    setQueryError(null);

    const applyEurToWells = (
      wells: WellRecord[],
      eurMap: Map<string, { eur_oil_kbbl: number; eur_gas_mm3: number }>
    ): WellRecord[] =>
      wells.map((w) => {
        const hit = eurMap.get(w.pozoDbu.trim().toUpperCase());
        if (!hit) return w;
        return { ...w, eurOilKbbl: hit.eur_oil_kbbl, eurGasMm3: hit.eur_gas_mm3 };
      });

    let eurMapReady: Map<string, { eur_oil_kbbl: number; eur_gas_mm3: number }> | null = null;
    let inventoryLoaded = false;

    mastersApi
      .getEnrichedInventory(activeFilterDto, controller.signal)
      .then((res) => {
        if (!mounted || controller.signal.aborted) return;
        inventoryLoaded = true;
        setQueryError(null);
        setLiveKpis(res.kpis);
        const mapped = mapEnrichedDtoToWellRecords(
          Array.isArray(res?.wells) ? res.wells : [],
          eurMapReady ?? undefined
        );
        setLiveWells(mapped.wells);
        setLiveGeoBounds(mapped.bounds);
        if (!hasActiveFilters(appliedFilters) && !soloConCambio) {
          setBaseWells(mapped.wells);
        }
        setLoadProgress(100);
        setLoadingStage('Datos listos para visualización');
        setLoadingInventory(false);
      })
      .catch((err) => {
        if (!mounted || controller.signal.aborted || (err instanceof Error && err.name === 'AbortError')) return;
        const apiErr = isApiError(err)
          ? err
          : createNetworkError(
              '/masters/inventory/enriched',
              err instanceof Error ? err.message : 'Error consultando inventario'
            );
        setQueryError(apiErr);
        setLiveWells([]);
        setLiveKpis(null);
        setLiveGeoBounds(null);
        setLoadingInventory(false);
      });

    mastersApi
      .getWellEurGorAnalytics(activeFilterDto, controller.signal)
      .then((eurRes) => {
        if (!mounted || controller.signal.aborted || !eurRes) return;
        setLiveEurAnalytics(eurRes);
        const eurMap = new Map<string, { eur_oil_kbbl: number; eur_gas_mm3: number }>();
        if (Array.isArray(eurRes.wells_eur)) {
          for (const item of eurRes.wells_eur) {
            if (!item?.pozo_dbu) continue;
            eurMap.set(String(item.pozo_dbu).trim().toUpperCase(), {
              eur_oil_kbbl: Number(item.eur_oil_kbbl ?? 0),
              eur_gas_mm3: Number(item.eur_gas_mm3 ?? 0),
            });
          }
        }
        eurMapReady = eurMap;
        if (inventoryLoaded && eurMap.size > 0) {
          setLiveWells((prev) => applyEurToWells(prev, eurMap));
          if (!hasActiveFilters(appliedFilters) && !soloConCambio) {
            setBaseWells((prev) => applyEurToWells(prev, eurMap));
          }
        }
      })
      .catch((err) => {
        if (mounted && !controller.signal.aborted) reportPartialError('Analítica EUR/GOR', err);
      });

    return () => {
      mounted = false;
      controller.abort();
    };
  }, [activeFilterDto, refreshTick, reportPartialError]);

  // Carga lazy exclusiva para la pestaña activa `mainTab` (evita fan-out de 7+ requests)
  useEffect(() => {
    let mounted = true;
    const controller = new AbortController();

    if (mainTab === 'Mapeo de Inventario') {
      mastersApi
        .getQaqc(activeFilterDto, controller.signal)
        .then((r) => mounted && !controller.signal.aborted && setLiveQaqc(r))
        .catch((err) => mounted && !controller.signal.aborted && reportPartialError('Auditoría QA/QC', err));
      mastersApi
        .getPaCompare(activeFilterDto, controller.signal)
        .then((r) => mounted && !controller.signal.aborted && setLivePaCompare(r))
        .catch((err) => mounted && !controller.signal.aborted && reportPartialError('Comparativa PA', err));
      mastersApi
        .getClassificationSummary(activeFilterDto, controller.signal)
        .then((r) => mounted && !controller.signal.aborted && setLiveClassification(r))
        .catch((err) => mounted && !controller.signal.aborted && reportPartialError('Resumen de clasificación', err));
    } else if (mainTab === 'Pozos Tipo') {
      mastersApi
        .getTypeWellCurves(activeFilterDto, controller.signal)
        .then((r) => mounted && !controller.signal.aborted && setLiveCurves(r.curves))
        .catch((err) => mounted && !controller.signal.aborted && reportPartialError('Curvas Pozos Tipo', err));
    } else if (mainTab === 'Volumenes RES-REC') {
      mastersApi
        .getResRec(activeFilterDto, controller.signal)
        .then((r) => mounted && !controller.signal.aborted && setLiveResRec(r))
        .catch((err) => mounted && !controller.signal.aborted && reportPartialError('Balances RES-REC', err));
    }
    // Nota: 'Volumenes TÉCNICOS' gestiona su propia consulta en TecnicosTab (sin doble fetch).

    return () => {
      mounted = false;
      controller.abort();
    };
  }, [mainTab, activeFilterDto, refreshTick, reportPartialError]);

  // Leyendas y Balance Previa x Nueva: efecto dedicado reactivo a colorMode y pestaña Mapeo
  useEffect(() => {
    if (mainTab !== 'Mapeo de Inventario') return;
    let mounted = true;
    const controller = new AbortController();
    mastersApi
      .getLegendsAndBalance(activeFilterDto, colorMode, controller.signal)
      .then((r) => {
        if (mounted && !controller.signal.aborted) setLiveBalance(r);
      })
      .catch((err) => {
        if (mounted && !controller.signal.aborted) reportPartialError('Leyendas y Balance', err);
      });
    return () => {
      mounted = false;
      controller.abort();
    };
  }, [mainTab, activeFilterDto, colorMode, refreshTick, reportPartialError]);

  // Parámetros KMZ con debounce (300 ms) para evitar ráfagas al mover el slider o escribir EPSG
  const [kmzQueryParams, setKmzQueryParams] = useState<{ maxPoints: number; targetEpsg: string }>({
    maxPoints: 1000,
    targetEpsg: 'EPSG:22182',
  });

  useEffect(() => {
    const nextMax = Math.max(100, Math.min(20000, Math.round(mapConfig.kmzDetail ?? 1000)));
    const nextEpsg = (mapConfig.kmzEpsg ?? 'EPSG:22182').trim() || 'EPSG:22182';
    const timer = window.setTimeout(() => {
      setKmzQueryParams((prev) => {
        if (prev.maxPoints === nextMax && prev.targetEpsg === nextEpsg) return prev;
        return { maxPoints: nextMax, targetEpsg: nextEpsg };
      });
    }, 300);
    return () => window.clearTimeout(timer);
  }, [mapConfig.kmzDetail, mapConfig.kmzEpsg]);

  const loadedUncertaintyKmzRef = useRef<Set<string>>(new Set());

  // Invalidar caché local de capas KMZ al cambiar detalle, EPSG o al refrescar datos
  useEffect(() => {
    loadedUncertaintyKmzRef.current.clear();
    setLiveKmzPolygons(null);
    setLiveFluidosPolygons(null);
    setUncertaintyKmzMap({});
  }, [kmzQueryParams.maxPoints, kmzQueryParams.targetEpsg, refreshTick]);

  // KMZ estáticos (AREAS.kmz / FLUIDOS.kmz): carga bajo demanda (paridad con Streamlit)
  useEffect(() => {
    const needAreasKmz = mapConfig.showAreaPolygonsKmz || mapConfig.showNeighborAdrNames;
    if (!needAreasKmz || liveKmzPolygons !== null) return;
    let mounted = true;
    mastersApi
      .getKmzLayers('AREAS.kmz', true, true, kmzQueryParams.maxPoints, kmzQueryParams.targetEpsg)
      .then((r) => mounted && setLiveKmzPolygons(r.placemarks))
      .catch((err) => mounted && reportPartialError('Capa KMZ Áreas', err));
    return () => {
      mounted = false;
    };
  }, [
    mapConfig.showAreaPolygonsKmz,
    mapConfig.showNeighborAdrNames,
    liveKmzPolygons,
    kmzQueryParams.maxPoints,
    kmzQueryParams.targetEpsg,
    reportPartialError,
  ]);

  useEffect(() => {
    if (!mapConfig.showFluidosPolygonsKmz || liveFluidosPolygons !== null) return;
    let mounted = true;
    mastersApi
      .getKmzLayers('FLUIDOS.kmz', false, true, kmzQueryParams.maxPoints, kmzQueryParams.targetEpsg)
      .then((r) => mounted && setLiveFluidosPolygons(r.placemarks))
      .catch((err) => mounted && reportPartialError('Capa KMZ Fluidos', err));
    return () => {
      mounted = false;
    };
  }, [
    mapConfig.showFluidosPolygonsKmz,
    liveFluidosPolygons,
    kmzQueryParams.maxPoints,
    kmzQueryParams.targetEpsg,
    reportPartialError,
  ]);

  // Lazy-load 9 capas KMZ de incertidumbre (sin simplificar, simplify=false)
  useEffect(() => {
    const specs: Array<[boolean, string]> = [
      [mapConfig.showRpGsZonaAKmz, 'RP_GS_ZonaA.kmz'],
      [mapConfig.showRpGsZonaBKmz, 'RP_GS_ZonaB.kmz'],
      [mapConfig.showRpGsZonaCKmz, 'RP_GS_ZonaC.kmz'],
      [mapConfig.showRpOilCoiZonaAKmz, 'RP_OIL_C+OI_ZonaA.kmz'],
      [mapConfig.showRpOilCoiZonaBKmz, 'RP_OIL_C+OI_ZonaB.kmz'],
      [mapConfig.showRpOilCoiZonaCKmz, 'RP_OIL_C+OI_ZonaC.kmz'],
      [mapConfig.showRpOilRestoZonaAKmz, 'RP_OIL_RESTO_ZonaA.kmz'],
      [mapConfig.showRpOilRestoZonaBKmz, 'RP_OIL_RESTO_ZonaB.kmz'],
      [mapConfig.showRpOilRestoZonaCKmz, 'RP_OIL_RESTO_ZonaC.kmz'],
    ];
    let mounted = true;
    for (const [enabled, fname] of specs) {
      if (enabled && !loadedUncertaintyKmzRef.current.has(fname)) {
        loadedUncertaintyKmzRef.current.add(fname);
        mastersApi
          .getKmzLayers(fname, false, false, kmzQueryParams.maxPoints, kmzQueryParams.targetEpsg)
          .then((r) => {
            if (mounted) {
              setUncertaintyKmzMap((prev) => ({ ...prev, [fname]: r.placemarks }));
            }
          })
          .catch((err) => {
            loadedUncertaintyKmzRef.current.delete(fname);
            if (mounted) reportPartialError(`Capa KMZ ${fname}`, err);
          });
      }
    }
    return () => {
      mounted = false;
    };
  }, [
    mapConfig.showRpGsZonaAKmz,
    mapConfig.showRpGsZonaBKmz,
    mapConfig.showRpGsZonaCKmz,
    mapConfig.showRpOilCoiZonaAKmz,
    mapConfig.showRpOilCoiZonaBKmz,
    mapConfig.showRpOilCoiZonaCKmz,
    mapConfig.showRpOilRestoZonaAKmz,
    mapConfig.showRpOilRestoZonaBKmz,
    mapConfig.showRpOilRestoZonaCKmz,
    kmzQueryParams.maxPoints,
    kmzQueryParams.targetEpsg,
    reportPartialError,
  ]);

  const filterOptions = useMemo<Record<keyof FilterState, string[]>>(() => {
    const candidateWells = baseWells.length > 0 ? baseWells : liveWells;
    return computeAllDynamicFilterOptions(
      candidateWells,
      draftFilters,
      marco,
      categoryMode,
      soloConCambio,
      liveOptions ?? EMPTY_FILTERS
    );
  }, [baseWells, liveWells, draftFilters, marco, categoryMode, soloConCambio, liveOptions]);

  const filteredWells = liveWells;

  const notifyTimerRef = useRef<number | null>(null);
  useEffect(() => {
    return () => {
      if (notifyTimerRef.current !== null) {
        window.clearTimeout(notifyTimerRef.current);
      }
    };
  }, []);

  const notify = (msg: string) => {
    setStatusMessage(msg);
    if (notifyTimerRef.current !== null) {
      window.clearTimeout(notifyTimerRef.current);
    }
    notifyTimerRef.current = window.setTimeout(() => {
      setStatusMessage(null);
      notifyTimerRef.current = null;
    }, 3200);
  };

  const forceRefresh = useCallback(() => {
    invalidateMastersHttpCache();
    setRefreshTick((t) => t + 1);
  }, []);

  const {
    jobs: asyncJobs,
    submitFile: handleUploadMasterFile,
    submitBatch: handleUploadMasterBatch,
    dismissJob: dismissAsyncJob,
  } = useAsyncFileIngestion((completedJob) => {
    notify(`Procesamiento finalizado: ${completedJob.filename} (${completedJob.masterFolder})`);
    forceRefresh();
  });

  return (
    <AppErrorBoundary>
      <div className="st-app">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
        advancedVersions={advancedVersions}
        onToggleAdvancedVersions={handleToggleAdvancedVersions}
        marco={marco}
        onChangeMarco={setMarco}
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
        activityLabelDirection={activityLabelDirection}
        onChangeActivityLabelDirection={setActivityLabelDirection}
        versionsData={versionsData}
        selectedVersions={selectedVersions}
        onChangeSelectedVersions={setSelectedVersions}
        draftMode={draftMode}
        onToggleDraftMode={setDraftMode}
        qaqcResaltarMapa={qaqcResaltarMapa}
        onChangeQaqcResaltarMapa={setQaqcResaltarMapa}
        qaqcSoloMapa={qaqcSoloMapa}
        onChangeQaqcSoloMapa={setQaqcSoloMapa}
        qaqcTiposMapa={qaqcTiposMapa}
        onChangeQaqcTiposMapa={setQaqcTiposMapa}
        onNotifyAction={notify}
        asyncJobs={asyncJobs}
        onDismissAsyncJob={dismissAsyncJob}
        onSubmitMasterFile={(file, folder, ejercicioAnio, quarterCode, marcoOverride, onProgress, draft) =>
          handleUploadMasterFile(
            file,
            folder,
            marcoOverride ?? marco,
            {
              ejercicioAnio: ejercicioAnio !== undefined && quarterCode ? ejercicioAnio : undefined,
              quarterCode: ejercicioAnio !== undefined && quarterCode ? quarterCode : undefined,
              draft: draft ?? 'FALSE',
              onProgress,
            }
          )
        }
        onSubmitMasterBatch={(
          files,
          folder,
          ejercicioAnio,
          quarterCode,
          marcoOverride,
          onFileProgress,
          onAllCompleted,
          draft
        ) =>
          handleUploadMasterBatch(
            files,
            folder,
            marcoOverride ?? marco,
            {
              ejercicioAnio: ejercicioAnio !== undefined && quarterCode ? ejercicioAnio : undefined,
              quarterCode: ejercicioAnio !== undefined && quarterCode ? quarterCode : undefined,
              draft: draft ?? 'FALSE',
              onFileProgress,
              onAllCompleted,
            }
          )
        }
      />

      <main className="st-main">
        {statusMessage && (
          <div className="st-header-bar">
            <div className="st-status-widget" style={{ fontSize: '0.625rem' }}>✓ {statusMessage}</div>
          </div>
        )}
        <AsyncJobsProgressTray jobs={asyncJobs} onDismiss={dismissAsyncJob} />

        {/* Barra de progreso de carga de datos para vistas */}
        <LoadingProgressBar
          loading={loadingInventory}
          progress={loadProgress}
          stage={loadingStage}
        />

        <div className="ypf-brand-header">
          <div className="ypf-brand-title-wrap">
            <img
              src="/brand/YPF-sin-fondo.svg"
              alt="YPF"
              style={{ height: '2rem', width: 'auto', display: 'block' }}
            />
            <div style={{ borderLeft: '2px solid #7FD4FA', paddingLeft: '0.85rem' }}>
              <h1 className="st-title">🗺️ Mapa de Inventario ({marco})</h1>
              <p className="st-caption" style={{ margin: '0.15rem 0 0 0' }}>
                <HeaderBackendStatus
                  monitor={connectivityMonitor}
                  isLoadingData={loadingInventory}
                  loadingLabel="⏳ Cargando inventario real..."
                  onlineLabel={`🟢 Conectado (${filteredWells.length.toLocaleString('es-AR')} pozos reales)`}
                  onRetry={forceRefresh}
                />
              </p>
            </div>
          </div>
          <img
            src="/brand/Perforacion.svg"
            alt="Operaciones YPF"
            style={{ height: '2.125rem', width: 'auto', opacity: 0.85 }}
          />
        </div>

        {queryError && (
          <Alert
            severity="error"
            sx={{ my: 1, borderRadius: '0.5rem' }}
            action={
              <Button
                color="inherit"
                size="small"
                onClick={() => {
                  setQueryError(null);
                  forceRefresh();
                }}
              >
                Reintentar
              </Button>
            }
          >
            {queryError.httpStatus
              ? `Error en consulta de inventario (HTTP ${queryError.httpStatus}): ${queryError.message}`
              : `Error en consulta de inventario: ${queryError.message}`}
          </Alert>
        )}

        {advancedVersions && draftMode && (
          <Alert
            severity="warning"
            icon={false}
            sx={{
              my: 1,
              border: '2px solid #D97706',
              borderRadius: '0.75rem',
              backgroundColor: '#FFFBEB',
              color: '#92400E',
              fontWeight: 600,
            }}
          >
            📝 <b>MODO DRAFT ACTIVO: TODO EL DATASET SE ESTÁ ARMANDO CON LOTES EN ESTADO BORRADOR (DRAFT)</b>
            {(['Inventario', 'Agrupa Pozos', 'RES-REC'] as const).map((k) => {
              const info = versionsData?.active_sources?.[k];
              const detail =
                info && info.version && info.version !== 'SIN_DRAFT'
                  ? `${info.year ?? '-'} / ${info.version}`
                  : 'Sin lotes DRAFT cargados';
              return (
                <React.Fragment key={k}>
                  <br />
                  <b>{k}:</b> {detail}
                </React.Fragment>
              );
            })}
          </Alert>
        )}

        {advancedVersions &&
          !draftMode &&
          (['Inventario', 'Agrupa Pozos', 'RES-REC'] as const).some(
            (k) => parseSelectedVersionOption(selectedVersions[k]).mode === 'HISTORICO'
          ) && (
            <Alert
              severity="warning"
              icon={false}
              sx={{
                my: 1,
                border: '2px solid #F77F00',
                borderRadius: '0.75rem',
                backgroundColor: '#FFF6EB',
                color: '#9A3412',
                fontWeight: 600,
              }}
            >
              ⚠️ <b>MODO HISTÓRICO / SE ESTÁN VISUALIZANDO DATOS DE TRIMESTRES O AÑOS ANTERIORES</b>
              {(['Inventario', 'Agrupa Pozos', 'RES-REC'] as const).map((k) => {
                const parsed = parseSelectedVersionOption(selectedVersions[k]);
                const detail =
                  parsed.mode === 'HISTORICO' && parsed.year && parsed.version
                    ? `${parsed.year} / ${parsed.version}`
                    : 'ACTUAL';
                return (
                  <React.Fragment key={k}>
                    <br />
                    <b>{k}:</b> {detail}
                  </React.Fragment>
                );
              })}
              <br />
              <span style={{ fontSize: '0.88rem', fontWeight: 500 }}>
                Verificá las versiones antes de interpretar o exportar resultados.
              </span>
            </Alert>
          )}

        {partialWarnings.length > 0 && (
          <Alert
            severity="warning"
            sx={{ mb: 1, fontSize: '0.84rem' }}
            action={
              <Button color="inherit" size="small" onClick={() => setRefreshTick((t) => t + 1)}>
                Reintentar
              </Button>
            }
          >
            <strong>Advertencia de carga parcial:</strong> {partialWarnings.join(' · ')}
          </Alert>
        )}

        {/* 4 Main Tabs */}
        <MapeoTabs
          tabs={['Mapeo de Inventario', 'Pozos Tipo', 'Volumenes RES-REC', 'Volumenes TÉCNICOS'] as const}
          value={mainTab}
          onChange={setMainTab}
        />

        {mainTab === 'Mapeo de Inventario' && (
          <SectionErrorBoundary sectionName="Mapeo de Inventario">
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
              qaqcTiposMapa={qaqcTiposMapa}
              resaltarCambios={resaltarCambios}
              activityLabelMode={activityLabelMode}
              activityLabelPosition={activityLabelPosition}
              activityLabelDirection={activityLabelDirection}
              activeFilterDto={activeFilterDto}
              liveKpis={liveKpis}
              liveGeoBounds={liveGeoBounds}
              liveKmzPolygons={liveKmzPolygons}
              liveFluidosPolygons={liveFluidosPolygons}
              uncertaintyKmzMap={uncertaintyKmzMap}
              selectedAdrs={appliedFilters.adr}
              liveQaqc={liveQaqc}
              livePaCompare={livePaCompare}
              liveClassification={liveClassification}
              liveBalance={liveBalance}
              prevGeometryMode={prevGeometryMode}
              onChangePrevGeometryMode={setPrevGeometryMode}
              paOverlayActive={paOverlayActive}
              onChangePaOverlayActive={setPaOverlayActive}
              calcPa={calcPa}
              onChangeCalcPa={setCalcPa}
              calcGunBarrel={calcGunBarrel}
              onChangeCalcGunBarrel={setCalcGunBarrel}
              locatorWells={locatorWells}
              onChangeLocatorWells={setLocatorWells}
              locatorPads={locatorPads}
              onChangeLocatorPads={setLocatorPads}
              zoomOnLocate={zoomOnLocate}
              onChangeZoomOnLocate={setZoomOnLocate}
              onNotifyAction={notify}
            />
          </SectionErrorBoundary>
        )}

        {mainTab === 'Pozos Tipo' && (
          <SectionErrorBoundary sectionName="Pozos Tipo">
            <Suspense fallback={<div style={{ padding: '1.5rem', color: '#52657A', fontSize: '0.88rem' }}>Cargando Pozos Tipo...</div>}>
              <PozosTipoTab
                wells={filteredWells}
                liveCurves={liveCurves}
                liveEurAnalytics={liveEurAnalytics}
                liveKmzPolygons={liveKmzPolygons}
                liveFluidosPolygons={liveFluidosPolygons}
                mapConfig={mapConfig}
              />
            </Suspense>
          </SectionErrorBoundary>
        )}
        {mainTab === 'Volumenes RES-REC' && (
          <SectionErrorBoundary sectionName="Volúmenes RES-REC">
            <Suspense fallback={<div style={{ padding: '1.5rem', color: '#52657A', fontSize: '0.88rem' }}>Cargando Volúmenes RES-REC...</div>}>
              <ResRecTab wells={filteredWells} marco={marco} liveResRec={liveResRec} />
            </Suspense>
          </SectionErrorBoundary>
        )}
        {mainTab === 'Volumenes TÉCNICOS' && (
          <SectionErrorBoundary sectionName="Volúmenes TÉCNICOS">
            <Suspense fallback={<div style={{ padding: '1.5rem', color: '#52657A', fontSize: '0.88rem' }}>Cargando Volúmenes TÉCNICOS...</div>}>
              <TecnicosTab
                wells={filteredWells}
                marco={marco}
                activeFilterDto={activeFilterDto}
                liveTecnicos={liveTecnicos}
              />
            </Suspense>
          </SectionErrorBoundary>
        )}
      </main>
    </div>
    </AppErrorBoundary>
  );
}
