import React from 'react';
import { MarcoType, WellRecord } from '../../data/mockData';
import { TecnicosResponseDto } from '../../api/mastersApi';
import { DataTable, KpiRow } from '../ui/StreamlitWidgets';

export const TecnicosTab: React.FC<{
  wells: WellRecord[];
  marco: MarcoType;
  liveTecnicos?: TecnicosResponseDto | null;
}> = ({ wells, marco, liveTecnicos }) => {
  const years = [2024, 2025, 2026, 2027, 2028];
  const rows =
    liveTecnicos && liveTecnicos.annual_profile_by_category.length > 0
      ? Array.from(
          liveTecnicos.annual_profile_by_category.reduce((acc, item) => {
            const cur = acc.get(item.anio) ?? { oil: 0, gas: 0 };
            acc.set(item.anio, { oil: cur.oil + item.oil_m3_d, gas: cur.gas + item.gas_km3_d });
            return acc;
          }, new Map<number, { oil: number; gas: number }>())
        )
          .slice(0, 12)
          .map(([yr, vals]) => ({
            Año: yr,
            'Pozos Activos': wells.length,
            'Oil (m³/d)': Math.round(vals.oil).toLocaleString('es-AR'),
            'Gas (Km³/d)': Math.round(vals.gas).toLocaleString('es-AR'),
            'NGL (ton/d)': Math.round(vals.gas * 0.12).toLocaleString('es-AR'),
          }))
      : years.map((yr) => {
          const sub = wells.filter((w) => w.anio <= yr);
          const oilM3d = sub.filter((w) => w.fluido === 'Oil').length * 145;
          const gasKm3d = sub.filter((w) => w.fluido === 'Gas').length * 290 + sub.filter((w) => w.fluido === 'Oil').length * 18;
          return {
            Año: yr,
            'Pozos Activos': sub.length,
            'Oil (m³/d)': oilM3d.toLocaleString('es-AR'),
            'Gas (Km³/d)': gasKm3d.toLocaleString('es-AR'),
            'NGL (ton/d)': Math.round(gasKm3d * 0.12).toLocaleString('es-AR'),
          };
        });

  return (
    <div>
      <h2 style={{ fontSize: '1.45rem', margin: '0.2rem 0 0.75rem 0' }}>
        Volumenes TÉCNICOS ({marco})
      </h2>
      <KpiRow
        items={[
          { label: 'Pozos Agrupa Pozos', value: String(wells.length) },
          { label: 'Pico Oil (m³/d)', value: rows[rows.length - 1]?.['Oil (m³/d)'] ?? '0' },
          { label: 'Pico Gas (Km³/d)', value: rows[rows.length - 1]?.['Gas (Km³/d)'] ?? '0' },
        ]}
      />
      <DataTable columns={['Año', 'Pozos Activos', 'Oil (m³/d)', 'Gas (Km³/d)', 'NGL (ton/d)']} rows={rows} />
    </div>
  );
};
