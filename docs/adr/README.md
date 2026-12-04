# Índice Maestro de Architecture Decision Records (ADRs) — `new_mapeo`

**Actualizado:** 04/12/2026 — Catálogo completo (**38 ADRs**, `ADR-001` a `ADR-038`)
centralizado y versionado en Git dentro de `docs/adr/`.

| ID | Título | Estado |
|---|---|---|
| [ADR-001](ADR-001-arquitectura-hexagonal-ports-adapters.md) | Arquitectura Hexagonal (Ports & Adapters) como Paradigma de Diseño | `ACCEPTED / IMPLEMENTED` |
| [ADR-002](ADR-002-motor-vectorial-polars.md) | Motor de Cómputo Vectorial Polars + DuckDB (Reemplazo de Pandas) | `ACCEPTED / IMPLEMENTED` |
| [ADR-003](ADR-003-cache-multinivel-parquet.md) | Caché Multinivel: L1 RAM + L2 Apache Parquet (zstd) con firma SHA-256 | `ACCEPTED / IMPLEMENTED` |
| [ADR-004](ADR-004-modelo-relacional-der-v1-mariadb.md) | Modelo Relacional Portable Dual-DBMS (`DER_v1` en Castellano, `v15`, 19 tablas) | `ACCEPTED / IMPLEMENTED` |
| [ADR-005](ADR-005-exportacion-streaming-excel.md) | Exportación Streaming en Memoria con XlsxWriter + BytesIO + StreamingResponse | `ACCEPTED / IMPLEMENTED` |
| [ADR-006](ADR-006-promocion-acid-draft-actual-historico.md) | Ciclo de Vida `DRAFT` / `ACTUAL` / `HISTORICO` por `(anio_actual, q_actual)` y Maestros Globales | `ACCEPTED / IMPLEMENTED` |
| [ADR-007](ADR-007-entidades-inmutables-value-objects.md) | Separación Estricta de Dominio: Entidades Inmutables y Value Objects | `ACCEPTED / IMPLEMENTED` |
| [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md) | Frontend React: Mapa Isotrópico 1:1 con Pan/Zoom O(1) en SVG Nativo | `ACCEPTED / IMPLEMENTED` |
| [ADR-009](ADR-009-frontend-estado-global-draft-applied.md) | Separación Estricta Estado Global React: `draftFilters` vs. `appliedFilters` + Wizard Promoción | `ACCEPTED / IMPLEMENTED` |
| [ADR-010](ADR-010-pipeline-7-etapas-inventario.md) | Pipeline de Datos 7 Etapas con Trazabilidad Completa (Archivo → Maestro Unificado) | `ACCEPTED / IMPLEMENTED` |
| [ADR-011](ADR-011-cruces-maestros-6-joins.md) | Cruces de Maestros: 6 Joins con Llaves Compuestas y Fallbacks Explícitos | `ACCEPTED / IMPLEMENTED` |
| [ADR-012](ADR-012-motores-analiticos-8-servicios.md) | Motores Analíticos: 8 Servicios de Dominio con Specification + Composite (QA/QC) | `ACCEPTED / IMPLEMENTED` |
| [ADR-013](ADR-013-exportacion-animacion-binaria.md) | Exportación Binaria de Animación: Pillow + PPTX + ZIP en Memoria | `ACCEPTED / IMPLEMENTED` |
| [ADR-014](ADR-014-lectura-nativa-xlsb.md) | Lectura Nativa de Excel Binario `.xlsb` con `pyxlsb` (RES-REC) | `ACCEPTED / IMPLEMENTED` |
| [ADR-015](ADR-015-crs-gauss-kruger.md) | Proyección Gauss-Krüger Faja 2 (EPSG:22182) como CRS Unificado del Proyecto | `ACCEPTED / IMPLEMENTED` |
| [ADR-016](ADR-016-selector-2x2-control-vista.md) | Selector 2×2 (Marco × Categoría × Color × Etiqueta) como Control de Vista Central | `ACCEPTED / IMPLEMENTED` |
| [ADR-017](ADR-017-estrategia-migracion-incremental.md) | Estrategia de Migración Incremental (Fase 0→3) sin Big Bang | `ACCEPTED / IMPLEMENTED` |
| [ADR-018](ADR-018-17-filtros-multivalor-dinamicos.md) | 17 Filtros Multi-Valor con Opciones Dinámicas desde Base de Datos | `ACCEPTED / IMPLEMENTED` |
| [ADR-019](ADR-019-versionado-historico-independiente.md) | Versionado Histórico Independiente por Dominio Periódico (DBMS Agnóstico) | `ACCEPTED / IMPLEMENTED` |
| [ADR-020](ADR-020-kpis-exactos-streamlit.md) | KPIs Exactos del Layout Streamlit: 4 Métricas con Mediana de Long por Pozo Único | `ACCEPTED / IMPLEMENTED` |
| [ADR-021](ADR-021-despliegue-local-desarrollo.md) | Despliegue Local: FastAPI (`:8000`) + Dual-DBMS + Dual-Frontend Vite (`:5174` / `:5173`) | `ACCEPTED / IMPLEMENTED` |
| [ADR-022](ADR-022-decisiones-infraestructura-deferred.md) | Decisiones de Infraestructura Pendientes (`Deferred`) y Estado de Resolución | `ACCEPTED / IMPLEMENTED` |
| [ADR-023](ADR-023-estrategia-validacion-ingesta-calidad-qaqc-polars.md) | Estrategia de Validación de Ingesta (Nivel 1) y Calidad QA/QC (Nivel 2) con Polars | `ACCEPTED / IMPLEMENTED` |
| [ADR-024](ADR-024-configuracion-global-app-config-singleton-document-storage.md) | Configuración Global `App_config` (Singleton RAM + JSON Cero-DDL Dual-DBMS) | `ACCEPTED / IMPLEMENTED` |
| [ADR-025](ADR-025-rollover-trimestral-q-actual-draft-actual-historico.md) | Rollover Trimestral Irreversible (`(anio_actual, q_actual)`, `Q4 → Q1` +1 año, Dual-DBMS) | `ACCEPTED / IMPLEMENTED` |
| [ADR-026](ADR-026-construccion-segura-urls-bd-url-create.md) | Construcción Segura de URLs y Contraseñas de BD mediante `SqlAlchemyUrlBuilder` (`URL.create`) | `ACCEPTED / IMPLEMENTED` |
| [ADR-027](ADR-027-persistencia-dual-dbms-mariadb-sqlserver.md) | Persistencia Dual-DBMS Nativa (MariaDB + SQL Server) con Tipos Portables y `v10..v15` | `ACCEPTED / IMPLEMENTED` |
| [ADR-028](ADR-028-ingesta-asincrona-sse-y-dual-frontend.md) | Ingesta Asíncrona No Bloqueante (`202` + SSE) y Arquitectura Dual-Frontend (`mapeo-frontend` + `loader`) | `ACCEPTED / IMPLEMENTED` |
| [ADR-029](ADR-029-modo-draft-operativo-y-aislamiento-estricto.md) | Modo `DRAFT` Operativo de Punta a Punta (`q_actual + 1` y Switch Global Estricto) | `ACCEPTED / IMPLEMENTED` |
| [ADR-030](ADR-030-deduplicacion-sha256-y-volumenes-tecnicos-preagregados.md) | Deduplicación Idempotente por SHA-256 y Volúmenes Técnicos Preagregados (`v10`) | `ACCEPTED / IMPLEMENTED`* |
| [ADR-031](ADR-031-bypass-proxy-noproxy-y-tls-en-backend-wheels.md) | Bypass de Proxy (`NO_PROXY`) en Proceso Python y Configuración TLS/HTTPS Compatible con Wheels | `ACCEPTED / IMPLEMENTED` |
| [ADR-032](ADR-032-resiliencia-http-hexagonal-y-conectividad-frontend.md) | Resiliencia HTTP Hexagonal, Códigos Estándar y Conectividad Desacoplada en Frontend | `ACCEPTED / IMPLEMENTED` |
| [ADR-033](ADR-033-paridad-arranque-mapas-kmz-y-limites-react-streamlit.md) | Paridad de Arranque, Renderizado KMZ con Huecos, Reproyección y Universo Sin Corte | `ACCEPTED / IMPLEMENTED` |
| [ADR-034](ADR-034-ingesta-multigeometry-linestring-y-render-fluidos-kmz.md) | Extracción Completa `MultiGeometry` (`LineString`) y Paridad de Fluidos KMZ | `ACCEPTED / IMPLEMENTED` |
| [ADR-035](ADR-035-paridad-actividad-por-ano-oil-gas-y-detalle-categoria.md) | Paridad 1:1 de Actividad por Año (Oil / Gas) y Tablas de Detalle por Categoría | `ACCEPTED / IMPLEMENTED` |
| [ADR-036](ADR-036-paridad-resumen-clasificacion-sec-prms.md) | Paridad 1:1 del Resumen de Clasificación de Pozos SEC / PRMS | `ACCEPTED / IMPLEMENTED` |
| [ADR-037](ADR-037-optimizacion-transporte-http-concurrencia-y-cache-backend.md) | Optimización de Transporte HTTP, Concurrencia y Caché Hexagonal en Backend | `ACCEPTED / IMPLEMENTED` |
| [ADR-038](ADR-038-optimizacion-renderizado-svg-red-cache-y-bundle-frontend.md) | Optimización de Renderizado SVG, Caché HTTP Hexagonal y Bundle en Frontend | `ACCEPTED / IMPLEMENTED` |

*\* `ADR-030`: Volúmenes Técnicos y tablas `v10` están activos en producción local; `Sha256DeduplicationService` está implementado y probado al 100 %, pendiente de cableado en el router de ingesta.*
