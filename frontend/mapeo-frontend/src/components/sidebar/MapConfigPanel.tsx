import React from 'react';
import { Divider, MenuItem, Select, Slider, TextField, Typography } from '@mui/material';
import { Checkbox, Expander } from '../ui/StreamlitWidgets';
import type { MapConfigState } from '../Sidebar';

export interface MapConfigPanelProps {
  mapConfig: MapConfigState;
  onChangeMapConfig: (next: MapConfigState) => void;
}

export const MapConfigPanel: React.FC<MapConfigPanelProps> = ({
  mapConfig,
  onChangeMapConfig,
}) => (
        <Expander title="⚙️ Configuración MAPA" defaultExpanded={false}>
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.75 }}>
            🏷️ Etiquetas PAD/POZO
          </Typography>
          <div className="st-field">
            <label className="st-label">Tamaño etiqueta: {mapConfig.labelSize}</label>
            <Slider
              min={8}
              max={18}
              value={mapConfig.labelSize}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, labelSize: Number(val) })}
            />
          </div>
          <div className="st-field">
            <label className="st-label">Densidad de etiquetas: {mapConfig.labelDensity}</label>
            <Slider
              min={1}
              max={8}
              value={mapConfig.labelDensity}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, labelDensity: Number(val) })}
            />
          </div>
          <div className="st-field">
            <label className="st-label">Dirección etiqueta PAD/POZO</label>
            <Select
              fullWidth
              value={mapConfig.labelOrientation}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelOrientation: e.target.value as 'Horizontal' | 'Vertical' })}
            >
              <MenuItem value="Horizontal">Horizontal</MenuItem>
              <MenuItem value="Vertical">Vertical</MenuItem>
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Posición etiqueta PAD/POZO</label>
            <Select
              fullWidth
              value={mapConfig.labelPosition}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, labelPosition: String(e.target.value) })}
            >
              {['Arriba', 'Abajo', 'Izquierda', 'Derecha', 'Arriba izquierda', 'Arriba derecha', 'Abajo izquierda', 'Abajo derecha', 'Centro'].map((pos) => (
                <MenuItem key={pos} value={pos}>{pos}</MenuItem>
              ))}
            </Select>
          </div>

          <Divider sx={{ my: 1.25 }} />
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5 }}>
            📚 Leyenda
          </Typography>
          <Checkbox
            label="Mostrar leyenda lateral"
            checked={mapConfig.showSideLegend}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showSideLegend: v })}
          />
          <div className="st-field">
            <label className="st-label">Tipo de leyenda</label>
            <Select
              fullWidth
              value={mapConfig.legendTableMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, legendTableMode: e.target.value as MapConfigState['legendTableMode'] })}
            >
              <MenuItem value="Simple">Simple</MenuItem>
              <MenuItem value="Doble entrada (Año & Color por)">Doble entrada (Año &amp; Color por)</MenuItem>
            </Select>
          </div>

          <Divider sx={{ my: 1.25 }} />
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5 }}>
            🗺️ Mapa y geometría
          </Typography>
          <Checkbox
            label="Polígono"
            checked={mapConfig.showPolygon}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showPolygon: v })}
          />
          <Checkbox
            label="Grilla"
            checked={mapConfig.showGrid}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showGrid: v })}
          />
          <Checkbox
            label="Mostrar Landing points"
            checked={mapConfig.showLandingPoints}
            disabled={mapConfig.geometryMode === 'Sólo Boca de Pozo'}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showLandingPoints: v })}
          />
          <div className="st-field">
            <label className="st-label">Geometría a mostrar</label>
            <Select
              fullWidth
              value={mapConfig.geometryMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, geometryMode: e.target.value as MapConfigState['geometryMode'] })}
            >
              <MenuItem value="Todo completo">Todo completo</MenuItem>
              <MenuItem value="Sólo Boca de Pozo">Sólo Boca de Pozo</MenuItem>
              <MenuItem value="Curva Boca → Landing">Curva Boca → Landing</MenuItem>
              <MenuItem value="Rama Landing → Ending">Rama Landing → Ending</MenuItem>
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Espesor: {mapConfig.lineWidthMultiplier.toFixed(1)}</label>
            <Slider
              min={0.5}
              max={3.0}
              step={0.1}
              value={mapConfig.lineWidthMultiplier}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, lineWidthMultiplier: Number(val) })}
            />
          </div>
          <div className="st-field">
            <label className="st-label">Padding: {mapConfig.paddingMeters}</label>
            <Slider
              min={0}
              max={3000}
              step={100}
              value={mapConfig.paddingMeters}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, paddingMeters: Number(val) })}
            />
          </div>

          <Divider sx={{ my: 1.25 }} />
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5 }}>
            🧭 Polígonos KMZ
          </Typography>
          <Checkbox
            label="Mostrar polígonos de áreas KMZ"
            checked={mapConfig.showAreaPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showAreaPolygonsKmz: v })}
          />
          <Checkbox
            label="Mostrar nombres de AdR vecinas"
            checked={mapConfig.showNeighborAdrNames}
            disabled={!mapConfig.showAreaPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showNeighborAdrNames: v })}
          />
          <Checkbox
            label="Mostrar polígonos de fluidos KMZ"
            checked={mapConfig.showFluidosPolygonsKmz}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, showFluidosPolygonsKmz: v })}
          />
          <Typography variant="caption" sx={{ fontWeight: 700, color: '#475569', display: 'block', mt: 0.75, mb: 0.25 }}>
            Incertidumbre RP_GS
          </Typography>
          <Checkbox label="Zona A · Baja incertidumbre" checked={mapConfig.showRpGsZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaAKmz: v })} />
          <Checkbox label="Zona B · Media incertidumbre" checked={mapConfig.showRpGsZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaBKmz: v })} />
          <Checkbox label="Zona C · Alta incertidumbre" checked={mapConfig.showRpGsZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpGsZonaCKmz: v })} />

          <Typography variant="caption" sx={{ fontWeight: 700, color: '#475569', display: 'block', mt: 0.75, mb: 0.25 }}>
            Incertidumbre RP OIL · C+OI
          </Typography>
          <Checkbox label="C+OI · Zona A" checked={mapConfig.showRpOilCoiZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaAKmz: v })} />
          <Checkbox label="C+OI · Zona B" checked={mapConfig.showRpOilCoiZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaBKmz: v })} />
          <Checkbox label="C+OI · Zona C" checked={mapConfig.showRpOilCoiZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilCoiZonaCKmz: v })} />

          <Typography variant="caption" sx={{ fontWeight: 700, color: '#475569', display: 'block', mt: 0.75, mb: 0.25 }}>
            Incertidumbre RP OIL · RESTO
          </Typography>
          <Checkbox label="RESTO · Zona A" checked={mapConfig.showRpOilRestoZonaAKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaAKmz: v })} />
          <Checkbox label="RESTO · Zona B" checked={mapConfig.showRpOilRestoZonaBKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaBKmz: v })} />
          <Checkbox label="RESTO · Zona C" checked={mapConfig.showRpOilRestoZonaCKmz} onChange={(v) => onChangeMapConfig({ ...mapConfig, showRpOilRestoZonaCKmz: v })} />

          <div className="st-field" style={{ marginTop: '0.4rem' }}>
            <label className="st-label">Detalle polígonos KMZ: {mapConfig.kmzDetail ?? 1000}</label>
            <Slider
              min={100}
              max={2000}
              step={100}
              value={mapConfig.kmzDetail ?? 1000}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, kmzDetail: Number(val) })}
            />
          </div>
          <div className="st-field">
            <label className="st-label">Grosor línea Áreas KMZ: {(mapConfig.kmzLineWidth ?? 1.0).toFixed(2)}</label>
            <Slider
              min={0.5}
              max={5.0}
              step={0.25}
              value={mapConfig.kmzLineWidth ?? 1.0}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, kmzLineWidth: Number(val) })}
            />
          </div>
          <div className="st-field">
            <label className="st-label">EPSG destino para KMZ</label>
            <TextField
              fullWidth
              size="small"
              value={mapConfig.kmzEpsg ?? 'EPSG:22182'}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, kmzEpsg: e.target.value })}
            />
          </div>
          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
            Áreas: AREAS.kmz | Fluidos: FLUIDOS_Jul-26.kmz.
          </Typography>

          <Divider sx={{ my: 1.25 }} />
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5 }}>
            🧩 Etiqueta grupal
          </Typography>
          <div className="st-field">
            <label className="st-label">Etiqueta grupal en mapa</label>
            <Select
              fullWidth
              value={mapConfig.groupLabelMode}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelMode: e.target.value as MapConfigState['groupLabelMode'] })}
            >
              <MenuItem value="Ninguna">Ninguna</MenuItem>
              <MenuItem value="AdR">AdR</MenuItem>
              <MenuItem value="Área">Área</MenuItem>
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Posición etiqueta grupal</label>
            <Select
              fullWidth
              value={mapConfig.groupLabelPosition ?? 'Centro'}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelPosition: String(e.target.value) })}
            >
              {[
                'Centro',
                'Arriba',
                'Abajo',
                'Izquierda',
                'Derecha',
                'Arriba izquierda',
                'Arriba derecha',
                'Abajo izquierda',
                'Abajo derecha',
              ].map((pos) => (
                <MenuItem key={pos} value={pos}>
                  {pos}
                </MenuItem>
              ))}
            </Select>
          </div>
          <div className="st-field">
            <label className="st-label">Distancia etiqueta grupal: {mapConfig.groupLabelDistance ?? 220}</label>
            <Slider
              min={0}
              max={700}
              step={20}
              value={mapConfig.groupLabelDistance ?? 220}
              valueLabelDisplay="auto"
              onChange={(_e, val) => onChangeMapConfig({ ...mapConfig, groupLabelDistance: Number(val) })}
            />
          </div>
          <Checkbox
            label="Resaltar etiqueta grupal"
            checked={mapConfig.highlightGroupLabel ?? false}
            onChange={(v) => onChangeMapConfig({ ...mapConfig, highlightGroupLabel: v })}
          />
          <div className="st-field">
            <label className="st-label">Estilo etiqueta grupal</label>
            <Select
              fullWidth
              value={mapConfig.groupLabelStyle}
              onChange={(e) => onChangeMapConfig({ ...mapConfig, groupLabelStyle: e.target.value as MapConfigState['groupLabelStyle'] })}
            >
              <MenuItem value="Destacado (nuevo)">Destacado (nuevo)</MenuItem>
              <MenuItem value="Clásico">Clásico</MenuItem>
            </Select>
          </div>
        </Expander>

);
