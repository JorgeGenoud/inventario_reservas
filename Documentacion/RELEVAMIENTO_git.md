# RELEVAMIENTO: Especificación de Git Workflow y Versionamiento Streamlit → FastAPI+React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_git.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar el workflow Git, estrategia de versionamiento, ramas y colaboracion para el equipo de migración Streamlit → FastAPI + React, asegurando que el historial de cambios, backups y recuperación sean mantenidos correctamente.

## 1. Resumen Ejecutivo

La aplicación actual no tiene un workflow Git formal documentado (el checkpoint indica "no es git repo"). Este documento especifica el workflow Git que debe implementarse para la migración, las ramas estratégicas, el versionamiento de releases y las mejores prácticas para el equipo de FastAPI + React.

**Workflow Git:** Estrategia branching model basada en Git Flow adaptado  
**Ramas estratégicas:** 5 ramas principales definidas  
**Versionamiento:** Semantic Versioning 2.0.0

## 2. Estado Actual de Git en el Proyecto

### 2.1 Repositorio Actual

| Atributo | Valor | Comentario |
|----------|-------|------------|
| `Es repositorio Git` | ❌ No | `C:\proyectos\App_Mapeo_Inventario_Reservas` no es repo Git |
| `Workflow actual` | Archivos xcopy / backup manual | Sin versionamiento estructurado identificado |
| `Historial de cambios` | No documentado | 30+ docs generados en esta sesión sin control Git |
| `Ramas existentes` | Ninguna | Fresh start para migración |

**Decision:** Inicializar nuevo repositorio Git con estructura migración-ready.

### 2.2 ¿Qué Debe Versionarse?

| Elemento | Prioridad | Motivación |
|----------|-----------|------------|
| `fastapi/` directorio | CRÍTICA | Código backend nuevo |
| `src/react/` directorio | CRÍTICA | Código frontend React |
| `Documentacion/` directorio | ALTA | 15 RELEVAMIENTOS + specs |
| `requirements.txt` | ALTA | Dependencias Python |
| `Dockerfile(s)` | ALTA | Despliegue containerizado |
| `.env.example` | MEDIA | Variables de entorno |
| `python_version.txt` | BAJA | Ya versionado explícitamente |
| Archivos Excel generados | BAJA | Outputs, no source |
| cache/` directorio | BAJA | Derivado, rebuildable |

## 3. Estrategia de Branching (Git Flow Adaptado)

### 3.1 Ramas Principales

| Rama | Propósito | Protección | Flujo |
|------|-----------|------------|-------|
| `main` | Production releases Only | ❌ No push directo | `git merge` vía PR |
| `develop` | Integración continua | ❌ No push directo | Feature branches merge aquí |
| `feature/*` | Nueva funcionalidad migración | ✅ Crear desde develop | ✅ Merge a develop cuando listo |
| `release/*` | Preparación release | ✅ Crear desde develop | ✅ Merge a main + develop |
| `hotfix/*` | Corrección crítica production | ✅ Crear desde main | ✅ Merge a main + develop |

### 3.2 Convención de Nombres de Ramas

| Tipo | Ejemplo | Descripción |
|------|---------|-------------|
| Feature | `feature/nav-react` | Migración navegación Streamlit → React |
| Feature | `feature/promotion-api` | Endpoints FastAPI promoción |
| Feature | `feature/charts-react` | Componentes chart React (Plotly/VisX) |
| Release | `release/v2.0.0` | Preparación release v2.0.0 |
| Hotfix | `hotfix/critical-bug-20261117` | Corrección crítica urgente |

### 3.3 Flujo de Trabajo Completo

```mermaid
gitflow
    axis x-axis
    axis y-axis
    
    %% Feature branch
    feature/nav-react --> develop
    feature/promotion-api --> develop
    feature/charts-react --> develop
    
    %% Release branch
    develop --> release/v2.0.0
    release/v2.0.0 --> main
    release/v2.0.0 --> develop
    
    %% Hotfix branch
    main --> hotfix/critical-bug-20261117
    hotfix/critical-bug-20261117 --> main
    hotfix/critical-bug-20261117 --> develop
```

## 4. Workflow Git Recomendado

### 4.1 Pull Request Template

```markdown
# Pull Request Template (estándar)

## Descripción
Breve descripción de qué cambia y por qué.

## Tipo de cambio
- [ ] Nueva funcionalidad (feature)
- [ ] Corrección de bug
- [ ] Mejora de UI/UX
- [ ] Refactorización
- [ ] Actualización de documentación
- [ ] Test addition
- [ ] Delete code

## Lista de chequeo
- [ ] Código siguiendo conventions del proyecto
- [ ] Tests unitarios agregados/actualizados (100% coverage de regla crítica)
- [ ] Snapshot tests actualizados para componentes UI
- [ ] Actualizado RELEVAMIENTO correspondiente si aplica
- [ ] Variables de entorno actualizadas si aplica
- [ ] Performance impact considerado (<20% overhead vs baseline)
- [ ] Cross-browser testing si aplica (UI components)
- [ ] Accessibility audit passing (>90% score)

## Cambios breaking (si aplica)
- [ ] Ningún cambio breaking introducido
- O descripción de cambios breaking y migration path

## Testing
- [ ] Tests locales pasan: `pytest --cov=src`
- [ ] Tests frontend pasan: `npm test -- --watchAll`
- [ ] E2E tests pasan: `npm run e2e`
- [ ] Manual testing de scenarios críticos

## Nuevas dependencias
| Paquete | Versión | Justificación |
|---------|---------|---------------|
| | | |

## Checklist Azure (si aplica)
- [ ] No se exponen secrets en código
- [ ] Azure Key Vault references correctas
- [ ] CORS configurado para dominios permitidos
- [ ] Application Insights instrumentation añadido

## Checklist Azure (Deployment)
- [ ] Docker build testado
- [ ] uvicorn run testado localmente
- [ ] React npm run build exitosa
- [ ] Health check endpoint responde 200
```

### 4.2 Commit Message Convention

| Formato | Ejemplo | Descripción |
|---------|---------|-------------|
| `feat: login con React Nav` | `feat: navigation React component` | Nueva funcionalidad |
| `fix: SHA-256 promos cuando cambia metadata` | `fix: fingerprint validation edge cases` | Bug fix |
| `docs: actualizar RELEVAMIENTO_navegacion.md` | `docs: update RELEVAMIENTO_navegacion.md` | Documentación |
| `style: fmt tabs indentación` | `style: format tab indentation` | Estilo de código |
| `refactor: extraer useFilterState hook` | `refactor: extract useFilterState hook` | Refactorización |
| `test: agregar 37 unit tests FILTER_KEYS` | `test: add 37 unit tests FILTER_KEYS` | Tests |
| `chore: actualizar requirements.txt` | `chore: update requirements.txt` | Tareas diversas |

**Regla:** Todos los commits deben seguir formato `tipo: descripción corta ≤ 50 chars`.

### 4.3 Tag Versionamiento

| Version | Cuándo Crear | Descripción |
|---------|--------------|-------------|
| `v1.0.0` | Kickoff migration | Estructura base FastAPI + React |
| `v1.1.0` | Core components migrated | Nav, FilterPanel, MetricCard migrados |
| `v1.2.0` | API endpoints críticos | Validación, promoción, export |
| `v2.0.0` | Full migration completa | Streamlit descontinuado, 100% FastAPI+React |
| `v2.1.0` | Hotfixes post-migration | Correcciones inmediatas |

**Comandos:**
```bash
# Crear tag para release
git tag v1.2.0
git push origin v1.2.0

# Ver tags
git tag --list

# Annotated tag con mensaje
git tag -a v2.0.0 -m "Full migration Streamlit → FastAPI + React complete"
```

## 5. Estrategia de Migrating Codebase

### 5.1 Migración Fase por Fase con Git

| Fase | Branch | Acciones Git | Objetivo |
|------|--------|--------------|----------|
| **Fase 1: Fundamentación** | `feature/estructura-basica` | - Inicializar repo Git<br>- Crear estructura de carpetas<br>- Agregar requirements.txt migrado<br>- `git commit -m "feat: estructura base FastAPI+React"` | Base infrastructural |
| **Fase 2: Núcleo Mínimo** | `feature/nav-filter-react` | - Migrar <Nav>, <FilterPanel><br>- Crear endpoints FastAPI básicos<br>- `git commit -m "feat: Nav y FilterPanel React"` | UI núcleo mínimo |
| **Fase 3: API Criticals** | `feature/api-criticas` | - Implementar /api/sources/validate<br>- /api/promotion/plan + execute<br>- `/api/data/load` pipeline<br>- `git commit -m "feat: API criticals endpointos"` | Backend crítico |
| **Fase 4: Completa** | `feature/completa` | - Todos los components migrados<br>- 16 formatos export<br>- Testing suite completa<br>- `git commit -m "feat: migration completa"` | Migración 100% |

### 5.2 Git Ignore Considerations

```gitignore
# Python
__pycache__/
*.pyc
*.pyo
*.pyd
*.egg-info/
*.egg/
.pytest_cache/
.coverage
htmlcov/
.tox/
venv/
env/
ENV/

# FastAPI / Uvicorn
*.log
uwsgi.*
nginx.*

# React
node_modules/
out/
build/
*.log

# Azure
*.azureKeys
*.env.local

# Datos generados
cache/
*.xlsx (a menos que sea test data)
*.pkl
*.pkl.gz

# Office generated files
*.tmp
~$*.xlsx
```

### 5.3 Herramientas Recomendadas

```bash
# Git extensions recomendadas
git config --global alias.lg "log --color --graph --pretty=format:'%h %s%d [%an]' --all"
git config --global alias.br "branch --all"
git config --global alias.ci "commit -m"
git config --global alias.st "status"

# Pre-commit hooks (opcional pero recomendado)
pip install pre-commit
pre-commit install
# Crear .pre-commit-config.yaml con:
# - black formateo
# - ruff linting
# - pytest tests/checks
# - markdown lints
```

## 6. Checklist de Implementación Git

### 6.1 Inicializar Repositorio (Fase 0)

```bash
# Desde el directorio del proyecto
cd C:\proyectos\App_Mapeo_Inventario_Reservas

# Inicializar repo Git
git init

# Agregar .gitignore (crear archivo .gitignore primero)
# Ver sección 5.2 para contenido recomendado

# Primer commit: estructura base
git add .
git commit -m "feat: initial project structure for migration"

# Verificar status
git status
```

### 6.2 Crear Branching Structure (Fase 0)

```bash
# Crear develop branch desde main
git branch develop

# Crear feature branches Fase 1
git checkout -b feature/estructura-basica
# ... hacer commits ...
git checkout develop
git merge --no-ff feature/estructura-basica

# Crear feature branches Fase 2
git checkout -b feature/nav-filter-react
# ... hacer commits ...
git checkout develop
git merge --no-ff feature/nav-filter-react

# Continuar para todas las fases...

# Finalmente hacer release
git checkout -b release/v1.0.0 develop
git checkout main
git merge --no-ff release/v1.0.0
git checkout develop
git merge --no-ff release/v1.0.0
git tag v1.0.0
```

### 6.3 Migración de 15 RELEVAMIENTOS (Fase Continuada)

```bash
# Cada RELEVAMIENTO documentado debe tener commits asociados
# Ejemplo para RELEVAMIENTO_navegacion.md:
git add Documentacion/RELEVAMIENTO_navegacion.md
git commit -m "docs: add RELEVAMIENTO_navegacion.md navigation specification"

# Igual para todos los 17 documentos planificados
# Al final, cada documento queda versionado en el repo

# Hacer tag para cada hito major
git tag -a v1.1.0 -m "RELEVAMIENTOS navegacion + componentes + tabs migracion"
git tag -a v1.2.0 -m "RELEVAMIENTOS export + validacion + resumen completos"
git tag -a v2.0.0 -m "Full migration Streamlit → FastAPI + React complete"
```

### 6.4 Colaboración Team (Fase Continuada)

```bash
# Workflow diario
1. git checkout develop
2. git pull origin develop
3. git checkout -b feature/breve-descripcion
4. Desarrollo ...
5. git add .
6. git commit -m "tipo: descripción corta"
7. git checkout develop
8. git merge --no-ff feature/breve-descripcion
9. git push origin develop
10. Abrir Pull Request contra main para revision

# Code Review (usando PR templates de sección 4.1)
# Merge after approvals

# Daily standup git status check
git status --short
git log --oneline -5  # últimos 5 commits
```

## 7. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `CONTEXTO_Y_ESTADO.md` | Contexto general, Python 3.14.7 | Visibilidad general |
| `RELEVAMIENTO_python.md` | Dependencias, requisitos | Migración stack tecnica |
| `RELEVAMIENTO_resumen.md` | Roadmap 61 historias, 205 puntos | Plan de implementación |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest baseline | Testing context |
| `python_version.txt` | Version Python 3.11 mínima | Configuracion entorno |

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Git Workflow y Versionamiento  
**Repositorio:** Nuevo (initially not Git repo)  
**Workflow:** Git Flow adaptado (5 ramas estratégicas)  
**Versionamiento:** SemVer 2.0.0 (v1.0.0 kickoff, v2.0.0 full migration)  
**Branches:** main, develop, feature/*, release/*, hotfix/*  
**Próximo documento:** RELEVAMIENTO_rendimiento.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*