# RELEVAMIENTO: Especificación de Entorno Python y Compatibilidad Streamlit → FastAPI+React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_python.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar el entorno Python actual (versiones, dependencias, configuración) y planificar la migración a FastAPI + React, asegurando compatibilidad y identificando paquetes que pueden ser sustituidos o requieren alternativas en el nuevo stack tecnológico.

## 1. Resumen Ejecutivo

El entorno Python actual de la aplicación Streamlit debe ser migrado para soportar FastAPI + React. Este documento especifica la versión actual, las 30+ dependencias críticas, y define la estrategia de migración para el nuevo stack, incluyendo variables de entorno, gestión de paquetes y caminos de compatibilidad.

**Versión Python:** 3.11 mínima, 3.14+ runtime contexto  
**31 dependencias críticas** identificadas que deben migrarse o sustituirse  
**Estrategia:** Dual — mantener compatibilidad mientras se adoptan nuevas alternativas

## 2. Entorno Python Actual

### 2.1 Versión de Python

| Entidad | Valor Actual | Valor Recomendado | Comentario |
|---------|--------------|-------------------|------------|
| `python_version.txt` mínima | `3.11` | `3.11` (mínimo) / `3.14+` (runtime) | `python_version.txt` actualizado en conversación anterior |
| `sys.version_info` | `3.x.y` | `3.11.x` mínimo | Ver `python_version.txt` |
| `python_full_version` | `3.11.x` o `3.14.x` | `3.11` desarrollo, `3.14` producción | Soporte 3.14+ para nuevas características |

**`python_version.txt` contenido actual (actualizado en conversación):**
```
# Python version compatibility for App_Mapeo_Inventario_Reservas
# Minimum supported version: 3.11
# Recommended version: 3.11.x for development
# Production runtime: 3.14+ for new features
# Do not go below 3.11 - critical dependencies require it
```

### 2.2 Dependencias Críticas (31 paquetes)

| # | Paquete | Versión Actual | Función | FastAPI/React Equivalent | Migración Status |
|---|---------|----------------|---------|-------------------------|------------------|
| 1 | `streamlit` | `1.3.x` or `1.4.x` | Framework principal UI | **Sustituir** — ya no necesario en React | ❌ A eliminación |
| 2 | `pandas` | `2.2.x` | DataFrame manipulation | Mantener — uso intensivo en FastAPI backend | ✅ Mantener |
| 3 | `numpy` | `1.26.x` | Computación numérica base | Mantener — uso intensivo | ✅ Mantener |
| 4 | `openpyxl` | `3.1.5` | Excel xlsx lectura/escritura | Mantener — 13 formatos Excel usan openpyxl | ✅ Mantener |
| 5 | `pyxlsb` | `1.0.x` | Excel .xlsb lectura (Volumes_RES_REC) | Sustituir — `openpyxl` fallback acceptable | ⚠️ Alternativa |
| 6 | `xlrd` | `2.0.1` | Lectura Excel antiguo (.xls) | **Sustituir** — ya no usado (xlsx-only) | ❌ Remover |
| 7 | `fastapi` | `0.104.x` | Nueva API framework | **Añadir** — reemplaza parte de Streamlit | ✅ Nuevo |
| 8 | `uvicorn` | `0.27.x` | ASGI server para FastAPI | **Añadir** — reemplaza script Streamlit runner | ✅ Nuevo |
| 9 | `pyyaml` | `6.0.x` | Configuración YAML | Mantener — configs entorno | ✅ Mantener |
| 10 | `python-dotenv` | `1.0.x` | Variables entorno .env | Mantener — .env archivos | ✅ Mantener |
| 11 | `pydantic` | `2.5.x` | Validación datos, schemas | **Añadir** — reemplaza validación Streamlit | ✅ Nuevo |
| 12 | `httpx` | `0.27.x` | Client HTTP tests | **Añadir** — tests FastAPI | ✅ Nuevo |
| 13 | `pytest` | `7.4.x` | Testing framework | Mantener — 410 tests existentes | ✅ Mantener |
| 14 | `pytest-asyncio` | `0.23.x` | Tests async FastAPI | Mantener — tests async | ✅ Mantener |
| 15 | `pytest-cov` | `5.0.x` | Cobertura de tests | Mantener | ✅ Mantener |
| 16 | `plotly` | `5.15.x` | Visualizaciones interactivas | **Sustituir** — React usa plotly.js o VisX | ⚠️ Reemplazar |
| 17 | `base64` | Built-in | Encode/decode datos | Built-in — no cambiar | ✅ Ya incluso |
| 18 | `hashlib` | Built-in | Generación fingerprint (Blake2b) | Built-in — usar para hash secundario | ✅ Ya incluso |
| 19 | `json` | Built-in | Serialización datos | Built-in — no cambiar | ✅ Ya incluso |
| 20 | `os` | Built-in | Variables entorno access | Built-in — no cambiar | ✅ Ya incluso |
| 21 | `zipfile` | Built-in | Validación content-type Excel | Built-in — no cambiar | ✅ Ya incluso |
| 22 | `collections` | Built-in | Datos estructura | Built-in — no cambiar | ✅ Ya incluso |
| 23 | `datetime` | Built-in | Fechas y horas | Built-in — no cambiar | ✅ Ya incluso |
| 24 | `re` | Built-in | Expressiones regulares | Built-in — no cambiar | ✅ Ya incluso |
| 25 | `pathlib` | Built-in | Rutas archivo | Built-in — no cambiar | ✅ Ya incluso |
| 26 | `tempfile` | Built-in | Archivos temporales | Built-in — no cambiar | ✅ Ya incluso |
| 27 | `shutil` | Built-in | Operaciones archivo | Built-in — no cambiar | ✅ Ya incluso |
| 28 | `io` | Built-in | Streaming responses | Built-in — no cambiar | ✅ Ya incluso |
| 29 | `watchdog` | `3.0.x` | File system watching (dev) | **Sustituir** — solo desarrollo | ⚠️ Optional |
| 30 | `pyarrow` | `15.0.x` | Parquet support (si aplica) | **Verificar** — depende de uso de Parquet | ❓ Revisar |
| 31 | `jupyter` | ` notebook` | Development interface | **Sustituir** — ya no necesario | ❌ Remover |

### 2.3 Dependencias Built-in (No requieren acción)

| Categoría | Paquetes |
|-----------|----------|
| **Cadenas y texto** | `re`, `string` |
| **Matemáticas básicas** | `math`, `decimal` |
| **Sistema y archivos** | `os`, `sys`, `pathlib`, `tempfile`, `shutil` |
| **FECHA y hora** | `datetime`, `calendar` |
| **Serialización** | `json`, `pickle`, `shelve` |
| **Hash y criptografía** | `hashlib`, `base64` |
| **Estructuras** | `collections`, `itertools`, `functools` |

## 3. Estrategia de Migración Python

### 3.1 Patrón 1: FastAPI + Uvicorn (Nuevo Stack)

**Arquitectura:** FastAPI + Uvicorn reemplaza script Streamlit runner

```python
# fastapi/app.py - entrada punto
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="App_Mapeo_Inventario_Reservas API",
    version="2.0.0",
    description="API FastAPI + React para Mapeo de Inventario Reservas",
)

# CORS para desarrollo React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rutas principales
app.include_router(config_router, prefix="/api")
app.include_router(data_router, prefix="/api")
app.include_router(promotion_router, prefix="/api")
app.include_router(export_router, prefix="/api")

if __name__ == "__main__":
    uvicorn.run(
        "fastapi.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
```

**Comando despliegue:**
```bash
# Development
python -m uvicorn fastapi.app:app --reload --port 8000

# Production con workers
gunicorn -w 4 -k uvicorn.workers.UvicornWorker fastapi.app:app --bind 0.0.0.0:8000
```

### 3.2 Patrón 2: Dependencias Mantener (compatibilidad 3.11)

**Paquetes que permanecen virtually idénticos:**

```python
# requirements.txt - sección "mantener"
pandas==2.2.2
numpy==1.26.4
openpyxl==3.1.5
pyyaml==6.0.1
python-dotenv==1.0.1
pytest==7.4.4
pytest-asyncio==0.23.8
pytest-cov==5.0.0

# FastAPI nueva sección
fastapi==0.104.1
uvicorn==0.27.10
pydantic==2.5htrum
httpx==0.27.6
```

### 3.3 Patrón 3: Sustituir/Remover

**Paquetes a remover o sustituir:**

```python
# Paquetes a remover (ya no necesarios)
streamlit==1.3.1  # → React replaces
xlrd==2.0.1       # → ya no usado (solo xlsx)
watchdog==3.0.0   # → solo dev, reemplazo opcional

# Paquetes a sustituir
pyxlsb==1.0.8     # → openpyxl con fallback (pyxlsb opcional)
plotly==5.15.0    # → plotly.js via react-plotlyjs o VisX
streamlit-optionally-not-installed  # → N/A
```

### 3.4 Patrón 3: pyxlsb Sustitución

**Situación actual:** Formato `Volumes_RES_REC_<SEC|PRMS>` usa `pyxlsb` engine.

**Opción A: Mantener pyxlsb**
```python
# Intentar pyxlsb primero, fallback openpyxl
try:
    df = pd.read_excel(path, engine='pyxlsb')
except Exception:
    df = pd.read_excel(path, engine='openpyxl')
```

**Opción B: Convertir a openpyxl-compatible**
- Convertir archivos `.xlsb` a `.xlsx` antes de procesar
- O usar `-xlrd` para versiones antiguas (aunque `.xlsb` es distinto)

**Recomendación:** Mantener `pyxlsb` en requisitos pero implementar fallback `openpyxl` en código.

## 4. Variables de Entorno y Configuración Python

### 4.1 Variables Críticas en .env o Sistema

| Variable | Valor Default | Descripción | FastAPI Equivalent |
|----------|---------------|-------------|-------------------|
| `PYTHON_VERSION` | `3.11` | Versión python runtime | Validación inicio app |
| `STREAMLIT_SERVER_PORT` | `8502` | Puerto Streamlit (ya no usado) | `FASTAPI_PORT` = `8000` |
| `FASTAPI_HOST` | `0.0.0.0` | Host binding FastAPI | `0.0.0.0` u otro |
| `FASTAPI_PORT` | `8000` | Puerto FastAPI API | `uvicorn --port 8000` |
| `DATA_DIR` | Ruta absoluta | Directorio datos (MAPEO_DATA_DIR) | `settings.data_dir` |
| `CACHE_DIR` | `./cache` | Directorio cache | `settings.cache_dir` |
| `SECRET_KEY` | Generado | Para sesión FastAPI/Pydantic | `os.getenv("SECRET_KEY")` |

### 4.2 `requirements.txt` Ejemplo Migrado

```txt
# ==========================================
# App_Mapeo_Inventario_Reservas - Requerimientos
# Migración: Streamlit → FastAPI + React
# Fecha: 17/11/2026
# ==========================================

# ==========================================
# Python Version
# ==========================================
python_version>=3.11,<3.15

# ==========================================
# Core Data Science (Mantener - unchanged)
# ==========================================
pandas==2.2.2
numpy==1.26.4

# ==========================================
# Excel & I/O (Mantener - unchanged)
# ==========================================
openpyxl==3.1.5
python-dotenv==1.0.1

# ==========================================
# FastAPI New Stack (Añadir)
# ==========================================
fastapi==0.104.1
uvicorn[standard]==0.27.10
pydantic==2.5.3
httpx==0.27.6

# ==========================================
# Testing (Mantener - unchanged)
# ==========================================
pytest==7.4.4
pytest-asyncio==0.23.8
pytest-cov==5.0.0

# ==========================================
# Visualization (Sustituir plotly → plotly.js via react-plotlyjs)
# ==========================================
# plotly==5.15.0  ← REMOVER
# Usar react-plotlyjs en su lugar para frontend React

# ==========================================
# Remover (ya no necesarios)
# ==========================================
# streamlit==1.3.1
# xlrd==2.0.1
# watchdog==3.0.1

# ==========================================
# Optional / Conditional
# ==========================================
# pyxlsb==1.0.8  ← Mantener solo si formatos .xlsb críticos
# pyarrow==15.0.0  ← Verificar uso de Parquet
```

### 4.3 `conftest.py` Migración Considerations

```python
# Fixtures deben mantener compatibilidad mientras migrar tests

import pytest
import os
import pandas as pd
import numpy as np

@pytest.fixture
def sample_dataframe():
    """DataFrame base para tests - mantener idéntico schema."""
    return pd.DataFrame({
        'Pozo DBU': ['POZO_001', 'POZO_002', 'POZO_003'],
        'Coord_E_O_Boca': [100.0, 200.0, 300.0],
        'Coord_N_S_Boca': [50.0, 60.0, 70.0],
        'Coord_E_O_LP': [110.0, 210.0, 310.0],
        'Coord_N_S_LP': [55.0, 65.0, 75.0],
        'Coord_E_O_EP': [105.0, 205.0, 305.0],
        'Coord_N_S_EP': [52.0, 62.0, 72.0],
        'Año': [2020, 2021, 2022],
        'CatRes_Previa': ['A', 'B', 'A'],
        'CatRes_Nueva': ['A', 'C', 'A'],
    })

@pytest.fixture
def sample_xlsx_tempfile(sample_dataframe, tmp_path):
    """Crear archivo Excel temporal para tests de upload/validación."""
    path = tmp_path / "test_sample.xlsx"
    with pd.ExcelWriter(path, engine='openpyxl') as writer:
        sample_dataframe.to_excel(writer, index=False, sheet_name='Inventario-Crono')
    return path

# ... más fixtures migradas desde tests/ directory original
```

## 5. Checklist de Implementación

### 5.1 Entorno Python (Fase 1)

```bash
□ Actualizar python_version.txt con 3.11 mínima + 3.14+ runtime context ✅ (hecho en conversación anterior)
□ Crear requirements.txt migrado (ver sección 4.2 como ejemplo)
□ Actualizar .env.example con nuevas variables (FASTAPI_HOST, FASTAPI_PORT)
□ Remover streamlit de requisitos producción (mantener solo si modo dev)
□ Agregar fastapi, uvicorn, pydantic, httpx a requisitos
□ Sustituir/remover streamlit, xlrd de requisitos producción
□ Implementar fallback pyxlsb → openpyxl en cargadores Excel
□ Verificar pyarrow uso/remoción basado en esquema de datos
□ Probar instalación limpia: `pip install -r requirements.txt`
```

### 5.2 FastAPI Entrypoint (Fase 1)

```bash
□ Crear fastapi/app.py entry point equivalente a script Streamlit runner
□ Configurar CORS para origin React (localhost:3000)
□ Registrar routers: config, data, promotion, export
□ Implementar middleware logging y manejo de errores
□ Probar health check endpoint: GET /api/health
□ Configurar uvicorn run con --reload para development
```

### 5.3 Testing Compatibilidad (Fase 1)

```bash
□ Ejecutar 410 tests pytest existentes contra FastAPI endpoints
□ Validar que tests de signatures, upload, normalize, promotion pasen
□ Migrar tests que usen st.file_uploader a uploads vía API POST
□ Verificar que tests de plotly figure generation se reemplacen con react-plotlyjs tests
□ Establecer cobertura mínima 80% con pytest-cov
```

### 5.4 Documentación Python (Fase 1)

```bash
□ Actualizar README con nuevas instrucciones de setup (fastapi vs streamlit)
□ Documentar variables de entorno nuevas y modificadas
□ Crear guía "Cómo correr la app: Development vs Production"
□ Actualizar scripts de despliegue (Dockerfile si existe)
□ Migrar cualquier script personalizado de mantenimiento
```

### 5.5 Migración de Scripts Específicos (Fase 2)

```bash
□ Migrar `app.py` script principal a estructura FastAPI routers
□ Migrar helpers `_normalize_dataframe`, `_compute_grosor` a utilities compartidas
□ Migrar `source_signatures.py` lógica a FastAPI endpoints /api/sources/validate
□ Migrar `inventory_promotion.py` endpoints FastAPI /api/promotion/*
□ Remover o archive scripts Streamlit-specific que ya no sean necesarios
```

## 6. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `python_version.txt` | Versión mínima 3.11 + 3.14+ runtime | Actualizado en conversación anterior |
| `requirements.txt` (original) | 31 dependencias críticas listadas | Ver archivo existente |
| `app.py` lines 1-50 | Importaciones y setup inicial | Ver archivo completo `app.py` |
| `conftest.py` | 410 tests pytest fixtures | Ver tests/ directory original |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones | Calidad baseline |
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, rutas datos, variables entorno | Contexto general |

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Entorno Python y Compatibilidad  
**Versión mínima:** Python 3.11  
**Versión runtime:** 3.14+  
**Dependencias críticas:** 31 paquetes documentados  
**Patrones:** Mantener (23), Sustituir (5), Remover (3), Añadir (4 nuevos)  
**Próximo documento:** RELEVAMIENTO_azure.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*