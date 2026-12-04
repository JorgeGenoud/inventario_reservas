import React, { useState, useMemo, useEffect, useRef } from 'react';
import { WellRecord } from '../../data/mockData';
import { KmzPlacemarkDto, TypeWellCurveDto, WellEurGorAnalyticsResponseDto } from '../../api/mastersApi';
import { DataTable, Expander, KpiRow } from '../ui/StreamlitWidgets';
import { ContinuousGeoMap, ContinuousPalette } from '../map/ContinuousGeoMap';
import { TypeWellCurveChart } from '../charts/TypeWellCurveChart';
import { POZOS_TIPO_TITLES } from '../../theme/chartPalettes';
import { MapConfigState } from '../Sidebar';
import { downloadTextFile } from '../../utils/download';

import type { PtConsolidadoData, PtCurveItem, PtDetalleItem, PtResumenItem, PtSubTab } from './pozos-tipo/pozosTipoTypes';
import { PtCurvesSubTab } from './pozos-tipo/PtCurvesSubTab';
import { PtGorMapSubTab } from './pozos-tipo/PtGorMapSubTab';
import { PtEurMapSubTab } from './pozos-tipo/PtEurMapSubTab';

export const PozosTipoTab: React.FC<{
  wells: WellRecord[];
  liveCurves?: TypeWellCurveDto[] | null;
  liveEurAnalytics?: WellEurGorAnalyticsResponseDto | null;
  liveKmzPolygons?: KmzPlacemarkDto[] | null;
  liveFluidosPolygons?: KmzPlacemarkDto[] | null;
  mapConfig?: MapConfigState;
}> = ({ wells, liveCurves, liveEurAnalytics, liveKmzPolygons, liveFluidosPolygons, mapConfig }) => {
  // Proyección en vivo desde /api/v1/masters/pozos-tipo (sin JSON estáticos)
  const ptData = useMemo<PtConsolidadoData>(() => {
    const curvesInput = Array.isArray(liveCurves) ? liveCurves : [];
    const resumen: PtResumenItem[] = [];
    const curves: PtCurveItem[] = [];
    const detalle_sample: PtDetalleItem[] = [];

    for (const c of curvesInput) {
      const pts = Array.isArray(c.points) ? c.points : [];
      const qiOil = c.qi_oil ?? c.arps_params?.qi_qmax ?? (pts.length > 0 ? Math.max(...pts.map((p) => p.Oil)) : 0);
      const qiGas = c.qi_gas ?? (pts.length > 0 ? Math.max(...pts.map((p) => p.Gas)) : 0);
      const eurOil = Number(c.eur_oil_km3 ?? 0);
      const eurGas = Number(c.eur_gas_mm3 ?? 0);
      const incr = Number(c.incr_p50_p90 ?? 0);
      const fasb = Number(c.factor_fasb_bdp ?? 0);
      const ngl = Number(c.factor_ngl_bdp ?? 0);
      const gasol = Number(c.factor_gasol_bdp ?? 0);

      resumen.push({
        p_tipo: c.p_tipo,
        archivo: c.archivo,
        qi_oil: qiOil,
        qi_gas: qiGas,
        eur_oil: eurOil,
        eur_gas: eurGas,
        incr_p50_p90: incr,
        factor_fasb: fasb,
        factor_ngl: ngl,
        factor_gasol: gasol,
      });

      curves.push({
        p_tipo: c.p_tipo,
        archivo: c.archivo,
        points: pts,
        eur_oil: eurOil,
        eur_gas: eurGas,
      });

      for (let i = 0; i < pts.length && detalle_sample.length < 3000; i += 1) {
        const pt = pts[i];
        detalle_sample.push({
          p_tipo: c.p_tipo,
          archivo: c.archivo,
          periodo: pt.Periodo,
          oil: pt.Oil,
          gas: pt.Gas,
          incr_p50_p90: incr,
          factor_fasb: fasb,
          factor_ngl: ngl,
          factor_gasol: gasol,
        });
      }
    }

    return {
      total_pozos_tipo: resumen.length,
      resumen,
      curves,
      detalle_sample,
    };
  }, [liveCurves]);
  const [subTab, setSubTab] = useState<PtSubTab>('Datos y Curvas PoTi');
  const [gorPalette, setGorPalette] = useState<ContinuousPalette>('Clima');
  const [eurPtMetric, setEurPtMetric] = useState<'oil' | 'gas'>('oil');
  const [escenarioPt, setEscenarioPt] = useState<'P50' | 'P90'>('P90');
  const [sistemaUnidades, setSistemaUnidades] = useState<'Métrico' | 'Imperial'>('Métrico');

  // Estados de control para Resumen por Pozo Tipo
  const [mostrarResumenCompleto, setMostrarResumenCompleto] = useState<boolean>(false);
  const [searchResumen, setSearchResumen] = useState<string>('');

  // Estados de control para Detalle de Perfiles
  const [mostrarDetalleConsolidado, setMostrarDetalleConsolidado] = useState<boolean>(false);
  const [searchDetalle, setSearchDetalle] = useState<string>('');
  const [usarSoloCurvasFiltradas, setUsarSoloCurvasFiltradas] = useState<boolean>(true);
  const [mostrarDiagnosticoPt, setMostrarDiagnosticoPt] = useState<boolean>(false);
  const [ptModoRapidoCurvas, setPtModoRapidoCurvas] = useState<boolean>(true);

  // Estados de control para Mapa GOR PoTi
  const [gorScalePos, setGorScalePos] = useState<'Derecha' | 'Izquierda' | 'Arriba' | 'Debajo'>('Derecha');
  const [gorMapStyle, setGorMapStyle] = useState<'Color por GOR' | 'Burbujas GOR'>('Color por GOR');
  const [calcularAnalisisGor, setCalcularAnalisisGor] = useState<boolean>(false);
  const [searchDatosUsadosGor, setSearchDatosUsadosGor] = useState<string>('');
  const [searchResumenGor, setSearchResumenGor] = useState<string>('');

  // Estados de control para Mapa EUR PoTi (paridad 1:1 app.py:L30949-L31039)
  const [eurPotiViewMode, setEurPotiViewMode] = useState<'Una variable' | 'Comparar ambas'>('Una variable');
  const [eurPotiPalette, setEurPotiPalette] = useState<ContinuousPalette>('Clima');
  const [eurPotiScalePos, setEurPotiScalePos] = useState<'Derecha' | 'Izquierda' | 'Arriba' | 'Debajo'>('Debajo');
  const [eurPotiMapStyle, setEurPotiMapStyle] = useState<'Color por EUR' | 'Burbujas EUR'>('Color por EUR');
  const [eurPotiVariable, setEurPotiVariable] = useState<'EUR OIL' | 'EUR GAS'>('EUR OIL');
  const [searchDatosUsadosEur, setSearchDatosUsadosEur] = useState<string>('');

  // Sincronizar subpestaña según URL hash
  useEffect(() => {
    const handleHash = () => {
      const h = (window.location.hash || '').toLowerCase();
      if (h.includes('mapa-gor')) {
        setSubTab('Mapa GOR PoTi');
      } else if (h.includes('mapa-eur')) {
        setSubTab('Mapa EUR PoTi');
      } else if (h.includes('curvas') || h.includes('perfiles') || (h.includes('resumen') && subTab === 'Datos y Curvas PoTi')) {
        setSubTab('Datos y Curvas PoTi');
      }
    };
    handleHash();
    window.addEventListener('hashchange', handleHash);
    return () => window.removeEventListener('hashchange', handleHash);
  }, []);

  // Mapeo de pozos asociados a cada PoTi (normalizando espacios y mayúsculas)
  const potiCountMap = useMemo(() => {
    const map: Record<string, number> = {};
    wells.forEach((w) => {
      const p = (w.poti || '').trim().toUpperCase().replace(/\s+/g, ' ');
      if (p) map[p] = (map[p] || 0) + 1;
    });
    return map;
  }, [wells]);

  const hasLoadedWellPotis = Object.keys(potiCountMap).length > 0;

  // Lista de Resumen con cálculo de Pozos Asociados (filtrada si usarSoloCurvasFiltradas está activo)
  const fullResumen = useMemo(() => {
    const mapped = ptData.resumen.map((r) => {
      const pKey = r.p_tipo.trim().toUpperCase().replace(/\s+/g, ' ');
      const pozosAsoc = potiCountMap[pKey] || 0;
      return {
        ...r,
        pozos_asociados: pozosAsoc,
      };
    });
    if (!usarSoloCurvasFiltradas || !hasLoadedWellPotis) return mapped;
    return mapped.filter((r) => r.pozos_asociados > 0);
  }, [ptData, potiCountMap, usarSoloCurvasFiltradas, hasLoadedWellPotis]);

  const archivosConCurvasCount = useMemo(() => {
    const files = new Set(fullResumen.map((r) => (r.archivo || '').trim()).filter(Boolean));
    return files.size;
  }, [fullResumen]);

  const totalPozosAsociados = useMemo(() => {
    return fullResumen.reduce((acc, r) => acc + (r.pozos_asociados || 0), 0);
  }, [fullResumen]);

  // Filtro de búsqueda en Resumen
  const filteredResumen = useMemo(() => {
    if (!searchResumen.trim()) return fullResumen;
    const q = searchResumen.toLowerCase();
    return fullResumen.filter((r) =>
      r.p_tipo.toLowerCase().includes(q) ||
      r.archivo.toLowerCase().includes(q)
    );
  }, [fullResumen, searchResumen]);

  // Filas para la tabla Resumen por Pozo Tipo
  const resumenTableRows = useMemo(() => {
    const list = mostrarResumenCompleto ? filteredResumen : filteredResumen.slice(0, 100);
    return list.map((r) => {
      const qiOilStr = r.qi_oil != null ? (sistemaUnidades === 'Métrico' ? `${r.qi_oil.toLocaleString('es-AR')} m³/d` : `${Math.round(r.qi_oil * 6.2898).toLocaleString('es-AR')} BPD`) : '-';
      const qiGasStr = r.qi_gas != null ? (sistemaUnidades === 'Métrico' ? `${r.qi_gas.toLocaleString('es-AR')} Km³/d` : `${Math.round(r.qi_gas * 35.3147).toLocaleString('es-AR')} Mscf/d`) : '-';
      const eurOilStr = r.eur_oil != null ? (sistemaUnidades === 'Métrico' ? `${r.eur_oil.toLocaleString('es-AR')} Km³` : `${Math.round(r.eur_oil * 6.2898).toLocaleString('es-AR')} Kbbl`) : '-';
      const eurGasStr = r.eur_gas != null ? (sistemaUnidades === 'Métrico' ? `${r.eur_gas.toLocaleString('es-AR')} Mm³` : `${Math.round(r.eur_gas * 35.3147).toLocaleString('es-AR')} MMscf`) : '-';
      const incrStr = r.incr_p50_p90 != null ? `${(r.incr_p50_p90 * 100).toFixed(0)}%` : '-';
      const fasbStr = r.factor_fasb != null ? r.factor_fasb.toFixed(3) : '-';
      const nglStr = r.factor_ngl != null ? r.factor_ngl.toFixed(1) : '-';
      const gasolStr = r.factor_gasol != null ? r.factor_gasol.toFixed(1) : '-';
      const pozosStr = (r.pozos_asociados || 0).toLocaleString('es-AR');

      return {
        'Pozo Tipo': r.p_tipo,
        'Pozos Asociados': pozosStr,
        'Qi Oil': qiOilStr,
        'Qi Gas': qiGasStr,
        'EUR Oil': eurOilStr,
        'EUR Gas': eurGasStr,
        'Incr P50/P90': incrStr,
        'Factor Fasb': fasbStr,
        'Factor NGL': nglStr,
        'Factor Gasol': gasolStr,
        'Archivo': r.archivo,
      };
    });
  }, [filteredResumen, mostrarResumenCompleto, sistemaUnidades]);

  // Filtro de búsqueda en Detalle
  const filteredDetalle = useMemo(() => {
    const rows = ptData.detalle_sample || [];
    if (!searchDetalle.trim()) return rows;
    const q = searchDetalle.toLowerCase();
    return rows.filter((r) =>
      r.p_tipo.toLowerCase().includes(q) ||
      r.archivo.toLowerCase().includes(q)
    );
  }, [ptData, searchDetalle]);

  // Filas para la tabla Detalle de Perfiles
  const detalleTableRows = useMemo(() => {
    return filteredDetalle.slice(0, 150).map((r) => {
      const incr = r.incr_p50_p90 || 0;
      const mult = escenarioPt === 'P50' ? (1 + incr) : 1.0;
      const oilVal = r.oil != null ? r.oil * mult : null;
      const gasVal = r.gas != null ? r.gas * mult : null;

      const oilRateStr = oilVal != null ? (sistemaUnidades === 'Métrico' ? `${oilVal.toFixed(2)} m³/d` : `${(oilVal * 6.2898).toFixed(2)} BPD`) : '-';
      const gasRateStr = gasVal != null ? (sistemaUnidades === 'Métrico' ? `${gasVal.toFixed(2)} Km³/d` : `${(gasVal * 35.3147).toFixed(2)} Mscf/d`) : '-';
      const incrStr = r.incr_p50_p90 != null ? `${(r.incr_p50_p90 * 100).toFixed(0)}%` : '-';
      const fasbStr = r.factor_fasb != null ? r.factor_fasb.toFixed(3) : '-';
      const nglStr = r.factor_ngl != null ? r.factor_ngl.toFixed(1) : '-';
      const gasolStr = r.factor_gasol != null ? r.factor_gasol.toFixed(1) : '-';

      return {
        'Pozo Tipo': r.p_tipo,
        'Periodo': `M${r.periodo}`,
        'Oil Rate': oilRateStr,
        'Gas Rate': gasRateStr,
        'Incr P50/P90': incrStr,
        'Factor Fasb': fasbStr,
        'Factor NGL': nglStr,
        'Factor Gasol': gasolStr,
        'Archivo': r.archivo,
      };
    });
  }, [filteredDetalle, escenarioPt, sistemaUnidades]);

  const exportDetalleCsv = () => {
    const rows = ptData.detalle_sample || [];
    if (rows.length === 0) return;
    const headers = Object.keys(rows[0]).join(',');
    const csvContent = [headers, ...rows.map((r) => Object.values(r).join(','))].join('\n');
    downloadTextFile(csvContent, `detalle_perfiles_pozo_tipo_${escenarioPt}.csv`);
  };

  const downloadCsv = (rows: Array<Record<string, unknown>>, filename: string) => {
    if (!rows.length) return;
    const keys = Object.keys(rows[0]);
    const csvLines = [
      keys.join(','),
      ...rows.map((r) => keys.map((k) => `"${String(r[k] ?? '').replace(/"/g, '""')}"`).join(',')),
    ];
    downloadTextFile(csvLines.join('\n'), filename);
  };

  // =====================================================
  // DATOS Y CÁLCULOS PARA MAPA GOR POTI (FIDELIDAD STREAMLIT)
  // =====================================================
  const gorWells = useMemo(() => {
    return wells.filter((w) => w.gor != null && w.gor > 0);
  }, [wells]);

  const gorKpis = useMemo(() => {
    const totalPozos = new Set(wells.map((w) => (w.pozoDbu || '').trim()).filter(Boolean)).size;
    const totalPads = new Set(wells.map((w) => (w.pad || '').trim()).filter(Boolean)).size;
    const totalLandings = new Set(wells.map((w) => (w.nivel || '').trim()).filter(Boolean)).size;
    const potiCount = new Set(gorWells.map((w) => (w.poti || '').trim().toUpperCase()).filter(Boolean)).size;
    const gorSum = gorWells.reduce((acc, w) => acc + Number(w.gor || 0), 0);
    const gorPromPoti = gorWells.length > 0 ? Math.round(gorSum / gorWells.length) : 0;
    return {
      totalPozos,
      totalPads,
      totalLandings,
      potiCount,
      gorPromPoti,
    };
  }, [wells, gorWells]);

  // Datos reales usados en Mapa GOR PoTi (desde inventario filtrado en vivo)
  const datosUsadosGorRows = useMemo(() => {
    const q = searchDatosUsadosGor.trim().toLowerCase();
    const list = q
      ? gorWells.filter((w) =>
          (w.pozoDbu || '').toLowerCase().includes(q) ||
          (w.pad || '').toLowerCase().includes(q) ||
          (w.poti || '').toLowerCase().includes(q) ||
          (w.area || '').toLowerCase().includes(q) ||
          (w.adr || '').toLowerCase().includes(q)
        )
      : gorWells;

    return list.slice(0, 150).map((w) => ({
      'AdR': w.adr || '-',
      'Area': w.area || '-',
      'Trimestre': w.trimestre || '-',
      'Pozo': w.pozoDbu || '-',
      'Pad': w.pad || '-',
      'P Tipo': w.poti || '-',
      'Zona': w.zona || '-',
      'GOR_PoTi [m3/m3]': w.gor != null ? Math.round(w.gor).toLocaleString('es-AR') : '-',
    }));
  }, [gorWells, searchDatosUsadosGor]);

  // Resumen por Pozo Tipo calculado en vivo desde gorWells / liveEurAnalytics
  const resumenPorPotiGorRows = useMemo(() => {
    const groups = new Map<
      string,
      { adr: string; area: string; trimestre: string; poti: string; zona: string; count: number; gorSum: number }
    >();
    for (const w of gorWells) {
      const poti = (w.poti || '').trim();
      if (!poti) continue;
      const adr = w.adr || '-';
      const area = w.area || '-';
      const trimestre = w.trimestre || '-';
      const zona = w.zona || '-';
      const key = `${adr}||${area}||${trimestre}||${poti}||${zona}`;
      const existing = groups.get(key);
      if (existing) {
        existing.count += 1;
        existing.gorSum += Number(w.gor || 0);
      } else {
        groups.set(key, {
          adr,
          area,
          trimestre,
          poti,
          zona,
          count: 1,
          gorSum: Number(w.gor || 0),
        });
      }
    }

    let entries = Array.from(groups.values()).map((g) => ({
      AdR: g.adr,
      Area: g.area,
      Trimestre: g.trimestre,
      'P Tipo': g.poti,
      'Pozos Asociados': g.count,
      Zona: g.zona,
      'GOR_PoTi [m3/m3]': g.count > 0 ? g.gorSum / g.count : 0,
    }));

    if (entries.length === 0 && Array.isArray(liveEurAnalytics?.gor_by_poti_analytics)) {
      entries = liveEurAnalytics.gor_by_poti_analytics.map((g) => ({
        AdR: '-',
        Area: '-',
        Trimestre: '-',
        'P Tipo': g.p_tipo,
        'Pozos Asociados': g.count,
        Zona: '-',
        'GOR_PoTi [m3/m3]': g.mean,
      }));
    }

    if (searchResumenGor.trim()) {
      const q = searchResumenGor.toLowerCase();
      entries = entries.filter((e) =>
        (e['P Tipo'] || '').toLowerCase().includes(q) ||
        (e.Area || '').toLowerCase().includes(q) ||
        (e.AdR || '').toLowerCase().includes(q) ||
        (e.Zona || '').toLowerCase().includes(q)
      );
    }

    return entries.map((e) => ({
      'AdR': e.AdR,
      'Area': e.Area,
      'Trimestre': e.Trimestre,
      'P Tipo': e['P Tipo'],
      'Pozos Asociados': (e['Pozos Asociados'] || 0).toLocaleString('es-AR'),
      'Zona': e.Zona,
      'GOR_PoTi [m3/m3]': Math.round(e['GOR_PoTi [m3/m3]']).toLocaleString('es-AR'),
    }));
  }, [gorWells, liveEurAnalytics, searchResumenGor]);

  const gorHistContainerRef = useRef<HTMLDivElement | null>(null);
  const [gorHistWidth, setGorHistWidth] = useState<number>(1120);

  useEffect(() => {
    const el = gorHistContainerRef.current;
    if (!el) return;
    const syncWidth = () => {
      const w = Math.floor(el.getBoundingClientRect().width);
      if (w > 240) setGorHistWidth(w);
    };
    syncWidth();
    if (typeof ResizeObserver === 'undefined') return;
    const ro = new ResizeObserver(syncWidth);
    ro.observe(el);
    return () => ro.disconnect();
  }, [subTab, calcularAnalisisGor]);

  // Estadísticas e Histograma exactos para "🧠 Análisis GOR PoTi" (paridad 1:1 app.py:L28548-L28626)
  const analisisGorStats = useMemo(() => {
    const sourceWells = gorWells.length > 0 ? gorWells : wells;
    const vals = sourceWells
      .map((w) => Number(w.gor))
      .filter((v) => Number.isFinite(v) && v > 0)
      .sort((a, b) => a - b);

    if (vals.length === 0) return null;

    const quantile = (sorted: number[], q: number) => {
      const pos = (sorted.length - 1) * q;
      const base = Math.floor(pos);
      const rest = pos - base;
      return sorted[base + 1] !== undefined
        ? sorted[base] + rest * (sorted[base + 1] - sorted[base])
        : sorted[base];
    };

    const min = vals[0];
    const max = vals[vals.length - 1];
    const sum = vals.reduce((acc, v) => acc + v, 0);
    const mean = sum / vals.length;
    const p10 = quantile(vals, 0.1);
    const p50 = quantile(vals, 0.5);
    const p90 = quantile(vals, 0.9);

    // nbinsx = 30 (exacto a go.Histogram(x=gor_series, nbinsx=30) en app.py:L28592)
    const nBins = 30;
    const span = Math.max(1e-6, max - min);
    const step = span / nBins;
    const bins: Array<{ x0: number; x1: number; count: number }> = Array.from({ length: nBins }, (_, i) => ({
      x0: min + i * step,
      x1: min + (i + 1) * step,
      count: 0,
    }));

    for (const v of vals) {
      const idx = Math.min(nBins - 1, Math.max(0, Math.floor((v - min) / step)));
      bins[idx].count += 1;
    }

    const maxBinCount = Math.max(1, ...bins.map((b) => b.count));

    // Escala Y "nice" estilo Plotly plotly_white
    const rawStepY = maxBinCount / 4;
    const magY = Math.pow(10, Math.floor(Math.log10(Math.max(1, rawStepY))));
    const normY = rawStepY / magY;
    const niceStepY = (normY <= 1 ? 1 : normY <= 2 ? 2 : normY <= 2.5 ? 2.5 : normY <= 5 ? 5 : 10) * magY;
    const yAxisMax = Math.ceil((maxBinCount * 1.06) / niceStepY) * niceStepY;
    const yTicks: number[] = [];
    for (let v = 0; v <= yAxisMax + 1e-6; v += niceStepY) {
      yTicks.push(Math.round(v));
    }

    // Escala X "nice" estilo Plotly (ej. 0, 5k, 10k, 15k, 20k)
    const rawStepX = max / 4;
    const magX = Math.pow(10, Math.floor(Math.log10(Math.max(1, rawStepX))));
    const normX = rawStepX / magX;
    const niceStepX = (normX <= 1 ? 1 : normX <= 2 ? 2 : normX <= 5 ? 5 : 10) * magX;
    const xAxisMax = Math.max(max, Math.ceil(max / niceStepX) * niceStepX);
    const xTicks: Array<{ xVal: number; label: string }> = [];
    for (let v = 0; v <= xAxisMax + 1e-6; v += niceStepX) {
      const label = v === 0 ? '0' : v >= 1000 ? `${Number((v / 1000).toFixed(1))}k` : String(Math.round(v));
      xTicks.push({ xVal: v, label });
    }

    return {
      count: vals.length,
      min,
      p10,
      p50,
      mean,
      p90,
      max,
      bins,
      maxBinCount,
      yAxisMax,
      yTicks,
      xAxisMax,
      xTicks,
    };
  }, [gorWells, wells]);

  // Curvas para graficar (filtradas por selección actual cuando usarSoloCurvasFiltradas está activo)
  const activeCurves = useMemo(() => {
    if (!usarSoloCurvasFiltradas || !hasLoadedWellPotis) return ptData.curves;
    return ptData.curves.filter((c) => {
      const key = (c.p_tipo || '').trim().toUpperCase().replace(/\s+/g, ' ');
      return (potiCountMap[key] || 0) > 0;
    });
  }, [ptData, potiCountMap, usarSoloCurvasFiltradas, hasLoadedWellPotis]);

  // Métricas dinámicas exactas para encabezados de Curva PETRÓLEO y Curva GAS (app.py:L30075-L30140)
  const curveHeaderStats = useMemo(() => {
    const isImp = sistemaUnidades === 'Imperial';
    const isP50 = escenarioPt === 'P50';

    let wSum = 0;
    let oilWeighted = 0;
    let gasWeighted = 0;
    for (const r of fullResumen) {
      const w = r.pozos_asociados > 0 ? r.pozos_asociados : 1;
      const p50Factor = isP50 ? 1 + (Number(r.incr_p50_p90) || 0) : 1;
      const eurOil = (Number(r.eur_oil) || 0) * p50Factor * (isImp ? 6.2898 : 1);
      const eurGas = (Number(r.eur_gas) || 0) * p50Factor * (isImp ? 35.3147 : 1);
      oilWeighted += eurOil * w;
      gasWeighted += eurGas * w;
      wSum += w;
    }

    const promEurOil = wSum > 0 ? oilWeighted / wSum : 0;
    const promEurGas = wSum > 0 ? gasWeighted / wSum : 0;

    let oilQmax = 0;
    let oilTqmax: number | null = null;
    let gasQmax = 0;
    let gasTqmax: number | null = null;

    for (const c of activeCurves) {
      for (const p of c.points) {
        const oilVal = (Number(p.Oil) || 0) * (isImp ? 6.2898 : 1);
        const gasVal = (Number(p.Gas) || 0) * (isImp ? 0.0353147 : 1);
        if (oilVal > oilQmax) {
          oilQmax = oilVal;
          oilTqmax = p.Periodo;
        }
        if (gasVal > gasQmax) {
          gasQmax = gasVal;
          gasTqmax = p.Periodo;
        }
      }
    }

    const oilRateUnit = isImp ? 'bbl/d' : 'm3/d';
    const gasRateUnit = isImp ? 'MMscf/d' : 'Km3/d';

    return {
      oilEurLabel: isImp ? 'Prom EUR OIL [Kbbl]' : 'Prom EUR OIL [Km3]',
      gasEurLabel: isImp ? 'Prom EUR GAS [MMscf]' : 'Prom EUR GAS [Mm3]',
      promEurOilTxt: promEurOil.toLocaleString('es-AR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
      promEurGasTxt: promEurGas.toLocaleString('es-AR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
      oilQmaxTxt: `${oilQmax.toLocaleString('es-AR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} [${oilRateUnit}]${oilTqmax !== null ? ` @ t = ${oilTqmax}` : ''}`,
      gasQmaxTxt: `${gasQmax.toLocaleString('es-AR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} [${gasRateUnit}]${gasTqmax !== null ? ` @ t = ${gasTqmax}` : ''}`,
    };
  }, [fullResumen, activeCurves, sistemaUnidades, escenarioPt]);

  return (
    <div style={{ paddingBottom: '2.5rem' }}>
      {/* Subtabs horizontales estilo Streamlit */}
      <div className="st-tabs-list" style={{ marginBottom: '1rem' }}>
        {(['Datos y Curvas PoTi', 'Mapa GOR PoTi', 'Mapa EUR PoTi'] as PtSubTab[]).map((t) => (
          <button
            key={t}
            type="button"
            className={`st-tab-btn ${subTab === t ? 'active' : ''}`}
            onClick={() => setSubTab(t)}
          >
            {t}
          </button>
        ))}
      </div>

      {subTab === 'Datos y Curvas PoTi' && (
        <PtCurvesSubTab
          wells={wells}
          sistemaUnidades={sistemaUnidades}
          setSistemaUnidades={setSistemaUnidades}
          escenarioPt={escenarioPt}
          setEscenarioPt={setEscenarioPt}
          usarSoloCurvasFiltradas={usarSoloCurvasFiltradas}
          setUsarSoloCurvasFiltradas={setUsarSoloCurvasFiltradas}
          ptModoRapidoCurvas={ptModoRapidoCurvas}
          setPtModoRapidoCurvas={setPtModoRapidoCurvas}
          mostrarResumenCompleto={mostrarResumenCompleto}
          setMostrarResumenCompleto={setMostrarResumenCompleto}
          mostrarDetalleConsolidado={mostrarDetalleConsolidado}
          setMostrarDetalleConsolidado={setMostrarDetalleConsolidado}
          mostrarDiagnosticoPt={mostrarDiagnosticoPt}
          setMostrarDiagnosticoPt={setMostrarDiagnosticoPt}
          searchResumen={searchResumen}
          setSearchResumen={setSearchResumen}
          searchDetalle={searchDetalle}
          setSearchDetalle={setSearchDetalle}
          activeCurves={activeCurves}
          fullResumen={fullResumen}
          filteredResumen={filteredResumen}
          archivosConCurvasCount={archivosConCurvasCount}
          totalPozosAsociados={totalPozosAsociados}
          potiCountMap={potiCountMap}
          curveHeaderStats={curveHeaderStats}
          resumenTableRows={resumenTableRows}
          detalleTableRows={detalleTableRows}
          exportDetalleCsv={exportDetalleCsv}
        />
      )}

      {subTab === 'Mapa GOR PoTi' && (
        <PtGorMapSubTab
          wells={wells}
          gorWells={gorWells}
          gorKpis={gorKpis}
          gorPalette={gorPalette}
          setGorPalette={setGorPalette}
          gorMapStyle={gorMapStyle}
          setGorMapStyle={setGorMapStyle}
          gorScalePos={gorScalePos}
          setGorScalePos={setGorScalePos}
          calcularAnalisisGor={calcularAnalisisGor}
          setCalcularAnalisisGor={setCalcularAnalisisGor}
          searchResumenGor={searchResumenGor}
          setSearchResumenGor={setSearchResumenGor}
          searchDatosUsadosGor={searchDatosUsadosGor}
          setSearchDatosUsadosGor={setSearchDatosUsadosGor}
          resumenPorPotiGorRows={resumenPorPotiGorRows}
          datosUsadosGorRows={datosUsadosGorRows}
          analisisGorStats={analisisGorStats}
          gorHistContainerRef={gorHistContainerRef}
          gorHistWidth={gorHistWidth}
          liveKmzPolygons={liveKmzPolygons}
          liveFluidosPolygons={liveFluidosPolygons}
          mapConfig={mapConfig}
        />
      )}

      {subTab === 'Mapa EUR PoTi' && (
        <PtEurMapSubTab
          wells={wells}
          ptData={ptData}
          sistemaUnidades={sistemaUnidades}
          setSistemaUnidades={setSistemaUnidades}
          escenarioPt={escenarioPt}
          setEscenarioPt={setEscenarioPt}
          eurPotiVariable={eurPotiVariable}
          setEurPotiVariable={setEurPotiVariable}
          eurPotiPalette={eurPotiPalette}
          setEurPotiPalette={setEurPotiPalette}
          eurPotiMapStyle={eurPotiMapStyle}
          setEurPotiMapStyle={setEurPotiMapStyle}
          eurPotiScalePos={eurPotiScalePos}
          setEurPotiScalePos={setEurPotiScalePos}
          eurPotiViewMode={eurPotiViewMode}
          setEurPotiViewMode={setEurPotiViewMode}
          searchDatosUsadosEur={searchDatosUsadosEur}
          setSearchDatosUsadosEur={setSearchDatosUsadosEur}
          resumenTableRows={resumenTableRows}
          downloadCsv={downloadCsv}
          liveKmzPolygons={liveKmzPolygons}
          liveFluidosPolygons={liveFluidosPolygons}
          mapConfig={mapConfig}
        />
      )}
    </div>
  );
};
