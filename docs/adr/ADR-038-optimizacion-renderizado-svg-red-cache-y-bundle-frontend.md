# ADR-038 — Optimización de Renderizado SVG, Caché HTTP Hexagonal y Bundle en Frontend

- **Estado:** `ACCEPTED / IMPLEMENTED` — Actualizado: `2026-12-04`
- **Relacionado con:** [ADR-008](ADR-008-frontend-mapa-isotropico-svg.md),
  [ADR-009](ADR-009-frontend-estado-global-draft-applied.md),
  [ADR-018](ADR-018-17-filtros-multivalor-dinamicos.md),
  [ADR-028](ADR-028-ingesta-asincrona-sse-y-dual-frontend.md),
  [ADR-032](ADR-032-resiliencia-http-hexagonal-y-conectividad-frontend.md)
- **Previene:** re-renders masivos de miles de nodos SVG en cada píxel del mouse (`onMouseMove`), re-renders globales
  de toda la aplicación cada 30 s por el monitor de conectividad, waterfalls de 10 requests simultáneos en arranque,
  tráfico redundante al alternar pestañas, cálculo O(17 × N × F) en filtros dinámicos y chunks monolíticos de ~950 kB.

## Contexto

La auditoría del frontend (`@mapeo/analytics-web`, `@mapeo/loader-web` y `@mapeo/shared`) identificó cinco cuellos de
botella principales:
1. `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx` ejecutaban `setState` en cada `onMouseMove`, forzando la
   reconciliación de miles de nodos SVG sin `React.memo`.
2. `App.tsx` (934 líneas) suscribía `useBackendConnectivity` en la raíz; cada 30 s se emitía un nuevo snapshot que
   re-renderizaba toda la interfaz.
3. En arranque se disparaban 10 requests simultáneos (saturando las 6 conexiones HTTP/1.1 del navegador), bloqueando el
   mapa en `Promise.all` con `getWellEurGorAnalytics`, sin caché/deduplicación de consultas repetidas y con un delay
   artificial de 250 ms.
4. `computeAllDynamicFilterOptions` recorría 17 veces todos los pozos usando `Array.includes()`, y `Expander` mantenía
   montado el DOM de paneles colapsados.
5. `vite.config.ts` no dividía chunks de vendor (`manualChunks`) y `App.tsx` importaba las 4 pestañas de forma eager.

## Decisión

1. **Renderizado SVG sin `setState` por píxel (`interfaces/ui`):**
   - Posicionar tooltips de hover en `InteractiveWellMap.tsx` y `ContinuousGeoMap.tsx` mediante `ref` directo al DOM
     (`style.left` / `style.top`), limitando `setState` solo a cambios de pozo activo (`onMouseEnter`/`onMouseLeave`).
   - Memoizar capas estáticas SVG con `useMemo` / `React.memo` para aislarlas del estado de hover.
2. **Aislamiento de conectividad y descomposición SRP (`@mapeo/shared` + apps):**
   - Evitar en `BackendConnectivityMonitor` emitir notificaciones redundantes cuando no cambian `status`,
     `databaseConnected`, `httpStatus` ni `reason`.
   - Encapsular `useBackendConnectivity` en un componente hoja `<HeaderBackendStatus />` en ambas apps y memoizar
     `Sidebar` y pestañas principales con `React.memo`.
3. **Caché y deduplicación HTTP vía Decorator sobre `HttpTransportPort` (Hexagonal + OCP/LSP):**
   - Implementar `CachedReadHttpTransportDecorator` en `@mapeo/shared/infrastructure/http/` envolviendo el transporte
     HTTP: deduplica promesas en vuelo, cachea lecturas analíticas idempotentes con TTL/LRU e invalida explícitamente
     en refrescos o finalización de ingestas.
   - Desacoplar `getWellEurGorAnalytics` del `Promise.all` crítico de `App.tsx`, eliminar el `setTimeout(250)`, evitar
     fetches duplicados en capas KMZ de incertidumbre y aplicar throttle en `AppConfigContext`.
4. **Filtros O(N), DOM diferido y Code Splitting (`domain/` + Vite):**
   - Optimizar `computeAllDynamicFilterOptions` a una sola pasada O(N) con `Set<string>` y conteo de fallos por
     dimensión.
   - Habilitar `unmountOnExit` en `Expander` (`StreamlitWidgets.tsx`) y usar `Math.round(v * 10) / 10` en
     `mastersMappers.ts`.
   - Cargar `PozosTipoTab`, `ResRecTab` y `TecnicosTab` con `React.lazy` + `Suspense`, y configurar `manualChunks`
     (`vendor-react`, `vendor-mui`) en ambos `vite.config.ts`.

## Consecuencias

- **Pro:** Interacción fluida a 60 FPS en mapas, 0 re-renders periódicos en raíz, arranque sustancialmente más rápido,
  0 requests duplicados al cambiar de pestaña y caché HTTP de largo plazo para vendors React/MUI.
- **Con:** Las pestañas secundarias descargan un pequeño chunk la primera vez que se abren (mitigado por `<Suspense>`
  y carga instantánea posterior desde caché del navegador).

## Trazabilidad en Código

- `docs/specs/SPEC-016-optimizacion-rendimiento-integral-hexagonal-solid.md`
- `docs/planes/PLAN-optimizacion-rendimiento-integral.md`
- `frontend/packages/shared/src/infrastructure/http/CachedReadHttpTransportDecorator.ts`
- `frontend/packages/shared/src/application/services/BackendConnectivityMonitor.ts`
- `frontend/packages/shared/src/components/ui/StreamlitWidgets.tsx`
- `frontend/mapeo-frontend/src/api/httpClient.ts`
- `frontend/mapeo-frontend/src/App.tsx`
- `frontend/mapeo-frontend/src/application/context/AppConfigContext.tsx`
- `frontend/mapeo-frontend/src/domain/selectorAndFilters.ts`
- `frontend/mapeo-frontend/src/api/mastersMappers.ts`
- `frontend/mapeo-frontend/src/components/map/InteractiveWellMap.tsx`
- `frontend/mapeo-frontend/src/components/map/ContinuousGeoMap.tsx`
- `frontend/mapeo-frontend/vite.config.ts`
- `frontend/loader/vite.config.ts`
- `frontend/loader/src/App.tsx`
