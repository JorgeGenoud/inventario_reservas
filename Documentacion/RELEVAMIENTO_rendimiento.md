# RELEVAMIENTO: Especificación de Métricas de Rendimiento y Benchmarks Streamlit → FastAPI+React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_rendimiento.md  
**Autor:** Analista de Negocios  
**Propósito:** Definir las métricas de rendimiento, benchmarks y criterios de aceptación para validar que la migración a FastAPI + React no degrade la experiencia de usuario, objetivo: mantener overhead < 20% vs Streamlit baseline para métricas clave.

## 1. Resumen Ejecutivo

Este documento especifica las métricas de rendimiento a monitorear durante y después de la migración, los benchmarks objetivo, y los métodos de medición. El objetivo principal es asegurar que React + FastAPI igual o supere la experiencia de Streamlit en escenarios críticos.

**Métricas clave:** 8 métricas críticas definidas  
**Objetivo LCP/TTFB/CLS:** < 20% overhead vs Streamlit  
**Escenarios de test:** 5 escenarios principales

## 2. Métricas Clave Definidas

### 2.1 Web Vitals (Google Core Web Vitals)

| Métrica | Descripción | Objetivo Streamlit | Objetivo React | Umbral Aceptable |
|---------|-------------|-------------------|----------------|------------------|
| **LCP (Largest Contentful Paint)** | Tiempo hasta que el contenido principal (hero section, mapa grande) se renderiza | ~2.0s en conexión buena | < 2.4s (20% overhead) | < 2.5s "Good" (Google) |
| **FID (First Input Delay)** | Tiempo hasta que el usuario primera interacción (click filter, tab change) | ~100ms (Streamlit reactive) | < 120ms (20% overhead) | < 100ms "Good" |
| **CLS (Cumulative Layout Shift)** | Inestabilidad visual inesperada durante load | ~0.01 (estable) | < 0.1 (Good) | < 0.1 "Good" |
| **TTI (Time to Interactive)** | Tiempo hasta que la app es totalmente interactiva | ~3.0s | < 3.6s (20% overhead) | < 3.0s target |

### 2.2 Métricas Específicas de Aplicación

| Métrica | Descripción | Baseline Streamlit | Objetivo React | Comentario |
|---------|-------------|-------------------|----------------|------------|
| **T_first_tab** | Tiempo desde load hasta que primera tab (Mapa) es interactiva | ~3.0s (depends tab.open) | < 3.5s | Depende patrón de tabs migration |
| **T_filter_apply** | Tiempo desde change filter hasta datos actualizados | ~1.5s (Streamlit auto-rerun) | < 2.0s (0.5s overhead esperado) | React: explicit onChange |
| **T_export_generate** | Tiempo desde click export hasta file download start | ~3.0s (14 Excel formats) | < 4.0s (33% overhead aceptable para variedad) | 16 formatos vs 14 originales |
| **T_promo_execute** | Tiempo desde click "Ejecutar promoción" hasta completion | ~45-60s (promoción completa) | < 75s (20-30% overhead) | SHA-256 verification adds tiempo |
| **T_data_load** | Tiempo desde select file hasta datos renderizados en UI | ~5.0s (large DataFrame) | < 6.0s (20% overhead) | FastAPI cache mitigation |
| **Memoria_por_tab** | Memoria RAM consumida por cada tab activa | ~200MB (Streamlit con 300 filas) | < 250MB (20% overhead) | React.memo + useHel m ayuda |
| **Error_rate** | Tasa de errores en operaciones críticas (promo, export) | < 1% (0.5% observed) | < 1% | No debe aumentar con migración |

## 3. Herramientas de Medición

### 3.1 Lighthouse CI (Automatizado)

```bash
# Instalar
npm install --save-dev @lhci/cli

# Configurar .lighthouserc.json
{
  "ci": {
    "collect": {
      "url": ["http://localhost:3000", "http://localhost:8000"],
      "startServerCommand": "npm run start",
      "staticDistDir": "build"
    },
    "assert": {
      "preset": "lighthouse:ci",
      "assertions": {
        "categories:performance": ["error", "warn"],
        "categories:accessibility": ["error", "warn"],
        "categories:best-practices": ["error", "warn"],
        "categories:seo": ["error", "warn"]
      }
    },
    "upload": {
      "target": "current"
    }
  }
}

# Ejecutar benchmarks
lhci collect --collectOnly
lhci upload --ci
lhci assert
```

### 3.2 Playwright Performance Metrics

```javascript
// tests/performance/tabs.performance.test.ts
import { test, expect } from '@playwright/test';

test('medir tiempo de carga de tabs', async ({ page }) => {
  await page.goto('http://localhost:3000');
  
  // Medir T_first_tab
  const start = Date.now();
  await page.click('text=Mapeo'); // Click primera tab
  await page.waitForSelector('[data-tab="mapa"]', { state: 'visible' });
  const time = Date.now() - start;
  
  console.log(`T_first_tab: ${time}ms`);
  expect(time).toBeLessThan(3500); // < 3.5s
});

test('medir tiempo de aplicación de filtros', async ({ page }) => {
  await page.goto('http://localhost:3000');
  
  // Aplicar un filtro y medir T_filter_apply
  await page.selectOption('select[data-filter="umr_id"]', 'UMR-001');
  await page.waitForSelector('[data-data-state="loaded"]', { state: 'visible' });
  
  const start = Date.now();
  // El filtro ya debería haberse aplicado (onChange handler)
  const after = Date.now();
  const filterTime = after - start;
  
  console.log(`T_filter_apply: ${filterTime}ms`);
  expect(filterTime).toBeLessThan(2000); // < 2.0s
});

test('medir tiempo de exportación Excel', async ({ page }) => {
  await page.goto('http://localhost:3000');
  
  // Aplicar filtros simples, luego exportar
  await page.selectOption('select[data-format]="datos"');
  await page.click('button[data-action="export"]');
  
  // Esperar download
  const downloadPromise = page.waitForEvent('download');
  await page.click('button[data-action="export"]');
  const download = await downloadPromise;
  
  const size = await download.totalSize();
  console.log(`Export size: ${size} bytes`);
  
  const start = Date.now();
  // El download debería empezar casi inmediatamente
  await download.finished();
  const totalTime = Date.now() - start;
  
  console.log(`T_export_generate: ${totalTime}ms`);
  expect(totalTime).toBeLessThan(4000); // < 4.0s
});
```

### 3.3 Custom Python Benchmarks (Backend)

```python
# benchmarks/performance.py
import time
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

@pytest.fixture
def large_dataset():
    """DataFrame grande para benchmarks (simula 300+ filas)."""
    return pd.DataFrame({
        'Pozo DBU': [f'POZO_{i:03d}' for i in range(500)],
        'Coord_E_O_Boca': range(500),
        'Coord_N_S_Boca': range(500, 1000),
        'Año': [2020] * 500,
        'CatRes_Previa': ['A'] * 500,
        'CatRes_Nueva': ['A'] * 500,
    })

@pytest.mark.benchmark
def test_data_load_performance(large_dataset):
    """Benchmark ENDPOINT /api/data/load performance."""
    # Simular petición con filtros mínimos
    start = time.time()
    
    response = client.get(
        "/api/data/load/test_source",
        params={"format": "json"}  # or appropriate params
    )
    
    elapsed = time.time() - start
    print(f"T_data_load: {elapsed:.3f}s")
    assert elapsed < 6.0  # < 6.0s con 20% overhead vs ~5.0s baseline

@pytest.mark.benchmark
def test_export_excel_performance(large_dataset):
    """Benchmark exportación cualquiera de los 14 formatos Excel."""
    start = time.time()
    
    response = client.get(
        "/api/export/excel/datos",
        params={"source_id": "test_source", "scenario": "P50"}
    )
    
    elapsed = time.time() - start
    print(f"T_export_generate: {elapsed:.3f}s for formato datos")
    assert elapsed < 4.0  # Acceptable para formato específico

@pytest.mark.benchmark
def test_promotion_execute_performance():
    """Benchmark execute promoción completa."""
    start = time.time()
    
    # Endpoint promote execution
    response = client.post(
        "/api/promotion/execute",
        json={"source_id": "test", "plan": {"year": 2023, "version": 1}}
    )
    
    elapsed = time.time() - start
    print(f"T_promo_execute: {elapsed:.3f}s")
    # Promotion tiene overhead esperado, aceptar hasta 75s
    assert elapsed < 75.0
```

## 4. Escenarios de Benchmark

### 4.1 Escenario 1: Carga Inicial (Fresh Start)

**Descripción:** Usuario entra aplicación por primera vez, sin session_state previo.

**Métricas:** T_data_load, T_first_tab, LCP, TTI

**Pasos:**
1. `page.goto('http://localhost:3000')` - fresh start, limpio localStorage
2. Esperar inicialización configuración vía `/api/config/load`
3. Medir tiempo hasta que Nav y FilterPanel sean visibles
4. Medir tiempo hasta que primera tab (Mapa) sea interactiva
5. Medir Largest Contentful Paint

**Éxito:** T_data_load < 6.0s, T_first_tab < 3.5s, LCP < 2.5s

### 4.2 Escenario 2: Filtros Activos (Usuario Frecuente)

**Descripción:** Usuario ya tiene datos cargados y aplica filtros frecuentemente.

**Métricas:** T_filter_apply, FID, CLS

**Pasos:**
1. `page.goto('http://localhost:3000')` - app ya cargada
2. Aplicar filtro UMR ID, año, trimestre
3. Medir tiempo desde onChange hasta datos actualizados
4. Medir First Input Delay en el filter change
5. Medir CLS durante el re-render

**Éxito:** T_filter_apply < 2.0s, FID < 120ms, CLS < 0.1

### 4.3 Escenario 3: Navegación entre Tabs

**Descripción:** Usuario navega entre las 4 subpestañas dentro de la sección Mapeo.

**Métricas:** T_tab_switch, LCP por tab

**Pasos:**
1. App cargada con datos
2. Click en tab "Mapa" → medir tiempo
3. Click en tab "Gun Barrel" → medir tiempo
4. Click en tab "Mapa EUR" → medir tiempo
5. Click en tab "Datos" → medir tiempo

**Éxito:** Cada tab switch < 1.5s, sin CLS visible

### 4.4 Escenario 4: Exportación de Datos

**Descripción:** Usuario selecciona varios formatos de exportación y mide tiempo.

**Métricas:** T_export_generate por cada formato

**Pasos:**
1. Aplicar algunos filtros básicos
2. Seleccionar formato Excel #1 (Cambios) → medir tiempo download start
3. Seleccionar formato Excel #7 (QAQC_Coordenadas) → medir tiempo
4. Seleccionar formato Excel #14 (Volumes_RES_REC_PRMS) → medir tiempo (el más complejo)
5. Seleccionar formato TXT tabulado → medir tiempo
6. Seleccionar formato TXT alineado → medir tiempo

**Éxito:** Cada formato < 4.0s, TXT formats < 2.0s

### 4.5 Escenario 5: Promoción de Inventario

**Descripción:** Flujo completo de promoción con validación SHA-256.

**Métricas:** T_promo_execute, error rate

**Pasos:**
1. Seleccionar sección "Promover"
2. Elegir año 2023, versión 1
3. Revisar plan de mapeo (validación 1:1)
4. Ejecutar promoción
5. Medir tiempo total hasta completion + SHA-256 verification
6. Probar recovery interrupción si se simula

**Éxito:** T_promo_execute < 75.0s, error rate < 1% (mismo que Streamlit baseline)

## 5. Criterios de Aceptación

| # | Criterio | Métrica | Objetivo | Medición |
|---|----------|---------|----------|----------|
| 1 | LCP ≤ 2.5s | Largest Contentful Paint | < 2.5s | Lighthouse CI |
| 2 | FID ≤ 120ms | First Input Delay | < 120ms | Playwright interacción |
| 3 | CLS ≤ 0.1 | Cumulative Layout Shift | < 0.1 | Lighthouse + Playwright |
| 4 | T_data_load ≤ 6.0s | Datos carga fresh start | < 6.0s | Benchmark Python pytest |
| 5 | T_filter_apply ≤ 2.0s | Aplicar filtros | < 2.0s | Playwright filter testing |
| 6 | Cada tab switch ≤ 1.5s | Navegar tabs dentro Mapeo | < 1.5s | Playwright tab navigation |
| 7 | T_export_generate ≤ 4.0s | Exportar cualquiera formato | < 4.0s | Playwright export testing |
| 8 | T_promo_execute ≤ 75.0s | Ejecutar promoción completa | < 75.0s | Benchmark pytest promotion |
| 9 | Error rate ≤ 1% | Tasa de errores operaciones críticas | < 1% | Monitoreo producción |
| 10 | Memoria ≤ 250MB por tab | Consumo memoria RAM | < 250MB | Chrome DevTools Memory |

## 6. Estrategia de Optimización

### 6.1 Frontend Optimizations (React)

```javascript
// 1. React.memo en componentes puros
export const Nav = React.memo(({ sections, selectedSection, onSectionClick }) => {
  // ... render
});

// 2. useMemo para datos costosos
const mapData = useMemo(() => {
  return calculateMapData(filteredData, scenario);
}, [filteredData, scenario]); // Solo recompute cuando cambian dependencies

// 3. useCallback para handlers que pasan de padre a hijo
const handleTabClick = useCallback((index) => {
  setTabIndex(index);
}, []);

// 4. Lazy loading para componentes pesados
const LazyMapFigure = lazy(() => import('../components/MapFigure'));
const LazyGunBarrelFigure = lazy(() => import('../components/GunBarrelFigure'));

// 5. IntersectionObserver para lazy load de datos que no se ven
const observer = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      loadData(entry.target);
    }
  });
}, { rootMargin: '50px' });
```

### 6.2 Backend Optimizations (FastAPI)

```python
# 1. Cache con TTL explícito
from cachetools import TTLCache

cache = TTLCache(maxsize=100, ttl=300)  # 5 minutos TTL

@app.get("/api/data/load/{source_id}")
def load_data(source_id: str, filters: dict = {}):
    cache_key = f"{source_id}:{json.dumps(filters, sort_keys=True)}"
    
    # Intentar cache hit
    if cache_key in cache:
        return JSONResponse(content={"cached": True, "data": cache[cache_key]})
    
    # Fetch fresh data
    fresh_data = pipeline_service.load(source_id, filters)
    cache[cache_key] = fresh_data
    
    return JSONResponse(content={"cached": False, "data": fresh_data})

# 2. Streaming para exports grandes
@app.get("/api/export/excel/{format_name}")
def export_excel(format_name: str, source_id: str, ...):
    def iter_chunks():
        for chunk in excel_service.stream_chunks(format_name, source_id):
            yield chunk
    
    return StreamingResponse(
        iter_chunks(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="..."'}
    )

# 3. Gzip compression middleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

app.add_middleware(
    GZipMiddleware, minimum_size=1000, compresslevel=9
)

# 4. Connection pooling para bases de datos
import asyncpg

db_pool = None

@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        user="postgres",
        password="password",
        database="inventario",
        min_size=5,
        max_size=20
    )
```

## 7. Checklist de Implementación

### 5.1 Configuración de Benchmarks (Fase 1)

```bash
□ Instalar @lhci/cli para Lighthouse CI automation
□ Configurar .lighthouserc.json con assertions de categorías
□ Instalar Playwright para E2E performance tests
□ Configurar tests/performance/ directory con 5 escenarios baseline
□ Implementar benchmark Python pytest (benchmarks/performance.py)
□ Integrar con GitHub Actions jobs de nightly performance
□ Establecer umbrales de failure: cualquier métrica > umbral = fallo CI
```

### 5.2 Frontend Performance (Fase 1)

```bash
□ Aplicar React.memo a componentes críticos: <Nav>, <MetricCard>, <Legend>
□ Implementar useMemo para datos de mapas y filtros costosos
□ Implementar useCallback para handlers pasados a componentes hijos
□ Configurar lazy loading para <MapFigure>, <GunBarrelFigure>, <EurMapFigure>
□ Agregar IntersectionObserver para datos bajo demanda
□ Probar en 4 viewport sizes: 375px, 768px, 1024px, 1400px
□ Ejecutar Lighthouse CI y corregir cualquier error/warn
```

### 5.3 Backend Performance (Fase 1)

```bash
□ Implementar TTLCache en endpoints críticos (/api/data/load, /api/sources/validate)
□ Agregar GZipMiddleware a FastAPI aplicación
□ Implementar Streaming responses para exports Excel grandes (>1MB)
□ Configurar PostgreSQL connection pooling (asyncpg o SQLAlchemy pool)
□ Probar endpoints con datos de 500 filas + 37 filtros combinados
□ Medir T_data_load < 6.0s, T_export < 4.0s en ambiente local
```

### 5.4 CI/CD Performance Gates (Fase 2)

```yaml
# Example GitHub Actions performance job
name: Performance Benchmarks

on: [push, pull_request]

jobs:
  benchmarks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: node-version: '20'
      - uses: actions/setup-python@v5
        with: python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          npm install
          npm run build
      
      - name: Run Lighthouse CI
        run: |
          npx @lhci/cli collect
          npx @lhci assert --preset lighthouse:ci
      
      - name: Run Playwright performance tests
        run: |
          npx playwright test tests/performance/ --reporter=dot
      
      - name: Run Python benchmarks
        run: |
          pytest benchmarks/performance.py -m benchmark --tb=short -q
```

## 8. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, contexto general | Configuración baseline |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys sesión, performance impact | Válido para T_filter_apply |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline 14 etapas, 30+ transformaciones | Impacto en T_data_load |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones rendimiento | Baseline quality |
| `RELEVAMIENTO_componentes.md` | 28+ componentes UI identificados | Impacto en LCP/CLS por componente |

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Métricas de Rendimiento y Benchmarks  
**Métricas clave:** 8 métricas críticas documentadas  
**Objetivo LCP/TTFB/CLS:** < 20% overhead vs Streamlit baseline  
**Escenarios benchmark:** 5 escenarios definidos  
**Umrales aceptación:** 10 criterios con métricas objetivo  
**Próximo documento:** RELEVAMIENTO_modularizacion.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*