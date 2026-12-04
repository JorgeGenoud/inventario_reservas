import React from 'react';
import type { WellRecord } from '../../../domain/models/well';
import type { KmzPlacemarkDto } from '../../../api/mastersApi';
import { DataTable, Expander, KpiRow } from '../../ui/StreamlitWidgets';
import { ContinuousGeoMap, ContinuousPalette } from '../../map/ContinuousGeoMap';
import type { MapConfigState } from '../../Sidebar';

export interface PtGorMapSubTabProps {
  wells: WellRecord[];
  gorWells: WellRecord[];
  gorKpis: {
    totalPozos: number; totalPads: number; totalLandings: number; gorPromPoti: number; potiCount: number;
  };
  gorPalette: ContinuousPalette;
  setGorPalette: (v: ContinuousPalette) => void;
  gorMapStyle: 'Color por GOR' | 'Burbujas GOR';
  setGorMapStyle: (v: 'Color por GOR' | 'Burbujas GOR') => void;
  gorScalePos: 'Arriba' | 'Izquierda' | 'Derecha' | 'Debajo';
  setGorScalePos: (v: 'Arriba' | 'Izquierda' | 'Derecha' | 'Debajo') => void;
  calcularAnalisisGor: boolean;
  setCalcularAnalisisGor: (v: boolean) => void;
  searchResumenGor: string;
  setSearchResumenGor: (v: string) => void;
  searchDatosUsadosGor: string;
  setSearchDatosUsadosGor: (v: string) => void;
  resumenPorPotiGorRows: Record<string, string | number>[];
  datosUsadosGorRows: Record<string, string | number>[];
  analisisGorStats: {
    count: number;
    min: number;
    max: number;
    mean: number;
    p10: number;
    p50: number;
    p90: number;
    bins: Array<{ x0: number; x1: number; count: number }>;
    maxBinCount: number;
    yAxisMax: number;
    yTicks: number[];
    xAxisMax: number;
    xTicks: Array<{ xVal: number; label: string }>;
  } | null;
  gorHistContainerRef: React.RefObject<HTMLDivElement | null>;
  gorHistWidth: number;
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  mapConfig?: MapConfigState;
}

export const PtGorMapSubTab: React.FC<PtGorMapSubTabProps> = ({
  wells,
  gorWells,
  gorKpis,
  gorPalette,
  setGorPalette,
  gorMapStyle,
  setGorMapStyle,
  gorScalePos,
  setGorScalePos,
  calcularAnalisisGor,
  setCalcularAnalisisGor,
  searchResumenGor,
  setSearchResumenGor,
  searchDatosUsadosGor,
  setSearchDatosUsadosGor,
  resumenPorPotiGorRows,
  datosUsadosGorRows,
  analisisGorStats,
  gorHistContainerRef,
  gorHistWidth,
  liveKmzPolygons,
  liveFluidosPolygons,
  mapConfig,
}) => (
        <div id="mapa-gor-po-ti" style={{ scrollMarginTop: '3.75rem' }}>
          <h3 style={{ fontSize: '1.35rem', color: '#0065BD', margin: '0.2rem 0 0.85rem 0', fontWeight: 800 }}>
            Mapa GOR PoTi
          </h3>

          {/* Alerta warning Streamlit */}
          <div style={{
            background: '#FFFBEB',
            border: '1.2px solid #FDE68A',
            color: '#92400E',
            borderRadius: '0.375rem',
            padding: '0.65rem 0.95rem',
            fontSize: '0.88rem',
            fontWeight: 600,
            marginBottom: '0.85rem',
            display: 'flex',
            alignItems: 'center',
            gap: '0.5rem',
          }}>
            <span>⚠️</span>
            <span>Se detectaron 4 P Tipo con más de un valor distinto de GOR_PoTi. Para evitar duplicar pozos, se usó la primera ocurrencia de cada P Tipo.</span>
          </div>

          {/* KPIs superiores del Mapa GOR PoTi */}
          <div style={{ marginBottom: '1rem' }}>
            <KpiRow
              items={[
                {
                  label: 'Pozos',
                  value: gorKpis.totalPozos.toLocaleString('es-AR'),
                  help: 'Cantidad de pozos en la selección actual.',
                },
                {
                  label: 'Pads',
                  value: gorKpis.totalPads.toLocaleString('es-AR'),
                },
                {
                  label: 'Landings',
                  value: gorKpis.totalLandings.toLocaleString('es-AR'),
                },
                {
                  label: 'PoTi considerados',
                  value: gorKpis.potiCount.toLocaleString('es-AR'),
                  help: 'Cantidad de PoTi considerados = cantidad de P Tipo únicos de la selección actual que tienen GOR_PoTi válido y positivo.',
                },
                {
                  label: 'GOR_Prom_POTI [m3/m3]',
                  value: gorKpis.gorPromPoti.toLocaleString('es-AR'),
                  help: 'GOR Promedio Ponderado del POTI = Suma (GOR_PoTi x Cantidad de Pozos Asociados al POTI) / Suma (Cantidad de Pozos Asociados al POTI). El cálculo usa la selección actual del tablero.',
                },
              ]}
              columns={5}
            />
          </div>

          {/* Banner informativo de variable */}
          <div style={{
            background: '#EBF8FF',
            border: '1.5px solid #7FD4FA',
            color: '#0F4C66',
            borderRadius: '0.375rem',
            padding: '0.65rem 0.95rem',
            fontSize: '0.88rem',
            fontWeight: 600,
            marginBottom: '1rem',
          }}>
            ℹ️ La variable GOR_PoTi corresponde al GOR del Pozo Tipo (PoTi), no de un área ni de un pozo en particular.
          </div>

          {/* Configuración del Mapa GOR PoTi */}
          <div style={{
            border: '1px solid #CBD5E1',
            borderRadius: '0.5rem',
            padding: '0.85rem 1rem',
            background: '#F8FAFC',
            marginBottom: '1.25rem',
          }}>
            <div style={{ color: '#0065BD', fontSize: '1.02rem', fontWeight: 900, marginBottom: '0.65rem' }}>
              Configuración del Mapa GOR PoTi
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1rem' }}>
              <div className="st-field">
                <label className="st-label">Paleta</label>
                <select
                  className="st-select"
                  value={gorPalette}
                  onChange={(e) => setGorPalette(e.target.value as ContinuousPalette)}
                >
                  <option value="Clima">Clima</option>
                  <option value="Viridis">Viridis</option>
                  <option value="Turbo">Turbo</option>
                  <option value="Plasma">Plasma</option>
                </select>
              </div>

              <div className="st-field">
                <label className="st-label">Ubicación escala</label>
                <select
                  className="st-select"
                  value={gorScalePos}
                  onChange={(e) => setGorScalePos(e.target.value as any)}
                >
                  <option value="Derecha">Derecha</option>
                  <option value="Izquierda">Izquierda</option>
                  <option value="Arriba">Arriba</option>
                  <option value="Debajo">Debajo</option>
                </select>
              </div>

              <div className="st-field">
                <label className="st-label">Tipo de mapa</label>
                <select
                  className="st-select"
                  value={gorMapStyle}
                  onChange={(e) => setGorMapStyle(e.target.value as any)}
                >
                  <option value="Color por GOR">Color por GOR</option>
                  <option value="Burbujas GOR">Burbujas GOR</option>
                </select>
              </div>
            </div>
          </div>

          {/* Render del Mapa interactivo */}
          <ContinuousGeoMap
            title="Mapa de GOR_PoTi [m3/m3]"
            metricLabel="GOR_PoTi"
            unit="m³/m³"
            wells={gorWells.length > 0 ? gorWells : wells}
            getValue={(w) => w.gor}
            palette={gorPalette}
            scalePosition={gorScalePos}
            mapStyle={gorMapStyle}
            liveKmzPolygons={liveKmzPolygons}
            liveFluidosPolygons={liveFluidosPolygons}
            showAreaPolygonsKmz={mapConfig?.showAreaPolygonsKmz ?? true}
            showFluidosPolygonsKmz={mapConfig?.showFluidosPolygonsKmz ?? false}
            geometryMode={mapConfig?.geometryMode ?? 'Todo completo'}
          />

          <hr style={{ border: 'none', borderTop: '1px solid #CBD5E1', margin: '1.5rem 0' }} />

          {/* 1) Datos usados en Mapa GOR PoTi */}
          <div id="datos-usados-mapa-gor-poti" style={{ marginBottom: '1.5rem' }}>
            <Expander title="Ver datos usados en Mapa GOR PoTi" defaultExpanded={false}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                <input
                  type="text"
                  placeholder="Buscar por Pozo, Pad, Pozo Tipo, Área..."
                  value={searchDatosUsadosGor}
                  onChange={(e) => setSearchDatosUsadosGor(e.target.value)}
                  style={{
                    padding: '0.35rem 0.65rem',
                    borderRadius: '0.25rem',
                    border: '1px solid #94A3B8',
                    fontSize: '0.84rem',
                    width: '17.5rem',
                  }}
                />
                <span style={{ fontSize: '0.82rem', color: '#64748B' }}>
                  Mostrando las primeras {datosUsadosGorRows.length} filas
                </span>
              </div>
              <DataTable
                columns={[
                  'AdR',
                  'Area',
                  'Trimestre',
                  'Pozo',
                  'Pad',
                  'P Tipo',
                  'Zona',
                  'GOR_PoTi [m3/m3]',
                ]}
                rows={datosUsadosGorRows}
              />
            </Expander>
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid #CBD5E1', margin: '1.5rem 0' }} />

          {/* 2) Resumen por Pozo Tipo (en Mapa GOR PoTi) */}
          <div id="resumen-por-pozo-tipo" style={{ scrollMarginTop: '3.75rem', marginBottom: '1.5rem' }}>
            <h3 style={{ fontSize: '1.25rem', color: '#0065BD', margin: '0 0 0.5rem 0', fontWeight: 800 }}>
              Resumen por Pozo Tipo
            </h3>

            <div style={{
              background: '#EFF6FF',
              border: '1px solid #BFDBFE',
              color: '#1E40AF',
              padding: '0.55rem 0.85rem',
              borderRadius: '0.375rem',
              fontSize: '0.88rem',
              fontWeight: 600,
              marginBottom: '0.75rem',
            }}>
              Se muestran todas las {resumenPorPotiGorRows.length.toLocaleString('es-AR')} filas disponibles del Resumen por Pozo Tipo.
            </div>

            <div style={{ marginBottom: '0.65rem' }}>
              <input
                type="text"
                placeholder="Buscar por Pozo Tipo, Área, AdR..."
                value={searchResumenGor}
                onChange={(e) => setSearchResumenGor(e.target.value)}
                style={{
                  padding: '0.35rem 0.65rem',
                  borderRadius: '0.25rem',
                  border: '1px solid #94A3B8',
                  fontSize: '0.84rem',
                  width: '17.5rem',
                }}
              />
            </div>

            <DataTable
              columns={[
                'AdR',
                'Area',
                'Trimestre',
                'P Tipo',
                'Pozos Asociados',
                'Zona',
                'GOR_PoTi [m3/m3]',
              ]}
              rows={resumenPorPotiGorRows}
            />
          </div>

          <hr style={{ border: 'none', borderTop: '1px solid #CBD5E1', margin: '1.5rem 0' }} />

          {/* 3) Análisis GOR PoTi - bajo demanda */}
          <div style={{ marginBottom: '1.5rem' }}>
            <Expander title="🧠 Análisis GOR PoTi" defaultExpanded={false}>
              <div style={{
                background: '#EBF8FF',
                border: '1.5px solid #7FD4FA',
                color: '#0F4C66',
                borderRadius: '0.5rem',
                padding: '0.75rem 0.95rem',
                fontWeight: 700,
                fontSize: '0.88rem',
                marginBottom: '0.75rem',
              }}>
                ℹ️ Este análisis calcula estadísticas descriptivas de GOR PoTi. Para mantener rápida la carga del tablero, se calcula solo cuando lo activás.
              </div>

              <div style={{ marginBottom: '0.75rem' }}>
                <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.9rem', cursor: 'pointer', fontWeight: 700, color: '#1E293B' }}>
                  <input
                    type="checkbox"
                    checked={calcularAnalisisGor}
                    onChange={(e) => setCalcularAnalisisGor(e.target.checked)}
                  />
                  <span>Calcular análisis GOR PoTi</span>
                </label>
              </div>

              {!calcularAnalisisGor ? (
                <div style={{
                  background: '#EFF6FF',
                  border: '1px solid #BFDBFE',
                  color: '#1E40AF',
                  padding: '0.65rem 0.9rem',
                  borderRadius: '0.375rem',
                  fontSize: '0.88rem',
                  fontWeight: 500,
                }}>
                  Análisis GOR PoTi desactivado. Activá la opción superior para calcular estadísticas.
                </div>
              ) : analisisGorStats ? (
                <div>
                  <div style={{ marginBottom: '1.5rem', maxWidth: '26.25rem' }}>
                    <DataTable
                      columns={['Métrica', 'Valor']}
                      rows={[
                        { 'Métrica': 'Pozos con GOR PoTi', 'Valor': analisisGorStats.count.toLocaleString('es-AR') },
                        { 'Métrica': 'Mínimo', 'Valor': analisisGorStats.min.toFixed(2) },
                        { 'Métrica': 'P10', 'Valor': analisisGorStats.p10.toFixed(2) },
                        { 'Métrica': 'P50 / Mediana', 'Valor': analisisGorStats.p50.toFixed(2) },
                        { 'Métrica': 'Promedio', 'Valor': analisisGorStats.mean.toFixed(2) },
                        { 'Métrica': 'P90', 'Valor': analisisGorStats.p90.toFixed(2) },
                        { 'Métrica': 'Máximo', 'Valor': analisisGorStats.max.toFixed(2) },
                      ]}
                    />
                  </div>

                  {/* Histograma Distribución GOR PoTi — proporciones 1:1 con Plotly legacy (height=420, full width) */}
                  <div
                    ref={gorHistContainerRef}
                    style={{
                      width: '100%',
                      background: '#FFFFFF',
                      border: '1px solid #E2E8F0',
                      borderRadius: '0.5rem',
                      padding: '0.5rem 0.25rem',
                      marginTop: '1rem',
                    }}
                  >
                    {(() => {
                      const svgW = Math.max(480, gorHistWidth);
                      const svgH = 420;
                      const padL = 74;
                      const padR = 24;
                      const padT = 60;
                      const padB = 56;
                      const plotW = svgW - padL - padR;
                      const plotH = svgH - padT - padB;
                      const xMax = Math.max(1, analisisGorStats.xAxisMax);
                      const yMax = Math.max(1, analisisGorStats.yAxisMax);

                      return (
                        <svg
                          width={svgW}
                          height={svgH}
                          viewBox={`0 0 ${svgW} ${svgH}`}
                          style={{ width: '100%', height: `${svgH}px`, display: 'block', background: '#FFFFFF' }}
                        >
                          {/* Título centrado igual a app.py:L28606-L28615 */}
                          <text
                            x={svgW / 2}
                            y={32}
                            textAnchor="middle"
                            fontSize="18"
                            fontWeight={700}
                            fill="#156082"
                            fontFamily="Arial, sans-serif"
                          >
                            Distribución de GOR PoTi
                          </text>

                          {/* Gridlines horizontales y Ticks Eje Y (plotly_white) */}
                          {analisisGorStats.yTicks.map((val) => {
                            const y = padT + (1 - val / yMax) * plotH;
                            return (
                              <g key={`ygrid-${val}`}>
                                <line
                                  x1={padL}
                                  y1={y}
                                  x2={padL + plotW}
                                  y2={y}
                                  stroke={val === 0 ? '#C8D4E3' : '#EBF0F8'}
                                  strokeWidth={val === 0 ? 1.2 : 1}
                                />
                                <text
                                  x={padL - 10}
                                  y={y + 4}
                                  textAnchor="end"
                                  fontSize="12"
                                  fill="#2A3F5F"
                                  fontFamily="Arial, sans-serif"
                                >
                                  {val.toLocaleString('es-AR')}
                                </text>
                              </g>
                            );
                          })}

                          {/* Título Eje Y */}
                          <text
                            x={-(padT + plotH / 2)}
                            y={20}
                            transform="rotate(-90)"
                            textAnchor="middle"
                            fontSize="14"
                            fontWeight={400}
                            fill="#2A3F5F"
                            fontFamily="Arial, sans-serif"
                          >
                            Cantidad de pozos
                          </text>

                          {/* Barras del Histograma (nbinsx=30, marker=#156082, line=white 0.6) */}
                          {analisisGorStats.bins.map((b, i) => {
                            const x0 = padL + (b.x0 / xMax) * plotW;
                            const x1 = padL + (b.x1 / xMax) * plotW;
                            const w = Math.max(1, x1 - x0);
                            const h = (b.count / yMax) * plotH;
                            const y = padT + plotH - h;
                            return (
                              <g key={`bar-${i}`}>
                                <rect
                                  x={x0}
                                  y={y}
                                  width={w}
                                  height={h}
                                  fill="#156082"
                                  stroke="#FFFFFF"
                                  strokeWidth="0.6"
                                >
                                  <title>{`Rango: ${Math.round(b.x0).toLocaleString('es-AR')} - ${Math.round(b.x1).toLocaleString('es-AR')} m³/m³\nPozos: ${b.count.toLocaleString('es-AR')}`}</title>
                                </rect>
                              </g>
                            );
                          })}

                          {/* Ticks y Labels Eje X */}
                          {analisisGorStats.xTicks.map((t) => {
                            const x = padL + (t.xVal / xMax) * plotW;
                            return (
                              <g key={`xval-${t.label}`}>
                                <text
                                  x={x}
                                  y={padT + plotH + 20}
                                  textAnchor="middle"
                                  fontSize="12"
                                  fill="#2A3F5F"
                                  fontFamily="Arial, sans-serif"
                                >
                                  {t.label}
                                </text>
                              </g>
                            );
                          })}

                          {/* Título Eje X igual a app.py:L28616 */}
                          <text
                            x={padL + plotW / 2}
                            y={svgH - 12}
                            textAnchor="middle"
                            fontSize="14"
                            fontWeight={400}
                            fill="#2A3F5F"
                            fontFamily="Arial, sans-serif"
                          >
                            GOR PoTi
                          </text>
                        </svg>
                      );
                    })()}
                  </div>
                </div>
              ) : (
                <div style={{ color: '#E11D48', fontWeight: 600 }}>No hay valores positivos de GOR PoTi para analizar.</div>
              )}
            </Expander>
          </div>
        </div>
);
