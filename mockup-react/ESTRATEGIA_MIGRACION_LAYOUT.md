# Estrategia de Migración de Streamlit a React (Mismo Layout)

Este documento define la estrategia para migrar la interfaz de `app.py` (33.200 líneas) y `map_enhancements.py` (1.111 líneas) hacia React **preservando exactamente el mismo layout, jerarquía visual y flujo de usuario** de Streamlit, sin rediseñar ni refactorizar la lógica de negocio existente hasta conectar el backend.

---

## 1. Mapeo 1:1 del Layout Streamlit → React

| Elemento en Streamlit (`app.py` / `assets/app.css`) | Equivalente en React (`mockup-react/`) | Regla de fidelidad visual |
| --- | --- | --- |
| `st.set_page_config(layout="wide")` + `.streamlit/config.toml` | `:root` en `src/styles/streamlit.css` | Paleta `#156082`, `#EAF3F6`, `#8FB6C3`, indicador activo `#FF4B4B`. |
| `st.sidebar` (`min-width: 22rem`) | `<Sidebar />` (`width: 22rem`, colapsable) | Mismos 7 expanders en el orden exacto: `🗃️ Versiones de datos`, `🎛️ Selector`, `🧰 Filtros`, `📦 Datos`, `⚙️ Configuración MAPA`, `📊 Configuración GRÁFICO`, `🧪 QA/QC`. |
| `_choice_buttons_vertical` en grilla 2×2 | `<ChoiceButtonsVertical />` en `.selector-grid-2x2` | Marco (`SEC`/`PRMS`), Ver categoría (`NUEVA`/`PREVIA`), Color por (`CAT_RES`/`LANDING`/`AREA`/`POTI`/`AÑO`), Etiqueta por (`PAD`/`POZO`/`NINGUNA`). |
| `st.form("filters_form")` + 17 `st.multiselect` | `<MultiSelect />` + botones `Limpiar filtros` / `Aplicar filtros` | Estado borrador (`draftFilters`) aplicado al confirmar, igual que `st.form`. |
| `st.tabs(...)` principal (4 pestañas) | `.st-tabs-list` en `App.tsx` | `Mapeo de Inventario`, `Pozos Tipo`, `Volumenes RES-REC`, `Volumenes TÉCNICOS`. |
| `_render_kpi_card` / `_render_kpi_row` | `<KpiRow />` | Borde `#8FB6C3`, barra superior `#156082` de `4px`, radio `12px`, badge `(i)`. |
| `render_quick_layer_bar()` (`map_enhancements.py`) | `.quick-layer-bar` (6 toggles) | Sincronización bidireccional con `⚙️ Configuración MAPA` de la barra lateral. |
| `st.columns([4.8, 2.0])` (Mapa + Leyenda lateral) | `.map-legend-split` (`4.8fr 2.0fr`) | Mapa a la izquierda, `Leyenda` por fluido (Oil/Gas) a la derecha (se oculta si `Mostrar leyenda lateral = false`). |
| `render_year_animation()` (`map_enhancements.py`) | Barra de animación temporal debajo del mapa | Reproducción en cliente sin recargar la app. |

---

## 2. Estrategia de Migración Incremental (Sin Big Bang)

Como el directorio `src/` ya está desacoplado de Streamlit (`src/loaders/`, `src/filters/`, `src/plots/`, `src/pozos_tipo_consolidador.py`), la migración se ejecuta en **4 fases** manteniendo el layout congelado:

1. **Fase 0 — Validación del Mockup (Actual):**
   - Validar con los usuarios finales que el layout de `mockup-react/` reproduce fielmente la experiencia de Streamlit.
2. **Fase 1 — Contrato de API (FastAPI sobre `src/` existente):**
   - Exponer endpoints JSON que reutilizan directamente `src/loaders/inventario_loader.py`, `src/filters/inventory_filters.py` y `src/plots/` (devolviendo trazas Plotly JSON o GeoJSON/coordenadas ya normalizadas).
3. **Fase 2 — Conexión Tab por Tab (Mismo orden de pestañas):**
   - Conectar primero `Mapeo de Inventario` (reemplazando el SVG mock del mapa por `react-plotly.js` o Deck.gl/SVG con los datos reales de `map_plot.py`).
   - Luego conectar `Pozos Tipo`, `Volumenes RES-REC` y `Volumenes TÉCNICOS` bajo demanda (lazy fetch por pestaña activa, replicando `if tab_main_*.open:` de `app.py`).
4. **Fase 3 — Paridad de Descargas, QA/QC y Modo Histórico:**
   - Conectar exportación Excel/PNG (`src/utils/export_helpers.py`), comparativa `RESERVAS vs PA` y selector de versiones históricas.
