import React from 'react';
import { CategoryMode, MarcoType, WellRecord } from '../../data/mockData';
import { getWellCategoryActive } from '../../utils/catResColors';

interface WellHoverTooltipProps {
  well: WellRecord;
  marco: MarcoType;
  categoryMode: CategoryMode;
  pos: { x: number; y: number } | null;
}

export const WellHoverTooltip: React.FC<WellHoverTooltipProps> = ({
  well,
  marco,
  categoryMode,
  pos,
}) => {
  const left = pos ? Math.max(12, pos.x + 14) : 20;
  const top = pos ? Math.max(46, pos.y - 16) : 50;

  return (
    <div
      style={{
        position: 'absolute',
        top: `${top}px`,
        left: `${left}px`,
        background: 'rgba(17, 24, 39, 0.94)',
        color: '#FFFFFF',
        padding: '0.55rem 0.8rem',
        borderRadius: '0.375rem',
        fontSize: '0.77rem',
        pointerEvents: 'none',
        lineHeight: 1.42,
        boxShadow: '0 4px 12px rgba(0,0,0,0.22)',
        zIndex: 15,
        maxWidth: '18.75rem',
      }}
    >
      <div style={{ fontWeight: 700, color: '#7DD3FC' }}>Pozo: {well.pozoDbu}</div>
      <div><b>Pad:</b> {well.pad} · <b>Área:</b> {well.area}</div>
      <div><b>Cat. previa ({marco}):</b> {marco === 'SEC' ? well.catSecPrevia : well.catPrmsPrevia}</div>
      <div><b>Cat. nueva ({marco}):</b> {marco === 'SEC' ? well.catSecNueva : well.catPrmsNueva}</div>
      <div><b>Categoría activa:</b> {getWellCategoryActive(well, marco, categoryMode)} · <b>Fluido:</b> {well.fluido}</div>
      <div><b>Landing:</b> {well.nivel} · <b>Zona:</b> {well.zona}</div>
      <div><b>Año:</b> {well.anioReal === null ? 'Existente (sin Año)' : well.anio} · <b>Long:</b> {well.long.toLocaleString('es-AR')} m</div>
      <div><b>Cambio:</b> {well.cambioCategoria}</div>
    </div>
  );
};
