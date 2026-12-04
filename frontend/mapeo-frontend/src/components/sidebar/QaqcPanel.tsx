import React from 'react';
import { Checkbox, Expander, MultiSelect } from '../ui/StreamlitWidgets';

export interface QaqcPanelProps {
  qaqcResaltarMapa: boolean;
  onChangeQaqcResaltarMapa: (v: boolean) => void;
  qaqcSoloMapa: boolean;
  onChangeQaqcSoloMapa: (v: boolean) => void;
  qaqcTiposMapa: string[];
  onChangeQaqcTiposMapa: (v: string[]) => void;
}

export const QaqcPanel: React.FC<QaqcPanelProps> = ({
  qaqcResaltarMapa,
  onChangeQaqcResaltarMapa,
  qaqcSoloMapa,
  onChangeQaqcSoloMapa,
  qaqcTiposMapa,
  onChangeQaqcTiposMapa,
}) => (
        <Expander title="🧪 QA/QC" defaultExpanded={false}>
          <Checkbox
            label="Resaltar anomalías en mapa"
            checked={qaqcResaltarMapa}
            onChange={onChangeQaqcResaltarMapa}
          />
          <Checkbox
            label="Mostrar solo anomalías en mapa"
            checked={qaqcSoloMapa}
            onChange={onChangeQaqcSoloMapa}
          />
          <MultiSelect
            label="Tipo de anomalía QA/QC a mostrar"
            options={[
              'Todas las anomalías QA/QC',
              'Verificación entre coordenada de Boca de Pozo y Landing',
              'Verificación de Coordenadas en Y',
              'Posibles anomalías en EUR',
            ]}
            selected={qaqcTiposMapa}
            onChange={onChangeQaqcTiposMapa}
          />
        </Expander>
);
