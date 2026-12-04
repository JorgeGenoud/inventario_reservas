import React, { useState, useEffect, useMemo } from 'react';
import {
  Alert,
  Button,
  FormControlLabel,
  MenuItem,
  Radio,
  RadioGroup,
  Select,
  Slider,
} from '@mui/material';
import CleaningServicesIcon from '@mui/icons-material/CleaningServices';
import DownloadIcon from '@mui/icons-material/Download';
import {
  CategoryMode,
  ColorMode,
  LabelMode,
  MarcoType,
  WellRecord,
  getWellCategory,
} from '../../data/mockData';
import { MapConfigState } from '../Sidebar';
import {
  ClassificationSummaryResponseDto,
  GeoBounds,
  GunBarrelResponseDto,
  InventoryKpisDto,
  KmzPlacemarkDto,
  LegendsAndBalanceResponseDto,
  MultiFilterInventoryRequestDto,
  PaCompareResponseDto,
  QaqcResponseDto,
  mastersApi,
} from '../../api/mastersApi';
import {
  Checkbox,
  DataTable,
  Expander,
  KpiRow,
  MapeoTabs,
  MultiSelect,
  Toggle,
} from '../ui/StreamlitWidgets';
import { InteractiveWellMap } from '../map/InteractiveWellMap';
import { MapLegendPanel } from '../map/MapLegendPanel';
import { ContinuousPalette } from '../map/ContinuousGeoMap';
import { GunBarrelSubTab } from './mapeo/GunBarrelSubTab';
import { EurMapSubTab } from './mapeo/EurMapSubTab';
import { InventoryDataSubTab } from './mapeo/InventoryDataSubTab';
import { ActivityStackedChart } from '../charts/ActivityStackedChart';
import { GunBarrelChart } from '../charts/GunBarrelChart';
import { GunBarrelGuideMap } from '../charts/GunBarrelGuideMap';
import { ClassificationSummarySection } from '../sections/ClassificationSummarySection';
import { CategoryBalanceSection } from '../sections/CategoryBalanceSection';
import { QaqcDetailSection } from '../sections/QaqcDetailSection';
import { PaCompareSection } from '../sections/PaCompareSection';
import { buildColorMapForKeys, getWellMapColorKey } from '../../utils/catResColors';

interface MapeoTabProps {
  wells: WellRecord[];
  marco: MarcoType;
  categoryMode: CategoryMode;
  colorMode: ColorMode;
  labelMode: LabelMode;
  mapConfig: MapConfigState;
  onChangeMapConfig: (next: MapConfigState) => void;
  qaqcResaltarMapa: boolean;
  qaqcSoloMapa: boolean;
  qaqcTiposMapa?: string[];
  resaltarCambios?: boolean;
  activityLabelMode?: string;
  activityLabelPosition?: string;
  activityLabelDirection?: string;
  activeFilterDto?: MultiFilterInventoryRequestDto;
  liveKpis?: InventoryKpisDto | null;
  liveGeoBounds?: GeoBounds | null;
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  uncertaintyKmzMap?: Record<string, KmzPlacemarkDto[]>;
  selectedAdrs?: string[];
  liveQaqc?: QaqcResponseDto | null;
  livePaCompare?: PaCompareResponseDto | null;
  liveClassification?: ClassificationSummaryResponseDto | null;
  liveBalance?: LegendsAndBalanceResponseDto | null;
  prevGeometryMode: MapConfigState['geometryMode'];
  onChangePrevGeometryMode: (m: MapConfigState['geometryMode']) => void;
  paOverlayActive: boolean;
  onChangePaOverlayActive: (v: boolean) => void;
  calcPa: boolean;
  onChangeCalcPa: (v: boolean) => void;
  calcGunBarrel: boolean;
  onChangeCalcGunBarrel: (v: boolean) => void;
  locatorWells: string[];
  onChangeLocatorWells: (v: string[]) => void;
  locatorPads: string[];
  onChangeLocatorPads: (v: string[]) => void;
  zoomOnLocate: boolean;
  onChangeZoomOnLocate: (v: boolean) => void;
  onNotifyAction?: (msg: string) => void;
}

type SubTab = 'Mapa' | 'Gun Barrel' | 'Mapa de EUR' | 'Datos';

export const MapeoTab: React.FC<MapeoTabProps> = ({
  wells,
  marco,
  categoryMode,
  colorMode,
  labelMode,
  mapConfig,
  onChangeMapConfig,
  qaqcResaltarMapa,
  qaqcSoloMapa,
  qaqcTiposMapa = ['Todas las anomalías QA/QC'],
  resaltarCambios = false,
  activityLabelMode = 'Total por año',
  activityLabelPosition = 'Dentro',
  activityLabelDirection = 'Horizontal',
  activeFilterDto,
  liveKpis,
  liveGeoBounds: _liveGeoBounds,
  liveKmzPolygons,
  liveFluidosPolygons,
  uncertaintyKmzMap,
  selectedAdrs = [],
  liveQaqc,
  livePaCompare,
  liveClassification,
  liveBalance,
  prevGeometryMode,
  onChangePrevGeometryMode,
  paOverlayActive,
  onChangePaOverlayActive,
  calcPa,
  onChangeCalcPa,
  calcGunBarrel,
  onChangeCalcGunBarrel,
  locatorWells,
  onChangeLocatorWells,
  locatorPads,
  onChangeLocatorPads,
  zoomOnLocate,
  onChangeZoomOnLocate,
  onNotifyAction,
}) => {
  const [subTab, setSubTab] = useState<SubTab>('Mapa');
  const [activityExpanded, setActivityExpanded] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false;
    const h = window.location.hash.replace(/^#/, '');
    return (
      h === 'detalle-oil-por-ano-y-categoria' ||
      h === 'detalle-gas-por-ano-y-categoria'
    );
  });
  const [showAllChanges, setShowAllChanges] = useState(false);
  const [prepChangesDownload, setPrepChangesDownload] = useState(false);
  const [showFullDataTable, setShowFullDataTable] = useState(false);
  const [gunGuideMode, setGunGuideMode] = useState<'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y'>('Ninguna');
  const [gunAxisMode, setGunAxisMode] = useState<'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo'>('Automático simple');
  const [gunToleranceM, setGunToleranceM] = useState<number>(250);
  const [gunLineValue, setGunLineValue] = useState<number | null>(null);
  const [liveGunBarrel, setLiveGunBarrel] = useState<GunBarrelResponseDto | null>(null);
  const [eurUnits, setEurUnits] = useState<'Métrico' | 'Imperial'>('Métrico');
  const [eurMetric, setEurMetric] = useState<'oil' | 'gas'>('oil');
  const [eurPalette, setEurPalette] = useState<ContinuousPalette>('Viridis');
  const [downloadReportType, setDownloadReportType] = useState<'inventory' | 'qaqc' | 'classification' | 'balance' | 'pa_compare'>('inventory');
  const [gunBarrelError, setGunBarrelError] = useState<string | null>(null);
  const [gunBarrelRetryTick, setGunBarrelRetryTick] = useState<number>(0);

  useEffect(() => {
    const syncActivityAnchor = () => {
      if (typeof window === 'undefined') return;
      const hashId = window.location.hash.replace(/^#/, '');
      if (
        hashId !== 'detalle-oil-por-ano-y-categoria' &&
        hashId !== 'detalle-gas-por-ano-y-categoria'
      ) {
        return;
      }
      setSubTab('Mapa');
      setActivityExpanded(true);
      window.setTimeout(() => {
        document.getElementById(hashId)?.scrollIntoView({
          behavior: 'smooth',
          block: 'start',
        });
      }, 120);
    };
    syncActivityAnchor();
    window.addEventListener('hashchange', syncActivityAnchor);
    return () => window.removeEventListener('hashchange', syncActivityAnchor);
  }, []);

  useEffect(() => {
    if (!calcGunBarrel || !activeFilterDto) return;
    let active = true;
    setGunBarrelError(null);
    mastersApi
      .getGunBarrel(activeFilterDto, {
        geometryMode: mapConfig.geometryMode,
        guideMode: gunGuideMode,
        axisMode: gunAxisMode,
        lineValue: gunLineValue,
        toleranceM: gunToleranceM,
      })
      .then((res) => {
        if (active) setLiveGunBarrel(res);
      })
      .catch((err: unknown) => {
        if (active) {
          setLiveGunBarrel(null);
          setGunBarrelError(err instanceof Error ? err.message : 'Error consultando Gun Barrel');
        }
      });
    return () => {
      active = false;
    };
  }, [calcGunBarrel, activeFilterDto, mapConfig.geometryMode, gunGuideMode, gunAxisMode, gunLineValue, gunToleranceM, gunBarrelRetryTick]);

  const changedWells = useMemo(
    () => wells.filter((w) => w.cambioCategoria && w.cambioCategoria !== 'Sin cambio'),
    [wells]
  );
  const changedUniquePozos = useMemo(() => new Set(changedWells.map((w) => w.pozoDbu)).size, [changedWells]);
  const changedUniquePads = useMemo(() => new Set(changedWells.map((w) => w.pad)).size, [changedWells]);
  const changedUniqueAreas = useMemo(() => new Set(changedWells.map((w) => w.area)).size, [changedWells]);

  const uniquePads = liveKpis?.total_pads ?? new Set(wells.map((w) => w.pad)).size;
  const uniqueNiveles = liveKpis?.total_landings ?? new Set(wells.map((w) => w.nivel)).size;
  const avgLong = liveKpis?.longitud_promedio_ponderada != null
    ? Math.round(liveKpis.longitud_promedio_ponderada)
    : wells.length > 0
      ? Math.round(wells.reduce((a, b) => a + b.long, 0) / wells.length)
      : 0;

  const { uniqueAreas, uniqueAdrs, uniqueFluidos, uniqueArchivos, wellDbuOptions, padOptions } = useMemo(() => {
    const areas = new Set<string>();
    const adrs = new Set<string>();
    const fluidos = new Set<string>();
    const archivos = new Set<string>();
    const pads = new Set<string>();
    const dbus: string[] = new Array(wells.length);
    for (let i = 0; i < wells.length; i += 1) {
      const w = wells[i];
      areas.add(w.area);
      adrs.add(w.adr);
      fluidos.add(w.fluido);
      if (w.archivoFuente) archivos.add(w.archivoFuente);
      pads.add(w.pad);
      dbus[i] = w.pozoDbu;
    }
    return {
      uniqueAreas: Array.from(areas),
      uniqueAdrs: Array.from(adrs),
      uniqueFluidos: Array.from(fluidos),
      uniqueArchivos: Array.from(archivos),
      wellDbuOptions: dbus,
      padOptions: Array.from(pads),
    };
  }, [wells]);

  // QA/QC Anomalous Wells Set (filtered by selected qaqcTiposMapa)
  const qaqcAnomalousSet = useMemo(() => {
    const includeAll = qaqcTiposMapa.length === 0 || qaqcTiposMapa.includes('Todas las anomalías QA/QC');
    const set = new Set<string>();
    for (const w of wells) {
      if (w.anomaliaQaqc && (includeAll || qaqcTiposMapa.includes(w.anomaliaQaqc))) {
        set.add(w.pozoDbu);
      }
    }
    return set;
  }, [wells, qaqcTiposMapa]);

  const paWellSet = useMemo(() => {
    const set = new Set<string>();
    for (const w of wells) {
      if (w.enPa) set.add(w.pozoDbu.toUpperCase());
    }
    return set;
  }, [wells]);

  // Wells visible in Map (respecting QA/QC solo anomalías)
  const mapWells = useMemo(() => {
    return wells.filter((w) => {
      if (qaqcSoloMapa && !qaqcAnomalousSet.has(w.pozoDbu)) return false;
      return true;
    });
  }, [wells, qaqcSoloMapa, qaqcAnomalousSet]);

  const colorMap = useMemo(() => {
    const keys = mapWells.map((w) => getWellMapColorKey(w, colorMode, marco, categoryMode));
    return buildColorMapForKeys(keys, colorMode);
  }, [mapWells, colorMode, marco, categoryMode]);

  // Activity by Year counts
  const years = useMemo(() => {
    const yrs = Array.from(
      new Set(wells.map((w) => (w.anioReal !== undefined ? w.anioReal : w.anio)).filter((y): y is number => typeof y === 'number' && y > 0))
    ).sort((a, b) => a - b);
    return yrs.length > 0 ? yrs : [2024, 2025, 2026, 2027, 2028];
  }, [wells]);
  // Activity by Year counts — indexación O(N) en una sola pasada + useMemo
  const activityByYear = useMemo(() => {
    const byYear = new Map<number, { oil: number; gas: number; total: number }>();
    for (let i = 0; i < wells.length; i += 1) {
      const w = wells[i];
      const y = w.anioReal !== undefined ? w.anioReal : w.anio;
      if (typeof y !== 'number' || y <= 0) continue;
      let acc = byYear.get(y);
      if (!acc) {
        acc = { oil: 0, gas: 0, total: 0 };
        byYear.set(y, acc);
      }
      if (w.fluido === 'Oil') acc.oil += 1;
      else if (w.fluido === 'Gas') acc.gas += 1;
      acc.total += 1;
    }
    return years.map((y) => {
      const acc = byYear.get(y);
      return {
        year: y,
        oil: acc ? acc.oil : 0,
        gas: acc ? acc.gas : 0,
        total: acc ? acc.total : 0,
      };
    });
  }, [wells, years]);

  const eurMapTableRows = useMemo(
    () =>
      wells.slice(0, 500).map((w) => ({
        'Pozo DBU': w.pozoDbu,
        Área: w.area,
        Fluido: w.fluido,
        Nivel: w.nivel,
        'Pozo Tipo': w.poti,
        'EUR Oil (Kbbl)': w.eurOilKbbl,
        'EUR Gas (MMm³)': w.eurGasMm3,
      })),
    [wells]
  );

  const eurByFluidTableRows = useMemo(() => {
    let oilCnt = 0;
    let oilSumOil = 0;
    let oilSumGas = 0;
    let gasCnt = 0;
    let gasSumOil = 0;
    let gasSumGas = 0;
    for (let i = 0; i < wells.length; i += 1) {
      const w = wells[i];
      if (w.fluido === 'Oil') {
        oilCnt += 1;
        oilSumOil += w.eurOilKbbl;
        oilSumGas += w.eurGasMm3;
      } else if (w.fluido === 'Gas') {
        gasCnt += 1;
        gasSumOil += w.eurOilKbbl;
        gasSumGas += w.eurGasMm3;
      }
    }
    return [
      {
        Fluido: 'Oil',
        Pozos: oilCnt,
        'EUR Oil Prom (Kbbl)': oilCnt ? Math.round(oilSumOil / oilCnt) : 0,
        'EUR Gas Prom (MMm³)': oilCnt ? Math.round(oilSumGas / oilCnt) : 0,
      },
      {
        Fluido: 'Gas',
        Pozos: gasCnt,
        'EUR Oil Prom (Kbbl)': gasCnt ? Math.round(gasSumOil / gasCnt) : 0,
        'EUR Gas Prom (MMm³)': gasCnt ? Math.round(gasSumGas / gasCnt) : 0,
      },
    ];
  }, [wells]);

  const fullDataTableRows = useMemo(() => {
    if (!showFullDataTable) return [];
    return wells.map((w) => ({
      'Pozo DBU': w.pozoDbu,
      Pad: w.pad,
      AdR: w.adr,
      Área: w.area,
      Fluido: w.fluido,
      Nivel: w.nivel,
      [`Cat ${marco}`]: getWellCategory(w, marco, categoryMode),
      Año: w.anio,
      'Long (m)': w.long,
      'Pozo Tipo': w.poti,
    }));
  }, [wells, showFullDataTable, marco, categoryMode]);

  return (
    <div>
      {/* Contextual Subtitles (exact match to _render_mapeo_inventario_header) */}
      <div style={{ marginBottom: '0.35rem' }}>
        <div className="mapeo-subtitle-line">
          <span className="mapeo-subtitle-label">Área de Reserva (AdR):</span>{' '}
          {uniqueAdrs.length <= 2 ? uniqueAdrs.join(', ') : `${uniqueAdrs.length} AdRs seleccionadas`}
          <span className="mapeo-subtitle-sep">|</span>
          <span className="mapeo-subtitle-label">Área:</span>{' '}
          {uniqueAreas.length <= 2 ? uniqueAreas.join(', ') : `${uniqueAreas.length} Áreas`}
        </div>
        <div className="mapeo-subtitle-line">
          <span className="mapeo-subtitle-label">Fluido Principal:</span> {uniqueFluidos.join(', ') || 'N/D'}
          <span className="mapeo-subtitle-sep">|</span>
          <span className="mapeo-subtitle-label">Archivo fuente:</span>{' '}
          {uniqueArchivos.length === 0 ? 'N/D' : uniqueArchivos.length <= 2 ? uniqueArchivos.join(', ') : `${uniqueArchivos.length} archivos`}
        </div>
      </div>

      {/* 4 KPI Cards */}
      <KpiRow
        items={[
          {
            label: 'Pozos',
            value: (liveKpis?.total_pozos ?? wells.length).toLocaleString('es-AR'),
            help: 'Pozos únicos del inventario filtrado actual, excluyendo Categoría Nueva UPS.',
          },
          { label: 'Pads', value: uniquePads.toLocaleString('es-AR') },
          { label: 'Landings', value: uniqueNiveles.toLocaleString('es-AR') },
          {
            label: 'Longitud Promedio Ponderada',
            value: avgLong > 0 ? `${avgLong.toLocaleString('es-AR')} m` : 'N/D',
            help: 'Longitud Promedio Ponderada de los pozos visibles, en metros.',
          },
        ]}
      />

      {/* Sub-tabs */}
      <MapeoTabs
        tabs={['Mapa', 'Gun Barrel', 'Mapa de EUR', 'Datos'] as const}
        value={subTab}
        onChange={setSubTab}
      />

      {/* SUB-TAB 1: MAPA */}
      {subTab === 'Mapa' && (
        <div>
          <Expander title="🔎 Localizar pozos o PAD en el mapa" defaultExpanded={false}>
            <div className="st-cols-2">
              <MultiSelect
                label="Pozos DBU"
                options={wellDbuOptions}
                selected={locatorWells}
                onChange={onChangeLocatorWells}
                placeholder="Seleccionar uno o varios pozos..."
              />
              <MultiSelect
                label="PAD"
                options={padOptions}
                selected={locatorPads}
                onChange={onChangeLocatorPads}
                placeholder="Seleccionar uno o varios PAD..."
              />
            </div>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '0.6rem', marginTop: '0.45rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
                <Checkbox
                  label="Acercar a la selección"
                  checked={zoomOnLocate}
                  onChange={onChangeZoomOnLocate}
                />
                <Button
                  variant="outlined"
                  color="primary"
                  size="small"
                  startIcon={<CleaningServicesIcon fontSize="small" />}
                  onClick={() => {
                    onChangeLocatorWells([]);
                    onChangeLocatorPads([]);
                    onChangeZoomOnLocate(false);
                  }}
                >
                  Limpiar
                </Button>
              </div>
              {(locatorWells.length > 0 || locatorPads.length > 0) && (
                <span className="st-caption">
                  Selección directa: <b>{locatorWells.length}</b> pozo(s) | PAD: <b>{locatorPads.length}</b> · Fucsia = pozo directo; naranja = por PAD.
                </span>
              )}
            </div>
          </Expander>

          {/* Quick Layer Bar (exact 6 toggles matching map_enhancements.py) */}
          <div className="quick-layer-bar">
            <Toggle
              label="🗺️ Áreas KMZ"
              checked={mapConfig.showAreaPolygonsKmz}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, showAreaPolygonsKmz: v })}
            />
            <Toggle
              label="🏷️ AdR vecinas"
              checked={mapConfig.showNeighborAdrNames}
              disabled={!mapConfig.showAreaPolygonsKmz}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, showNeighborAdrNames: v })}
              help="Requiere Áreas KMZ activas."
            />
            <Toggle
              label="💧 Fluidos KMZ"
              checked={mapConfig.showFluidosPolygonsKmz}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, showFluidosPolygonsKmz: v })}
            />
            <Toggle
              label="🔵 Etiquetas AdR"
              checked={mapConfig.groupLabelMode === 'AdR'}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, groupLabelMode: v ? 'AdR' : 'Ninguna' })}
              help="Atajo de 'Etiqueta grupal en mapa = AdR'. Estilo en Configuración MAPA."
            />
            <Toggle
              label="📍 Landing points"
              checked={mapConfig.showLandingPoints}
              disabled={mapConfig.geometryMode === 'Sólo Boca de Pozo'}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, showLandingPoints: v })}
              help="Dibuja un punto en el landing point de cada pozo, con el color de su grupo."
            />
            <Toggle
              label="〰️ Sólo rama"
              checked={mapConfig.geometryMode === 'Rama Landing → Ending'}
              onChange={(v) => {
                if (v) {
                  if (mapConfig.geometryMode !== 'Rama Landing → Ending') {
                    onChangePrevGeometryMode(mapConfig.geometryMode);
                  }
                  onChangeMapConfig({ ...mapConfig, geometryMode: 'Rama Landing → Ending' });
                } else {
                  const restore = prevGeometryMode !== 'Rama Landing → Ending' ? prevGeometryMode : 'Todo completo';
                  onChangeMapConfig({ ...mapConfig, geometryMode: restore });
                }
              }}
              help="Grafica solo la rama horizontal (Landing → Ending), sin el tramo Boca → Landing. Al apagarlo vuelve a la geometría anterior."
            />
          </div>

          {/* Map + Side Legend [4.8, 2.0] */}
          <div className={`map-legend-split ${mapConfig.showSideLegend ? '' : 'no-legend'}`}>
            <InteractiveWellMap
              wells={mapWells}
              marco={marco}
              categoryMode={categoryMode}
              colorMode={colorMode}
              labelMode={labelMode}
              colorMap={colorMap}
              mapConfig={mapConfig}
              resaltarCambios={resaltarCambios}
              qaqcResaltarMapa={qaqcResaltarMapa}
              qaqcAnomalousSet={qaqcAnomalousSet}
              locatorWells={locatorWells}
              locatorPads={locatorPads}
              zoomOnLocate={zoomOnLocate}
              paOverlayActive={paOverlayActive}
              paWellSet={paWellSet}
              paOnlyWells={livePaCompare?.pa_only}
              liveKmzPolygons={liveKmzPolygons}
              liveFluidosPolygons={liveFluidosPolygons}
              uncertaintyKmzMap={uncertaintyKmzMap}
              selectedAdrs={selectedAdrs}
            />

            {mapConfig.showSideLegend && (
              <MapLegendPanel
                wells={mapWells}
                marco={marco}
                categoryMode={categoryMode}
                colorMode={colorMode}
                legendTableMode={mapConfig.legendTableMode}
                colorMap={colorMap}
                resaltarCambios={resaltarCambios}
                paOverlayActive={paOverlayActive}
                paWellSet={paWellSet}
              />
            )}
          </div>

          {/* Expanders below Map (exact Streamlit order) */}
          <div style={{ marginTop: '0.75rem' }}>
            <Expander
              title="📊 Actividad por Año - Oil / Gas y detalle por categoría"
              expanded={activityExpanded}
              onToggle={setActivityExpanded}
            >
              <ActivityStackedChart
                wells={mapWells}
                marco={marco}
                colorMode={colorMode}
                soloConCambio={resaltarCambios}
                categoryMode={categoryMode}
                activityLabelMode={activityLabelMode}
                activityLabelPosition={activityLabelPosition}
                activityLabelDirection={activityLabelDirection}
              />
            </Expander>

            <ClassificationSummarySection
              marco={marco}
              data={liveClassification}
              wells={wells}
              categoryMode={categoryMode}
            />

            <CategoryBalanceSection data={liveBalance} activeFilterDto={activeFilterDto} onNotifyAction={onNotifyAction} />

            <PaCompareSection
              wells={wells}
              livePaCompare={livePaCompare}
              calcPa={calcPa}
              onChangeCalcPa={onChangeCalcPa}
              paOverlayActive={paOverlayActive}
              onChangePaOverlayActive={onChangePaOverlayActive}
            />

            {/* Fixed Section: 🔄 Resumen de cambios (exact match to Streamlit) */}
            <div className="st-section-header-card">
              <div className="st-section-header-title">🔄 Resumen de cambios</div>
              <div className="st-section-header-sub">
                Pozos con cambio detectado respecto de la categoría previa ({marco}).
              </div>
            </div>

            <KpiRow
              items={[
                {
                  label: 'Pozos con cambio',
                  value: changedUniquePozos.toLocaleString('es-AR'),
                  help: 'Cantidad de pozos DBU únicos con cambio de categoría.',
                },
                { label: 'Pads afectados', value: changedUniquePads.toLocaleString('es-AR') },
                { label: 'Áreas afectadas', value: changedUniqueAreas.toLocaleString('es-AR') },
                {
                  label: 'Casos detectados',
                  value: changedWells.length.toLocaleString('es-AR'),
                  help: 'Total de registros en el inventario filtrado con cambio detectado.',
                },
              ]}
            />

            <div style={{ marginBottom: '0.45rem' }}>
              <Checkbox
                label="Mostrar tabla completa de cambios"
                checked={showAllChanges}
                onChange={setShowAllChanges}
              />
            </div>

            {!showAllChanges && changedWells.length > 300 && (
              <Alert severity="info" sx={{ mb: 0.75, fontSize: '0.84rem' }}>
                Vista rápida: mostrando las primeras 300 filas de {changedWells.length.toLocaleString('es-AR')} detectadas.
              </Alert>
            )}

            <DataTable
              columns={['Pozo DBU', 'PAD', 'Área', 'Fluido', 'Nivel', 'Cat Previa', 'Cat Nueva', 'Detalle Cambio']}
              rows={(showAllChanges ? changedWells : changedWells.slice(0, 300)).map((w) => ({
                'Pozo DBU': w.pozoDbu,
                PAD: w.pad,
                Área: w.area,
                Fluido: w.fluido,
                Nivel: w.nivel,
                'Cat Previa': marco === 'SEC' ? w.catSecPrevia : w.catPrmsPrevia,
                'Cat Nueva': marco === 'SEC' ? w.catSecNueva : w.catPrmsNueva,
                'Detalle Cambio': w.cambioCategoria,
              }))}
            />

            <div style={{ marginTop: '0.65rem' }}>
              <Expander title="⬇️ Descargas del resumen de cambios" defaultExpanded={false}>
                <Checkbox
                  label="Preparar descargas TXT / Excel de cambios"
                  checked={prepChangesDownload}
                  onChange={setPrepChangesDownload}
                />
                {prepChangesDownload ? (
                  <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', marginTop: '0.35rem' }}>
                    <Button
                      variant="outlined"
                      color="primary"
                      startIcon={<DownloadIcon fontSize="small" />}
                      onClick={() => {
                        const headers = ['Pozo DBU', 'PAD', 'Area', 'Fluido', 'Nivel', 'Cat_Previa', 'Cat_Nueva', 'Detalle_Cambio'];
                        const lines = [
                          headers.join('\t'),
                          ...changedWells.map((w) =>
                            [
                              w.pozoDbu,
                              w.pad,
                              w.area,
                              w.fluido,
                              w.nivel,
                              marco === 'SEC' ? w.catSecPrevia : w.catPrmsPrevia,
                              marco === 'SEC' ? w.catSecNueva : w.catPrmsNueva,
                              w.cambioCategoria,
                            ].join('\t')
                          ),
                        ];
                        const blob = new Blob([lines.join('\n')], { type: 'text/tab-separated-values;charset=utf-8' });
                        const url = URL.createObjectURL(blob);
                        const a = document.createElement('a');
                        a.href = url;
                        a.download = `resumen_cambios_${marco.toLowerCase()}.txt`;
                        a.click();
                        URL.revokeObjectURL(url);
                        onNotifyAction?.('Resumen de cambios (.txt) descargado');
                      }}
                    >
                      Descargar TXT ({changedWells.length.toLocaleString('es-AR')} filas)
                    </Button>
                    {activeFilterDto && (
                      <Button
                        variant="contained"
                        color="primary"
                        startIcon={<DownloadIcon fontSize="small" />}
                        onClick={async () => {
                          try {
                            const fn = await mastersApi.downloadExcelReport(
                              { ...activeFilterDto, solo_con_cambio: true },
                              'inventory'
                            );
                            onNotifyAction?.(`Excel de cambios descargado: ${fn}`);
                          } catch {
                            onNotifyAction?.('Error al descargar Excel de cambios');
                          }
                        }}
                      >
                        Descargar Excel (.xlsx)
                      </Button>
                    )}
                  </div>
                ) : (
                  <p className="st-caption" style={{ marginBottom: 0 }}>
                    Activá el check superior para preparar la exportación del resumen de cambios.
                  </p>
                )}
              </Expander>
            </div>

            <QaqcDetailSection
              liveQaqc={liveQaqc}
              fallbackWellCount={wells.length}
              fallbackAnomalyCount={wells.filter((w) => w.anomaliaQaqc).length}
              activeFilterDto={activeFilterDto}
              onNotifyAction={onNotifyAction}
            />
          </div>
        </div>
      )}

      {/* SUB-TAB 2: GUN BARREL */}
      {subTab === 'Gun Barrel' && (
        <GunBarrelSubTab
          wells={wells}
          uniquePads={uniquePads}
          uniqueNiveles={uniqueNiveles}
          marco={marco}
          categoryMode={categoryMode}
          colorMode={colorMode}
          labelMode={labelMode}
          colorMap={colorMap}
          calcGunBarrel={calcGunBarrel}
          onChangeCalcGunBarrel={onChangeCalcGunBarrel}
          gunBarrelError={gunBarrelError}
          onRetryGunBarrel={() => setGunBarrelRetryTick((t) => t + 1)}
          gunGuideMode={gunGuideMode}
          onChangeGunGuideMode={setGunGuideMode}
          gunAxisMode={gunAxisMode}
          onChangeGunAxisMode={setGunAxisMode}
          gunToleranceM={gunToleranceM}
          onChangeGunToleranceM={setGunToleranceM}
          gunLineValue={gunLineValue}
          onSelectLineValue={setGunLineValue}
          liveGunBarrel={liveGunBarrel}
        />
      )}

      {/* SUB-TAB 3: MAPA DE EUR */}
      {subTab === 'Mapa de EUR' && (
        <EurMapSubTab
          wells={wells}
          liveKpis={liveKpis}
          uniquePads={uniquePads}
          uniqueNiveles={uniqueNiveles}
          eurUnits={eurUnits}
          onChangeEurUnits={setEurUnits}
          eurMetric={eurMetric}
          onChangeEurMetric={setEurMetric}
          eurPalette={eurPalette}
          onChangeEurPalette={setEurPalette}
          liveKmzPolygons={liveKmzPolygons}
          liveFluidosPolygons={liveFluidosPolygons}
          mapConfig={mapConfig}
          eurMapTableRows={eurMapTableRows}
          eurByFluidTableRows={eurByFluidTableRows}
        />
      )}

      {/* SUB-TAB 4: DATOS */}
      {subTab === 'Datos' && (
        <InventoryDataSubTab
          wells={wells}
          marco={marco}
          categoryMode={categoryMode}
          showFullDataTable={showFullDataTable}
          onChangeShowFullDataTable={setShowFullDataTable}
          fullDataTableRows={fullDataTableRows}
          downloadReportType={downloadReportType}
          onChangeDownloadReportType={setDownloadReportType}
          activeFilterDto={activeFilterDto}
          onNotifyAction={onNotifyAction}
        />
      )}
    </div>
  );
};
