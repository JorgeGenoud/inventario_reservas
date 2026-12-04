import React from 'react';
import { ActivityFluid } from '../../domain/activityByYear';
import { CHART_BASE_COLORS } from '../../theme/chartPalettes';

interface ActivityFluidLegendProps {
  fluid: ActivityFluid;
  categories: string[];
  colorByCategory: Record<string, string>;
}

/**
 * Leyenda custom debajo del gráfico Actividad por Año cuando Color por = CAT_RES.
 * Paridad 1:1 con _build_activity_cat_res_legend_html (app.py:L5128-5340).
 */
export const ActivityFluidLegend: React.FC<ActivityFluidLegendProps> = ({
  fluid,
  categories,
  colorByCategory,
}) => {
  if (categories.length === 0) return null;

  return (
    <div
      role="region"
      aria-label={`Leyenda de actividad ${fluid}`}
      style={{
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        width: '100%',
        padding: '0.125rem 0.625rem 0.375rem 0.625rem',
        boxSizing: 'border-box',
        background: '#FFFFFF',
        fontFamily: 'Arial, sans-serif',
      }}
    >
      <div
        style={{
          maxWidth: '100%',
          display: 'flex',
          alignItems: 'center',
          flexWrap: 'wrap',
        }}
      >
        <div
          style={{
            minWidth: '3.25rem',
            fontSize: '0.75rem',
            fontWeight: 900,
            color: '#156082',
            fontFamily: 'Arial, sans-serif',
            marginRight: '0.5rem',
            whiteSpace: 'nowrap',
          }}
        >
          {fluid} =&gt;
        </div>
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            flexWrap: 'wrap',
            flex: 1,
          }}
        >
          {categories.map((cat) => {
            const color = colorByCategory[cat] ?? CHART_BASE_COLORS.unknown;
            return (
              <div
                key={cat}
                style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '0.3125rem',
                  margin: '0.1875rem 0.625rem 0.1875rem 0',
                  whiteSpace: 'nowrap',
                  fontSize: '0.6875rem',
                  color: '#374151',
                  fontFamily: 'Arial, sans-serif',
                }}
              >
                <span
                  style={{
                    display: 'inline-block',
                    width: '0.75rem',
                    height: '0.75rem',
                    minWidth: '0.75rem',
                    background: color,
                    border: '1px solid rgba(0,0,0,0.35)',
                  }}
                />
                <span>{cat}</span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
