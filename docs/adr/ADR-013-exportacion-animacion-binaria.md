# ADR-013 — Exportación Binaria de Animación: Pillow + PPTX + ZIP en Memoria

- **Binds:** `UC-18`, `polars_excel_adapters.py`, `masters_pipeline.py`
- **Prevents:** escribir frames PNG/GIF/PPTX en disco; generar animación en frontend (lento, limitado por memoria del navegador); latencia de I/O
- **Rule:** La animación anual (frames `Oil/Gas × Categoría` por año) se renderiza en **servidor** usando **`Pillow`** para generar frames PNG individuales, que se ensamblan en:
  - **`.gif`** animado (loop=0, duration configurable)
  - **`.pptx`** con una diapositiva por frame (formato presentación)
  - **`.zip`** con todos los PNGs (para edición externa)

  Todo se genera en memoria (`BytesIO`) y se entrega via `StreamingResponse` sin escribir archivos temporales. El endpoint `POST /api/v1/masters/animation/export` acepta `speed_ms`, `line_width`, `show_lp`, `show_adr`, `include_kmz_areas`. Tiempo verificado: **1.028 ms** para 17 años (560 pozos).
- **Status:** [ADOPTED] — verificado en `backend/src/infrastructure/loaders/polars_excel_adapters.py` (`PillowAnimationExporterAdapter`)

## Alternativas Consideradas

1. **Frontend (Canvas/WebGL):** Transferir todos los datos al navegador, renderizar frame a frame. Muy lento, limitado por memoria del cliente, no genera PPTX.
2. **Plotly `to_image` (Kaleido):** Requiere navegador headless en servidor. Overhead enorme.
3. **Pillow en servidor:** Ligero, rápido, genera GIF/PPTX/ZIP nativamente. Control total sobre estilos.

## Consecuencias

- **Pro:** Animación generada en <1.5s. Funciona en servidor headless. Entrega streaming sin disco.
- **Con:** Requiere Pillow + python-pptx en requirements. Renderizado de mapas en Pillow requiere reimplementar estilos (colores, líneas, etiquetas).
- **Adopción:** `UC-18` implementado y conectado. `mockup-react` consume via `POST /api/v1/masters/animation/export`.
