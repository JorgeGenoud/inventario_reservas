import React from 'react';
import { formatIntComma } from '../../../domain/activityByYear';
import {
  NormalizedSummaryWell,
  PRMS_CONTINGENT_CUMULATIVE_DEFS,
  PRMS_CONTINGENT_DETAIL_DEFS,
  PRMS_OUTSIDE_DEFS,
  PRMS_PROSPECTIVE_DEFS,
  SummaryFluid,
  buildSummaryTable,
  summaryUniqueCount,
} from '../../../domain/classificationSummary';
import { Expander, KpiRow } from '../../ui/StreamlitWidgets';
import { ClassificationSummaryNote } from './ClassificationSummaryNote';
import { ClassificationSummaryTable } from './ClassificationSummaryTable';
import {
  ClassificationFluidMiniCharts,
  ClassificationVerticalTotalChart,
} from './ClassificationVerticalBarChart';

interface ClassificationPrmsResourcesProps {
  work: readonly NormalizedSummaryWell[];
  visibleFluids: readonly SummaryFluid[];
}

const SubsectionBanner: React.FC<{
  icon: string;
  title: string;
  subtitle: string;
}> = ({ icon, title, subtitle }) => (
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
      <span style={{ fontSize: '1.12rem' }}>{icon}</span>
      <span>{title}</span>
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
      {subtitle}
    </div>
  </div>
);

/**
 * Bloques PRMS completos: Recursos contingentes, Recursos prospectivos y Fuera de proyecto.
 * Paridad 1:1 con src/ui/sections/classification_summary.py (L650-738).
 */
export const ClassificationPrmsResources: React.FC<
  ClassificationPrmsResourcesProps
> = ({ work, visibleFluids }) => {
  const contingentDetailTable = buildSummaryTable(
    work,
    PRMS_CONTINGENT_DETAIL_DEFS,
    visibleFluids
  );
  const contingentCumulativeTable = buildSummaryTable(
    work,
    PRMS_CONTINGENT_CUMULATIVE_DEFS,
    visibleFluids
  );
  const prospectiveTable = buildSummaryTable(
    work,
    PRMS_PROSPECTIVE_DEFS,
    visibleFluids
  );
  const outsideTable = buildSummaryTable(work, PRMS_OUTSIDE_DEFS, visibleFluids);

  return (
    <div style={{ marginTop: '0.5rem' }}>
      {/* 1. Recursos contingentes */}
      <SubsectionBanner
        icon="🟤"
        title="Recursos contingentes"
        subtitle="Detalle y acumulados por pozo único."
      />
      <KpiRow
        columns={3}
        items={PRMS_CONTINGENT_CUMULATIVE_DEFS.map((def) => ({
          label: def.label,
          value: formatIntComma(summaryUniqueCount(work, def.categories)),
          help: `${def.label} acumulativo.`,
        }))}
      />
      <ClassificationVerticalTotalChart
        work={work}
        definitions={PRMS_CONTINGENT_CUMULATIVE_DEFS}
        title="Cantidad de pozos acumulada: 1C / 2C / 3C"
      />
      <Expander title="Detalle de recursos contingentes" defaultExpanded={false}>
        <ClassificationSummaryTable table={contingentDetailTable} />
        <ClassificationSummaryNote tone="info">
          C1-P, C2-P y C3-P incluyen también C1_P, C2_P y C3_P.
        </ClassificationSummaryNote>
        <ClassificationFluidMiniCharts
          work={work}
          definitions={PRMS_CONTINGENT_DETAIL_DEFS}
          visibleFluids={visibleFluids}
        />
      </Expander>
      <Expander title="Resumen acumulativo 1C / 2C / 3C" defaultExpanded={false}>
        <ClassificationSummaryTable table={contingentCumulativeTable} />
        <ClassificationSummaryNote tone="info">
          1C = C1-P; 2C = C1-P + C2-P; 3C = C1-P + C2-P + C3-P.
        </ClassificationSummaryNote>
        <ClassificationFluidMiniCharts
          work={work}
          definitions={PRMS_CONTINGENT_CUMULATIVE_DEFS}
          visibleFluids={visibleFluids}
        />
      </Expander>

      {/* 2. Recursos prospectivos */}
      <SubsectionBanner
        icon="🔎"
        title="Recursos prospectivos"
        subtitle="Códigos internos U1, U2 y U3."
      />
      <ClassificationVerticalTotalChart
        work={work}
        definitions={PRMS_PROSPECTIVE_DEFS}
        title="Cantidad de pozos por categoría prospectiva"
      />
      <Expander title="Detalle de recursos prospectivos" defaultExpanded={false}>
        <ClassificationSummaryTable table={prospectiveTable} />
        <ClassificationSummaryNote tone="info">
          U1, U2 y U3 se muestran por separado; no se suman como escenarios
          volumétricos.
        </ClassificationSummaryNote>
        <ClassificationFluidMiniCharts
          work={work}
          definitions={PRMS_PROSPECTIVE_DEFS}
          visibleFluids={visibleFluids}
        />
      </Expander>

      {/* 3. Fuera de proyecto */}
      <SubsectionBanner
        icon="◻️"
        title="Fuera de proyecto"
        subtitle="Clasificación interna del inventario."
      />
      <ClassificationVerticalTotalChart
        work={work}
        definitions={PRMS_OUTSIDE_DEFS}
        title="Cantidad de pozos por categoría fuera de proyecto"
      />
      <Expander title="Detalle de pozos fuera de proyecto" defaultExpanded={false}>
        <ClassificationSummaryTable table={outsideTable} />
        <ClassificationSummaryNote tone="info">
          C1-SD, C2-SD y C3-SD son agrupaciones internas.
        </ClassificationSummaryNote>
        <ClassificationFluidMiniCharts
          work={work}
          definitions={PRMS_OUTSIDE_DEFS}
          visibleFluids={visibleFluids}
        />
      </Expander>
    </div>
  );
};
