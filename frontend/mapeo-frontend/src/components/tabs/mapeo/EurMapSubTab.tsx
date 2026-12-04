import React from 'react';
import { Alert, FormControlLabel, MenuItem, Radio, RadioGroup, Select } from '@mui/material';
import type { WellRecord } from '../../../domain/models/well';
import type { InventoryKpisDto, KmzPlacemarkDto } from '../../../api/mastersApi';
import type { MapConfigState } from '../../Sidebar';
import { DataTable, Expander, KpiRow } from '../../ui/StreamlitWidgets';
import { ContinuousGeoMap, ContinuousPalette } from '../../map/ContinuousGeoMap';

export interface EurMapSubTabProps {
  wells: WellRecord[];
  liveKpis?: InventoryKpisDto | null;
  uniquePads: number;
  uniqueNiveles: number;
  eurUnits: 'Métrico' | 'Imperial';
  onChangeEurUnits: (v: 'Métrico' | 'Imperial') => void;
  eurMetric: 'oil' | 'gas';
  onChangeEurMetric: (v: 'oil' | 'gas') => void;
  eurPalette: ContinuousPalette;
  onChangeEurPalette: (v: ContinuousPalette) => void;
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  mapConfig: MapConfigState;
  eurMapTableRows: Record<string, string | number>[];
  eurByFluidTableRows: Record<string, string | number>[];
}

export const EurMapSubTab: React.FC<EurMapSubTabProps> = ({
  wells,
  liveKpis,
  uniquePads,
  uniqueNiveles,
  eurUnits,
  onChangeEurUnits,
  eurMetric,
  onChangeEurMetric,
  eurPalette,
  onChangeEurPalette,
  liveKmzPolygons,
  liveFluidosPolygons,
  mapConfig,
  eurMapTableRows,
  eurByFluidTableRows,
}) => (
  <div>
    <h3 style={{ margin: '0 0 0.45rem 0', fontWeight: 700, color: '#111827' }}>Mapa de EUR</h3>
    <Alert severity="info" sx={{ mb: 1, fontSize: '0.84rem' }}>
      EUR calculado por pozo cruzando <b>P_Tipo</b> y escalando por longitud de rama horizontal respecto a la curva de referencia.
    </Alert>

    <KpiRow
      items={[
        { label: 'Pozos', value: (liveKpis?.total_pozos ?? wells.length).toLocaleString('es-AR') },
        { label: 'Pads', value: uniquePads.toLocaleString('es-AR') },
        { label: 'Landings', value: uniqueNiveles.toLocaleString('es-AR') },
        {
          label:
            eurMetric === 'oil'
              ? `EUR Prom OIL [${eurUnits === 'Métrico' ? 'Km³' : 'Kbbl'}]`
              : `EUR Prom GAS [${eurUnits === 'Métrico' ? 'MMm³' : 'KBOE'}]`,
          value: (() => {
            const avgOilKbbl = Math.round(wells.reduce((a, b) => a + b.eurOilKbbl, 0) / Math.max(1, wells.length));
            const avgGasMm3 = Math.round(wells.reduce((a, b) => a + b.eurGasMm3, 0) / Math.max(1, wells.length));
            if (eurMetric === 'oil') {
              return eurUnits === 'Métrico'
                ? `${Math.round(avgOilKbbl * 0.158987).toLocaleString('es-AR')} Km³`
                : `${avgOilKbbl.toLocaleString('es-AR')} Kbbl`;
            }
            return eurUnits === 'Métrico'
              ? `${avgGasMm3.toLocaleString('es-AR')} MMm³`
              : `${Math.round(avgGasMm3 * 6.28981).toLocaleString('es-AR')} KBOE`;
          })(),
        },
      ]}
    />

    <div className="st-config-card-panel">
      <div style={{ fontWeight: 700, fontSize: '0.9rem', color: '#0065BD', marginBottom: '0.5rem' }}>
        Configuración del Mapa de EUR
      </div>
      <div className="st-cols-3">
        <div>
          <label className="st-label">Sistema de unidades</label>
          <RadioGroup
            row
            name="eur_units_radio"
            value={eurUnits}
            onChange={(e) => onChangeEurUnits(e.target.value as 'Métrico' | 'Imperial')}
          >
            <FormControlLabel value="Métrico" control={<Radio size="small" />} label="Métrico" />
            <FormControlLabel value="Imperial" control={<Radio size="small" />} label="Imperial" />
          </RadioGroup>
        </div>
        <div className="st-field" style={{ marginBottom: 0 }}>
          <label className="st-label">Variable EUR</label>
          <Select fullWidth value={eurMetric} onChange={(e) => onChangeEurMetric(e.target.value as 'oil' | 'gas')}>
            <MenuItem value="oil">EUR OIL</MenuItem>
            <MenuItem value="gas">EUR GAS</MenuItem>
          </Select>
        </div>
        <div className="st-field" style={{ marginBottom: 0 }}>
          <label className="st-label">Paleta</label>
          <Select fullWidth value={eurPalette} onChange={(e) => onChangeEurPalette(e.target.value as ContinuousPalette)}>
            <MenuItem value="Viridis">Viridis</MenuItem>
            <MenuItem value="Clima">Clima</MenuItem>
            <MenuItem value="Turbo">Turbo</MenuItem>
            <MenuItem value="Plasma">Plasma</MenuItem>
          </Select>
        </div>
      </div>
    </div>

    <ContinuousGeoMap
      title={`Mapa de EUR (${eurMetric === 'oil' ? 'OIL' : 'GAS'})`}
      metricLabel={eurMetric === 'oil' ? 'EUR Oil' : 'EUR Gas'}
      unit={
        eurMetric === 'oil'
          ? eurUnits === 'Métrico'
            ? 'Km³'
            : 'Kbbl'
          : eurUnits === 'Métrico'
            ? 'MMm³'
            : 'KBOE'
      }
      wells={wells}
      getValue={(w) =>
        eurMetric === 'oil'
          ? eurUnits === 'Métrico'
            ? Math.round(w.eurOilKbbl * 0.158987)
            : w.eurOilKbbl
          : eurUnits === 'Métrico'
            ? w.eurGasMm3
            : Math.round(w.eurGasMm3 * 6.28981)
      }
      palette={eurPalette}
      liveKmzPolygons={liveKmzPolygons}
      liveFluidosPolygons={liveFluidosPolygons}
      showAreaPolygonsKmz={mapConfig.showAreaPolygonsKmz}
      showFluidosPolygonsKmz={mapConfig.showFluidosPolygonsKmz}
      geometryMode={mapConfig.geometryMode}
    />

    <div style={{ fontWeight: 700, color: '#0065BD', margin: '0.65rem 0 0.35rem 0' }}>
      Datos del Mapa de EUR
    </div>
    <DataTable
      columns={['Pozo DBU', 'Área', 'Fluido', 'Nivel', 'Pozo Tipo', 'EUR Oil (Kbbl)', 'EUR Gas (MMm³)']}
      rows={eurMapTableRows}
    />

    <div style={{ marginTop: '0.65rem' }}>
      <Expander title="🧠 Análisis EUR por Fluido" defaultExpanded={false}>
        <DataTable
          columns={['Fluido', 'Pozos', 'EUR Oil Prom (Kbbl)', 'EUR Gas Prom (MMm³)']}
          rows={eurByFluidTableRows}
        />
      </Expander>
    </div>
  </div>
);
