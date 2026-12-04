# Documentación Técnica del Mockup UI (`mockup-react`)

Esta documentación describe la arquitectura interna del mockup React y su correspondencia directa con la aplicación Streamlit original.

---

## 1. Sistema de Diseño y Tokens CSS (`src/styles/streamlit.css`)

Los estilos replican `.streamlit/config.toml` y `assets/app.css`:

| Variable / Regla | Valor | Origen en Streamlit |
| --- | --- | --- |
| `--mapeo-primary` | `#156082` | `.streamlit/config.toml` (`primaryColor`) y `assets/app.css` |
| `--mapeo-primary-background` | `#EAF3F6` | `assets/app.css` (fondo de botones secundarios y cards) |
| `--mapeo-primary-border` | `#8FB6C3` | `assets/app.css` (bordes de botones y KPI cards) |
| `--st-red-indicator` | `#FF4B4B` | `assets/app.css` (indicador inferior de pestaña activa) |
| `.st-sidebar` | `width: 22rem` | `assets/app.css` (`section[data-testid="stSidebar"]`) |
| `.st-kpi-card` | Borde `1.4px solid #8FB6C3`, barra superior `4px` `#156082`, radio `12px` | `_render_kpi_card` en `app.py` |

---

## 2. Componentes Base (`src/components/ui/StreamlitWidgets.tsx`)

- **`Expander`**: contenedor colapsable con cabecera en negrita (`1.02rem`), equivalente a `st.expander(..., expanded=...)`.
- **`KpiRow`**: grilla responsiva de tarjetas KPI con título, badge informativo `(i)` y valor destacado.
- **`ChoiceButtonsVertical`**: grupo de botones verticales con estado activo (`type="primary"`), equivalente a `_choice_buttons_vertical` en `app.py`.
- **`MultiSelect`**: selector múltiple con chips removibles en rojo (`#FF4B4B`) y lista desplegable, equivalente a `st.multiselect`.
- **`Toggle` / `Checkbox`**: interruptores visuales equivalentes a `st.toggle` y `st.checkbox`.
- **`DataTable`**: tabla con encabezado fijo (`position: sticky`), equivalente a `st.dataframe(..., use_container_width=True, hide_index=True)`.

---

## 3. Barra Lateral (`src/components/Sidebar.tsx`)

Mantiene el orden exacto de los 7 expanders de `app.py`:

1. `🗃️ Versiones de datos`: toggle *Selección avanzada de fuentes* (activa el banner de advertencia histórico).
2. `🎛️ Selector`: grilla 2×2 de `ChoiceButtonsVertical`.
3. `🧰 Filtros`: botones *Limpiar filtros* / *Aplicar filtros*, 17 `MultiSelect` y checkboxes *Solo cambios* / *Resaltar cambios*.
4. `📦 Datos`: botones de recarga de fuentes Excel y limpieza de caché visual.
5. `⚙️ Configuración MAPA`: controles de etiquetas, leyenda lateral, geometría, polígonos KMZ y etiqueta grupal.
6. `📊 Configuración GRÁFICO`: configuración de etiquetas del gráfico de actividad.
7. `🧪 QA/QC`: resaltado y filtrado de anomalías en el mapa.

---

## 4. Pestañas Principales (`src/components/tabs/`)

- **`MapeoTab.tsx`**:
  - Renderiza subtítulos contextuales (`Área de Reserva (AdR)`, `Área`, `Fluido Principal`, `Archivo fuente`) y la fila de 4 KPIs (`Pozos`, `Pads`, `Landings`, `Longitud Promedio Ponderada`).
  - Incluye las 4 sub-pestañas: `Mapa`, `Gun Barrel`, `Mapa de EUR`, `Datos`.
  - En `Mapa`: localizador de pozos/PAD, barra rápida de 6 capas, split `[4.8, 2.0]` (mapa SVG interactivo con tooltip + leyenda por fluido), reproductor de animación por año y los 4 expanders inferiores (`Actividad por Año`, `Resumen de clasificación`, `RESERVAS vs PA`, `QA/QC`).
- **`PozosTipoTab.tsx`**: 3 sub-pestañas (`Curvas de Pozos Tipo`, `Mapa GOR PoTi`, `EUR por Pozo Tipo`) con gráfico de declinación Arps y tabla de parámetros.
- **`ResRecTab.tsx`**: resumen volumétrico (Oil MMbbl / Gas Bcf) por categoría según el marco activo (`SEC` o `PRMS`).
- **`TecnicosTab.tsx`**: proyección anual acumulada de caudales técnicos (`Oil m³/d`, `Gas Km³/d`, `NGL ton/d`).

---

## 5. Estado y Flujo de Datos (`src/App.tsx` y `src/data/mockData.ts`)

- El estado global de `App.tsx` mantiene separados `draftFilters` (edición en sidebar) y `appliedFilters` (aplicados al presionar **Aplicar filtros**), replicando el comportamiento de `st.form("filters_form")` en `app.py`.
- `MOCK_WELLS` contiene 16 pozos representativos de Vaca Muerta (Loma Campana, La Amarga Chica, Bandurria Sur, Aguada del Chañar) con coordenadas normalizadas (`Boca`, `LP`, `EP`), niveles estratigráficos, categorías `SEC`/`PRMS`, valores `EUR`, `GOR` y banderas `PA`/`QAQC`.
