# Guía de Conexión: `mockup-react` ↔ FastAPI (`C:\proyectos\new_mapeo`)

Este documento detalla cómo conectar el frontend [mockup-react](file:///c:/proyectos/App_Mapeo_Inventario_Reservas/mockup-react) (layout 1:1 de la aplicación Streamlit definida en [relevamiento_interfaz.md](file:///c:/proyectos/App_Mapeo_Inventario_Reservas/mockup-react/relevamiento_interfaz.md) y `app.py`) con el backend FastAPI modular existente en `C:\proyectos\new_mapeo`.

---

## 1. Arquitectura de Conexión

```text
┌─────────────────────────────────────────────┐       HTTP / JSON       ┌────────────────────────────────────────────┐
│  mockup-react (Vite + React + TypeScript)   │ ──────────────────────► │  C:\proyectos\new_mapeo\backend\main.py    │
│  http://localhost:5173                      │   /api/v1/*             │  FastAPI + Uvicorn (http://127.0.0.1:8000) │
│                                             │ ◄────────────────────── │  CORS ya habilitado para :5173 y :3000     │
└─────────────────────────────────────────────┘                         └─────────────────────┬──────────────────────┘
                                                                                              │ PyMySQL / SQLAlchemy
                                                                                              ▼
                                                                        ┌────────────────────────────────────────────┐
                                                                        │  MariaDB (`mapeo_inventario`, puerto 3306) │
                                                                        │  Tabla principal: `inventory_records`      │
                                                                        └────────────────────────────────────────────┘
```

- **CORS**: `C:\proyectos\new_mapeo\backend\src\config\settings.py` ya incluye `http://localhost:5173` y `http://127.0.0.1:5173` en `cors_origins`.
- **Prefijo base**: todos los routers en `new_mapeo` se montan bajo `/api/v1`.

---

## 2. Mapeo de Endpoints Existentes en `new_mapeo` → Componentes de `mockup-react`

| Componente / Pestaña en `mockup-react` | Endpoint en `new_mapeo` (`backend/main.py`) | Payload / Query | Qué devuelve hoy `new_mapeo` |
| --- | --- | --- | --- |
| Estado de conexión / Header | `GET /api/v1/health` | — | `status`, `database_connected`, `database`, `environment` |
| `KpiRow` en `MapeoTab` | `GET /api/v1/kpis` | `?fluido=&hub=&show_only_changes=` | `total_pozos`, `volumen_p50`, `activos_pct`, `cambios_pendientes`, `unidad_volumen` |
| `MapeoTab` → Sub-tab **Mapa** | `POST /api/v1/map/wells` | `DataFilterRequest` (JSON) | `bounds` (`min_x`, `max_x`, `min_y`, `max_y`) y `wells[]` (`id`, `pozu_db`, `categoria`, `landing`, `fluido`, `volumen`, `has_changes`, `boca: [x,y]`, `lp: [x,y]`, `ep: [x,y]`) |
| `MapeoTab` → Sub-tab **Gun Barrel** | `POST /api/v1/gunbarrel` | `DataFilterRequest` (JSON) | `bands` (`["BerrS", "COC", "COC_2", "OS1"]`) y `wells[]` (`pozu_db`, `landing`, `band_index`, `coord_x`, `categoria`, `fluido`, `volumen`) |
| `MapeoTab` → Sub-tab **Mapa de EUR** | `POST /api/v1/eur/data` | `DataFilterRequest` (`escenario`, `unit`) | `escenario`, `unit`, `wells[]` (`pozu_db`, `eur_value`, `radio`, `boca_x`, `boca_y`, `hub`, `landing`) |
| `MapeoTab` → Sub-tab **Datos** | `POST /api/v1/inventory/data` | `DataFilterRequest` (`page`, `page_size`, `sort_by`, `sort_dir`, `search`) | Paginación (`total`, `total_pages`, `items[]` con coordenadas, `fluido`, `year`, `quarter`, `volumen`) |
| `MapeoTab` → Descargas | `GET /api/v1/export/excel/{format_type}`<br>`GET /api/v1/export/txt/{format_type}` | `format_type`: `inventario`, `resrec`, `poti`, etc. | Archivo descargable (`StreamingResponse`) |
| `Sidebar` → Filtros / Keys | `GET /api/v1/filter/keys`<br>`POST /api/v1/filter` | `FilterParams` (37 `FILTER_KEYS`) | Lista de 37 keys oficiales y validación de filtros activos |
| `Sidebar` → Datos / Carga y Promoción | `POST /api/v1/load-inventory`<br>`POST /api/v1/promote/{record_id}/step1..5` | Multipart Excel / ID de registro | Carga de inventarios y flujo de promoción con SHA-256 |

---

## 3. Adaptación de Contratos (Frontend ↔ Backend)

### A. Traducción de `FilterState` (`Sidebar.tsx`) → `DataFilterRequest` (`inventory_data.py`)
Actualmente `DataFilterRequest` en `new_mapeo` acepta filtros escalares (`Optional[str]`, `Optional[int]`), mientras que `Sidebar.tsx` maneja arrays (`string[]`) por cada `MultiSelect`:

```ts
// Ejemplo de adaptador en src/api/inventoryApi.ts
export function toDataFilterRequest(
  filters: FilterState,
  marco: MarcoType,
  soloConCambio: boolean,
  page = 1,
  pageSize = 25
) {
  return {
    page,
    page_size: pageSize,
    hub: filters.hub[0] ?? null,
    fluido: filters.fluido[0] ?? null,
    year: filters.anio[0] ? Number(filters.anio[0]) : null,
    quarter: filters.trimestre[0] ? Number(filters.trimestre[0].replace(/\D/g, '')) : null,
    categoria: filters.categoria[0] ?? null,
    framework: marco,
    landing: filters.nivel[0] ?? null,
    show_only_changes: soloConCambio,
  };
}
```

### B. Normalización de Coordenadas Reales (`boca`, `lp`, `ep`) al Mapa SVG
`/api/v1/map/wells` devuelve coordenadas Gauss-Krüger reales (ej. `x ~ 2.530.000`, `y ~ 5.730.000`) junto con `bounds` (`min_x`, `max_x`, `min_y`, `max_y`). Para dibujarlas en el `<svg>` de `MapeoTab.tsx` (o migrar luego a `react-plotly.js`):

```ts
export function projectToSvg(
  x: number,
  y: number,
  bounds: { min_x: number; max_x: number; min_y: number; max_y: number },
  width = 770,
  height = 420
) {
  const dx = Math.max(1, bounds.max_x - bounds.min_x);
  const dy = Math.max(1, bounds.max_y - bounds.min_y);
  const px = 100 + ((x - bounds.min_x) / dx) * width;
  // Invertir eje Y porque en SVG Y crece hacia abajo y en Gauss-Krüger hacia el Norte
  const py = 490 - ((y - bounds.min_y) / dy) * height;
  return [px, py] as const;
}
```

---

## 4. Brechas Detectadas (Gaps entre `new_mapeo` y `relevamiento_interfaz.md`)

Al comparar los endpoints actuales de `C:\proyectos\new_mapeo` contra toda la funcionalidad descripta en `relevamiento_interfaz.md` y `app.py`, existen 4 grupos de endpoints/campos que **todavía faltan en `new_mapeo`** y deben agregarse progresivamente:

1. **Filtros multi-valor y opciones dinámicas**:
   - `DataFilterRequest` solo filtra por un valor único de `fluido`, `categoria`, `year`, `show_only_changes` y `search`; aún no filtra por listas (`List[str]`) ni por `ADR`, `ÁREA`, `ARCHIVO FUENTE`, `TIPO DE INVENTARIO`, `POTI`, `PAD`, `ZONA`, `CAMBIO CATEGORÍA`.
   - Falta un `GET /api/v1/filter/options` que devuelva los valores únicos de MariaDB para poblar los 17 `MultiSelect` de `Sidebar.tsx`.
2. **KPIs exactos del layout Streamlit**:
   - `GET /api/v1/kpis` devuelve `total_pozos`, `volumen_p50`, `activos_pct`, `cambios_pendientes`. Para el layout de `MapeoTab` (`Pozos`, `Pads`, `Landings`, `Longitud Promedio Ponderada`), conviene ampliar `/api/v1/kpis` con `total_pads`, `total_landings` y `longitud_promedio_ponderada`.
3. **Capas KMZ y módulos analíticos de `MapeoTab`**:
   - Faltan endpoints para polígonos KMZ (`Áreas`, `Fluidos`, `Incertidumbre RP_GS` / `RP OIL`), `Actividad por Año`, `Resumen de clasificación (1P/2P/3P, 1C/2C/3C)`, `RESERVAS vs PA` y `QA/QC`.
4. **Pestañas 2, 3 y 4**:
   - `new_mapeo` aún no expone endpoints para **Pozos Tipo** (`Curvas Arps`, `Mapa GOR PoTi`, `EUR por Pozo Tipo`), **Volumenes RES-REC** ni **Volumenes TÉCNICOS**. Mientras se implementan en FastAPI, `mockup-react` puede seguir mostrando sus datos mock en esas 3 pestañas.

---

## 5. Pasos para Conectar `mockup-react` con `new_mapeo`

### Paso 1: Configurar variable de entorno y proxy en `mockup-react`
1. Crear `mockup-react/.env.local`:
   ```env
   VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1
   ```
2. *(Opcional recomendado)* Agregar proxy en `mockup-react/vite.config.ts` para evitar problemas de CORS en cualquier entorno:
   ```ts
   server: {
     proxy: {
       '/api': {
         target: 'http://127.0.0.1:8000',
         changeOrigin: true,
       },
     },
   },
   ```

### Paso 2: Crear la capa cliente API en `mockup-react/src/api/`
1. `src/api/client.ts`: wrapper sobre `fetch` usando `import.meta.env.VITE_API_BASE_URL ?? '/api/v1'`.
2. `src/api/inventoryApi.ts`: funciones tipadas `fetchHealth()`, `fetchKpis()`, `fetchMapWells()`, `fetchGunBarrel()`, `fetchEurData()`, `fetchInventoryTable()`, con **fallback automático** a `MOCK_WELLS` si el servidor FastAPI no está levantado.

### Paso 3: Conectar `App.tsx` y `MapeoTab.tsx`
1. En `App.tsx`, agregar un `useEffect` que consulte `GET /api/v1/health` al iniciar y muestre el estado de MariaDB en el badge superior.
2. Al presionar **Aplicar filtros** en `Sidebar.tsx`, disparar en paralelo `fetchKpis`, `fetchMapWells` y `fetchInventoryTable` (y bajo demanda `fetchGunBarrel` cuando se active `Calcular Gun Barrel`, o `fetchEurData` al abrir la sub-pestaña `Mapa de EUR`).

---

## 6. Arranque Conjunto (Backend + Frontend)

1. **Terminal 1 — Backend FastAPI (`C:\proyectos\new_mapeo`)**:
   ```powershell
   cd C:\proyectos\new_mapeo
   .\venv\Scripts\Activate.ps1
   python start_backend.py
   ```
   Verificar Swagger en `http://127.0.0.1:8000/docs` y salud en `http://127.0.0.1:8000/api/v1/health`.

2. **Terminal 2 — Frontend (`C:\proyectos\App_Mapeo_Inventario_Reservas\mockup-react`)**:
   ```powershell
   cd C:\proyectos\App_Mapeo_Inventario_Reservas\mockup-react
   npm run dev
   ```
   Abrir `http://localhost:5173`.
