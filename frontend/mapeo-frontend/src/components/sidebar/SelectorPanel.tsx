import React from 'react';
import {
  CATEGORY_MODE_OPTIONS,
  CategoryMode,
  COLOR_MODE_OPTIONS,
  ColorMode,
  LABEL_MODE_OPTIONS,
  LabelMode,
  MARCO_OPTIONS,
  MarcoType,
} from '../../domain/selectorAndFilters';
import { ChoiceButtonsVertical, Expander } from '../ui/StreamlitWidgets';

export interface SelectorPanelProps {
  marco: MarcoType;
  onChangeMarco: (next: MarcoType) => void;
  categoryMode: CategoryMode;
  onChangeCategoryMode: (next: CategoryMode) => void;
  colorMode: ColorMode;
  onChangeColorMode: (next: ColorMode) => void;
  labelMode: LabelMode;
  onChangeLabelMode: (next: LabelMode) => void;
}

export const SelectorPanel: React.FC<SelectorPanelProps> = ({
  marco,
  onChangeMarco,
  categoryMode,
  onChangeCategoryMode,
  colorMode,
  onChangeColorMode,
  labelMode,
  onChangeLabelMode,
}) => (
  <Expander title="🎛️ Selector" defaultExpanded={false}>
    <div className="selector-grid-2x2">
      <ChoiceButtonsVertical
        label="Marco"
        options={[...MARCO_OPTIONS]}
        value={marco}
        onChange={(v) => onChangeMarco(v as MarcoType)}
      />
      <ChoiceButtonsVertical
        label="Ver categoría"
        options={[...CATEGORY_MODE_OPTIONS]}
        value={categoryMode}
        onChange={(v) => onChangeCategoryMode(v as CategoryMode)}
      />
      <ChoiceButtonsVertical
        label="Color por"
        options={[...COLOR_MODE_OPTIONS]}
        value={colorMode}
        onChange={(v) => onChangeColorMode(v as ColorMode)}
      />
      <ChoiceButtonsVertical
        label="Etiqueta por"
        options={[...LABEL_MODE_OPTIONS]}
        value={labelMode}
        onChange={(v) => onChangeLabelMode(v as LabelMode)}
      />
    </div>
  </Expander>
);
