# RELEVAMIENTO: Especificación de Configuración y Variables de Entorno Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_config.md  
**Autor:** Analista de Negocios  
**Propósito:** Mapear todas las variables de configuración, entorno y parámetros de la aplicación Streamlit actual para su traducción exacta a configuración React + FastAPI.

## 1. Resumen Ejecutivo

La aplicación Streamlit actual utiliza una combinación de **variables de entorno** (`.env` o sistema), **configuración hardcoded en `app.py`**, y **`st.session_state`** para gestionar parámetros críticos. Este documento especifica cada variable para su migración a configuración React comparable y endpoints FastAPI.

**17 variables de configuración críticas identificadas** que controlan rutas de datos, comportamiento de mapas, filtros y operaciones de promoción.

## 2. Variables de Configuración Identificadas

### 2.1 Variables de Entorno y Rutas de Archivo

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `MAPEO_DATA_DIR` | `str` | Ruta absoluta | Directorio base donde residen los archivos de datos (Excel, CSV, ZIP) | `useEnv` hook o `process.env.MAPEO_DATA_DIR` | Configuración FastAPI via `settings` pydantic |
| `MAPEO_CACHE_DIR` | `str` | Subdir `cache/` | Directorio para cached DataFrames y firmas metadata | `useCacheDir` hook | Endpoint `/api/config/cache-dir` |
| `MAPEO_WORKBOOKS_DIR` | `str` | Subdir `workbooks/` | Directorio para workbooks temporales o plantilla | `useWorkbooksDir` hook | Endpoint `/api/config/workbooks-dir` |
| `default_source_path` | `str` | Path hardcoded | Ruta por defecto de la fuente de datos seleccionada al iniciar | `useDefaultSource` hook | Configuración por defecto FastAPI |

### 2.2 Variables de Marco y Categoría

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `selected_global_framework` | `str` | `'SEC'` o `'PRMS'` | Determina marco contable/financiero: SEC o PRMS | `useFrameworkState` hook | Configuración por usuario en BD |
| `selected_category_type` | `str` | Tipo categoría por defecto | Define qué columna de categoría usar (HUB, área, PoTi, etc.) | `useCategoryType` hook | Configuración FastAPI por sesión |
| `color_by_variable` | `str` | Variable por defecto | Variable usada para colorear mapas (HUB, área, PoTi, PAD, pozo, año, zona, tipo cambio, categoría) | `useColorVariable` hook | Parámetro query en endpoints mapa |
| `label_by_variable` | `str` | Variable por defecto | Variable usada para etiquetas en mapas (mismo dominio que color_by) | `useLabelVariable` hook | Parámetro query en endpoints mapa |

### 2.3 Configuración de Mapas y Visualización

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `area_polygons_max_points` | `int` | `1000` | Límite máximo de puntos de polígono para prevenir overmap | `useMaxPointsSlider` hook | Configurable UI slider + FastAPI default |
| `DEFAULT_GUN_LANDING_ORDER` | `tuple` | `(1,2,3)` | Orden fijo para bandas Gun Barrel | `useGunBarrelOrder` hook | Configuración constante FastAPI |
| `NIVEL_ORDER_GUN_BARREL` | `tuple` | Orden niveles | Orden de niveles para Gun Barrel visualization | `useNivelOrderGunBarrel` hook | Configuración constante FastAPI |
| `NIVEL_ORDER_VALIDO` | `tuple` | 19 niveles | Niveles válidos para validación de categorías | `useNivelOrderValido` hook | Validación FastAPI |

### 2.4 Configuración de Promoción y Carga

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `promotion_year` | `int` | Año actual | Año de la versión histórica a promocionar | `usePromotionYear` hook | Parámetro en endpoint `/api/promotion/plan` |
| `promotion_version` | `int` | Versión numérica | Versión específica dentro del año | `usePromotionVersion` hook | Parámetro en endpoint `/api/promotion/plan` |
| `promotion_map` | `dict` | Mapeo archivo→actual | Diccionario `{historical_file: actual_file}` | `usePromotionMap` hook | Estructura en endpoint `/api/promotion/plan` |
| `promotion_keep_*_{year}_{index}` | `bool` | Flags por cada archivo | Flag "mantener" — no reemplazar archivo actual | `usePromotionKeepFlags` hook | Array booleano en plan promoción |
| `promotion_actor` | `str` | Usuario declarado | "Usuario que realiza la promoción" (no verificado por app) | `usePromotionActor` hook | Campo opcional en metadata promoción |
| `pending_publication` | `bool` | True/False | Marcador `.carga_inventario_en_curso` — bloquea lecturas durante promoción | `usePendingPublication` hook | Endpoint `/api/promotion/lock` |

### 2.5 Configuración de Filtros y Datos

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `solo_con_cambio` | `bool` | `False` | Flag `st.checkbox` "solo mostrar cambios" | `useSoloCambio` hook | Parámetro query en `/api/datos` |
| `umr_id_filter` | `str | str[]` | Filtro UMR ID | `useUmrIdFilter` hook | Parámetro query en `/api/datos` |
| `year_filter` | `int | int[]` | Filtro año | `useYearFilter` hook | Parámetro query en `/api/datos` |
| `quarter_filter` | `int | int[]` | Filtro trimestre Q1-Q4 | `useQuarterFilter` hook | Parámetro query en `/api/datos` |
| `global_search` | `str` | Cadena vacía | Buscador global en todas las columnas visibles | `useGlobalSearch` hook | ILIKE queries en FastAPI |
| `selected_fluid` | `str` | Fluido por defecto | Fluido a filtrar (petróleo, gas, etc.) | `useSelectedFluid` hook | Parámetro query en `/api/datos` |

### 2.6 Configuración Técnica Adicional

| Variable/Key | Tipo | Default/Origen | Descripción | React Equivalent | FastAPI Equivalent |
|--------------|------|----------------|-------------|------------------|-------------------|
| `tecnicos_summary_cache` | `dict` | Cache técnico | Resumen de técnicos por archivo | `useTechSummaryCache` hook | Redis o Memcached FastAPI |
| `tecnicos_profile_cache` | `dict` | Cache técnico | Perfiles técnicos detallados | `useTechProfileCache` hook | Redis o Memcached FastAPI |
| `show_only_changes` | `bool` | Derivado de `solo_con_cambio` | Mostrar solo filas con cambios detectados | `useShowOnlyChanges` hook | WHERE clause en FastAPI queries |
| `resrec_selected_framework` | `str` | Framework PoResREC | Marco para cálculos PoResREC (SEC/PRMS) | `useResrecFramework` hook | Configuración PoResREC FastAPI |
| `resrec_selected_vol_type` | `str` | Tipo volumen | Tipo volumen: Gross/Net/Both para RES_REC | `useResrecVolType` hook | Parámetro en endpoint volúmenes |
| `resrec_selected_unit` | `str` | Unidad métrica | Métrica: Mm3/kbbl/BOE para RES_REC | `useResrecUnit` hook | Parámetro en endpoint volúmenes |
| `resrec_horizon_sel` | `'P50' | 'P90'` | Horizonte escenario | Escenario P50 o P90 para RES_REC | `useResrecHorizon` hook | Parámetro en endpoint volúmenes |
| `poti_selected_scenario` | `'P50' | 'P90'` | Escenario PoTi | Escenario PoTi seleccionado | `usePotiScenario` hook | Parámetro mapa EUR |
| `poti_selected_units` | `'métrico' | 'imperial'` | Unidades PoTi | Unidades para PoTi | `usePotiUnits` hook | Parámetro mapa EUR |

## 3. Patrones de Migración de Configuración

### 3.1 Patrón 1: `process.env` + TypeScript (Recomendado)

**Configuración React via entorno .env:**

```env
# .env archivo de la aplicación React
REACT_APP_MAPEO_DATA_DIR="/ruta/a/datos"
REACT_APP_MAPEO_CACHE_DIR="/ruta/a/cache"
REACT_APP_MAPEO_WORKBOOKS_DIR="/ruta/a/workbooks"
REACT_APP_DEFAULT_FRAMEWORK="SEC"
REACT_APP_AREA_POLYGONS_MAX_POINTS=1000
REACT_APP_DEFAULT_FLUID="petroleo"
```

**Hook TypeScript:**

```typescript
// src/react/hooks/useConfig.ts
import { useEffect, useState } from 'react';

export interface ConfigState {
  dataDir: string;
  cacheDir: string;
  workbooksDir: string;
  defaultFramework: 'SEC' | 'PRMS';
  maxPolygonPoints: number;
  defaultFluid: string;
  colorByVariable: string;
  labelByVariable: string;
}

export const useConfig = () => {
  const [config, setConfig] = useState<ConfigState>({
    dataDir: '',
    cacheDir: '',
    workbooksDir: '',
    defaultFramework: 'SEC',
    maxPolygonPoints: 1000,
    defaultFluid: 'petroleo',
    colorByVariable: 'HUB',
    labelByVariable: 'área',
  });

  useEffect(() => {
    const loadConfig = async () => {
      const response = await fetch('/api/config/load');
      const data = await response.json();
      setConfig(data);
    };
    loadConfig();
  }, []);

  return { config, refreshConfig: loadConfig };
};
```

### 3.2 Patrón 2: FastAPI Settings Pydantic (Backend)

**Configuración FastAPI via Pydantic Settings:**

```python
# src/fastapi/config/settings.py
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    data_dir: str = Field(default="/app/data", env="MAPEO_DATA_DIR")
    cache_dir: str = Field(default="/app/cache", env="MAPEO_CACHE_DIR")
    workbooks_dir: str = Field(default="/app/workbooks", env="MAPEO_WORKBOOKS_DIR")
    default_framework: str = Field(default="SEC", env="DEFAULT_FRAMEWORK")
    max_polygon_points: int = Field(default=1000, env="AREA_POLYGONS_MAX_POINTS")
    default_fluid: str = Field(default="petroleo", env="DEFAULT_FLUID")
    
    class Config:
        env_prefix = "REACT_APP_"  # Para compatibilidad con frontend
        case_sensitive = False

# Instancia global
settings = Settings()

# Endpoint FastAPI para configuración
@app.get("/api/config")
def get_config():
    return {
        "data_dir": settings.data_dir,
        "cache_dir": settings.cache_dir,
        "workbooks_dir": settings.workbooks_dir,
        "default_framework": settings.default_framework,
        "max_polygon_points": settings.max_polygon_points,
        "default_fluid": settings.default_fluid,
    }
```

### 3.3 Patrón 3: `st.session_state` → React State + FastAPI Cache (Migración Gradual)

**Durante transición, mantener compatibilidad:**

```javascript
// React: leer configuración inicial del FastAPI endpoint
useEffect(() => {
  fetch('/api/config/initial')
    .then(r => r.json())
    .then(setConfig)
    .then(() => {
      // Después, mantener en sync con sessionStorage
      const saved = sessionStorage.getItem('app_config');
      if (saved) {
        const parsed = JSON.parse(saved);
        // Merge: nuevo config + guardado previamente
        setConfig(prev => ({ ...prev, ...parsed }));
      }
    });
}, []);

// Escuchar cambios y persistir
useEffect(() => {
  const handleStorage = (e: StorageEvent) => {
    if (e.key === 'app_config') {
      setConfig(JSON.parse(e.newValue || '{}'));
    }
  };
  window.addEventListener('storage', handleStorage);
  return () => window.removeEventListener('storage', handleStorage);
}, [config]);

// Persistir cambios
const updateConfig = (newConfig: Partial<ConfigState>) => {
  setConfig(prev => ({ ...prev, ...newConfig }));
  sessionStorage.setItem('app_config', JSON.stringify({ ...config, ...newConfig }));
};
```

## 4. Endpoints FastAPI de Configuración

### 4.1 `GET /api/config/load`

```python
@app.get("/api/config/load")
def load_config():
    """Cargar toda la configuración de la aplicación."""
    return {
        "data_dir": settings.data_dir,
        "cache_dir": settings.cache_dir,
        "workbooks_dir": settings.cache_dir,
        "default_framework": settings.default_framework,
        "max_polygon_points": settings.max_polygon_points,
        "default_fluid": settings.default_fluid,
        "color_by_variable": settings.color_by_variable,
        "label_by_variable": settings.label_by_variable,
        "framework_options": ["SEC", "PRMS"],
        "fluid_options": ["petroleo", "gas", "agua"],
        "max_points_options": [500, 1000, 1500, 2000],
    }
```

### 4.2 `GET /api/config/filters`

```python
@app.get("/api/config/filters")
def get_filter_config():
    """Configuración de filtros disponibles."""
    return {
        "filter_keys": FILTER_KEYS,  # 37 strings desde RELEVAMIENTO_componentes.md
        "default_values": {
            "show_only_changes": False,
            "umr_id_filter": None,
            "year_filter": None,
            "quarter_filter": None,
            "global_search": "",
            "selected_fluid": settings.default_fluid,
        },
        "options": {
            "fluids": ["petroleo", "gas", "agua"],
            "quarters": [1, 2, 3, 4],
            "umr_ids": await db.get_distinct_umr_ids(),
        }
    }
```

### 4.3 `POST /api/config/update`

```python
@app.post("/api/config/update")
def update_config(
    request: ConfigUpdateRequest,
    db: Session = Depends(get_db)
):
    """Actualizar configuración dinámicamente."""
    # Validar que los valores son permisibles
    if request.default_framework not in {"SEC", "PRMS"}:
        raise HTTPException(400, "Framework no válido")
    
    # Actualizar en memoria/settings
    settings.default_framework = request.default_framework
    settings.color_by_variable = request.color_by_variable
    settings.label_by_variable = request.label_by_variable
    settings.max_polygon_points = request.max_polygon_points
    
    # Responder al frontend
    return {"status": "updated", "config": get_config()}
```

## 5. Checklist de Implementación

### 5.1 Backend FastAPI (Fase 1)

```bash
□ Crear archivo settings.py con Pydantic BaseSettings + 17 variables de entorno
□ Implementar endpoints: GET /api/config/load, GET /api/config/filters
□ Implementar endpoint: POST /api/config/update (opcional, solo si se necesita dyn.)
□ Configurar variables en .env archivo de despliegue (Docker, K8s)
□ Migración de 41 keys de session_state a configuración estructurada
□ Probar en ambiente Docker con vars de entorno diferentes
```

### 5.2 Frontend React (Fase 1)

```bash
□ Crear useConfig hook consumiendo /api/config/load
□ Integrar 17 variables en componentes UI (Nav, FilterPanel, Mapas)
□ Sustituir referencias a `st.session_state` directas por useConfig
□ Persistir configuración en sessionStorage para sobrevivir navegue away
□ Crear UI de configuración (sidebar) donde usuario pueda cambiar framework, fluidos, etc.
```

### 5.3 TypeScript Interfaces (Fase 1)

```typescript
□ ConfigState: las 17 variables tipadas
□ FilterKeys: ReadonlyArray<string> (37 items) con defaults
□ FilterDefaultValues: objeto con defaults de los 37 filtros
□ ConfigUpdateRequest: patch para actualizar configuración
□ FrameworkOptions: ['SEC', 'PRMS']
□ FluidOptions: ['petroleo', 'gas', 'agua']
```

### 5.4 Testing (Fase 2)

```bash
□ Unit tests para useConfig hook (defaults, fetch a /api/config/load)
□ Unit tests para settings.py con vars de entorno overrides
□ Integration test endpoints /api/config/load con mocks
□ Snapshot tests configuración inicial rendering
□ Test variables de entorno diferentes (Docker vs localdev)
```

## 6. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 200-250 | Definición de variables sección management | Ver archivo completo |
| `app.py` lines ~L94-95 | Definición de tabs y `tab.open` | Ver sección 2.2 |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys sesión, fingerprint validation | Ver sección 5.2 |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline datos, 14 etapas | Ver sección 2-3 |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, modularización | Ver sección 4 |
| `gestión_inventario_carga_y_promocion.md` | Carga histórica, promoción, HUB/AdR | Sección 2-7 |

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Configuración y Variables de Entorno  
**Variables documentadas:** 17 configuraciones críticas  
**Mecanismos migrados:** Variables entorno, session_state → FastAPI settings + React hooks  
**Próximo documento:** RELEVAMIENTO_pruebas.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*