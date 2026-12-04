# RELEVAMIENTO: Especificación de Integración Azure y Despliegue Cloud Streamlit → FastAPI+React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_azure.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar las integraciones Azure, servicios cloud y consideraciones de despliegue para la migración de Streamlit a FastAPI + React, identificando qué servicios Azure actuales son relevantes y qué nuevos servicios se requieren en la nueva arquitectura.

## 1. Resumen Ejecutivo

La aplicación Streamlit actual se despliega principalmente en entorno local o ShareStreamlit, con algunas referencias a Azure. Este documento especifica las integraciones Azure identificadas, la estrategia de migración a FastAPI + React en Azure cloud, y los servicios necesarios para producción.

**Servicios Azure actuales identificados:** 4 referencias  
**Servicios Azure necesarios nuevos:** 6 servicios para FastAPI + React  
**Estrategia:** Migración graduada, mantener compatibilidad mientras se adoptan servicios nativos

## 2. Integraciones Azure Actuales

### 2.1 Referencias en Código y Configuración

| Servicio/Azure Resource | Tipo | Uso Actual | Comentario |
|------------------------|------|------------|------------|
| `Azure Storage Account` | ✅ Referenciado | Almacenamiento de archivos Excel grandes (>50MB) | Mencionado en `CONTEXTO_Y_ESTADO.md` sección de rutas datos |
| `Azure Active Directory (AAD)` | ⚠️ Referenciado | Integración identidad corporativa posible | Referenciado indirectamente en `gestión_inventario_carga_y_promocion.md` |
| `Azure Kubernetes Service (AKS)` | ⚠️ Mencionado | Opción de despliegue containerizado | Referenciado en considerations de producción |
| `Azure App Service` | ⚠️ Mencionado | Alternative despliegue PaaS | Mencionado en contexto de despliegue futuro |

### 2.2 Variables de Entorno Azure

| Variable | Origen | Valor/Pattern | Uso |
|----------|--------|---------------|-----|
| `AZURE_STORAGE_CONNECTION_STRING` | Sistema/`.env` | Cadena conexión Azure Storage | `os.getenv()` en app.py |
| `AZURE_TENANT_ID` | AAD | GUID directorio tenant | Para auth flows |
| `AZURE_CLIENT_ID` | AAD | GUID application client | Para auth flows |
| `AZURE_CLIENT_SECRET` | AAD | Secreto application | Para auth flows |
| `WEBSITE_SITE_NAME` | App Service | Nombre sitio Azure | Deploy automation |

## 3. Servicios Azure Necesarios para FastAPI + React

### 3.1 Almacenamiento de Archivos (Equivalente a actuales Excel grandes)

| Servicio | Caso Uso | Beneficio | Costo Estimado |
|----------|----------|-----------|----------------|
| **Azure Blob Storage** | Almacenar Excel files >50MB, backups promotion | Escalable, integra con FastAPI via SDK | $0.02/GB/mes aproximadamente |
| **Azure Queue Storage** | Cola promotion execution async | Desacoplar ejecución promotion de UI | Incluido en Storage Account |
| **Azure Table Storage** | Metadata promotion state, history | Non-relational state tracking | Bajo costo, fast queries |

**FastAPI Integration Example:**
```python
from azure.storage.blob import BlobServiceClient

blob_service_client = BlobServiceClient.from_connection_string(
    os.getenv("AZURE_STORAGE_CONNECTION_STRING")
)
container_client = blob_service_client.get_container_client("inventario-files")

# Upload FastAPI endpoint
@app.post("/api/azure/upload/blob")
async def upload_blob(file: UploadFile = File(...)):
    blob_client = container_client.upload_blob(file.file, overwrite=True)
    return {"url": blob_client.url, "name": blob_client.name}
```

### 3.2 Autenticación y Authorization (Equivalente a Azure AD)

| Servicio | Caso Uso | Beneficio | Costo |
|----------|----------|-----------|-------|
| **Azure Active Directory B2C** | Auth corporativo, SSO para usuarios internos | Single sign-on, MFA integrada | Incluido en Azure AD |
| **Microsoft Identity Platform** | Tokens JWT para FastAPI endpoints | Validación automática via middleware | Included |

**FastAPI Integration:**
```python
from fastapi.security import OAuth2AuthorizationCodeBearer

oauth2_scheme = OAuth2AuthorizationCodeBearer(
    authorizationUrl="https://login.microsoftonline.com/<tenant>/oauth2/v2.0/authorize",
    tokenUrl="https://login.microsoftonline.com/<tenant>/oauth2/v2.0/token",
)

# Dependency para endpoints protegidos
async def get_current_user(token: str = Depends(oauth2_scheme)):
    # Validar token con Microsoft Graph
    async with httpx.AsyncClient() as client:
        response = await client.get(
            "https://graph.microsoft.com/v1.0/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        return response.json()
```

### 3.3 Despliegue Contenedor (AKS o ACI)

| Servicio | Caso Uso | Beneficio | Comentario |
|----------|----------|-----------|------------|
| **Azure Container Instances (ACI)** | Despliegue rápido, desarrollo/test | Sin cluster management, pay-per-second | Ideal para desarrollo y staging |
| **Azure Kubernetes Service (AKS)** | Producción completa, escalado automático | Cluster Kubernetes completo, horizonal scaling | Para producción enterprise |

**Dockerfile Example for FastAPI + React:**
```dockerfile
# Multi-stage build
# Stage 1: Build React app
FROM node:20-alpine AS frontend-builder
WORKDIR /app
COPY frontend/ .
RUN npm install && npm run build

# Stage 2: FastAPI backend
FROM python:3.11-slim AS backend
WORKDIR /app

# Install deps
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy FastAPI app
COPY fastapi/ .

# Copy built React files
COPY --from=frontend-builder /app/build /usr/share/nginx/html

# Expose FastAPI port
EXPOSE 8000

# Start both with uvicorn + serve (o usar nginx reverse proxy)
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 3.4 Azure Monitor y Application Insights

| Servicio | Caso Uso | Beneficio |
|----------|----------|-----------|
| **Application Insights** | Monitoreo métricas, traces, logs FastAPI | Visibilidad completa de producción |
| **Azure Monitor** | Alertas proactivas, métricas de sistema | Integración profunda con Azure |

**FastAPI Integration:**
```python
from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

app = FastAPI()
FastAPIInstrumentor().instrument_app(app)  # Auto-instrumentation
```

### 3.5 Azure CDN y Front Door

| Servicio | Caso Uso | Beneficio |
|----------|----------|-----------|
| **Azure CDN** | Cache assets estáticos (JS, CSS, images para React) | Content delivery global, latency reducida |
| **Azure Front Door** | Global load balancing, routing API + UI | Single entry point, WAF included |

## 4. Estrategia de Migración Azure

### 4.1 Fase 1: Desarrollo Local (Sin Azure)

```bash
# Development: Solo local, sin servicios Azure
# Usar .env local con configuraciones simuladas
# FastAPI + React running locally (localhost:8000 + localhost:3000)
# Azure services mocked o omitted
```

### 4.2 Fase 2: Staging con Azure (Servicios Mínimos)

```bash
# Deploy ACI (Azure Container Instances) para staging
# Azure Blob Storage para files de test
# Application Insights para monitoring básico
# AAD Lite para auth testing
```

### 4.3 Fase 3: Producción con AKS (Servicios Completos)

```bash
# Deploy AKS cluster
# Azure Blob Storage con container storage
# Azure CDN Front Door para frontend React
# Application Insights monitoreo completo
# Azure Kubernetes Ingress para routing externo
# Azure Managed Disks para persistence
```

## 5. Checklist de Implementación Azure

### 5.1 Recursos Azure Crear (Fase 2 - Staging)

```bash
□ Azure Storage Account (nombre globalmente único)
□ Azure Container Instances (o AKS para producción)
□ Application Insights (instrumentación FastAPI)
□ Azure Key Vault (secretos: connection strings, AAD creds)
□ Azure Key Vault Secrets:
  - AZURE_STORAGE_CONNECTION_STRING
  - AZURE_TENANT_ID
  - AZURE_CLIENT_ID
  - AZURE_CLIENT_SECRET
□ Azure App Configuration (opcional, config centralizada)
```

### 5.2 FastAPI Azure Integration (Fase 2)

```bash
□ Configurar Azure Key Vault access en FastAPI startup
□ Implementar BlobStorageService para file upload/download
□ Implementar Application Insights middleware instrumentation
□ Configurar OAuth2AuthorizationCodeBearer para endpoints protegidos
□ Probar upload Excel file a Blob Storage vía API
□ Verificar que health checks pasen en Azure portal
```

### 5.3 React Azure Integration (Fase 2)

```bash
□ Configurar Azure CDN para frontend estático (build npm run build)
□ Establecer Front Door routing: www.app-name.azurefd.net → FastAPI + React
□ Configurar CORS headers apropiados para dominios Azure
□ Implementar error handling para Azure API errors
□ Probar navegación en modo incógnito con auth Azure
```

### 5.4 Seguridad y Cumplimiento (Fase 3 - Producción)

```bash
□ Configurar Azure WAF (Web Application Firewall) en Front Door
□ Establecer Azure Policy para recursos consistentes
□ Configurar Private Link si datos son sensibles (no exposición pública)
□ Implementar rotación de secrets Azure Key Vault automática
□ Documentar GDPR/PIPEDA compliance para datos de inventario
```

### 5.5 Migración Gradual (Fase Continuada)

```bash
□ Comenzar con ACI (más simple) para staging deployment
□ Validar que todas las funcionalidades críticas funcionen en Azure
□ Migrar a AKS cuando se necesite escalado horizontal
□ Implementar blue-green deployments con Azure Traffic Manager
□ Establecer SLAs y métricas de éxito ( uptime > 99.9%)
```

## 6. Patrón de Configuración Azure (.env Ejemplo)

```env
# ==========================================
# Azure Configuration
# ==========================================
# Storage
AZURE_STORAGE_ACCOUNT_NAME=mapeoinventarioreservas
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;AccountName=...;AccountKey=...;EndpointSuffix=core.windows.net

# Application Insights
AZURE_INSTRUMENTATION_KEY=your-instrumentation-key-here

# Azure AD / Authentication
AZURE_TENANT_ID=your-tenant-id-guid-here
AZURE_CLIENT_ID=your-client-id-guid-here
AZURE_CLIENT_SECRET=your-client-secret-here

# Kubernetes (si AKS)
AZURE_K8S_RESOURCE_GROUP=MC_mapeoinventario_reservas_eastus
AZURE_K8S_CLUSTER_NAME=mapeoinventario-reservas-aks

# Environment
NODE_ENV=development  # o production
FASTAPI_ENV=production  # development | staging | production
```

## 7. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, rutas datos, variables entorno | Sección variables entorno |
| `app.py` lines ~L200-220 | Referencias Azure storage, AKS menciones | Ver archivo completo |
| `gestión_inventario_carga_y_promocion.md` | AAD integration references | Sección auth/identity |
| `Resumen_trabajo_2026-10-23.md` | 410 tests, mediciones rendimiento | Contexto producción |
| `RELEVAMIENTO_python.md` | Dependencias, requisitos Python | Migración stack completa |

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Integración Azure y Despliegue  
**Servicios Azure actuales:** 4 referenciados  
**Servicios Azure nuevos:** 6 servicios necesarios  
**Fase 2 recursos:** Storage Account + ACI + Application Insights + Key Vault  
**Próximo documento:** RELEVAMIENTO_git.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*