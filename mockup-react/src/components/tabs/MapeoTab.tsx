import React, { useState, useEffect } from 'react';
import {
  CategoryMode,
  ColorMode,
  KMZ_POLYGONS,
  LabelMode,
  MarcoType,
  NIVEL_ORDER,
  WellRecord,
  getColorForKey,
  getWellCategory,
  getWellColorKey,
} from '../../data/mockData';
import { MapConfigState } from '../Sidebar';
import {
  GunBarrelResponseDto,
  InventoryKpisDto,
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
  MultiSelect,
  Toggle,
} from '../ui/StreamlitWidgets';
import { ActivityStackedChart } from '../charts/ActivityStackedChart';
import { ClassificationSummarySection } from '../sections/ClassificationSummarySection';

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
  activityLabelMode?: string;
  activityLabelPosition?: string;
  activityLabelOrientation?: string;
  activeFilterDto?: MultiFilterInventoryRequestDto;
  liveKpis?: InventoryKpisDto | null;
  liveQaqc?: QaqcResponseDto | null;
  livePaCompare?: PaCompareResponseDto | null;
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
  activityLabelMode = 'Total por año',
  activityLabelPosition = 'Dentro',
  activityLabelOrientation = 'Horizontal',
  activeFilterDto,
  liveKpis,
  liveQaqc,
  livePaCompare,
  onNotifyAction,
}) => {
  const [subTab, setSubTab] = useState<SubTab>('Mapa');
  const [locatorWells, setLocatorWells] = useState<string[]>([]);
  const [locatorPads, setLocatorPads] = useState<string[]>([]);
  const [hoveredWell, setHoveredWell] = useState<WellRecord | null>(null);
  const [animOn, setAnimOn] = useState(false);
  const [animYear, setAnimYear] = useState(2028);
  const [animMode, setAnimMode] = useState<'Acumulado' | 'Por año'>('Acumulado');
  const [animExportFmt, setAnimExportFmt] = useState<'gif' | 'pptx' | 'zip'>('gif');
  const [calcGunBarrel, setCalcGunBarrel] = useState(false);
  const [gunGuideMode, setGunGuideMode] = useState<'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y'>('Ninguna');
  const [gunAxisMode, setGunAxisMode] = useState<'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo'>('Automático simple');
  const [gunToleranceM, setGunToleranceM] = useState<number>(250);
  const [liveGunBarrel, setLiveGunBarrel] = useState<GunBarrelResponseDto | null>(null);
  const [calcPa, setCalcPa] = useState(false);

  useEffect(() => {
    if (!calcGunBarrel || !activeFilterDto) return;
    let active = true;
    mastersApi
      .getGunBarrel(activeFilterDto, {
        geometryMode: mapConfig.geometryMode,
        guideMode: gunGuideMode,
        axisMode: gunAxisMode,
        toleranceM: gunToleranceM,
      })
      .then((res) => {
        if (active) setLiveGunBarrel(res);
      })
      .catch(() => {
        if (active) setLiveGunBarrel(null);
      });
    return () => {
      active = false;
    };
  }, [calcGunBarrel, activeFilterDto, mapConfig.geometryMode, gunGuideMode, gunAxisMode, gunToleranceM]);

  useEffect(() => {
    if (!animOn) return;
    const id = setInterval(() => {
      setAnimYear((y) => (y >= 2028 ? 2024 : y + 1));
    }, 1100);
    return () => clearInterval(id);
  }, [animOn]);

  const uniquePads = liveKpis ? liveKpis.total_pads : new Set(wells.map((w) => w.pad)).size;
  const uniqueNiveles = liveKpis ? liveKpis.total_landings : new Set(wells.map((w) => w.nivel)).size;
  const avgLong = liveKpis
    ? Math.round(liveKpis.longitud_promedio_ponderada)
    : wells.length > 0
      ? Math.round(wells.reduce((a, b) => a + b.long, 0) / wells.length)
      : 0;

  const uniqueAreas = Array.from(new Set(wells.map((w) => w.area)));
  const uniqueAdrs = Array.from(new Set(wells.map((w) => w.adr)));
  const uniqueFluidos = Array.from(new Set(wells.map((w) => w.fluido)));

  // Wells visible in Map (respecting QA/QC solo anomalías and year animation if active)
  const mapWells = wells.filter((w) => {
    if (qaqcSoloMapa && !w.anomaliaQaqc) return false;
    if (animOn) {
      return animMode === 'Acumulado' ? w.anio <= animYear : w.anio === animYear;
    }
    return true;
  });

  // Group counts for Legend
  const legendByFluid = (['Oil', 'Gas'] as const)
    .map((fluid) => {
      const subset = mapWells.filter((w) => w.fluido === fluid);
      const counts = new Map<string, number>();
      subset.forEach((w) => {
        const k = getWellColorKey(w, colorMode, marco, categoryMode);
        counts.set(k, (counts.get(k) ?? 0) + 1);
      });
      return {
        fluid,
        total: subset.length,
        rows: Array.from(counts.entries()).map(([key, count]) => ({
          key,
          count,
          color: getColorForKey(key, colorMode),
        })),
      };
    })
    .filter((b) => b.total > 0);

  // Activity by Year counts
  const years = [2024, 2025, 2026, 2027, 2028];
  const activityByYear = years.map((y) => {
    const sub = wells.filter((w) => w.anio === y);
    return {
      year: y,
      oil: sub.filter((w) => w.fluido === 'Oil').length,
      gas: sub.filter((w) => w.fluido === 'Gas').length,
      total: sub.length,
    };
  });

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
          <span className="mapeo-subtitle-label">Archivo fuente:</span> Inv_4Q25_Oficial.xlsx
        </div>
      </div>

      {/* 4 KPI Cards */}
      <KpiRow
        items={[
          {
            label: 'Pozos',
            value: wells.length.toLocaleString('es-AR'),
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
      <div className="st-tabs-list">
        {(['Mapa', 'Gun Barrel', 'Mapa de EUR', 'Datos'] as SubTab[]).map((t) => (
          <button
            key={t}
            type="button"
            className={`st-tab-btn ${subTab === t ? 'active' : ''}`}
            onClick={() => setSubTab(t)}
          >
            {t}
          </button>
        ))}
      </div>

      {/* SUB-TAB 1: MAPA */}
      {subTab === 'Mapa' && (
        <div>
          <Expander title="🔎 Localizar pozos o PAD en el mapa" defaultExpanded={false}>
            <div className="st-cols-2">
              <MultiSelect
                label="Buscar Pozo DBU"
                options={wells.map((w) => w.pozoDbu)}
                selected={locatorWells}
                onChange={setLocatorWells}
                placeholder="Seleccionar pozo(s)..."
              />
              <MultiSelect
                label="Buscar PAD"
                options={Array.from(new Set(wells.map((w) => w.pad)))}
                selected={locatorPads}
                onChange={setLocatorPads}
                placeholder="Seleccionar PAD(s)..."
              />
            </div>
          </Expander>

          {/* Quick Layer Bar (6 toggles matching map_enhancements.py) */}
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
            />
            <Toggle
              label="📍 Landing points"
              checked={mapConfig.showLandingPoints}
              onChange={(v) => onChangeMapConfig({ ...mapConfig, showLandingPoints: v })}
            />
            <Toggle
              label="〰️ Sólo rama"
              checked={mapConfig.geometryMode === 'Rama Landing → Ending'}
              onChange={(v) =>
                onChangeMapConfig({
                  ...mapConfig,
                  geometryMode: v ? 'Rama Landing → Ending' : 'Todo completo',
                })
              }
            />
          </div>

          {/* Map + Side Legend [4.8, 2.0] */}
          <div className={`map-legend-split ${mapConfig.showSideLegend ? '' : 'no-legend'}`}>
            <div className="st-container-border" style={{ position: 'relative', padding: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                <span style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>
                  Mapa de Inventario {marco} · Color por {colorMode}
                  {animOn ? ` · Año ${animYear} (${animMode})` : ''}
                </span>
                <span style={{ fontSize: '0.75rem', color: '#6B7280' }}>
                  Gauss-Krüger Faja 2 (EPSG:22182) · {mapWells.length} pozos visibles
                </span>
              </div>

              <svg
                viewBox="100 70 770 420"
                style={{
                  width: '100%',
                  height: '470px',
                  background: '#FAFBFD',
                  borderRadius: '6px',
                  border: '1px solid #E5E7EB',
                }}
              >
                {/* Grid */}
                {mapConfig.showGrid && (
                  <g stroke="#E5E7EB" strokeWidth="1" strokeDasharray="3,3">
                    {[150, 250, 350, 450, 550, 650, 750].map((x) => (
                      <line key={`gx-${x}`} x1={x} y1={70} x2={x} y2={490} />
                    ))}
                    {[120, 200, 280, 360, 440].map((y) => (
                      <line key={`gy-${y}`} x1={100} y1={y} x2={870} y2={y} />
                    ))}
                  </g>
                )}

                {/* Fluidos KMZ zone shading */}
                {mapConfig.showFluidosPolygonsKmz && (
                  <g opacity={0.14}>
                    <rect x="130" y="90" width="430" height="375" rx="18" fill="#16A34A" />
                    <rect x="570" y="275" width="275" height="175" rx="18" fill="#DC2626" />
                  </g>
                )}

                {/* Áreas KMZ Polygons */}
                {mapConfig.showAreaPolygonsKmz &&
                  KMZ_POLYGONS.map((poly) => (
                    <g key={poly.name}>
                      <polygon
                        points={poly.points}
                        fill="rgba(21, 96, 130, 0.04)"
                        stroke="#64748B"
                        strokeWidth="1.4"
                        strokeDasharray="5,4"
                      />
                      {mapConfig.showNeighborAdrNames && (
                        <text x={poly.labelX} y={poly.labelY} textAnchor="middle" fontSize="11" fill="#475569" fontWeight="700">
                          {poly.name}
                        </text>
                      )}
                    </g>
                  ))}

                {/* Well Trajectories (Boca -> LP -> EP) */}
                {mapWells.map((w) => {
                  const colorKey = getWellColorKey(w, colorMode, marco, categoryMode);
                  const strokeColor = getColorForKey(colorKey, colorMode);
                  const isHighlighted =
                    locatorWells.includes(w.pozoDbu) ||
                    locatorPads.includes(w.pad) ||
                    (qaqcResaltarMapa && Boolean(w.anomaliaQaqc));
                  const onlyBranch = mapConfig.geometryMode === 'Rama Landing → Ending';
                  const onlyBoca = mapConfig.geometryMode === 'Sólo Boca de Pozo';

                  return (
                    <g
                      key={w.pozoDbu}
                      style={{ cursor: 'pointer' }}
                      onMouseEnter={() => setHoveredWell(w)}
                      onMouseLeave={() => setHoveredWell(null)}
                    >
                      {!onlyBoca && (
                        <polyline
                          points={
                            onlyBranch
                              ? `${w.xLp},${w.yLp} ${w.xEp},${w.yEp}`
                              : `${w.xBoca},${w.yBoca} ${w.xLp},${w.yLp} ${w.xEp},${w.yEp}`
                          }
                          fill="none"
                          stroke={isHighlighted ? '#FF00A8' : strokeColor}
                          strokeWidth={(isHighlighted ? 3.5 : 2.1) * mapConfig.lineWidthMultiplier}
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      )}
                      {!onlyBranch && (
                        <circle
                          cx={w.xBoca}
                          cy={w.yBoca}
                          r={onlyBoca ? 5 : 3.2}
                          fill="#1F2937"
                          stroke="#FFFFFF"
                          strokeWidth="1"
                        />
                      )}
                      {mapConfig.showLandingPoints && !onlyBoca && (
                        <circle
                          cx={w.xLp}
                          cy={w.yLp}
                          r={4}
                          fill={strokeColor}
                          stroke="#111827"
                          strokeWidth="0.9"
                        />
                      )}
                      {labelMode !== 'NINGUNA' && (
                        <text
                          x={w.xEp + 6}
                          y={w.yEp + 3}
                          fontSize={mapConfig.labelSize}
                          fill="#1F2937"
                          fontWeight="600"
                        >
                          {labelMode === 'POZO' ? w.pozoDbu : w.pad}
                        </text>
                      )}
                    </g>
                  );
                })}

                {/* Group AdR Labels */}
                {mapConfig.groupLabelMode !== 'Ninguna' &&
                  KMZ_POLYGONS.map((poly) => (
                    <g key={`lbl-${poly.name}`} transform={`translate(${poly.labelX}, ${poly.labelY + 20})`}>
                      <rect x="-58" y="-12" width="116" height="22" rx="6" fill="#0065BD" opacity="0.92" />
                      <text x="0" y="3" textAnchor="middle" fontSize="10" fontWeight="700" fill="#FFFFFF">
                        {mapConfig.groupLabelMode === 'AdR' ? poly.adr : poly.name}
                      </text>
                    </g>
                  ))}
              </svg>

              {/* Hover Tooltip */}
              {hoveredWell && (
                <div
                  style={{
                    position: 'absolute',
                    top: '46px',
                    left: '20px',
                    background: 'rgba(17, 24, 39, 0.92)',
                    color: '#FFFFFF',
                    padding: '0.5rem 0.75rem',
                    borderRadius: '6px',
                    fontSize: '0.78rem',
                    pointerEvents: 'none',
                    lineHeight: 1.4,
                  }}
                >
                  <div style={{ fontWeight: 700, color: '#7DD3FC' }}>{hoveredWell.pozoDbu}</div>
                  <div>Pad: {hoveredWell.pad} · Área: {hoveredWell.area}</div>
                  <div>Nivel: {hoveredWell.nivel} · Fluido: {hoveredWell.fluido}</div>
                  <div>
                    Categoría ({marco}): <b>{getWellCategory(hoveredWell, marco, categoryMode)}</b> · Año: {hoveredWell.anio}
                  </div>
                  <div>Long: {hoveredWell.long} m</div>
                </div>
              )}
            </div>

            {/* Side Legend */}
            {mapConfig.showSideLegend && (
              <div>
                <h4 className="legend-panel-title">Leyenda</h4>
                {legendByFluid.map((block) => (
                  <div key={block.fluid}>
                    <div className="legend-fluid-header">
                      {block.fluid} ({block.total} pozos)
                    </div>
                    <table className="legend-table">
                      <thead>
                        <tr>
                          <th>{colorMode}</th>
                          <th style={{ textAlign: 'right' }}>Pozos</th>
                        </tr>
                      </thead>
                      <tbody>
                        {block.rows.map((r) => (
                          <tr key={r.key}>
                            <td>
                              <span className="legend-swatch" style={{ background: r.color }} />
                              {r.key}
                            </td>
                            <td style={{ textAlign: 'right', fontWeight: 700 }}>{r.count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Year Animation Bar */}
          <div className="st-container-border" style={{ marginTop: '0.85rem', marginBottom: '0.85rem' }}>
            <div style={{ fontSize: '0.88rem', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)', marginBottom: '0.45rem' }}>
              🎬 Reproducción temporal por Año de PEM
            </div>
            <div className="st-cols-5-anim">
              <Toggle label="Generar animación" checked={animOn} onChange={setAnimOn} />
              <div className="st-field" style={{ marginBottom: 0 }}>
                <label className="st-label">Modo</label>
                <div style={{ display: 'flex', gap: '0.75rem', fontSize: '0.82rem' }}>
                  <label>
                    <input
                      type="radio"
                      checked={animMode === 'Acumulado'}
                      onChange={() => setAnimMode('Acumulado')}
                    />{' '}
                    Acumulado
                  </label>
                  <label>
                    <input
                      type="radio"
                      checked={animMode === 'Por año'}
                      onChange={() => setAnimMode('Por año')}
                    />{' '}
                    Por año
                  </label>
                </div>
              </div>
              <div className="st-field" style={{ marginBottom: 0 }}>
                <label className="st-label">Velocidad</label>
                <select className="st-select" defaultValue="Normal">
                  <option>Lenta</option>
                  <option>Normal</option>
                  <option>Rápida</option>
                </select>
              </div>
              <div className="st-field" style={{ marginBottom: 0 }}>
                <label className="st-label">Desde año</label>
                <select className="st-select" defaultValue="2024">
                  {years.map((y) => (
                    <option key={y}>{y}</option>
                  ))}
                </select>
              </div>
              <div className="st-field" style={{ marginBottom: 0 }}>
                <label className="st-label">Año actual: {animYear}</label>
                <input
                  type="range"
                  min={2024}
                  max={2028}
                  value={animYear}
                  onChange={(e) => setAnimYear(Number(e.target.value))}
                  className="st-slider"
                />
              </div>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginTop: '0.6rem', paddingTop: '0.5rem', borderTop: '1px solid #E5E7EB' }}>
              <span style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--mapeo-primary, #0065BD)' }}>💾 Descargar animación para PowerPoint:</span>
              <select
                className="st-select"
                style={{ width: '280px' }}
                value={animExportFmt}
                onChange={(e) => setAnimExportFmt(e.target.value as 'gif' | 'pptx' | 'zip')}
              >
                <option value="gif">GIF animado (para insertar en PowerPoint)</option>
                <option value="pptx">PowerPoint .pptx (GIF + 1 diapositiva por año)</option>
                <option value="zip">ZIP de imágenes PNG (1 por año)</option>
              </select>
              <button
                type="button"
                className="st-btn primary"
                onClick={async () => {
                  if (!activeFilterDto) return;
                  try {
                    onNotifyAction?.(`Generando animación (${animExportFmt.toUpperCase()})...`);
                    const fn = await mastersApi.downloadAnimation(activeFilterDto, animExportFmt, animMode, colorMode);
                    onNotifyAction?.(`Animación descargada: ${fn}`);
                  } catch {
                    onNotifyAction?.('Backend offline: inicie FastAPI para exportar GIF/PPTX/ZIP');
                  }
                }}
              >
                Generar y Descargar
              </button>
            </div>
          </div>

          {/* Expanders below Map */}
          <Expander title="📊 Actividad por Año - Oil / Gas y detalle por categoría" defaultExpanded={false}>
            <ActivityStackedChart
              wells={wells}
              marco={marco}
              categoryMode={categoryMode}
              colorMode={colorMode}
              activityLabelMode={activityLabelMode}
              activityLabelPosition={activityLabelPosition}
              activityLabelOrientation={activityLabelOrientation}
            />
          </Expander>

          <ClassificationSummarySection
            wells={wells}
            marco={marco}
            categoryMode={categoryMode}
          />

          <Expander title="📅 RESERVAS vs PA" defaultExpanded={false}>
            <Checkbox label="Calcular comparativa Reservas vs Plan Anual (PA)" checked={calcPa} onChange={setCalcPa} />
            {calcPa && (
              <KpiRow
                items={[
                  { label: 'Pozos en Reservas y PA', value: String(livePaCompare ? livePaCompare.en_reservas_y_pa : wells.filter((w) => w.enPa).length) },
                  { label: 'Solo en Reservas', value: String(livePaCompare ? livePaCompare.solo_en_reservas : wells.filter((w) => !w.enPa).length) },
                  { label: 'Solo en PA', value: String(livePaCompare ? livePaCompare.solo_en_pa : 2) },
                ]}
              />
            )}
          </Expander>

          <Expander title="📋✅ Control de calidad de datos (QA/QC)" defaultExpanded={false}>
            <KpiRow
              items={[
                { label: 'Total Pozos Evaluados', value: String(liveQaqc ? liveQaqc.total_wells_evaluated : wells.length) },
                { label: 'Anomalías Detectadas', value: String(liveQaqc ? liveQaqc.unique_wells_with_anomalies : wells.filter((w) => w.anomaliaQaqc).length) },
                { label: 'Completitud Crítica', value: liveQaqc ? `${liveQaqc.critical_completeness_pct}%` : '98.4%' },
              ]}
            />
          </Expander>
        </div>
      )}

      {/* SUB-TAB 2: GUN BARREL */}
      {subTab === 'Gun Barrel' && (
        <div>
          <div className="st-alert info">
            ℹ️ Gun Barrel se calcula bajo demanda para mantener rápida la carga general del tablero.
            Activá la opción inferior si necesitás visualizar esta sección.
          </div>
          <Checkbox label="Calcular Gun Barrel" checked={calcGunBarrel} onChange={setCalcGunBarrel} />
          {!calcGunBarrel ? (
            <div className="st-alert" style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF' }}>
              Gun Barrel desactivado. Activá 'Calcular Gun Barrel' para construir la visualización.
            </div>
          ) : (
            <div>
              <div className="st-cols-3" style={{ marginBottom: '0.6rem' }}>
                <div className="st-field">
                  <label className="st-label">Línea guía de selección</label>
                  <select
                    className="st-select"
                    value={gunGuideMode}
                    onChange={(e) => setGunGuideMode(e.target.value as 'Ninguna' | 'Línea vertical X' | 'Línea horizontal Y')}
                  >
                    <option value="Ninguna">Ninguna</option>
                    <option value="Línea vertical X">Línea vertical X</option>
                    <option value="Línea horizontal Y">Línea horizontal Y</option>
                  </select>
                </div>
                <div className="st-field">
                  <label className="st-label">Eje horizontal Gun Barrel</label>
                  <select
                    className="st-select"
                    value={gunAxisMode}
                    onChange={(e) => setGunAxisMode(e.target.value as 'Automático simple' | 'Este-Oeste / X fijo' | 'Norte-Sur / Y fijo')}
                  >
                    <option value="Automático simple">Automático simple</option>
                    <option value="Este-Oeste / X fijo">Este-Oeste / X fijo</option>
                    <option value="Norte-Sur / Y fijo">Norte-Sur / Y fijo</option>
                  </select>
                </div>
                <div className="st-field">
                  <label className="st-label">Tolerancia de línea guía [m]: {gunToleranceM} m</label>
                  <input
                    type="range"
                    min={50}
                    max={2500}
                    step={50}
                    value={gunToleranceM}
                    onChange={(e) => setGunToleranceM(Number(e.target.value))}
                    className="st-slider"
                  />
                </div>
              </div>
              <KpiRow
                items={[
                  { label: 'Pozos Gun Barrel', value: String(liveGunBarrel ? liveGunBarrel.kpis.pozos_gun_barrel : wells.length) },
                  { label: 'Pads', value: String(liveGunBarrel ? liveGunBarrel.kpis.pads : uniquePads) },
                  { label: 'Landings', value: String(liveGunBarrel ? liveGunBarrel.kpis.landings : uniqueNiveles) },
                  { label: 'Eje Gun Barrel', value: liveGunBarrel ? liveGunBarrel.kpis.eje_efectivo : (gunGuideMode === 'Línea vertical X' ? 'Norte-Sur / Y' : 'Este-Oeste / X') },
                  { label: 'Espaciamiento Mediano', value: `${liveGunBarrel ? liveGunBarrel.kpis.espaciamiento_mediano_m : 265} m` },
                ]}
              />
              <div className="st-container-border">
                <div style={{ fontWeight: 700, fontSize: '0.9rem', color: 'var(--mapeo-primary, #0065BD)', fontFamily: 'var(--st-font-display)', marginBottom: '0.5rem' }}>
                  Corte Transversal Estratigráfico (Gun Barrel · Vaca Muerta)
                </div>
                <svg viewBox="0 0 800 320" style={{ width: '100%', height: '320px', background: '#FAFBFD' }}>
                  {NIVEL_ORDER.map((niv, idx) => {
                    const y = 35 + idx * 55;
                    return (
                      <g key={niv}>
                        <rect x="130" y={y} width="650" height="52" fill={idx % 2 === 0 ? '#F1F5F9' : '#FFFFFF'} stroke="#CBD5E1" />
                        <text x="120" y={y + 30} textAnchor="end" fontSize="11" fontWeight="700" fill="#334155">
                          {niv}
                        </text>
                      </g>
                    );
                  })}
                  {wells.map((w, idx) => {
                    const nivIdx = Math.max(0, NIVEL_ORDER.indexOf(w.nivel));
                    const cx = 160 + ((idx * 42) % 600);
                    const cy = 61 + nivIdx * 55;
                    const color = getColorForKey(getWellColorKey(w, colorMode, marco, categoryMode), colorMode);
                    return (
                      <g key={w.pozoDbu}>
                        <circle cx={cx} cy={cy} r={8} fill={color} stroke="#111827" strokeWidth="1.2" />
                        <text x={cx} y={cy - 12} textAnchor="middle" fontSize="9" fontWeight="700" fill="#1F2937">
                          {w.pozoDbu}
                        </text>
                      </g>
                    );
                  })}
                </svg>
              </div>
            </div>
          )}
        </div>
      )}

      {/* SUB-TAB 3: MAPA DE EUR */}
      {subTab === 'Mapa de EUR' && (
        <div>
          <KpiRow
            items={[
              { label: 'Pozos', value: String(wells.length) },
              { label: 'Pads', value: String(uniquePads) },
              { label: 'EUR Oil Promedio', value: `${Math.round(wells.reduce((a, b) => a + b.eurOilKbbl, 0) / Math.max(1, wells.length))} Kbbl` },
              { label: 'EUR Gas Promedio', value: `${Math.round(wells.reduce((a, b) => a + b.eurGasMm3, 0) / Math.max(1, wells.length))} MMm³` },
            ]}
          />
          <DataTable
            columns={['Pozo DBU', 'Área', 'Fluido', 'Nivel', 'Pozo Tipo', 'EUR Oil (Kbbl)', 'EUR Gas (MMm³)']}
            rows={wells.map((w) => ({
              'Pozo DBU': w.pozoDbu,
              Área: w.area,
              Fluido: w.fluido,
              Nivel: w.nivel,
              'Pozo Tipo': w.poti,
              'EUR Oil (Kbbl)': w.eurOilKbbl,
              'EUR Gas (MMm³)': w.eurGasMm3,
            }))}
          />
        </div>
      )}

      {/* SUB-TAB 4: DATOS */}
      {subTab === 'Datos' && (
        <div>
          <DataTable
            columns={['Pozo DBU', 'Pad', 'AdR', 'Área', 'Fluido', 'Nivel', `Cat ${marco}`, 'Año', 'Long (m)', 'Pozo Tipo']}
            rows={wells.map((w) => ({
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
            }))}
          />
          <div style={{ marginTop: '0.75rem' }}>
            <Expander title="⬇️ Descargas de datos filtrados" defaultExpanded={false}>
              <div style={{ display: 'flex', gap: '0.75rem' }}>
                <button
                  type="button"
                  className="st-btn"
                  onClick={async () => {
                    if (activeFilterDto) {
                      try {
                        const fn = await mastersApi.downloadTxtReport(activeFilterDto, 'inventory');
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
                    const blob = new Blob([lines.join('\n')], { type: 'text/tab-separated-values;charset=utf-8' });
                    const url = URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = `datos_filtrados_${marco.toLowerCase()}_tabulado.txt`;
                    a.click();
                    URL.revokeObjectURL(url);
                    onNotifyAction?.('TXT tabulado descargado');
                  }}
                >
                  Descargar TXT tabulado ({wells.length} filas)
                </button>
                <button
                  type="button"
                  className="st-btn primary"
                  onClick={async () => {
                    if (!activeFilterDto) return;
                    try {
                      onNotifyAction?.('Exportando Excel (.xlsx) con Polars + XlsxWriter...');
                      const fn = await mastersApi.downloadExcelReport(activeFilterDto, 'inventory');
                      onNotifyAction?.(`Excel descargado: ${fn}`);
                    } catch {
                      onNotifyAction?.('Inicie FastAPI para exportar .xlsx nativo con Polars + XlsxWriter');
                    }
                  }}
                >
                  Descargar Excel (.xlsx)
                </button>
              </div>
            </Expander>
          </div>
        </div>
      )}
    </div>
  );
};
