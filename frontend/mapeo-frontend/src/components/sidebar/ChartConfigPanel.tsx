import React from 'react';
import { MenuItem, Select, Typography } from '@mui/material';
import { Expander } from '../ui/StreamlitWidgets';

export interface ChartConfigPanelProps {
  activityLabelMode: string;
  onChangeActivityLabelMode: (m: string) => void;
  activityLabelPosition: string;
  onChangeActivityLabelPosition: (p: string) => void;
  activityLabelDirection: string;
  onChangeActivityLabelDirection: (d: string) => void;
}

export const ChartConfigPanel: React.FC<ChartConfigPanelProps> = ({
  activityLabelMode,
  onChangeActivityLabelMode,
  activityLabelPosition,
  onChangeActivityLabelPosition,
  activityLabelDirection,
  onChangeActivityLabelDirection,
}) => (
        <Expander title="📊 Configuración GRÁFICO" defaultExpanded={false}>
          <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 0.5 }}>
            📊 Gráfico de actividad
          </Typography>
          <div className="st-field">
            <label className="st-label" title="Total por año solo se mostrará en años con más de una categoría.">
              Etiquetas actividad
            </label>
            <Select
              fullWidth
              value={activityLabelMode}
              onChange={(e) => onChangeActivityLabelMode(String(e.target.value))}
            >
              <MenuItem value="Total por año">Total por año</MenuItem>
              <MenuItem value="Segmentos">Segmentos</MenuItem>
              <MenuItem value="Segmentos + total">Segmentos + total</MenuItem>
              <MenuItem value="Ocultar">Ocultar</MenuItem>
            </Select>
            <Typography variant="caption" sx={{ color: '#6B7280', display: 'block', mt: 0.25 }}>
              Total por año solo se mostrará en años con más de una categoría.
            </Typography>
          </div>
          <div className="st-field">
            <label className="st-label" title="Define dónde se muestran los valores de segmentos cuando están habilitados.">
              Posición etiquetas actividad
            </label>
            <Select
              fullWidth
              value={activityLabelPosition}
              onChange={(e) => onChangeActivityLabelPosition(String(e.target.value))}
            >
              <MenuItem value="Dentro">Dentro</MenuItem>
              <MenuItem value="Fuera">Fuera</MenuItem>
              <MenuItem value="Auto">Auto</MenuItem>
            </Select>
            <Typography variant="caption" sx={{ color: '#6B7280', display: 'block', mt: 0.25 }}>
              Define dónde se muestran los valores de segmentos cuando están habilitados.
            </Typography>
          </div>
          <div className="st-field">
            <label className="st-label" title="Define la orientación de los valores de segmentos del gráfico de Actividad por Año.">
              Dirección etiquetas actividad
            </label>
            <Select
              fullWidth
              value={activityLabelDirection}
              onChange={(e) => onChangeActivityLabelDirection(String(e.target.value))}
            >
              <MenuItem value="Horizontal">Horizontal</MenuItem>
              <MenuItem value="Vertical">Vertical</MenuItem>
            </Select>
            <Typography variant="caption" sx={{ color: '#6B7280', display: 'block', mt: 0.25 }}>
              Define la orientación de los valores de segmentos del gráfico de Actividad por Año.
            </Typography>
          </div>
        </Expander>
);
