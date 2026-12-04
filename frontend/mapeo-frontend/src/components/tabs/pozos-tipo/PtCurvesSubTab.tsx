import React from 'react';
import { WellRecord } from '../../../domain/models/well';
import { DataTable, Expander, KpiRow } from '../../ui/StreamlitWidgets';
import { TypeWellCurveChart } from '../../charts/TypeWellCurveChart';
import { POZOS_TIPO_TITLES } from '../../../theme/chartPalettes';
import { downloadTextFile } from '../../../utils/download';
import type { PtCurveItem, PtResumenItem } from './pozosTipoTypes';

export interface PtCurvesSubTabProps {
  wells: WellRecord[];
  sistemaUnidades: 'Métrico' | 'Imperial';
  setSistemaUnidades: (v: 'Métrico' | 'Imperial') => void;
  escenarioPt: 'P90' | 'P50';
  setEscenarioPt: (v: 'P90' | 'P50') => void;
  usarSoloCurvasFiltradas: boolean;
  setUsarSoloCurvasFiltradas: (v: boolean) => void;
  ptModoRapidoCurvas: boolean;
  setPtModoRapidoCurvas: (v: boolean) => void;
  mostrarResumenCompleto: boolean;
  setMostrarResumenCompleto: (v: boolean) => void;
  mostrarDetalleConsolidado: boolean;
  setMostrarDetalleConsolidado: (v: boolean) => void;
  mostrarDiagnosticoPt: boolean;
  setMostrarDiagnosticoPt: (v: boolean) => void;
  searchResumen: string;
  setSearchResumen: (v: string) => void;
  searchDetalle: string;
  setSearchDetalle: (v: string) => void;
  activeCurves: PtCurveItem[];
  fullResumen: PtResumenItem[];
  filteredResumen: PtResumenItem[];
  archivosConCurvasCount: number;
  totalPozosAsociados: number;
  potiCountMap: Record<string, number>;
  curveHeaderStats: {
    oilEurLabel: string;
    gasEurLabel: string;
    promEurOilTxt: string;
    promEurGasTxt: string;
    oilQmaxTxt: string;
    gasQmaxTxt: string;
  };
  resumenTableRows: Record<string, string | number>[];
  detalleTableRows: Record<string, string | number>[];
  exportDetalleCsv: () => void;
}

export const PtCurvesSubTab: React.FC<PtCurvesSubTabProps> = ({
  wells,
  sistemaUnidades,
  setSistemaUnidades,
  escenarioPt,
  setEscenarioPt,
  usarSoloCurvasFiltradas,
  setUsarSoloCurvasFiltradas,
  ptModoRapidoCurvas,
  setPtModoRapidoCurvas,
  mostrarResumenCompleto,
  setMostrarResumenCompleto,
  mostrarDetalleConsolidado,
  setMostrarDetalleConsolidado,
  mostrarDiagnosticoPt,
  setMostrarDiagnosticoPt,
  searchResumen,
  setSearchResumen,
  searchDetalle,
  setSearchDetalle,
  activeCurves,
  fullResumen,
  filteredResumen,
  archivosConCurvasCount,
  totalPozosAsociados,
  potiCountMap,
  curveHeaderStats,
  resumenTableRows,
  detalleTableRows,
  exportDetalleCsv,
}) => (
        <div>
          {/* Encabezado principal legacy: st.header("Curvas de Pozos Tipo") (app.py:L28637) */}
          <h2
            id="curvas-de-pozos-tipo"
            style={{
              fontSize: '1.65rem',
              fontWeight: 800,
              color: '#111827',
              margin: '0.15rem 0 0.85rem 0',
              scrollMarginTop: '3.75rem',
            }}
          >
            Curvas de Pozos Tipo
          </h2>

          {/* Dos recuadros lado a lado idénticos al legacy (app.py:L28670-L28727): Sistema de unidades | Escenario de curva */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '0.9rem' }}>
            <div
              style={{
                border: '1.5px solid rgba(21, 96, 130, 0.45)',
                borderRadius: '0.625rem',
                background: 'rgba(234, 243, 246, 0.22)',
                padding: '0.75rem 0.9rem',
              }}
            >
              <div style={{ fontSize: '0.86rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.5rem' }}>
                Sistema de unidades
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.55rem' }}>
                {(['Métrico', 'Imperial'] as const).map((u) => {
                  const selected = sistemaUnidades === u;
                  return (
                    <button
                      key={`u-${u}`}
                      type="button"
                      onClick={() => setSistemaUnidades(u)}
                      style={{
                        padding: '0.45rem 0.75rem',
                        borderRadius: '0.5rem',
                        cursor: 'pointer',
                        fontSize: '0.88rem',
                        backgroundColor: selected ? '#0065BD' : '#EBF8FF',
                        color: selected ? '#FFFFFF' : '#0065BD',
                        border: selected ? '2px solid #004A8F' : '1.5px solid #7FD4FA',
                        fontWeight: selected ? 800 : 700,
                        boxShadow: selected ? '0 2px 6px rgba(21, 96, 130, 0.18)' : 'none',
                      }}
                    >
                      {u}
                    </button>
                  );
                })}
              </div>
            </div>

            <div
              style={{
                border: '1.5px solid rgba(21, 96, 130, 0.45)',
                borderRadius: '0.625rem',
                background: 'rgba(234, 243, 246, 0.22)',
                padding: '0.75rem 0.9rem',
              }}
            >
              <div style={{ fontSize: '0.86rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.5rem' }}>
                Escenario de curva
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.55rem' }}>
                {(['P90', 'P50'] as const).map((sc) => {
                  const selected = escenarioPt === sc;
                  return (
                    <button
                      key={`sc-${sc}`}
                      type="button"
                      onClick={() => setEscenarioPt(sc)}
                      style={{
                        padding: '0.45rem 0.75rem',
                        borderRadius: '0.5rem',
                        cursor: 'pointer',
                        fontSize: '0.88rem',
                        backgroundColor: selected ? '#0065BD' : '#EBF8FF',
                        color: selected ? '#FFFFFF' : '#0065BD',
                        border: selected ? '2px solid #004A8F' : '1.5px solid #7FD4FA',
                        fontWeight: selected ? 800 : 700,
                        boxShadow: selected ? '0 2px 6px rgba(21, 96, 130, 0.18)' : 'none',
                      }}
                    >
                      {sc}
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Checkbox legacy debajo del Sistema de Unidades (app.py:L28796-L28803) */}
          <div style={{ marginBottom: '1rem' }}>
            <label
              title="Filtra las curvas por los P Tipo y por los archivos activos del inventario filtrado actual."
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '0.5rem',
                fontSize: '0.88rem',
                cursor: 'pointer',
                fontWeight: 600,
                color: '#1E293B',
              }}
            >
              <input
                type="checkbox"
                checked={usarSoloCurvasFiltradas}
                onChange={(e) => setUsarSoloCurvasFiltradas(e.target.checked)}
              />
              <span>Mostrar solo curvas usadas por la selección actual</span>
            </label>
          </div>

          {/* KPIs Pozos Tipo superiores (igual que en Streamlit) */}
          <KpiRow
            items={[
              { label: 'Pozo Tipo', value: String(fullResumen.length) },
              { label: 'Perfiles Pozo Tipo', value: String(activeCurves.length) },
              { label: 'Pozos Asociados', value: wells.length.toLocaleString('es-AR') },
              { label: sistemaUnidades === 'Imperial' ? 'Long_Prom_POTI [ft]' : 'Long_Prom_POTI [m]', value: sistemaUnidades === 'Imperial' ? '11.358' : '3.462' },
            ]}
          />

          <div style={{ fontSize: '0.90rem', fontWeight: 700, color: '#0065BD', margin: '-0.15rem 0 0.75rem 0' }}>
            Archivos con curvas consideradas: <span style={{ color: '#1F2937', fontWeight: 800 }}>{archivosConCurvasCount}</span>
          </div>

          <Expander title="Diagnóstico de filtros aplicados a Pozos Tipo" defaultExpanded={false}>
            <div style={{ marginBottom: '0.6rem' }}>
              <label
                title="Activá esta opción solo si necesitás auditar qué archivos y P Tipo están entrando en el cálculo. Mantenerlo desactivado mejora la velocidad."
                style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.86rem', cursor: 'pointer', fontWeight: 600, color: '#1E293B' }}
              >
                <input
                  type="checkbox"
                  checked={mostrarDiagnosticoPt}
                  onChange={(e) => setMostrarDiagnosticoPt(e.target.checked)}
                />
                <span>Mostrar diagnóstico detallado de filtros PT</span>
              </label>
            </div>
            {!mostrarDiagnosticoPt ? (
              <div style={{
                background: '#EBF8FF',
                border: '1.5px solid #7FD4FA',
                color: '#0F4C66',
                borderRadius: '0.625rem',
                padding: '0.65rem 0.90rem',
                fontWeight: 800,
                fontSize: '0.86rem',
              }}>
                ℹ️ Diagnóstico detallado desactivado para mejorar performance.
              </div>
            ) : (
              <div style={{ fontSize: '0.85rem', color: '#1F2937' }}>
                <div style={{ fontWeight: 700, marginBottom: '0.35rem' }}>Inventario filtrado actual</div>
                <div style={{ marginBottom: '0.75rem' }}>Pozos filtrados: <b>{wells.length.toLocaleString('es-AR')}</b></div>
                <div style={{ fontWeight: 700, marginBottom: '0.35rem' }}>P Tipo activos del inventario filtrado ({Object.keys(potiCountMap).length})</div>
                <DataTable
                  columns={['P Tipo', 'Pozos']}
                  rows={Object.entries(potiCountMap).slice(0, 50).map(([k, v]) => ({ 'P Tipo': k, Pozos: v }))}
                />
              </div>
            )}
          </Expander>

          {/* =====================================================
              SECCIÓN 1: RESUMEN POR POZO TIPO (#resumen-por-pozo-tipo)
          ===================================================== */}
          <div id="resumen-por-pozo-tipo" style={{ scrollMarginTop: '3.75rem', marginTop: '1.5rem', marginBottom: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', color: '#0065BD', margin: '0.5rem 0 0.85rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.4rem' }}>
              Resumen por Pozo Tipo
            </h3>

            <div style={{ background: '#FFFFFF', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #CBD5E1' }}>
              <div style={{
                background: '#EBF5FB',
                border: '1px solid #AED6F1',
                borderRadius: '0.375rem',
                padding: '0.5rem 0.8rem',
                color: '#154360',
                fontSize: '0.86rem',
                fontWeight: 600,
                marginBottom: '0.85rem',
              }}>
                ℹ️ {mostrarResumenCompleto
                  ? `Modo completo activo: mostrando ${filteredResumen.length.toLocaleString()} filas del Resumen por Pozo Tipo.`
                  : `Vista rápida: mostrando las primeras ${Math.min(100, filteredResumen.length)} filas de ${filteredResumen.length.toLocaleString()}.`}
              </div>

              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem', flexWrap: 'wrap', gap: '0.6rem' }}>
                <input
                  type="text"
                  placeholder="Buscar por Pozo Tipo o Archivo..."
                  value={searchResumen}
                  onChange={(e) => setSearchResumen(e.target.value)}
                  style={{
                    padding: '0.35rem 0.65rem',
                    borderRadius: '0.25rem',
                    border: '1px solid #94A3B8',
                    fontSize: '0.84rem',
                    width: '16.25rem',
                  }}
                />

                <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.375rem', fontSize: '0.86rem', cursor: 'pointer', fontWeight: 600, color: '#334155' }}>
                  <input
                    type="checkbox"
                    checked={mostrarResumenCompleto}
                    onChange={(e) => setMostrarResumenCompleto(e.target.checked)}
                  />
                  <span>Mostrar tabla completa del Resumen por Pozo Tipo</span>
                </label>
              </div>

              <DataTable
                columns={[
                  'Pozo Tipo',
                  'Pozos Asociados',
                  'Qi Oil',
                  'Qi Gas',
                  'EUR Oil',
                  'EUR Gas',
                  'Incr P50/P90',
                  'Factor Fasb',
                  'Factor NGL',
                  'Factor Gasol',
                  'Archivo',
                ]}
                rows={resumenTableRows}
              />
            </div>
          </div>

          {/* =====================================================
              SECCIÓN 2: CURVAS POR POZO TIPO (#curvas-por-pozo-tipo)
          ===================================================== */}
          <div id="curvas-por-pozo-tipo" style={{ scrollMarginTop: '3.75rem', marginBottom: '2rem' }}>
            <h3 style={{ fontSize: '1.25rem', color: '#0065BD', margin: '0.5rem 0 0.4rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.4rem' }}>
              Curvas por Pozo Tipo
            </h3>

            {/* Subtítulo informativo (app.py:L30081-L30098) */}
            <div style={{
              fontSize: '0.98rem',
              fontWeight: 800,
              color: '#0065BD',
              marginTop: '0.35rem',
              marginBottom: '0.75rem',
            }}>
              Pozo Tipo: {fullResumen.length.toLocaleString('es-AR')}
              <span style={{ color: '#7FD4FA', padding: '0 0.35rem' }}>|</span>
              Perfiles Pozo Tipo: {activeCurves.length.toLocaleString('es-AR')}
              <span style={{ color: '#7FD4FA', padding: '0 0.35rem' }}>|</span>
              Pozos asociados: {totalPozosAsociados.toLocaleString('es-AR')}
            </div>

            {activeCurves.length === 0 ? (
              <div
                style={{
                  background: '#FFFBEB',
                  border: '1.2px solid #FDE68A',
                  color: '#92400E',
                  borderRadius: '0.375rem',
                  padding: '0.85rem 1rem',
                  marginTop: '1rem',
                  fontSize: '0.88rem',
                  fontWeight: 600,
                }}
              >
                ⚠️ No hay curvas de Pozos Tipo asociadas a la selección actual. Probá limpiar filtros o desactivar &apos;Mostrar solo curvas usadas por la selección actual&apos;.
              </div>
            ) : (
              <>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginTop: '0.5rem' }}>
                  {/* Columna Izquierda: Header Oil pegado + Curva PETRÓLEO (app.py:L30629-L30650) */}
                  <div>
                    <div
                      style={{
                        display: 'flex',
                        width: '100%',
                        border: '2px solid #0065BD',
                        borderBottom: 0,
                        marginBottom: 0,
                        fontFamily: 'Arial, sans-serif',
                        borderRadius: '0.25rem 0.25rem 0 0',
                        overflow: 'hidden',
                      }}
                    >
                      <div
                        style={{
                          flex: 1,
                          background: '#0065BD',
                          color: 'white',
                          textAlign: 'center',
                          padding: '0.4375rem 0.375rem',
                          fontWeight: 700,
                          borderRight: '4px solid #D9E2EA',
                        }}
                      >
                        <div style={{ fontSize: '0.75rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <span>{curveHeaderStats.oilEurLabel}</span>
                          <span
                            title="Promedio ponderado de EUR. Se calcula como Suma (EUR por POTI x Pozos Asociados al POTI) / Suma (Pozos Asociados al POTI)."
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              width: '0.9375rem',
                              height: '0.9375rem',
                              marginLeft: '0.3125rem',
                              borderRadius: '50%',
                              background: 'rgba(255,255,255,0.22)',
                              border: '1px solid rgba(255,255,255,0.65)',
                              color: 'white',
                              fontSize: '0.625rem',
                              fontWeight: 900,
                              cursor: 'help',
                            }}
                          >
                            i
                          </span>
                        </div>
                        <div style={{ fontSize: '1.375rem', marginTop: '0.125rem' }}>{curveHeaderStats.promEurOilTxt}</div>
                      </div>
                      <div
                        style={{
                          flex: 1,
                          background: '#0065BD',
                          color: 'white',
                          textAlign: 'center',
                          padding: '0.4375rem 0.375rem',
                          fontWeight: 700,
                        }}
                      >
                        <div style={{ fontSize: '0.75rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <span>QoMax máx.</span>
                          <span
                            title="Maximo caudal observado entre las curvas visibles. El valor @ t indica el periodo, en meses, donde se alcanza el Q Máx."
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              width: '0.9375rem',
                              height: '0.9375rem',
                              marginLeft: '0.3125rem',
                              borderRadius: '50%',
                              background: 'rgba(255,255,255,0.22)',
                              border: '1px solid rgba(255,255,255,0.65)',
                              color: 'white',
                              fontSize: '0.625rem',
                              fontWeight: 900,
                              cursor: 'help',
                            }}
                          >
                            i
                          </span>
                        </div>
                        <div style={{ fontSize: '1.125rem', marginTop: '0.25rem' }}>{curveHeaderStats.oilQmaxTxt}</div>
                      </div>
                    </div>
                    <TypeWellCurveChart
                      title={`Curva PETRÓLEO - ${escenarioPt}`}
                      titleColor={POZOS_TIPO_TITLES.oil}
                      yaxisTitle={sistemaUnidades === 'Métrico' ? 'Caudal Petróleo [m3/d]' : 'Caudal Petróleo [bbl/d]'}
                      rateUnit={sistemaUnidades === 'Métrico' ? 'm3/d' : 'bbl/d'}
                      legendTitle="Curva visible"
                      height={455}
                      attachedToHeader
                      maxPointsPerCurve={ptModoRapidoCurvas ? 80 : null}
                      series={activeCurves.map((c) => ({
                        name: c.p_tipo,
                        points: c.points.map((p) => ({
                          Periodo: p.Periodo,
                          value: sistemaUnidades === 'Métrico' ? p.Oil : p.Oil * 6.2898,
                        })),
                      }))}
                    />
                  </div>

                  {/* Columna Derecha: Header Gas pegado + Curva GAS (app.py:L30652-L30673) */}
                  <div>
                    <div
                      style={{
                        display: 'flex',
                        width: '100%',
                        border: '2px solid #0065BD',
                        borderBottom: 0,
                        marginBottom: 0,
                        fontFamily: 'Arial, sans-serif',
                        borderRadius: '0.25rem 0.25rem 0 0',
                        overflow: 'hidden',
                      }}
                    >
                      <div
                        style={{
                          flex: 1,
                          background: '#0065BD',
                          color: 'white',
                          textAlign: 'center',
                          padding: '0.4375rem 0.375rem',
                          fontWeight: 700,
                          borderRight: '4px solid #D9E2EA',
                        }}
                      >
                        <div style={{ fontSize: '0.75rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <span>{curveHeaderStats.gasEurLabel}</span>
                          <span
                            title="Promedio ponderado de EUR. Se calcula como Suma (EUR por POTI x Pozos Asociados al POTI) / Suma (Pozos Asociados al POTI)."
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              width: '0.9375rem',
                              height: '0.9375rem',
                              marginLeft: '0.3125rem',
                              borderRadius: '50%',
                              background: 'rgba(255,255,255,0.22)',
                              border: '1px solid rgba(255,255,255,0.65)',
                              color: 'white',
                              fontSize: '0.625rem',
                              fontWeight: 900,
                              cursor: 'help',
                            }}
                          >
                            i
                          </span>
                        </div>
                        <div style={{ fontSize: '1.375rem', marginTop: '0.125rem' }}>{curveHeaderStats.promEurGasTxt}</div>
                      </div>
                      <div
                        style={{
                          flex: 1,
                          background: '#0065BD',
                          color: 'white',
                          textAlign: 'center',
                          padding: '0.4375rem 0.375rem',
                          fontWeight: 700,
                        }}
                      >
                        <div style={{ fontSize: '0.75rem', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <span>QgMax máx.</span>
                          <span
                            title="Maximo caudal observado entre las curvas visibles. El valor @ t indica el periodo, en meses, donde se alcanza el Q Máx."
                            style={{
                              display: 'inline-flex',
                              alignItems: 'center',
                              justifyContent: 'center',
                              width: '0.9375rem',
                              height: '0.9375rem',
                              marginLeft: '0.3125rem',
                              borderRadius: '50%',
                              background: 'rgba(255,255,255,0.22)',
                              border: '1px solid rgba(255,255,255,0.65)',
                              color: 'white',
                              fontSize: '0.625rem',
                              fontWeight: 900,
                              cursor: 'help',
                            }}
                          >
                            i
                          </span>
                        </div>
                        <div style={{ fontSize: '1.125rem', marginTop: '0.25rem' }}>{curveHeaderStats.gasQmaxTxt}</div>
                      </div>
                    </div>
                    <TypeWellCurveChart
                      title={`Curva GAS - ${escenarioPt}`}
                      titleColor={POZOS_TIPO_TITLES.gas}
                      yaxisTitle={sistemaUnidades === 'Métrico' ? 'Caudal Gas [Km3/d]' : 'Caudal Gas [MMscf/d]'}
                      rateUnit={sistemaUnidades === 'Métrico' ? 'Km3/d' : 'MMscf/d'}
                      legendTitle="Curva visible"
                      height={455}
                      attachedToHeader
                      maxPointsPerCurve={ptModoRapidoCurvas ? 80 : null}
                      series={activeCurves.map((c) => ({
                        name: c.p_tipo,
                        points: c.points.map((p) => ({
                          Periodo: p.Periodo,
                          value: sistemaUnidades === 'Métrico' ? p.Gas : p.Gas * 0.0353147,
                        })),
                      }))}
                    />
                  </div>
                </div>

                {/* Recuadro "Usar modo rápido de curvas" debajo de los gráficos (app.py:L30682-L30704) */}
                <div
                  style={{
                    marginTop: '0.9rem',
                    border: '1.5px solid rgba(21, 96, 130, 0.45)',
                    borderRadius: '0.625rem',
                    background: 'rgba(234, 243, 246, 0.22)',
                    padding: '0.7rem 0.95rem',
                  }}
                >
                  <label
                    title="Si está activado, los gráficos de Curvas por Pozo Tipo dibujan una muestra reducida de puntos por curva para acelerar la carga visual. No modifica los cálculos de EUR, caudales, P90/P50, KPIs, tablas ni descargas."
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '0.5rem',
                      fontSize: '0.88rem',
                      cursor: 'pointer',
                      fontWeight: 700,
                      color: '#1E293B',
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={ptModoRapidoCurvas}
                      onChange={(e) => setPtModoRapidoCurvas(e.target.checked)}
                    />
                    <span>Usar modo rápido de curvas</span>
                  </label>
                  <div style={{ fontSize: '0.78rem', color: '#64748B', marginTop: '0.25rem' }}>
                    {ptModoRapidoCurvas
                      ? 'Modo rápido activo: los gráficos cargan más rápido usando una muestra visual de puntos.'
                      : 'Modo completo activo: se dibujan todos los puntos de cada curva; puede demorar más.'}
                  </div>
                </div>
              </>
            )}
          </div>

          {/* =====================================================
              SECCIÓN 3: DETALLE DE PERFILES (#detalle-de-perfiles-pozo-tipo-p90 / p50)
          ===================================================== */}
          <div
            id={`detalle-de-perfiles-pozo-tipo-${escenarioPt.toLowerCase()}`}
            style={{ scrollMarginTop: '3.75rem', marginBottom: '1.5rem' }}
          >
            <h3 style={{ fontSize: '1.25rem', color: '#0065BD', margin: '0.5rem 0 0.85rem 0', borderBottom: '2px solid #E2E8F0', paddingBottom: '0.4rem' }}>
              Detalle de Perfiles - Pozo Tipo {escenarioPt}
            </h3>

            <div style={{ margin: '0.65rem 0 0.85rem 0' }}>
              <label style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.88rem', cursor: 'pointer', fontWeight: 600, color: '#1E293B' }}>
                <input
                  type="checkbox"
                  checked={mostrarDetalleConsolidado}
                  onChange={(e) => setMostrarDetalleConsolidado(e.target.checked)}
                />
                <span>Mostrar detalle mensual consolidado</span>
              </label>
              <div style={{ fontSize: '0.78rem', color: '#64748B', marginLeft: '1.5rem', marginTop: '0.125rem' }}>
                Activá esta opción para visualizar y descargar el detalle mensual consolidado de perfiles.
              </div>
            </div>

            {mostrarDetalleConsolidado && (
              <div style={{ background: '#FFFFFF', padding: '1rem', borderRadius: '0.5rem', border: '1px solid #CBD5E1', marginTop: '0.75rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.85rem', flexWrap: 'wrap', gap: '0.6rem' }}>
                  <input
                    type="text"
                    placeholder="Filtrar por Pozo Tipo..."
                    value={searchDetalle}
                    onChange={(e) => setSearchDetalle(e.target.value)}
                    style={{
                      padding: '0.35rem 0.65rem',
                      borderRadius: '0.25rem',
                      border: '1px solid #94A3B8',
                      fontSize: '0.84rem',
                      width: '16.25rem',
                    }}
                  />

                  <button
                    onClick={exportDetalleCsv}
                    style={{
                      padding: '0.4rem 0.85rem',
                      background: '#0F4C66',
                      color: '#FFFFFF',
                      border: 'none',
                      borderRadius: '0.25rem',
                      fontWeight: 600,
                      fontSize: '0.84rem',
                      cursor: 'pointer',
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '0.375rem',
                    }}
                  >
                    📥 Descargar Detalle Mensual (CSV)
                  </button>
                </div>

                <DataTable
                  columns={[
                    'Pozo Tipo',
                    'Periodo',
                    'Oil Rate',
                    'Gas Rate',
                    'Incr P50/P90',
                    'Factor Fasb',
                    'Factor NGL',
                    'Factor Gasol',
                    'Archivo',
                  ]}
                  rows={detalleTableRows}
                />
              </div>
            )}
          </div>
        </div>
);
