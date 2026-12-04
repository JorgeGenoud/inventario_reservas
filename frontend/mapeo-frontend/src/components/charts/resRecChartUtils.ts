export function computeNiceScale(maxVal: number, targetSteps = 5): { axisMax: number; ticks: number[] } {
  const safeMax = maxVal > 0 ? maxVal : 1;
  const rawStep = safeMax / Math.max(1, targetSteps);
  const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
  const norm = rawStep / mag;
  const niceFactor = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 2.5 ? 2.5 : norm <= 5 ? 5 : 10;
  const step = niceFactor * mag;
  const axisMax = Math.ceil((safeMax * 1.12) / step) * step;
  const ticks: number[] = [];
  for (let v = 0; v <= axisMax + step * 1e-6; v += step) {
    ticks.push(Number(v.toPrecision(10)));
  }
  return { axisMax: ticks[ticks.length - 1] || axisMax, ticks };
}

export function formatAxisTick(val: number): string {
  if (val === 0) return '0';
  if (Math.abs(val) >= 1_000_000) return `${Number((val / 1_000_000).toFixed(1))}M`;
  if (Math.abs(val) >= 10_000) return `${Number((val / 1_000).toFixed(1))}k`;
  return val.toLocaleString('es-AR', { maximumFractionDigits: 2 });
}

export function getResRecProductUnit(volumeLabel: string, productName: string): string {
  const vl = String(volumeLabel || '').toUpperCase();
  if (vl.includes('BOE')) return 'KBOE';
  const prod = String(productName || '').toUpperCase();
  const isGas = prod.includes('GAS LIBRE') || prod.includes('GAS DISUELTO');
  if (vl.includes('IMPERIAL')) {
    return isGas ? 'MMscf' : 'Kbbl';
  }
  return isGas ? 'Mm3' : 'Km3';
}
