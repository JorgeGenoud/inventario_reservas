import React, { useCallback, useState } from 'react';

export function useMapViewport(svgW: number, svgH: number) {
  const [zoomFactor, setZoomFactor] = useState<number>(1);
  const [panOffset, setPanOffset] = useState<{ dx: number; dy: number }>({ dx: 0, dy: 0 });
  const [dragStart, setDragStart] = useState<{ x: number; y: number; dx: number; dy: number } | null>(null);

  const resetViewport = useCallback(() => {
    setZoomFactor(1);
    setPanOffset({ dx: 0, dy: 0 });
  }, []);

  const zoomIn = useCallback(() => {
    setZoomFactor((z) => Math.min(25, Number((z * 1.35).toFixed(3))));
  }, []);

  const zoomOut = useCallback(() => {
    setZoomFactor((z) => Math.max(0.35, Number((z / 1.35).toFixed(3))));
  }, []);

  /**
   * Zoom centrado en el puntero del mouse: mantiene invariante el punto
   * geográfico bajo el cursor.
   */
  const handleWheelAtCursor = useCallback(
    (e: React.WheelEvent<SVGSVGElement>, svgEl: SVGSVGElement | null) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
      const zNext = Math.max(0.35, Math.min(25, Number((zoomFactor * factor).toFixed(3))));
      if (zNext === zoomFactor || !svgEl) {
        setZoomFactor(zNext);
        return;
      }
      const rect = svgEl.getBoundingClientRect();
      const sx = ((e.clientX - rect.left) / Math.max(1, rect.width)) * svgW;
      const sy = ((e.clientY - rect.top) / Math.max(1, rect.height)) * svgH;
      const cx = svgW / 2;
      const cy = svgH / 2;
      const ratio = zNext / zoomFactor;
      const dxNext = sx - cx - ratio * (sx - cx - panOffset.dx);
      const dyNext = sy - cy - ratio * (sy - cy - panOffset.dy);

      setZoomFactor(zNext);
      setPanOffset({ dx: dxNext, dy: dyNext });
    },
    [zoomFactor, panOffset, svgW, svgH]
  );

  const handleMouseDown: React.MouseEventHandler<SVGSVGElement> = useCallback(
    (e) => {
      if (e.button !== 0) return;
      setDragStart({ x: e.clientX, y: e.clientY, dx: panOffset.dx, dy: panOffset.dy });
    },
    [panOffset]
  );

  const handleMouseMove = useCallback(
    (e: React.MouseEvent<SVGSVGElement>, svgEl: SVGSVGElement | null) => {
      if (!dragStart || !svgEl) return;
      const rect = svgEl.getBoundingClientRect();
      const scaleX = svgW / Math.max(1, rect.width);
      const scaleY = svgH / Math.max(1, rect.height);
      setPanOffset({
        dx: dragStart.dx + (e.clientX - dragStart.x) * scaleX,
        dy: dragStart.dy + (e.clientY - dragStart.y) * scaleY,
      });
    },
    [dragStart, svgW, svgH]
  );

  const handleMouseUp = useCallback(() => {
    setDragStart(null);
  }, []);

  const layerTransform = `translate(${svgW / 2 + panOffset.dx}, ${svgH / 2 + panOffset.dy}) scale(${zoomFactor}) translate(${-svgW / 2}, ${-svgH / 2})`;

  return {
    zoomFactor,
    panOffset,
    isDragging: dragStart !== null,
    layerTransform,
    resetViewport,
    zoomIn,
    zoomOut,
    handleWheelAtCursor,
    handleMouseDown,
    handleMouseMove,
    handleMouseUp,
  };
}
