# RELEVAMIENTO: Integraciones Externas y Entorno

**Fecha:** 16/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_integracion.md  
**Prioridad:** Baja  
**Estado:** ✅ Generado

---

## 1. Resumen Ejecutivo

Este documento especifica las integraciones externas y el entorno del sistema actual de Streamlit y su equivalente propuesto en FastAPI + React. Incluye integración con Azure DevOps, control de Git, configuración de Python y consideraciones de despliegue. Este documento define los puntos de integración y las APIs propuestas para el nuevo sistema.

**Integraciones identificadas:** Azure DevOps, Git, Python environment  
**Entorno:** Windows, OneDrive, local deployment  
**Impacto:** Baja - Integraciones externas y despliegue

---

## 1. Integración con Azure DevOps

### 1.1 Recursos Mapeados

| Recurso | ID | Tipo | Estado (22/10/2026) | Propósito |
|---------|----|------|---------------------|-----------|
| **Épica** | 356065 | Épica | `New` | Revamping App Reservas |
| **Task 356105** | Task | `To Do` | Gestión y comparación de escenarios preliminares |
| **Task 356118** | Task | `To Do` | Gobierno de acceso y evolución colaborativa |
| **Task 356079** | Task | `To Do` | Ingesta centralizada y persistencia de inventarios |
| **Task 356066** | Task | `To Do` | Centralización y despliegue productivo de App Reservas |
| **Task 356092** | Task | `To Do` | Visualización consolidada y consulta de información |

### 1.2 Endpoints API Propuestos

```
GET /api/azure/epics - Listar épicos disponibles
GET /api/azure/epics/{id} - Obtener épica con sus hijos
GET /api/azure/workitems - Listar work items con filtros
GET /api/azure/workitems/{id} - Obtener work item detail
POST /api/azure/workitems - Crear/actualizar work item
```

### 1.2.1 Ejemplo de Response GET /api/azure/epics

```json
{
  "epics": [
    {
      "id": 356065,
      "title": "Revamping App Reservas",
      "state": "New",
      "children": [
        {"id": 356105, "title": "Gestión y comparación de escenarios preliminares", "state": "To Do"},
        {"id": 356118, "title": "Gobierno de acceso y evolución colaborativa", "state": "To Do"},
        {"id": 356079, "title": "Ingesta centralizada y persistencia de inventarios", "state": "To Do"},
        {"id": 356066, "title": "Centralización y despliegue productivo de App Reservas", "state": "To Do"},
        {"id": 356092, "title": "Visualización consolidada y consulta de información de Reservas", "state": "To Do"}
      ]
    }
  ]
}
```

---

## 2. Control de Git y Flujo de Trabajo

### 2.1 Ramas Actuales

| Nombre | Propósito | Estado | Notas |
|--------|-----------|--------|-------|
| `main` | Rama principal | Activa | Código producción, revisado |
| `backup/pre-revamping-2026-10-20` | Respaldo inicial | No trabajar | "No crear commits en esta rama" |
| `feature/356065-revamping` | Rama de trabajo actual | Activa | Epic 356065 development |

### 2.2 Commit de Modularización

| Commit | Descripción | Impacto |
|--------|-----------|---------|
| `c9727c9` | "Modularize app sections and PA dashboard" | Redujo `app.py` de 25,992 a 22,982 líneas |

### 2.3 .gitignore Políticas

| Patrones excluidos | Justificación |
|--------------------|---------------|
| `01-Inventarios/` | Datos de negocio, no versionados |
| `02-Agrupa Pozos/` | Datos de negocio, no versionados |
| `03-RES-REC/` | Datos de negocio, no versionados |
| `04-Poligonos KMZ/` | Datos de negocio, no versionados |
| `05-PA/` | Datos de negocio, no versionados |
| `.cache_mapa_inventario/` | Caché derivada, regenerable |
| `*.pkl` | Caché local, no versionar |
| `.venv/` | Entorno virtual, configuración local |

### 2.3 Flujo de Trabajo Recomendado

```
feature/356065-revamping
    |
    v
    after PR review
    |
    v
    main (production)
```

---

## 3. Integración FastAPI + React

### 3.1 Endpoints API Principales

| Endpoint | Método | Descripción |
|----------|--------|-----------|
| `GET /api/config` | Obtener configuración completa |
| `GET /api/path/config` | Obtener rutas de datos |
| `GET /api/azure/epics` | Listar épicas y work items |
| `GET /api/inventory/load` | Cargar inventario normalizado |
| `POST /api/eur/calculate` | Calcular escenarios EUR |
| `POST /api/resrec/volumes` | Calcular volúmenes RES-REC |
| `GET /api/health` | Health check + fingerprint validation |

### 3.2 Integración React

```javascript
// Uso de las APIs en React
const useAppData = () => {
  const [config, setConfig] = useState({});
  const [paths, setPaths] = useState({});
  const [epics, setEpics] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  
  useEffect(() => {
    Promise.all([
      fetch("/api/config").then(r => r.json()).then(setConfig),
      fetch("/api/path/config").then(r => r.json()).then(setPaths),
      fetch("/api/azure/epics").then(r => r.json()).then(setEpics),
    ]).finally(() => setIsLoading(false));
  }, []);
  
  return { config, paths, epics, isLoading };
};
```

---

## 3. Despliegue y Entorno

### 3.1 Requisitos de Despliegue

| Componente | Requisito | Comentario |
|------------|-----------|------------|
| **Python** | 3.11+ | Versión mínima recomendada |
| **FastAPI** | Ultraplateado | `pip install fastapi uvicorn` |
| **Node.js** | 16+ | Para aplicación React |
| **React** | 18.2.0 | Versión compatible con MUI |
| **Puertos** | 8502 (Streamlit legacy), configurable FastAPI | `127.0.0.1:8502` es el actual |
| **CORS** | Configurar para desarrollo | `allow_origins` para React dev server |

### 3.2 Script de Despliegue

```bash
# Backend FastAPI
cd backend
uvicorn app:app --host 127.0.0.1 --port 8000

# Frontend React
cd frontend
npm start  # o: npm run dev

# O usar el script unificado del proyecto
uvicorn app:app --host 127.0.0.1 --port 8502  # legado
```

---

## 4. Evidencia y Referencias

| Referencia | Descripción | Detalle |
|------------|-------------|---------|
| `CONTEXTO_Y_ESTADO.md` | Entorno Windows, OneDrive, Python 3.14.7 | Configuración general |
| `Resumen_trabajo_2026-10-23.md` | 3 ramas Git, commit c9727c9 | Estado actual |
| `definicion_proceso_negocio.md` | Integraciones externas, despliegue | Alineación |
| `app.py` | Referencias Azure Boards, Git | Código fuente |

---

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 16/11/2026  
**Propósito:** Integraciones externas React/FastAPI migración Streamlit  
**Integraciones:** Azure DevOps (épica 356065 + 5 tasks), Git (3 ramas), Python 3.11+  
**Endpoints propuestos:** GET /api/config, /api/path/config, /api/azure/epics, /api/inventory/load  
**Entorno:** Windows, OneDrive, despliegue local 127.0.0.1:8502  
**Próximo documento:** (cierre de lista)

---
*Relevamiento generado automáticamente. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Incluye Azure DevOps épica 356065 + 5 tasks, 3 ramas Git identificadas, commit c9727c9 modularización, FastAPI endpoints propuestos, y configuración de despliegue.*