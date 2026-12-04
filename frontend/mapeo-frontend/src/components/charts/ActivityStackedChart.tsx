import React, { useMemo } from 'react';
import {
  CategoryMode,
  ColorMode,
  MarcoType,
  WellRecord,
} from '../../data/mockData';
import {
  ActivityFluid,
  buildFluidActivityDataset,
  excludeUpsForMapeo,
} from '../../domain/activityByYear';
import { ActivityDetailTable } from './ActivityDetailTable';
import { ActivityFluidBarChart } from './ActivityFluidBarChart';
import { ActivityFluidLegend } from './ActivityFluidLegend';

export interface ActivityStackedChartProps {
  wells: WellRecord[];
  marco: MarcoType;
  colorMode?: ColorMode;
  soloConCambio?: boolean;
  /** Prop conservada por compatibilidad; la actividad usa siempre Categoría Nueva del marco (app.py:L5382). */
  categoryMode?: CategoryMode;
  activityLabelMode?: string;
  activityLabelPosition?: string;
  activityLabelDirection?: string;
}

const FLUIDS: readonly ActivityFluid[] = ['Oil', 'Gas'];

export const ActivityStackedChart: React.FC<ActivityStackedChartProps> = ({
  wells,
  marco,
  colorMode = 'CAT_RES',
  soloConCambio = false,
}) => {
  const visibleWithoutUps = useMemo(
    () => excludeUpsForMapeo(wells, marco),
    [wells, marco]
  );

  const fluidBlocks = useMemo(
    () =>
      FLUIDS.map((fluid) => ({
        fluid,
        chartDataset: buildFluidActivityDataset(visibleWithoutUps, marco, fluid, {
          soloConCambio: false,
          alreadyExcludedUps: true,
        }),
        tableDataset: buildFluidActivityDataset(visibleWithoutUps, marco, fluid, {
          soloConCambio,
          alreadyExcludedUps: true,
        }),
      })),
    [visibleWithoutUps, marco, soloConCambio]
  );

  return (
    <div style={{ width: '100%' }}>
      {/* Encabezado principal de sección (_section_title en app.py:L2363-2413 y L16358-16362) */}
      <div
        style={{
          marginTop: '0.35rem',
          marginBottom: '0.75rem',
          padding: '0.70rem 0.85rem',
          borderLeft: '6px solid #156082',
          background: 'linear-gradient(90deg, #EAF3F6 0%, #FFFFFF 85%)',
          borderRadius: '0.625rem',
          boxShadow: '0 1px 4px rgba(21,96,130,0.08)',
        }}
      >
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '0.50rem',
            color: '#111827',
            fontSize: '1.22rem',
            fontWeight: 800,
            lineHeight: 1.15,
          }}
        >
          <span style={{ fontSize: '1.30rem' }}>📊</span>
          <span>Actividad por Año y Categoría Nueva {marco}</span>
        </div>
        <div
          style={{
            fontSize: '0.88rem',
            fontWeight: 500,
            color: '#6B7280',
            marginTop: '0.15rem',
            lineHeight: 1.35,
          }}
        >
          La actividad se divide por fluido. Cada fluido tiene su propio gráfico y su propia tabla de detalle por año y
          categoría.
        </div>
      </div>

      {/* Guarda Color por = CAT_RES (app.py:L16364-16367) */}
      {String(colorMode).toUpperCase() !== 'CAT_RES' ? (
        <div
          style={{
            background: '#EFF6FF',
            border: '1px solid #BFDBFE',
            color: '#1E40AF',
            borderRadius: '0.375rem',
            padding: '0.75rem 1rem',
            fontSize: '0.88rem',
          }}
        >
          La vista separada Oil / Gas aplica cuando &apos;Color por&apos; está configurado como CAT_RES.
        </div>
      ) : (
        fluidBlocks.map(({ fluid, chartDataset, tableDataset }) => {
          if (chartDataset.fluidWellCount === 0) {
            return (
              <div
                key={fluid}
                style={{
                  background: '#EFF6FF',
                  border: '1px solid #BFDBFE',
                  color: '#1E40AF',
                  borderRadius: '0.375rem',
                  padding: '0.75rem 1rem',
                  fontSize: '0.88rem',
                  marginBottom: '0.85rem',
                }}
              >
                Sin datos para {fluid}.
              </div>
            );
          }

          return (
            <div key={fluid} style={{ width: '100%' }}>
              {/* Subtítulo de bloque (_subsection_title en app.py:L2416-2465 y L16400-16404) */}
              <div
                style={{
                  marginTop: '1.05rem',
                  marginBottom: '0.55rem',
                  padding: '0.48rem 0.65rem',
                  borderLeft: '4px solid #8FB6C3',
                  background: '#FFFFFF',
                  borderRadius: '0.5rem',
                }}
              >
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.45rem',
                    color: '#111827',
                    fontSize: '1.05rem',
                    fontWeight: 800,
                    lineHeight: 1.15,
                  }}
                >
                  <span style={{ fontSize: '1.12rem' }}>
                    {fluid === 'Oil' ? '🛢️' : '🔥'}
                  </span>
                  <span>Actividad por Año - {fluid}</span>
                </div>
                <div
                  style={{
                    fontSize: '0.84rem',
                    fontWeight: 500,
                    color: '#6B7280',
                    marginTop: '0.10rem',
                    lineHeight: 1.35,
                  }}
                >
                  Gráfico y tabla de detalle para {fluid}.
                </div>
              </div>

              {/* Gráfico de barras apiladas (500px, solo total arriba) */}
              <ActivityFluidBarChart dataset={chartDataset} />

              {/* Leyenda custom horizontal (Oil => ... / Gas => ...) */}
              <ActivityFluidLegend
                fluid={fluid}
                categories={chartDataset.categories}
                colorByCategory={chartDataset.colorByCategory}
              />

              {/* Tabla de doble entrada con ancla #detalle-{oil|gas}-por-ano-y-categoria */}
              <ActivityDetailTable dataset={tableDataset} />

              {/* Separador vertical idéntico a app.py:L16503 */}
              <div style={{ height: '1.2rem' }} />
            </div>
          );
        })
      )}
    </div>
  );
};
