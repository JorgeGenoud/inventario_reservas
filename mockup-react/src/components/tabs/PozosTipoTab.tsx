import React, { useState } from 'react';
import { TYPE_WELL_CURVES, WellRecord } from '../../data/mockData';
import { TypeWellCurveDto } from '../../api/mastersApi';
import { DataTable, Expander, KpiRow } from '../ui/StreamlitWidgets';

type PtSubTab = 'Curvas de Pozos Tipo' | 'Mapa GOR PoTi' | 'EUR por Pozo Tipo';

export const PozosTipoTab: React.FC<{ wells: WellRecord[]; liveCurves?: TypeWellCurveDto[] | null }> = ({
  wells,
  liveCurves,
}) => {
  const [subTab, setSubTab] = useState<PtSubTab>('Curvas de Pozos Tipo');
  const activeCurvesCount = liveCurves && liveCurves.length > 0 ? liveCurves.length : TYPE_WELL_CURVES.length;
  const tableRows =
    liveCurves && liveCurves.length > 0
      ? liveCurves.slice(0, 40).map((c) => ({
          'Pozo Tipo': c.p_tipo,
          Área: c.archivo.replace(/\.xlsx$|\.xlsm$/i, ''),
          Fluido: c.eur_gas_mm3 > c.eur_oil_km3 * 2 ? 'Gas' : 'Oil',
          Qi: c.arps_params.qi_qmax ? `${c.arps_params.qi_qmax}` : 'N/D',
          b: c.arps_params.b_exponent ?? 0.65,
          'Dei anual': c.arps_params.dei_anual ? `${Math.round(c.arps_params.dei_anual * 100)}%` : '62%',
          'EUR Oil (Kbbl)': c.eur_oil_kbbl,
          'EUR Gas (MMm³)': c.eur_gas_mm3,
        }))
      : TYPE_WELL_CURVES.map((c) => ({
          'Pozo Tipo': c.name,
          Área: c.area,
          Fluido: c.fluido,
          Qi: c.qi,
          b: c.b,
          'Dei anual': c.dei,
          'EUR Oil (Kbbl)': c.eurOilKbbl,
          'EUR Gas (MMm³)': c.eurGasMm3,
        }));

  return (
    <div>
      <div className="st-tabs-list">
        {(['Curvas de Pozos Tipo', 'Mapa GOR PoTi', 'EUR por Pozo Tipo'] as PtSubTab[]).map((t) => (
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

      {subTab === 'Curvas de Pozos Tipo' && (
        <div>
          <h2 style={{ fontSize: '1.45rem', margin: '0.2rem 0 0.75rem 0' }}>Curvas de Pozos Tipo</h2>
          <KpiRow
            items={[
              { label: 'Pozos Tipo Activos', value: String(activeCurvesCount) },
              { label: 'Pozos Asociados', value: String(wells.length) },
              { label: 'Qi Promedio Oil', value: '197 m³/d' },
              { label: 'Qi Promedio Gas', value: '420 Km³/d' },
            ]}
          />

          <Expander title="Diagnóstico de filtros aplicados a Pozos Tipo" defaultExpanded={false}>
            <p className="st-caption" style={{ margin: 0 }}>
              Todos los Pozos Tipo de las áreas seleccionadas coinciden con 00_GOR_PoTi.xlsx y 02-Agrupa Pozos.
            </p>
          </Expander>

          <h3 style={{ fontSize: '1.1rem', margin: '0.8rem 0 0.5rem 0', color: 'var(--mapeo-primary, #0065BD)', fontFamily: 'var(--st-font-display)' }}>
            Curvas por Pozo Tipo (Declinación Arps)
          </h3>
          <div className="st-container-border" style={{ marginBottom: '0.85rem' }}>
            <svg viewBox="0 0 760 220" style={{ width: '100%', height: '220px', background: '#FAFBFD' }}>
              {TYPE_WELL_CURVES.map((curve, idx) => {
                const colors = ['#0065BD', '#03BFFE', '#00DF81', '#F77F00'];
                const pts = curve.months
                  .map((val, m) => `${60 + m * 58},${200 - (val / 440) * 170}`)
                  .join(' ');
                return (
                  <g key={curve.name}>
                    <polyline points={pts} fill="none" stroke={colors[idx]} strokeWidth="2.5" />
                    <text x="680" y={30 + idx * 18} fontSize="11" fontWeight="700" fill={colors[idx]}>
                      ● {curve.name}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          <DataTable
            columns={['Pozo Tipo', 'Área', 'Fluido', 'Qi', 'b', 'Dei anual', 'EUR Oil (Kbbl)', 'EUR Gas (MMm³)']}
            rows={tableRows}
          />
        </div>
      )}

      {subTab === 'Mapa GOR PoTi' && (
        <div>
          <KpiRow
            items={[
              { label: 'GOR Promedio Oil', value: '121 m³/m³' },
              { label: 'GOR Promedio Gas', value: '2,823 m³/m³' },
              { label: 'Pozos con GOR asignado', value: String(wells.length) },
            ]}
          />
          <DataTable
            columns={['Pozo DBU', 'Área', 'Fluido', 'Pozo Tipo', 'GOR (m³/m³)']}
            rows={wells.map((w) => ({
              'Pozo DBU': w.pozoDbu,
              Área: w.area,
              Fluido: w.fluido,
              'Pozo Tipo': w.poti,
              'GOR (m³/m³)': w.gor,
            }))}
          />
        </div>
      )}

      {subTab === 'EUR por Pozo Tipo' && (
        <div>
          <KpiRow
            items={[
              { label: 'EUR Total Oil', value: `${wells.reduce((a, b) => a + b.eurOilKbbl, 0).toLocaleString('es-AR')} Kbbl` },
              { label: 'EUR Total Gas', value: `${wells.reduce((a, b) => a + b.eurGasMm3, 0).toLocaleString('es-AR')} MMm³` },
            ]}
          />
          <DataTable
            columns={['Pozo Tipo', 'Área', 'Fluido', 'EUR Oil (Kbbl)', 'EUR Gas (MMm³)']}
            rows={TYPE_WELL_CURVES.map((c) => ({
              'Pozo Tipo': c.name,
              Área: c.area,
              Fluido: c.fluido,
              'EUR Oil (Kbbl)': c.eurOilKbbl,
              'EUR Gas (MMm³)': c.eurGasMm3,
            }))}
          />
        </div>
      )}
    </div>
  );
};
