import React, { useMemo, useState } from 'react';
import { ClassificationSummaryResponseDto } from '../../api/mastersApi';
import { CategoryMode, MarcoType, WellRecord } from '../../data/mockData';
import { formatIntComma } from '../../domain/activityByYear';
import {
  PROVED_DEVELOPED_CATS,
  PROVED_UNDEVELOPED_CATS,
  buildReserveDefinitions,
  buildSummaryTable,
  buildUnclassifiedTable,
  getAllClassifiedCategories,
  normalizeReserveResourceCategory,
  prepareClassificationSummaryData,
  summaryUniqueCount,
} from '../../domain/classificationSummary';
import { Checkbox, Expander, KpiRow } from '../ui/StreamlitWidgets';
import { ClassificationPrmsResources } from './classification/ClassificationPrmsResources';
import { ClassificationSummaryNote } from './classification/ClassificationSummaryNote';
import { ClassificationSummaryTable } from './classification/ClassificationSummaryTable';
import { ClassificationTotalAndFluidCharts } from './classification/ClassificationVerticalBarChart';

interface ClassificationSummarySectionProps {
  marco: MarcoType;
  data?: ClassificationSummaryResponseDto | null;
  wells?: WellRecord[];
  categoryMode?: CategoryMode;
}

export const normalizeCategory = normalizeReserveResourceCategory;

function formatCategoryMoment(mode: CategoryMode): string {
  const txt = String(mode || 'NUEVA').trim().toLowerCase();
  return txt.charAt(0).toUpperCase() + txt.slice(1);
}

/**
 * Sección completa "Resumen de clasificación de pozos SEC / PRMS".
 * Paridad 1:1 con src/ui/sections/classification_summary.py (ADR-036, SPEC-015).
 */
export const ClassificationSummarySection: React.FC<
  ClassificationSummarySectionProps
> = ({ marco, wells = [], categoryMode = 'NUEVA' }) => {
  const [calcEnabled, setCalcEnabled] = useState(false);
  const [includeProvedDeveloped, setIncludeProvedDeveloped] = useState(true);
  const [showProvedBreakdown, setShowProvedBreakdown] = useState(false);

  const summary = useMemo(() => {
    if (!calcEnabled) return null;
    return prepareClassificationSummaryData(wells, marco, categoryMode);
  }, [calcEnabled, wells, marco, categoryMode]);

  const reserves = useMemo(
    () => buildReserveDefinitions(includeProvedDeveloped),
    [includeProvedDeveloped]
  );

  const computed = useMemo(() => {
    if (!summary) return null;
    const { work, visibleFluids } = summary;
    const reserveDefs = showProvedBreakdown ? reserves.open : reserves.compact;
    const reserveTable = buildSummaryTable(work, reserveDefs, visibleFluids);
    const cumulativeTable = buildSummaryTable(
      work,
      reserves.cumulative,
      visibleFluids
    );
    const allClassified = getAllClassifiedCategories(
      marco,
      reserves.classifiedBase
    );
    const unclassifiedTable = buildUnclassifiedTable(
      work,
      allClassified,
      visibleFluids
    );
    const kpiItems = reserves.cumulative.map((def) => ({
      label: def.label,
      value: formatIntComma(summaryUniqueCount(work, def.categories)),
      help: `${def.label} acumulativo por combinación de pozos.`,
    }));
    return {
      reserveTable,
      cumulativeTable,
      unclassifiedTable,
      kpiItems,
    };
  }, [summary, reserves, showProvedBreakdown, marco]);

  return (
    <Expander
      title="📋 Resumen de clasificación de pozos SEC / PRMS"
      defaultExpanded={false}
    >
      {/* Toggle bajo demanda (app.py:L16516-16538) */}
      <label
        className="st-toggle-row"
        onClick={() => setCalcEnabled((v) => !v)}
        style={{ cursor: 'pointer' }}
        title="Calcula pozos por reservas y recursos, respetando SEC/PRMS, Nueva/Previa, filtros y Fluido Principal."
      >
        <span className={`st-toggle-switch ${calcEnabled ? 'on' : ''}`}>
          <span className="st-toggle-knob" />
        </span>
        <span style={{ fontWeight: 600 }}>Calcular y mostrar resumen</span>
      </label>

      {!calcEnabled ? (
        <p className="st-caption" style={{ marginTop: '0.4rem', marginBottom: 0 }}>
          Activá el cálculo para generar KPI, gráfico Oil/Gas y tablas auditables.
        </p>
      ) : wells.length === 0 || !summary || !computed ? (
        <div
          style={{
            marginTop: '0.6rem',
            background: '#EFF6FF',
            border: '1px solid #BFDBFE',
            color: '#1E40AF',
            borderRadius: '0.375rem',
            padding: '0.7rem 0.95rem',
            fontSize: '0.86rem',
          }}
        >
          No hay datos en la selección actual.
        </div>
      ) : (
        <div style={{ marginTop: '0.5rem' }}>
          {/* Encabezado principal (_section_title) */}
          <div
            style={{
              marginTop: '0.5rem',
              marginBottom: '0.65rem',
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
              <span style={{ fontSize: '1.30rem' }}>📋</span>
              <span>Resumen {marco} de pozos por clasificación</span>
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
              Conteo de pozos. Respeta Nueva/Previa, filtros y Fluido Principal.
            </div>
          </div>

          {/* Caption exacto de metadatos (L510-514) */}
          <p
            className="st-caption"
            style={{ margin: '0 0 0.55rem 0', fontSize: '0.82rem', color: '#4B5563' }}
          >
            Categoría: {formatCategoryMoment(categoryMode)} | Fuente:{' '}
            {summary.sourceColumn} | Fluidos visibles:{' '}
            {summary.visibleFluids.join(', ') || 'Sin informar'} | Base:{' '}
            {formatIntComma(summary.totalUnique)} pozos | UPS excluidos:{' '}
            {formatIntComma(summary.upsRows)}.
          </p>

          {/* Alerta informativa (L515-518) */}
          <div
            className="st-alert info"
            style={{
              padding: '0.6rem 0.85rem',
              fontSize: '0.86rem',
              marginBottom: '0.8rem',
            }}
          >
            Todos los valores de esta sección representan cantidad de pozos o
            posiciones. No representan volúmenes de reservas ni de recursos.
          </div>

          {/* Checkboxes en 2 columnas (L528-545) */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(2, minmax(0, 1fr))',
              gap: '1rem',
              marginBottom: '0.85rem',
            }}
          >
            <div title="Incluye CDEP + CDNP en Probadas, 1P, 2P y 3P.">
              <Checkbox
                label="Incluir Probadas desarrolladas"
                checked={includeProvedDeveloped}
                onChange={setIncludeProvedDeveloped}
              />
            </div>
            <div title="Divide Probadas en desarrolladas y no desarrolladas dentro de la misma tabla y de los mismos gráficos.">
              <Checkbox
                label="Mostrar desglose de Probadas"
                checked={showProvedBreakdown}
                onChange={setShowProvedBreakdown}
              />
            </div>
          </div>

          {/* KPI Row 1P / 2P / 3P (L573-580) */}
          <KpiRow columns={3} items={computed.kpiItems} />

          {/* Tabla principal de Reservas (L589-591) */}
          <div style={{ marginTop: '0.75rem' }}>
            <ClassificationSummaryTable table={computed.reserveTable} />
          </div>

          {/* Nota destacada de Reservas (L592-608) */}
          {showProvedBreakdown ? (
            <ClassificationSummaryNote
              tone={includeProvedDeveloped ? 'info' : 'warning'}
            >
              <strong>Probadas desarrolladas</strong> = CDEP + CDNP
              &nbsp;&nbsp;//&nbsp;&nbsp;{' '}
              <strong>Probadas no desarrolladas</strong> = CND
            </ClassificationSummaryNote>
          ) : includeProvedDeveloped ? (
            <ClassificationSummaryNote tone="info">
              <strong>Probadas</strong> = CDEP + CDNP + CND
            </ClassificationSummaryNote>
          ) : (
            <ClassificationSummaryNote tone="warning">
              <strong>Probadas</strong> = CND &nbsp;&nbsp;//&nbsp;&nbsp; CDEP y
              CDNP están excluidas del análisis
            </ClassificationSummaryNote>
          )}

          {/* Gráficos de Reservas Total / Oil / Gas (L611-625) */}
          <ClassificationTotalAndFluidCharts
            work={summary.work}
            definitions={reserves.compact}
            visibleFluids={summary.visibleFluids}
            title="Cantidad de pozos por clasificación"
            provedBreakdown={
              showProvedBreakdown
                ? {
                    developed: includeProvedDeveloped
                      ? PROVED_DEVELOPED_CATS
                      : new Set<string>(),
                    undeveloped: PROVED_UNDEVELOPED_CATS,
                  }
                : null
            }
          />

          {/* Expander Resumen acumulativo 1P / 2P / 3P (L628-645) */}
          <Expander
            title="Resumen acumulativo 1P / 2P / 3P"
            defaultExpanded={true}
          >
            <ClassificationSummaryTable table={computed.cumulativeTable} />
            <ClassificationSummaryNote tone="info">
              <b>1P</b> = Probadas &nbsp;&nbsp;//&nbsp;&nbsp; <b>2P</b> = 1P +
              Probables &nbsp;&nbsp;//&nbsp;&nbsp; <b>3P</b> = 2P + Posibles
            </ClassificationSummaryNote>
            <ClassificationTotalAndFluidCharts
              work={summary.work}
              definitions={reserves.cumulative}
              visibleFluids={summary.visibleFluids}
              title="Cantidad de pozos acumulada: 1P / 2P / 3P"
            />
          </Expander>

          {/* Recursos PRMS completos (L650-738) */}
          {marco === 'PRMS' && (
            <ClassificationPrmsResources
              work={summary.work}
              visibleFluids={summary.visibleFluids}
            />
          )}

          {/* Categorías no clasificadas (L739-761) */}
          <div style={{ marginTop: '0.6rem' }}>
            <Expander
              title={`⚠️ Categorías ${marco} no clasificadas`}
              defaultExpanded={false}
            >
              {computed.unclassifiedTable.rows.length === 0 ? (
                <div
                  style={{
                    background: '#ECFDF5',
                    border: '1px solid #A7F3D0',
                    color: '#065F46',
                    borderRadius: '0.375rem',
                    padding: '0.65rem 0.9rem',
                    fontSize: '0.86rem',
                    fontWeight: 600,
                  }}
                >
                  No se detectaron categorías fuera de las reglas del resumen.
                </div>
              ) : (
                <ClassificationSummaryTable table={computed.unclassifiedTable} />
              )}
            </Expander>
          </div>
        </div>
      )}
    </Expander>
  );
};
