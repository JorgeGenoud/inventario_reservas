import React from 'react';
import { MarcoType, WellRecord, getWellCategory } from '../../data/mockData';
import { ResRecResponseDto } from '../../api/mastersApi';
import { DataTable, KpiRow } from '../ui/StreamlitWidgets';

export const ResRecTab: React.FC<{
  wells: WellRecord[];
  marco: MarcoType;
  liveResRec?: ResRecResponseDto | null;
}> = ({ wells, marco, liveResRec }) => {
  const categories = marco === 'SEC' ? ['PD', 'PDNP', 'PND', 'PRO', 'POS'] : ['PD', 'PDNP', 'PND', 'PRO', 'C1-P', 'C2-P', 'U1'];
  const summaryRows =
    liveResRec && liveResRec.by_categoria.length > 0
      ? liveResRec.by_categoria.map((r) => ({
        Categoría: r.categoria,
        Pozos: r.registros,
        'Oil (MMbbl)': r.oil_mmbbl.toFixed(2),
        'Gas (Bcf)': r.gas_bcf.toFixed(2),
      }))
      : categories.map((cat) => {
        const sub = wells.filter((w) => getWellCategory(w, marco, 'NUEVA') === cat);
        const oilMmbbl = (sub.reduce((a, b) => a + b.eurOilKbbl, 0) / 1000).toFixed(2);
        const gasBcf = (sub.reduce((a, b) => a + b.eurGasMm3, 0) * 0.0353).toFixed(2);
        return {
          Categoría: cat,
          Pozos: sub.length,
          'Oil (MMbbl)': oilMmbbl,
          'Gas (Bcf)': gasBcf,
        };
      });

  const totalOil =
    liveResRec && liveResRec.by_categoria.length > 0
      ? liveResRec.by_categoria.reduce((a, b) => a + b.oil_mmbbl, 0).toFixed(2)
      : (wells.reduce((a, b) => a + b.eurOilKbbl, 0) / 1000).toFixed(2);
  const totalGas =
    liveResRec && liveResRec.by_categoria.length > 0
      ? liveResRec.by_categoria.reduce((a, b) => a + b.gas_bcf, 0).toFixed(2)
      : (wells.reduce((a, b) => a + b.eurGasMm3, 0) * 0.0353).toFixed(2);
  const activeUmrs = liveResRec ? liveResRec.active_umr_count : new Set(wells.map((w) => w.umrId)).size;

  return (
    <div>
      <h2 style={{ fontSize: '1.45rem', margin: '0.2rem 0 0.75rem 0' }}>
        Volumenes RES-REC ({marco})
      </h2>
      <KpiRow
        items={[
          { label: 'UMR IDs Activos', value: String(activeUmrs) },
          { label: 'Oil Total (MMbbl)', value: totalOil },
          { label: 'Gas Total (Bcf)', value: totalGas },
          { label: 'Pozos Totales', value: String(wells.length) },
        ]}
      />
      <DataTable columns={['Categoría', 'Pozos', 'Oil (MMbbl)', 'Gas (Bcf)']} rows={summaryRows} />
    </div>
  );
};
