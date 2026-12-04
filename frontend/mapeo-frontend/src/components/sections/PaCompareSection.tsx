import React, { useMemo, useState } from 'react';
import { MenuItem, Select } from '@mui/material';
import { PaCompareResponseDto } from '../../api/mastersApi';
import { WellRecord } from '../../data/mockData';
import { DataTable, Expander, KpiRow, MapeoTabs, Toggle } from '../ui/StreamlitWidgets';
import { RES_PA_COLORS } from '../../theme/chartPalettes';

type PaSubTab = 'Resumen' | 'Por Año PEM' | 'Por Nivel' | 'Tabla Comparativa' | 'Solo en PA';

interface PaCompareSectionProps {
  wells: WellRecord[];
  livePaCompare: PaCompareResponseDto | null | undefined;
  calcPa: boolean;
  onChangeCalcPa: (v: boolean) => void;
  paOverlayActive: boolean;
  onChangePaOverlayActive: (v: boolean) => void;
}

export const PaCompareSection: React.FC<PaCompareSectionProps> = ({
  wells,
  livePaCompare,
  calcPa,
  onChangeCalcPa,
  paOverlayActive,
  onChangePaOverlayActive,
}) => {
  const [subTab, setSubTab] = useState<PaSubTab>('Resumen');
  const [selectedYear, setSelectedYear] = useState<string>('Todos');

  const matched = livePaCompare?.matched ?? [];
  const paOnly = livePaCompare?.pa_only ?? [];

  const availableYears = useMemo(() => {
    const yrs = new Set<string>();
    for (const m of matched) {
      if (m.fecha_pem_pa && m.fecha_pem_pa.length >= 4) yrs.add(m.fecha_pem_pa.slice(0, 4));
    }
    for (const p of paOnly) {
      if (p.fecha_pem_pa && p.fecha_pem_pa.length >= 4) yrs.add(p.fecha_pem_pa.slice(0, 4));
    }
    return ['Todos', ...Array.from(yrs).sort()];
  }, [matched, paOnly]);

  const filteredMatched = useMemo(
    () => (selectedYear === 'Todos' ? matched : matched.filter((m) => m.fecha_pem_pa?.startsWith(selectedYear))),
    [matched, selectedYear]
  );

  const filteredPaOnly = useMemo(
    () => (selectedYear === 'Todos' ? paOnly : paOnly.filter((p) => p.fecha_pem_pa?.startsWith(selectedYear))),
    [paOnly, selectedYear]
  );

  const byYearCounts = useMemo(() => {
    const map = new Map<string, { matched: number; paOnly: number }>();
    for (const m of matched) {
      const y = m.fecha_pem_pa?.slice(0, 4) || 'Sin Fecha';
      const cur = map.get(y) ?? { matched: 0, paOnly: 0 };
      cur.matched += 1;
      map.set(y, cur);
    }
    for (const p of paOnly) {
      const y = p.fecha_pem_pa?.slice(0, 4) || 'Sin Fecha';
      const cur = map.get(y) ?? { matched: 0, paOnly: 0 };
      cur.paOnly += 1;
      map.set(y, cur);
    }
    return Array.from(map.entries()).sort((a, b) => a[0].localeCompare(b[0]));
  }, [matched, paOnly]);

  const byLevelCounts = useMemo(() => {
    const map = new Map<string, { matched: number; paOnly: number }>();
    for (const m of filteredMatched) {
      const lv = m.nivel || 'Sin Nivel';
      const cur = map.get(lv) ?? { matched: 0, paOnly: 0 };
      cur.matched += 1;
      map.set(lv, cur);
    }
    for (const p of filteredPaOnly) {
      const lv = p.nivel || 'Sin Nivel';
      const cur = map.get(lv) ?? { matched: 0, paOnly: 0 };
      cur.paOnly += 1;
      map.set(lv, cur);
    }
    return Array.from(map.entries()).sort((a, b) => (b[1].matched + b[1].paOnly) - (a[1].matched + a[1].paOnly));
  }, [filteredMatched, filteredPaOnly]);

  const maxYrTotal = Math.max(1, ...byYearCounts.map(([, v]) => v.matched + v.paOnly));

  return (
    <Expander title="📅 RESERVAS vs PA" defaultExpanded={false}>
      <div style={{ display: 'flex', gap: '1.5rem', flexWrap: 'wrap', alignItems: 'center', marginBottom: '0.5rem' }}>
        <Toggle
          label="Calcular y mostrar análisis"
          checked={calcPa}
          onChange={onChangeCalcPa}
          help="Cruza pozos filtrados contra el Plan Anual vigente (05-PA)."
        />
        <Toggle
          label="Resaltar PA en el mapa"
          checked={paOverlayActive}
          onChange={onChangePaOverlayActive}
          help="Resalta pozos incluidos en Plan Anual (borde fucsia), dibuja Solo PA punteados y agrega columna PA en la leyenda."
        />
        {calcPa && availableYears.length > 1 && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
            <span style={{ fontSize: '0.8rem', fontWeight: 700, color: '#374151' }}>Año PEM PA:</span>
            <Select sx={{ minWidth: 120 }} value={selectedYear} onChange={(e) => setSelectedYear(String(e.target.value))}>
              {availableYears.map((y) => (
                <MenuItem key={y} value={y}>{y}</MenuItem>
              ))}
            </Select>
          </div>
        )}
      </div>

      {calcPa && (
        <div>
          <KpiRow
            items={[
              { label: 'Pozos en Reservas y PA', value: String(livePaCompare ? livePaCompare.en_reservas_y_pa : wells.filter((w) => w.enPa).length) },
              { label: 'Solo en Reservas', value: String(livePaCompare ? livePaCompare.solo_en_reservas : wells.filter((w) => !w.enPa).length) },
              { label: 'Solo en PA', value: String(livePaCompare ? livePaCompare.solo_en_pa : 0) },
              { label: 'Conflictos', value: String(livePaCompare ? livePaCompare.conflictos : 0) },
            ]}
          />

          <div style={{ marginTop: '0.5rem' }}>
            <MapeoTabs
              tabs={['Resumen', 'Por Año PEM', 'Por Nivel', 'Tabla Comparativa', 'Solo en PA'] as const}
              value={subTab}
              onChange={setSubTab}
            />
          </div>

          {subTab === 'Resumen' && (
            <DataTable
              columns={['Estado', 'Pozos']}
              rows={[
                { Estado: 'En Reservas y PA', Pozos: filteredMatched.length },
                { Estado: 'Solo en PA (fuera de inventario)', Pozos: filteredPaOnly.length },
                { Estado: 'Solo en Reservas', Pozos: livePaCompare?.solo_en_reservas ?? 0 },
              ]}
            />
          )}

          {subTab === 'Por Año PEM' && (
            <div className="st-container-border">
              <div style={{ fontWeight: 700, fontSize: '0.88rem', color: '#0065BD', marginBottom: '0.45rem' }}>
                Pozos PA por Año de PEM (En Reservas vs Solo PA)
              </div>
              <div style={{ display: 'flex', alignItems: 'flex-end', gap: '0.6rem', height: '10.3125rem', padding: '0.3rem' }}>
                {byYearCounts.map(([yr, vals]) => {
                  const tot = vals.matched + vals.paOnly;
                  const h = Math.max(4, Math.round((tot / maxYrTotal) * 120));
                  const mPct = (vals.matched / Math.max(1, tot)) * 100;
                  const pPct = (vals.paOnly / Math.max(1, tot)) * 100;
                  return (
                    <div key={yr} style={{ flex: 1, textAlign: 'center', minWidth: '2.125rem' }}>
                      <div style={{ fontSize: '0.74rem', fontWeight: 700 }}>{tot}</div>
                      <div style={{ height: `${h}px`, display: 'flex', flexDirection: 'column-reverse', borderRadius: '0.25rem 0.25rem 0 0', overflow: 'hidden', border: `1px solid ${RES_PA_COLORS.magentaBorder}` }}>
                        <div style={{ height: `${mPct}%`, background: RES_PA_COLORS.magenta }} title={`En Reservas y PA: ${vals.matched}`} />
                        <div style={{ height: `${pPct}%`, background: RES_PA_COLORS.soloPaFill }} title={`Solo PA: ${vals.paOnly}`} />
                      </div>
                      <div style={{ fontSize: '0.72rem', marginTop: '0.1875rem', color: '#374151', fontWeight: 600 }}>{yr}</div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {subTab === 'Por Nivel' && (
            <DataTable
              columns={['Nivel', 'En Reservas y PA', 'Solo en PA', 'Total PA']}
              rows={byLevelCounts.map(([lv, v]) => ({
                Nivel: lv,
                'En Reservas y PA': v.matched,
                'Solo en PA': v.paOnly,
                'Total PA': v.matched + v.paOnly,
              }))}
            />
          )}

          {subTab === 'Tabla Comparativa' && (
            <DataTable
              columns={['Pozo PA', 'Pozo DBU', 'UMR ID', 'Área', 'Nivel', 'Fecha PEM PA', 'Estado PEM', 'Modo Cruce']}
              rows={filteredMatched.slice(0, 150).map((m) => ({
                'Pozo PA': m.pozo_pa,
                'Pozo DBU': m.pozo_dbu,
                'UMR ID': m.umr_id ?? 'N/D',
                Área: m.area ?? 'N/D',
                Nivel: m.nivel ?? 'N/D',
                'Fecha PEM PA': m.fecha_pem_pa ?? 'N/D',
                'Estado PEM': m.estado_pem,
                'Modo Cruce': m.modo_cruce,
              }))}
            />
          )}

          {subTab === 'Solo en PA' && (
            <DataTable
              columns={['Pozo PA', 'Pozo DBU', 'UMR ID', 'Nivel', 'Fecha PEM PA', 'Estado PEM', 'Coordenadas PA']}
              rows={filteredPaOnly.slice(0, 150).map((p) => ({
                'Pozo PA': p.pozo_pa,
                'Pozo DBU': p.pozo_dbu,
                'UMR ID': p.umr_id ?? 'N/D',
                Nivel: p.nivel ?? 'N/D',
                'Fecha PEM PA': p.fecha_pem_pa ?? 'N/D',
                'Estado PEM': p.estado_pem,
                'Coordenadas PA': p.tiene_coordenadas_pa ? 'Sí' : 'No',
              }))}
            />
          )}
        </div>
      )}
    </Expander>
  );
};
