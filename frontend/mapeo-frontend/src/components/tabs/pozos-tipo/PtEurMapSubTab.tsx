import React from 'react';
import type { WellRecord } from '../../../domain/models/well';
import type { KmzPlacemarkDto } from '../../../api/mastersApi';
import { DataTable, Expander, KpiRow } from '../../ui/StreamlitWidgets';
import { ContinuousGeoMap, ContinuousPalette } from '../../map/ContinuousGeoMap';
import type { MapConfigState } from '../../Sidebar';
import { downloadTextFile } from '../../../utils/download';
import type { PtResumenItem } from './pozosTipoTypes';

export interface PtEurMapSubTabProps {
  wells: WellRecord[];
  ptData: { resumen: PtResumenItem[] };
  sistemaUnidades: 'Métrico' | 'Imperial';
  setSistemaUnidades: (v: 'Métrico' | 'Imperial') => void;
  escenarioPt: 'P90' | 'P50';
  setEscenarioPt: (v: 'P90' | 'P50') => void;
  eurPotiVariable: 'EUR OIL' | 'EUR GAS';
  setEurPotiVariable: (v: 'EUR OIL' | 'EUR GAS') => void;
  eurPotiPalette: ContinuousPalette;
  setEurPotiPalette: (v: ContinuousPalette) => void;
  eurPotiMapStyle: 'Color por EUR' | 'Burbujas EUR';
  setEurPotiMapStyle: (v: 'Color por EUR' | 'Burbujas EUR') => void;
  eurPotiScalePos: 'Arriba' | 'Izquierda' | 'Derecha' | 'Debajo';
  setEurPotiScalePos: (v: 'Arriba' | 'Izquierda' | 'Derecha' | 'Debajo') => void;
  eurPotiViewMode: 'Una variable' | 'Comparar ambas';
  setEurPotiViewMode: (v: 'Una variable' | 'Comparar ambas') => void;
  searchDatosUsadosEur: string;
  setSearchDatosUsadosEur: (v: string) => void;
  resumenTableRows: Record<string, string | number>[];
  downloadCsv: (rows: Array<Record<string, unknown>>, filename: string) => void;
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  mapConfig?: MapConfigState;
}

export const PtEurMapSubTab: React.FC<PtEurMapSubTabProps> = ({
  wells,
  ptData,
  sistemaUnidades,
  setSistemaUnidades,
  escenarioPt,
  setEscenarioPt,
  eurPotiVariable,
  setEurPotiVariable,
  eurPotiPalette,
  setEurPotiPalette,
  eurPotiMapStyle,
  setEurPotiMapStyle,
  eurPotiScalePos,
  setEurPotiScalePos,
  eurPotiViewMode,
  setEurPotiViewMode,
  searchDatosUsadosEur,
  setSearchDatosUsadosEur,
  resumenTableRows,
  downloadCsv,
  liveKmzPolygons,
  liveFluidosPolygons,
  mapConfig,
}) => (
        <div>
          {/* Encabezado principal + banner info (app.py:L30893-L30896) */}
          <h3
            id="mapa-eur-po-ti"
            style={{
              fontSize: '1.35rem',
              color: '#0065BD',
              margin: '0.2rem 0 0.7rem 0',
              fontWeight: 800,
              scrollMarginTop: '3.75rem',
            }}
          >
            Mapa EUR PoTi
          </h3>

          <div
            style={{
              background: '#EFF6FF',
              border: '1px solid #BFDBFE',
              color: '#1E40AF',
              borderRadius: '0.375rem',
              padding: '0.6rem 0.9rem',
              fontSize: '0.88rem',
              fontWeight: 600,
              marginBottom: '1rem',
            }}
          >
            ℹ️ Mapa de EUR por pozo tipo (PoTi).
          </div>

          {/* Recuadro Configuración del Mapa EUR PoTi (app.py:L30949-L31039) */}
          <div
            id="configuracion-del-mapa-eur-po-ti"
            style={{
              border: '1.5px solid rgba(21, 96, 130, 0.45)',
              borderRadius: '0.625rem',
              background: 'rgba(234, 243, 246, 0.22)',
              padding: '0.9rem 1.05rem',
              marginBottom: '1.15rem',
              scrollMarginTop: '3.75rem',
            }}
          >
            <h4
              style={{
                fontSize: '1.05rem',
                fontWeight: 800,
                color: '#0065BD',
                margin: '0 0 0.8rem 0',
              }}
            >
              Configuración del Mapa EUR PoTi
            </h4>

            {/* Fila 1: c1 (1.0) | c2 (1.2) | c3 (1.0) */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.2fr 1fr', gap: '0.85rem', marginBottom: '0.85rem' }}>
              {/* c1: Sistema de unidades */}
              <div
                style={{
                  border: '1.5px solid rgba(21, 96, 130, 0.45)',
                  borderRadius: '0.625rem',
                  background: '#FFFFFF',
                  padding: '0.65rem 0.8rem',
                }}
              >
                <div style={{ fontSize: '0.84rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.45rem' }}>
                  Sistema de unidades
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem' }}>
                  {(['Métrico', 'Imperial'] as const).map((u) => {
                    const selected = sistemaUnidades === u;
                    return (
                      <button
                        key={`eur-u-${u}`}
                        type="button"
                        onClick={() => setSistemaUnidades(u)}
                        style={{
                          padding: '0.42rem 0.6rem',
                          borderRadius: '0.5rem',
                          cursor: 'pointer',
                          fontSize: '0.84rem',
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

              {/* c2: Visualización EUR PoTi */}
              <div
                style={{
                  border: '1.5px solid rgba(21, 96, 130, 0.45)',
                  borderRadius: '0.625rem',
                  background: '#FFFFFF',
                  padding: '0.65rem 0.8rem',
                }}
              >
                <div style={{ fontSize: '0.84rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.45rem' }}>
                  Visualización EUR PoTi
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem' }}>
                  {(['Una variable', 'Comparar ambas'] as const).map((vm) => {
                    const selected = eurPotiViewMode === vm;
                    return (
                      <button
                        key={`eur-vm-${vm}`}
                        type="button"
                        onClick={() => setEurPotiViewMode(vm)}
                        style={{
                          padding: '0.42rem 0.6rem',
                          borderRadius: '0.5rem',
                          cursor: 'pointer',
                          fontSize: '0.84rem',
                          backgroundColor: selected ? '#0065BD' : '#EBF8FF',
                          color: selected ? '#FFFFFF' : '#0065BD',
                          border: selected ? '2px solid #004A8F' : '1.5px solid #7FD4FA',
                          fontWeight: selected ? 800 : 700,
                          boxShadow: selected ? '0 2px 6px rgba(21, 96, 130, 0.18)' : 'none',
                        }}
                      >
                        {vm}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* c3: Escenario de curva */}
              <div
                style={{
                  border: '1.5px solid rgba(21, 96, 130, 0.45)',
                  borderRadius: '0.625rem',
                  background: '#FFFFFF',
                  padding: '0.65rem 0.8rem',
                }}
              >
                <div style={{ fontSize: '0.84rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.45rem' }}>
                  Escenario de curva
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.45rem' }}>
                  {(['P90', 'P50'] as const).map((sc) => {
                    const selected = escenarioPt === sc;
                    return (
                      <button
                        key={`eur-sc-${sc}`}
                        type="button"
                        onClick={() => setEscenarioPt(sc)}
                        style={{
                          padding: '0.42rem 0.6rem',
                          borderRadius: '0.5rem',
                          cursor: 'pointer',
                          fontSize: '0.84rem',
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

            {/* Fila 2: c4 (Paleta) | c5 (Ubicación escala) | c6 (Tipo de mapa) */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '0.85rem', marginBottom: eurPotiViewMode === 'Una variable' ? '0.85rem' : '0' }}>
              <div className="st-field">
                <label className="st-label">Paleta</label>
                <select
                  className="st-select"
                  value={eurPotiPalette}
                  onChange={(e) => setEurPotiPalette(e.target.value as ContinuousPalette)}
                >
                  {(['Viridis', 'Turbo', 'Plasma', 'Cividis', 'Blues', 'RdYlGn_r', 'Clima'] as ContinuousPalette[]).map((pal) => (
                    <option key={`eur-pal-${pal}`} value={pal}>{pal}</option>
                  ))}
                </select>
              </div>

              <div className="st-field">
                <label className="st-label">Ubicación escala</label>
                <select
                  className="st-select"
                  value={eurPotiScalePos}
                  onChange={(e) => setEurPotiScalePos(e.target.value as 'Derecha' | 'Izquierda' | 'Arriba' | 'Debajo')}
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
                  value={eurPotiMapStyle}
                  onChange={(e) => setEurPotiMapStyle(e.target.value as 'Color por EUR' | 'Burbujas EUR')}
                >
                  <option value="Color por EUR">Color por EUR</option>
                  <option value="Burbujas EUR">Burbujas EUR</option>
                </select>
              </div>
            </div>

            {/* Fila 3: Variable EUR PoTi (solo si "Una variable", app.py:L31017-L31036) */}
            {eurPotiViewMode === 'Una variable' && (
              <div>
                <div style={{ fontSize: '0.84rem', fontWeight: 700, color: '#1F2937', marginBottom: '0.45rem' }}>
                  Variable EUR PoTi
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.55rem', maxWidth: '26.25rem' }}>
                  {(['EUR OIL', 'EUR GAS'] as const).map((v) => {
                    const selected = eurPotiVariable === v;
                    return (
                      <button
                        key={`eur-var-${v}`}
                        type="button"
                        onClick={() => setEurPotiVariable(v)}
                        style={{
                          padding: '0.45rem 0.75rem',
                          borderRadius: '0.5rem',
                          cursor: 'pointer',
                          fontSize: '0.86rem',
                          backgroundColor: selected ? '#0065BD' : '#EBF8FF',
                          color: selected ? '#FFFFFF' : '#0065BD',
                          border: selected ? '2px solid #004A8F' : '1.5px solid #7FD4FA',
                          fontWeight: selected ? 800 : 700,
                          boxShadow: selected ? '0 2px 6px rgba(21, 96, 130, 0.18)' : 'none',
                        }}
                      >
                        {v}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* Render Mapa único o Comparar ambas lado a lado con merge exacto de Resumen PT (app.py:L31148-L31825) */}
          {(() => {
            const isImp = sistemaUnidades === 'Imperial';
            const isP50 = escenarioPt === 'P50';
            const oilUnit = isImp ? 'kbbl' : 'Km3';
            const gasUnit = isImp ? 'MMscf' : 'Mm3';
            const oilLabel = `EUR Oil Total [${oilUnit}]`;
            const gasLabel = `EUR Gas Total [${gasUnit}]`;

            const normKey = (s?: string | null) => String(s ?? '').trim().toUpperCase();
            const normFile = (s?: string | null) => {
              const raw = String(s ?? '').trim().replace(/\\/g, '/');
              const idx = raw.lastIndexOf('/');
              return (idx >= 0 ? raw.slice(idx + 1) : raw).toUpperCase();
            };

            // 1) Construir tablas de lookup desde ptData.resumen (exacto a app.py:L31163-L31246)
            type ResumenEurAgg = { eurOil: number; eurGas: number; archivo: string };
            const byPotiAndFile = new Map<string, ResumenEurAgg>();
            const byPoti = new Map<string, ResumenEurAgg>();

            for (const r of ptData.resumen) {
              const pKey = normKey(r.p_tipo);
              if (!pKey) continue;
              const fKey = normFile(r.archivo);
              const multP50 = isP50 ? 1 + (Number(r.incr_p50_p90) || 0) : 1.0;
              const oilVal = (Number(r.eur_oil) || 0) * multP50 * (isImp ? 6.2898 : 1.0);
              const gasVal = (Number(r.eur_gas) || 0) * multP50 * (isImp ? 35.3147 : 1.0);

              if (fKey) {
                const ck = `${pKey}||${fKey}`;
                const prev = byPotiAndFile.get(ck);
                if (prev) {
                  prev.eurOil += oilVal;
                  prev.eurGas += gasVal;
                } else {
                  byPotiAndFile.set(ck, { eurOil: oilVal, eurGas: gasVal, archivo: r.archivo || '' });
                }
              }
              const prevP = byPoti.get(pKey);
              if (prevP) {
                prevP.eurOil += oilVal;
                prevP.eurGas += gasVal;
              } else {
                byPoti.set(pKey, { eurOil: oilVal, eurGas: gasVal, archivo: r.archivo || '' });
              }
            }

            // 2) Enriquecer cada pozo con el merge (P Tipo + Archivo -> fallback P Tipo)
            const eurByWell = new WeakMap<WellRecord, { eurOil: number; eurGas: number; pKey: string; fKey: string }>();
            let fileMergeHits = 0;
            for (const w of wells) {
              const pKey = normKey(w.poti);
              if (!pKey) continue;
              const fKey = normFile(w.archivoFuente);
              const hit = fKey ? byPotiAndFile.get(`${pKey}||${fKey}`) : undefined;
              if (hit) fileMergeHits += 1;
            }
            const useFileMerge = fileMergeHits > 0;

            for (const w of wells) {
              const pKey = normKey(w.poti);
              const fKey = normFile(w.archivoFuente);
              const match = pKey
                ? ((useFileMerge && fKey ? byPotiAndFile.get(`${pKey}||${fKey}`) : undefined) ?? byPoti.get(pKey))
                : undefined;
              if (match) {
                eurByWell.set(w, {
                  eurOil: match.eurOil,
                  eurGas: match.eurGas,
                  pKey,
                  fKey: useFileMerge ? fKey : '',
                });
              } else {
                // Fallback seguro a los valores EUR del backend si el PoTi no figura en el JSON estático
                const fallbackOil = (Number(w.eurOilKbbl) || 0) * (isImp ? 1.0 : 1 / 6.2898);
                const fallbackGas = (Number(w.eurGasMm3) || 0) * (isImp ? 35.3147 : 1.0);
                if (fallbackOil > 0 || fallbackGas > 0) {
                  eurByWell.set(w, {
                    eurOil: fallbackOil,
                    eurGas: fallbackGas,
                    pKey: pKey || '(SIN POTI)',
                    fKey: '',
                  });
                }
              }
            }

            const getOilVal = (w: WellRecord) => eurByWell.get(w)?.eurOil ?? 0;
            const getGasVal = (w: WellRecord) => eurByWell.get(w)?.eurGas ?? 0;

            const oilMappedWells = wells.filter((w) => Math.abs(getOilVal(w)) > 0);
            const gasMappedWells = wells.filter((w) => Math.abs(getGasVal(w)) > 0);

            // 3) Helper exacto de los 3 KPIs ponderados encima de cada mapa (app.py:L31333-L31454)
            const computeMapKpis = (mapped: WellRecord[], kind: 'OIL' | 'GAS') => {
              const getV = kind === 'OIL' ? getOilVal : getGasVal;
              const byKey = new Map<string, { pTipo: string; eur: number; count: number }>();
              for (const w of mapped) {
                const info = eurByWell.get(w);
                if (!info) continue;
                const uk = info.fKey ? `${info.pKey}||${info.fKey}` : info.pKey;
                const prev = byKey.get(uk);
                if (prev) {
                  prev.count += 1;
                } else {
                  byKey.set(uk, { pTipo: info.pKey, eur: getV(w), count: 1 });
                }
              }
              const distinctPoti = new Set(Array.from(byKey.values()).map((x) => x.pTipo)).size;
              let totalWeight = 0;
              let weightedSum = 0;
              for (const entry of byKey.values()) {
                totalWeight += entry.count;
                weightedSum += entry.eur * entry.count;
              }
              const weightedAvg = totalWeight > 0 ? weightedSum / totalWeight : NaN;
              const unit = kind === 'OIL' ? oilUnit : gasUnit;
              return [
                { label: `PoTi considerados ${kind}`, value: distinctPoti.toLocaleString('es-AR') },
                { label: 'Pozos Asociados', value: totalWeight.toLocaleString('es-AR') },
                {
                  label: `EUR prom ${kind} [${unit}]`,
                  value: Number.isFinite(weightedAvg)
                    ? weightedAvg.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
                    : 'N/D',
                },
              ];
            };

            const renderSingleEurPanel = (kind: 'OIL' | 'GAS') => {
              const mapped = kind === 'OIL' ? oilMappedWells : gasMappedWells;
              const label = kind === 'OIL' ? oilLabel : gasLabel;
              const unit = kind === 'OIL' ? oilUnit : gasUnit;
              const getV = kind === 'OIL' ? getOilVal : getGasVal;

              if (mapped.length === 0) {
                return (
                  <div style={{ background: '#EFF6FF', border: '1px solid #BFDBFE', color: '#1E40AF', borderRadius: '0.375rem', padding: '0.75rem 1rem', fontSize: '0.86rem' }}>
                    No hay pozos con valores distintos de cero para {label}.
                  </div>
                );
              }

              return (
                <div>
                  <KpiRow items={computeMapKpis(mapped, kind)} />
                  <div style={{ height: '1.5rem' }} />
                  <ContinuousGeoMap
                    title=""
                    metricLabel={label}
                    unit={unit}
                    wells={mapped}
                    getValue={getV}
                    palette={eurPotiPalette}
                    scalePosition={eurPotiScalePos}
                    mapStyle={eurPotiMapStyle}
                    markersOnly
                    liveKmzPolygons={liveKmzPolygons}
                    liveFluidosPolygons={liveFluidosPolygons}
                    showAreaPolygonsKmz={mapConfig?.showAreaPolygonsKmz ?? true}
                    showFluidosPolygonsKmz={mapConfig?.showFluidosPolygonsKmz ?? false}
                    geometryMode={mapConfig?.geometryMode ?? 'Todo completo'}
                  />
                </div>
              );
            };

            // 4) Tabla "Ver datos usados en Mapa EUR PoTi" con columnas exactas de app.py:L31779-L31816
            const controlSourceWells =
              eurPotiViewMode === 'Comparar ambas'
                ? Array.from(new Set([...oilMappedWells, ...gasMappedWells]))
                : eurPotiVariable === 'EUR OIL'
                  ? oilMappedWells
                  : gasMappedWells;

            const allEurControlRows = controlSourceWells
              .filter((w) => {
                if (!searchDatosUsadosEur.trim()) return true;
                const q = searchDatosUsadosEur.toLowerCase();
                return (
                  (w.pozoDbu || '').toLowerCase().includes(q) ||
                  (w.pad || '').toLowerCase().includes(q) ||
                  (w.poti || '').toLowerCase().includes(q) ||
                  (w.area || '').toLowerCase().includes(q) ||
                  (w.adr || '').toLowerCase().includes(q) ||
                  (w.archivoFuente || '').toLowerCase().includes(q)
                );
              })
              .map((w) => {
                const row: Record<string, string> = {
                  AdR: w.adr || '-',
                  Area: w.area || '-',
                  Trimestre: w.trimestre || '-',
                  Archivo_Origen: w.archivoFuente || '-',
                  'Pozo DBU': w.pozoDbu || '-',
                  Pad: w.pad || '-',
                  'P Tipo': w.poti || '-',
                };
                if (eurPotiViewMode === 'Comparar ambas' || eurPotiVariable === 'EUR OIL') {
                  row[oilLabel] = getOilVal(w).toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                }
                if (eurPotiViewMode === 'Comparar ambas' || eurPotiVariable === 'EUR GAS') {
                  row[gasLabel] = getGasVal(w).toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
                }
                return row;
              });

            const controlCols = [
              'AdR',
              'Area',
              'Trimestre',
              'Archivo_Origen',
              'Pozo DBU',
              'Pad',
              'P Tipo',
              ...(eurPotiViewMode === 'Comparar ambas' || eurPotiVariable === 'EUR OIL' ? [oilLabel] : []),
              ...(eurPotiViewMode === 'Comparar ambas' || eurPotiVariable === 'EUR GAS' ? [gasLabel] : []),
            ];

            return (
              <>
                {eurPotiViewMode === 'Una variable' ? (
                  renderSingleEurPanel(eurPotiVariable === 'EUR OIL' ? 'OIL' : 'GAS')
                ) : (
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                    {renderSingleEurPanel('OIL')}
                    {renderSingleEurPanel('GAS')}
                  </div>
                )}

                {/* Expander Ver datos usados en Mapa EUR PoTi (app.py:L31773-L31816) */}
                {controlSourceWells.length > 0 && (
                  <div style={{ marginTop: '1.25rem' }}>
                    <Expander title="Ver datos usados en Mapa EUR PoTi" defaultExpanded={false}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.65rem', flexWrap: 'wrap', gap: '0.5rem' }}>
                        <input
                          type="text"
                          placeholder="Buscar por Pozo DBU, Pad, P Tipo, Área, AdR o Archivo..."
                          value={searchDatosUsadosEur}
                          onChange={(e) => setSearchDatosUsadosEur(e.target.value)}
                          style={{
                            padding: '0.35rem 0.65rem',
                            borderRadius: '0.25rem',
                            border: '1px solid #94A3B8',
                            fontSize: '0.84rem',
                            width: '20rem',
                          }}
                        />
                        <span style={{ fontSize: '0.8rem', color: '#64748B', fontWeight: 600 }}>
                          Mostrando {Math.min(200, allEurControlRows.length).toLocaleString('es-AR')} de {allEurControlRows.length.toLocaleString('es-AR')} pozos
                        </span>
                      </div>
                      <DataTable columns={controlCols} rows={allEurControlRows.slice(0, 200)} />
                      <button
                        type="button"
                        onClick={() => downloadCsv(allEurControlRows, 'mapa_eur_poti_datos.csv')}
                        style={{
                          marginTop: '0.75rem',
                          width: '100%',
                          padding: '0.55rem 0.9rem',
                          borderRadius: '0.375rem',
                          background: '#0065BD',
                          color: '#FFFFFF',
                          border: '1px solid #004A8F',
                          fontWeight: 700,
                          fontSize: '0.86rem',
                          cursor: 'pointer',
                        }}
                      >
                        Descargar datos Mapa EUR PoTi
                      </button>
                    </Expander>
                  </div>
                )}

                <hr style={{ border: 'none', borderTop: '1px solid #CBD5E1', margin: '1.5rem 0' }} />

                {/* Resumen por Pozo Tipo debajo del mapa (app.py:L31820-L31824) */}
                <h3 style={{ fontSize: '1.18rem', color: '#0065BD', margin: '0.25rem 0 0.75rem 0', fontWeight: 800 }}>
                  Resumen por Pozo Tipo
                </h3>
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
              </>
            );
          })()}
        </div>
);
