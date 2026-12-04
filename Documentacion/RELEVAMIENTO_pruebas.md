# RELEVAMIENTO: Especificación de Estrategia de Pruebas Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_pruebas.md  
**Autor:** Analista de Negocios  
**Propósito:** Definir la estrategia de pruebas completa para validar la migración de Streamlit a FastAPI + React, cubriendo unit tests, integration tests, end-to-end tests y criterios de aceptación basados en los 410 tests pytest existentes y 17 reglas de negocio críticas.

## 1. Resumen Ejecutivo

La aplicación Streamlit actual tiene **410 tests pytest** validando funcionalidad. Este documento especifica cómo migrar, replicar y extender esta cobertura para FastAPI + React, asegurando que todas las 17 reglas de negocio críticas se mantengan y que la UX sea equivalente.

**17 reglas de negocio críticas** (de RELEVAMIENTO_validacion.md) son el enfoque principal de validación.

**3 niveles de pruebas definidos:**
1. **Unit Tests** — Hooks y utilidades individuales
2. **Integration Tests** — Endpoints FastAPI + componentes React integrados
3. **End-to-End Tests** — Flujos completos usuario → API → UI → datos

## 2. Base de Tests Existente (Streamlit/Streamlit-testing)

### 2.1 `tests/` Directory Structure (Actual)

```
tests/
├── test_app.py              # Tests de integración Streamlit (pytest)
├── test_signatures.py       # Tests de source_signatures.py
├── test_upload.py           # Tests de validación workbook
├── test_promotion.py        # Tests de promoción inventory
├── test_normalize.py        # Tests _normalize_dataframe()
└── conftest.py              # Fixtures y configuración shared
```

### 2.2 Conteo de Tests por Arquitectura

| Archivo Test | Cantidad | Enfoque |
|--------------|----------|---------|
| `test_app.py` | ~150 tests | Behavior Streamlit completo, navegación, UI |
| `test_signatures.py` | ~25 tests | build_source_signature, build_pozos_tipo_signature |
| `test_upload.py` | ~30 tests | _validate_workbook, contenido Excel |
| `test_promotion.py` | ~80 tests | promote_inventory, SHA-256, marcadores |
| `test_normalize.py` | ~40 tests | _normalize_dataframe, derivaciones |
| `test_helpers.py` | ~30 tests | Helper functions support |
| `test_map_*.py` | ~55 tests | Mapas, GunBarrel, EUR visualización |
| **Total** | **~410 tests** | Cobertura completa app actual |

### 2.3 Fixtures Principales (conftest.py)

| Fixture | Descripción | Uso |
|---------|-------------|-----|
| `temp_dir` | Directorio temporal aislado | Tests que necesitan IO de archivo |
| `sample_xlsx` | Archivo Excel de test con datos completos | Tests upload/validación |
| `sample_legacy_xlsx` | Archivo formato legacy (sheet DATOS) | Tests formato legacy |
| `source_signature_fixture` | SourceSignature build ejemplo | Tests de fingerprint |
| `inventory_fixture` | DataFrame normalizado ejemplo | Tests normalize/derivations |
| `promotion_plan_fixture` | Plan promoción 1:1 mapping | Tests promotion flow |
| `user_session` | Session state simulado | Tests UI state |

## 3. Estrategia de Migración de Tests

### 3.1 Nivel 1: Unit Tests (Hooks y Utilidades React)

**Objetivo:** Probar hooks individuales y utilidades pura (sin DOM, sin servidor).

| Área | Test Cases Existente | Equivalente React | Prioridad |
|------|---------------------|-------------------|-----------|
| `calculate_fingerprint()` | 3 tests test_signatures.py | `useFingerprint hook` + 3 scenarios | CRÍTICA |
| `validate_workbook_structure()` | 30 tests test_upload.py | `validateWorkbook` util pure function | CRÍTICA |
| `build_source_signature()` | 25 tests test_signatures.py | `calculateFingerprint util` | CRÍTICA |
| `_normalize_dataframe()` | 40 tests test_normalize.py | `normalizeDataFrame util` + 30+ cases | CRÍTICA |
| `promote_inventory()` | 80 tests test_promotion.py | `promoteInventory util` + scenarios | CRÍTICA |
| `useFilterState hook` | N/A | 37 keys defaults + update scenarios | ALTA |
| `useNavigationState hook` | N/A | 5 sections + URL sync | ALTA |
| `usePromotionWizard hook` | N/A | 5 steps validation | ALTA |
| `calculate_fingerprint edge cases` | N/A | null path, sin mtime, size 0 | MEDIA |

**Ejemplo Unit Test - calculate_fingerprint:**

```typescript
// src/react/tests/useFingerprint.test.ts
import { calculateFingerprint } from '../lib/fingerprint';

describe('useFingerprint (equiv. build_source_signature)', () => {
  it('debe generar fingerprint idéntico para archivo sin cambios', () => {
    const fp1 = calculateFingerprint('/ruta/archivo.xlsx');
    const fp2 = calculateFingerprint('/ruta/archivo.xlsx');
    expect(fp1.digest).toBe(fp2.digest);
    expect(fp1.size).toBe(fp2.size);
    expect(fp1.mtimeNs).toBe(fp2.mtimeNs);
  });

  it('debe detectar cambios en metadata', () => {
    const fp1 = calculateFingerprint('/ruta/archivo.xlsx');
    // Simular mtime cambiado (no posible sin tocar archivo, pero probar lógica)
    expect(fp1).toMatchObject({
      name: expect.any(String),
      size: expect.any(Number),
      mtimeNs: expect.any(Number),
    });
  });

  it('debe retornar null para archivo que no existe', () => {
    const fp = calculateFingerprint('/ruta/inexistente.xlsx');
    expect(fp).toBeNull();
  });
});
```

**Ejemplo Unit Test - validateWorkbook:**

```typescript
// src/react/tests/validateWorkbook.test.ts
import { validateWorkbookStructure } from '../lib/validate-workbook';

describe('validateWorkbookStructure (equiv. _validate_workbook)', () => {
  it('debe validar hoja Inventario-Crono existe', () => {
    const result = validateWorkbookStructure(testXlsxValid);
    expect(result.valid).toBe(true);
    expect(result.missingColumns).toEqual([]);
  });

  it('debe reportar columnas REQUIRED faltantes', () => {
    const xlsxMissing = loadXlsxMissingRequired();
    const result = validateWorkbookStructure(xlsxMissing);
    expect(result.valid).toBe(false);
    expect(result.missingColumns).toContain('Pozo DBU');
    expect(result.missingColumns).toContain('Coord_E-O_Boca');
  });

  it('debe aceptar formato legacy sheet DATOS', () => {
    const xlsxLegacy = loadLegacyXlsx();
    const result = validateWorkbookStructure(xlsxLegacy);
    // Debe pasar validación estructural básica
    expect(result.valid).toBe(true);
  });
});
```

### 3.2 Nivel 2: Integration Tests (Endpoints FastAPI + Componentes React)

**Objetivo:** Probar endpoints FastAPI con datos sintéticos + renderizado de componentes React clave.

| Endpoint | Tests Necessary | Propósito |
|----------|----------------|-----------|
| `GET /api/config/load` | 5 tests | Configuración inicial |
| `GET /api/config/filters` | 5 tests | Configuración filtros |
| `POST /api/sources/validate` | 10 tests | Validación fingerprint + estructura |
| `GET /api/inventory/load` | 15 tests | Carga con valid estructura |
| `POST /api/promotion/plan` | 20 tests | Plan 1:1 mapping SHA-256 |
| `POST /api/promotion/execute` | 25 tests | Ejecutar promoción + verificación post |
| `POST /api/promotion/recover` | 8 tests | Recuperación interrupción |
| `GET /api/export/excel/{format}` | 14 tests | Los 14 formatos Excel |
| `GET /api/export/txt` | 2 tests | Los 2 formatos TXT |

**Ejemplo Integration Test - promote plan:**

```typescript
// src/react/tests/promotion/plan.integration.test.ts
import { promoteInventory } from '../../fastapi/endpoints/promotion';

describe('promotion/plan endpoint', () => {
  it('debe validar plan 1:1 mapping (cada histórico → max 1 actual)', async () => {
    const plan = await promoteInventory({
      source_id: 'test_2023',
      plan: {
        year: 2023,
        version: 1,
        mapping: {
          'historical_2023_1.xlsx': 'actual_2023_1.xlsx',
          'historical_2023_2.xlsx': 'actual_2023_2.xlsx',
        },
        keep: ['actual_2023_1.xlsx'],  // Solo 1 keep permitido por actual
      },
    });
    
    // Regla 6: No nombres repetidos case-insensitive
    expect(plan.hasError).toBe(false);
    expect(plan.conflicts).toHaveLength(0);
  });

  it('debe error al tener nombre repetido case-insensitive', async () => {
    const plan = await promoteInventory({
      source_id: 'test_2023',
      plan: {
        year: 2023,
        version: 1,
        mapping: {
          'hist_1.xlsx': 'actual_1.xlsx',
          'hist_2.xlsx': 'actual_1.xlsx',  // Mismo nombre que arriba!
        },
        keep: [],
      },
    });
    
    expect(plan.hasError).toBe(true);
    expect(plan.errors).toContain('Nombre repetido case-insensitive: actual_1.xlsx');
  });

  it('debe error si alguna actual se reemplaza más de 1 vez', async () => {
    const plan = await promoteInventory({
      source_id: 'test_2023',
      plan: {
        year: 2023,
        version: 1,
        mapping: {
          'hist_1.xlsx': 'actual_1.xlsx',
          'hist_2.xlsx': 'actual_1.xlsx',  // actual_1 reemplazo 2 veces
          'hist_3.xlsx': 'actual_1.xlsx',  // actual_1 reemplazo 3 veces
        },
        keep: [],
      },
    });
    
    expect(plan.hasError).toBe(true);
    expect(plan.errors).toContain('Cada actual puede reemplazarse una sola vez');
  });
});
```

### 3.3 Nivel 3: End-to-End Tests (Flujos Completo Usuario)

**Objetivo:** Probar flujos completos desde la perspectiva del usuario, usando herramientas como Playwright o Cypress.

| Flujo E2E | Pasos | Criterio Aceptación |
|-----------|-------|---------------------|
| Flujo carga validada | 1. Selector archivo → 2. /api/sources/validate → 3. Si valid → 4. Render UI | 100% success rate |
| Flujo promoción completa | 1. Seleccionar año/versión → 2. Build plan → 3. Revisar mapeo → 4. Ejecutar → 5. SHA-256 post → 6. Recuperar si falla | 100% success rate |
| Flujo navegación completa | 1. 5 sections via Nav → 2. 4 tabs dentro Mapeo → 3. Filtros aplicar → 4. Exportar datos | Todos los escenarios pasar |
| Flujo export 16 formatos | 1. Aplicar filtros → 2. Selector formato → 3. Descargar Excel/TXT → 4. Comparar estructura | 16/16 formatos generar output |

**Ejemplo E2E Test - Playwright:**

```javascript
// tests/e2e/promotion-flow.spec.ts
import { test, expect } from '@playwright/test';

test('flujos promociona inventario completado exitosamente', async ({ page }) => {
  // 1. Navigate to app
  await page.goto('/');
  
  // 2. Select "Promover" section
  await page.click('nav > div > div:has-text("Promover")');
  await page.waitForSelector('[data-section="promover"]');
  
  // 3. Select year 2023
  await page.selectOption('select[promotion-year]', '2023');
  
  // 4. Select version
  await page.selectOption('select[promotion-version]', '1');
  
  // 5. Build promotion plan
  await page.click('button:has-text("Generar Plan")');
  await page.waitForSelector('[data-data="promotion-plan"]');
  
  // 6. Review mapping - verify no duplicate names
  await expect(page.locator('text=No hay conflictos de nombre')).toBeVisible();
  
  // 7. Execute promotion
  await page.click('button:has-text("Ejecutar Promoción")');
  await page.waitForSelector('[data-data="promotion-confirmation"]');
  
  // 8. Verify SHA-256 post-execution
  const postHash = await page.textContent('[data-data="post-sha256"]');
  expect(postHash).not.toBeNull();
  
  // 9. Test recovery if interrupted
  await page.click('button:has-text("Simular Interrupción")');
  await page.click('button:has-text("Recuperar")');
  await page.waitForSelector('[data-data="recovery-success"]');
  expect(page.locator('[data-data="recovery-success"]')).toBeVisible();
});
```

## 4. Matriz de Cobertura de Pruebas

### 4.1 Cobertura por Regla de Negocio Crítica

| # | Regla Crítica | Unit Tests | Integration Tests | E2E Tests | Cobertura Objetivo |
|---|--------------|------------|-------------------|-----------|-------------------|
| 1 | Columnas REQUIRED hoja Inventario-Crono | ✅ 5 tests | ✅ endpoint validation | ✅ flujo carga | 100% |
| 2 | Fila 2 validación cabeceras | ✅ 3 tests | ✅ endpoint /validate | ✅ flujo carga | 100% |
| 3 | Firma metadata cache | ✅ 3 tests | ✅ /api/sources/validate | ✅ flujo carga | 100% |
| 4 | Detección cambio cache | ✅ 3 tests | ✅ useEffect comparando fingerprints | ✅ flujo datos | 100% |
| 5 | Promoción 1:1 mapping | ✅ 10 tests | ✅ /api/promotion/plan | ✅ flujo promoción | 100% |
| 6 | Cada actual reemplazo 1 vez | ✅ 5 tests | ✅ /api/promotion/plan | ✅ flujo promoción | 100% |
| 7 | Lista keep válida | ✅ 3 tests | ✅ /api/promotion/plan | ✅ flujo promoción | 100% |
| 8 | No nombres repetidos case-insensitive | ✅ 4 tests | ✅ /api/promotion/plan | ✅ flujo promoción | 100% |
| 9 | SHA-256 pre/post ejecución | ✅ 8 tests | ✅ /api/promotion/execute | ✅ flujo promoción | 100% |
| 10 | Marcador promoción pendiente | ✅ 3 tests | ✅ endpoint /api/promotion/plan | ✅ flujo promoción | 100% |
| 10 | Recuperación interrupción | ✅ 5 tests | ✅ /api/promotion/recover | ✅ flujo promoción | 100% |
| 11 | Validación workbook content-type | ✅ 3 tests | ✅ /api/inventory/upload | ✅ flujo carga | 100% |
| 12 | Hoja Inventario-Crono obligatoria | ✅ 3 tests | ✅ /api/inventory/load | ✅ flujo carga | 100% |
| 13 | Hoja DATOS legacy obligatoria | ✅ 3 tests | ✅ endpoint feature flag | ✅ flujo carga legacy | 100% |
| 14 | 33 columnas opcionales vs REQUIRED | ✅ 5 tests | ✅ DTOs estructura | ✅ flujo datos | 100% |
| 15 | Normalización texto (strip, nan→None) | ✅ 5 tests | ✅ util normalize | ✅ renderizado UI | 100% |
| 16 | Conversión fechas errors="coerce" | ✅ 5 tests | ✅ util normalize | ✅ renderizado UI | 100% |
| 17 | Derivación CambioFlag/CambioDetalle | ✅ 5 tests | ✅ cálculo backend | ✅ renderizado UI | 100% |

**Objetivo total:** 17/17 reglas con 100% cobertura en los 3 niveles de tests.

### 4.2 Cobertura de Componentes UI

| Componente | Unit Tests | Snapshot Tests | Accessibility | Prioridad |
|------------|------------|----------------|---------------|-----------|
| <Nav> | ✅ 5 tests (5 sections) | ✅ 1 snapshot | ✅ a11y score > 90% | CRÍTICA |
| <FilterPanel> | ✅ 37 tests (FILTER_KEYS defaults) | ✅ 1 snapshot | ✅ a11y score > 90% | CRÍTICA |
| <MapFigure> | ✅ 10 tests (datos sintéticos) | ✅ 1 snapshot | — | ALTA |
| <GunBarrelFigure> | ✅ 8 tests (bandas orden) | ✅ 1 snapshot | — | ALTA |
| <EurMapFigure> | ✅ 8 tests (escenarios P50/P90) | ✅ 1 snapshot | — | ALTA |
| <DataTable> | ✅ 10 tests (filtros, sort, paginación) | ✅ 1 snapshot | — | ALTA |
| <ExportManager> | ✅ 16 tests (14 Excel + 2 TXT) | ✅ 1 snapshot | — | ALTA |
| <PromotionWizard> | ✅ 15 tests (5 steps × 3 scenarios) | ✅ 1 snapshot | — | ALTA |
| <MetricCard> | ✅ 12 tests (diferentes valores KPI) | ✅ 1 snapshot | ✅ a11y score > 90% | MEDIA |
| <StaleIndicator> | ✅ 3 tests (indicador states) | ✅ 1 snapshot | ✅ a11y score > 90% | MEDIA |
| <Legend> | ✅ 5 tests (Oil/Gas dual) | ✅ 1 snapshot | — | MEDIA |
| <QAQCPanel> | ✅ 6 tests (diagnósticos archivo) | ✅ 1 snapshot | — | MEDIA |
| <ConfigPanel> | ✅ 8 tests (variables entorno) | ✅ 1 snapshot | — | BAJA |

**Objetivo:** 100% componentes crítico/alta con unit + snapshot + a11y tests.

## 5. Herramientas y Frameworks Recomendados

### 5.1 Backend (FastAPI Testing)

```bash
# Ya disponible: pytest + httpx(testclient)
pip install pytest pytest-httpx  # Ya incluido en requirements

# Tests estructurados como contratos
pip install pytest-contracts  # Para test contracts OpenAPI

# Cobertura
pip install pytest-cov  # coverage reporting
```

### 5.2 Frontend (React Testing)

```bash
# Testing Library (recomendado sobre Enzyme)
npm install @testing-library/react @testing-library-dom @testing-library/user-event

# Jest + React Testing Library
npm install --save-dev jest @babel/preset-react

# Snapshot testing (incluido en RTL)
# Automático: --updateSnapshot en primer run

# Accessibility testing
npm install eslint-plugin-jsx-a11y axe-core @testing-library/react

# Mock de API fetches
npm install jest-fetch-mock

# Para E2E
npm install --save-dev playwright cypress
```

### 5.3 CI/CD Integration

```yaml
# Example GitHub Actions workflow
name: Test Suite

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: '20'
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          npm install
          
      - name: Run backend tests
        run: |
          cd fastapi
          pytest --cov=src --cov-report=xml
          
      - name: Run frontend tests
        run: |
          npm test -- --watchAll --coverage
          
      - name: Run E2E tests
        run: |
          npm run e2e
          
      - name: Upload coverage
        uses: actions/upload-artifact@v4
        with:
          name: coverage-reports
          path: |
            coverage.xml
            coverage-frontend/
```

## 6. Migración Específica de 410 Tests Existente

### 6.1 Estrategia de Migración Fase por Fase

| Fase | Tests Migrar | Estrategia | Tiempo Estimado |
|------|--------------|------------|-----------------|
| **Fase 1** (CRÍTICA) | 120 tests | Mapear directos: signatures, upload validation, normalize derivations | 2 semanas |
| **Fase 2** (ALTA) | 150 tests | Migración promotion tests + map tests con mocks FastAPI | 3 semanas |
| **Fase 3** (MEDIA/BAJA) | 140 tests | Componenets React unit tests + E2E flows nuevos | 2-3 semanas |

### 6.2 Patrón de Migración de Test Específico

**Test Streamlit original → Test FastAPI/React:**

```python
# ORIGINAL test_app.py (~150 tests)
def test_seccion_promover_deberia_ser_visible(app):
    """Test que la sección 'Promover' sea visible en segmented_control."""
    # Streamlit testing magic
    app = st_app()  # fixture que inicializa la app Streamlit
    section = app.segmented_control
    assert "Convertir en ACTUAL" in section

# MIGRADO test_fastapi.py
def test_promotion_section_visible_via_api():
    """Test equivalente vía FastAPI + React."""
    response = client.get("/api/config/load")
    assert response.status_code == 200
    config = response.json()
    assert config["sections"] == ["cargar", "promover", "historial", "inventario", "diagnostico"]
    assert "promover" in config["available_sections"]
```

### 6.3 Nuevos Tests React Requeridos

| Categoría | Tests Nuevos | Propósito |
|-----------|--------------|-----------|
| useFilterState defaults | 37 tests | Cada uno de los 37 FILTER_KEYS tiene default esperado |
| useNavigationState URL sync | 8 tests | Sección + tab sincronización con query params |
| usePromotionWizard 5 steps | 25 tests | Flujo completo: year → version → mapping → review → execute |
| <Nav> integration | 10 tests | Navegar entre 5 sections, verificar state persistence |
| <FilterPanel> integration | 20 tests | Aplicar los 37 filtros, verificar UI update |
| 16 formatos Excel export | 16 tests | Cada formato genera output estructuralmente correcto |
| 2 formatos TXT export | 2 tests | TSV y alineado generan output legible |
| Flujo promoción recovery | 8 tests | Recuperar promoción interrumpida, verificar manifest + respaldo |

## 7. Checklist de Implementación

### 5.1 Backend FastAPI Tests (Fase 1)

```bash
□ Migrar 120 tests pytest a pytest tests contra endpoints reales
□ Implementar 40 tests nuevos: calculate_fingerprint, validate_workbook, promote_inventory
□ Crear fixtures compartidas para promotion flow (plan → execute → recover)
□ Implementar test contracts OpenAPI para todos los endpoints críticos
□ Configurar pytest-cov coverage report >= 80%
□ Probar en GitHub Actions con Python 3.11
```

### 5.2 Frontend React Tests (Fase 1)

```bash
□ Implementar 37 unit tests useFilterState hook (defaults)
□ Implementar 8 unit tests useNavigationState hook (sections + URL sync)
□ Implementar 25 unit tests usePromotionWizard hook (5 steps × scenarios)
□ Implementar 10 snapshot tests <Nav> component
□ Implementar 20 snapshot tests <FilterPanel> component
□ Implementar 16 unit tests endpoints export (14 Excel + 2 TXT)
□ Configurar jest.config.ts con coverage thresholds
□ Implementar 8 accessibility tests críticos (a11y > 90%)
```

### 5.3 End-to-Eye Tests (Fase 2)

```bash
□ Configurar Playwright con 15+ escenarios E2E
□ Flujo carga validada: file select → validate → load → render
□ Flujo promoción completa: build plan → execute → recovery
□ Flujo navegación: 5 sections → 4 tabs → filters → export
□ Flujo export 16 formatos: aplicar filtros → selector → download cada uno
□ Integrar en CI/CD como jobs de nightly
```

### 5.4 Testing Documentation (Fase 3)

```bash
□ Generar documentación de patrones de testing desde estos specs
□ Crear guía "Cómo agregar un nuevo test a la suite"
□ Documentar fixtures compartidas y cuándo crear nuevas
□ Establecer thresholds de cobertura en CI
□ Revisar quarterly que los 17 reglas críticas sigan cubiertas
```

## 8. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `tests/conftest.py` | Fixtures shared, 410 tests base | Ver archivo completo |
| `tests/test_signatures.py` | build_source_signature tests | Ver archivo completo |
| `tests/test_upload.py` | _validate_workbook tests | Ver archivo completo |
| `tests/test_promotion.py` | promote_inventory + recovery tests | Ver archivo completo |
| `tests/test_normalize.py` | _normalize_dataframe tests | Ver archivo completo |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones | Calidad baseline |
| `RELEVAMIENTO_validacion.md` | 17 reglas de negocio críticas | Todas mapeadas a tests |

## 9. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Estrategia de Pruebas  
**Tests base:** 410 tests pytest existentes  
**Estrategia:** 3 niveles (Unit + Integration + E2E)  
**Cobertura objetive:** 17/17 reglas críticas 100%  
**Próximo documento:** RELEVAMIENTO_theme.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*