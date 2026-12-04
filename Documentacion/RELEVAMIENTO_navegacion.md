# RELEVAMIENTO: Especificación de Navegación y Routing Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_navegacion.md  
**Autor:** Analista de Negocios  
**Propósito:** Mapear el comportamiento de navegación actual para su traducción exacta a React Router/Nav component

---

## 1. Resumen Ejecutivo

La aplicación Streamlit actual gestiona la navegación mediante dos mecanismos principales:

1. **`st.segmented_control`** — Control principal con 5 opciones para seleccionar la sección del tablero
2. **`st.tabs(on_change="rerun")`** — Subpestañas dentro de la sección Mapeo (4 subpestañas: Mapa, Gun Barrel, Mapas EUR, Datos)

Este documento especifica el comportamiento de ambos mecanismos, los guards de navegación, el estado stale y el mapeo a React Router.

---

## 2. Matriz de Mapeo de Navegación

### 2.1 `st.segmented_control` (Secciones Principales)

| Estado Streamlit | Descripción | Componente React Equivalente | Comentarios |
|------------------|-------------|-----------------------------|-------------|
| `section="Cargar versión"` | Pestaña de carga de archivos Excel históricos | `<NavItem>` "Cargar" | Estado persistente en `useNavigationState` |
| `section="Convertir en ACTUAL"` | Pestaña de promoción de versión histórica a ACTUAL | `<NavItem>` "Promover" | Valida que no haya promoción pendiente |
| `section="Historial"` | Consulta de promociones previas y versiones históricas | `<NavItem>` "Historial" | Lista las promociones registradas |
| `section="Gestión de Inventario"** | *(dependiendo de configuración)* | `<NavItem>` "Inventario" | *Ver sección 3.3* |
| `section="Diagnóstico performance"** | *(mostrado ocasionalmente)* | `<NavItem>` "Diagnóstico" | *Ver sección 4.2* |

**Navegación principal:**
```
┌─────────────┐
│ segmented_control │
│ 5 opciones      │
└─────────────┘
```

**Reglas de navegación:**
- `on_change="rerun"` → La selección dispara un rerun completo del script
- **Bloqueo visual** durante rerun: Se muestra indicador "Actualizando tablero..." (ver `RELEVAMIENTO_estado_sesion.md` línea 528-595)
- **Indicador stale**: Se oculta contenido anterior durante la transición (estilo CSS en `app.py` línea 498-504)

### 2.2 `st.tabs(on_change="rerun")` (Subpestañas dentro de Mapeo)

La sección **Mapeo** usa tabs con comportamiento condicional:

| Subpestaña | Condición de renderizado | Componente React Equivalente | Comentarios |
|------------|-------------------------|-----------------------------|-------------|
| **Mapa** | `tab.open` = true o sección activa | `<MapTab>` | Renderiza mapa con pozos, capas KMZ, indicadores |
| **Gun Barrel** | `tab.open` = true o sección activa | `<GunBarrelTab>` | Renderiza gráficas de bandas por landing |
| **Mapa EUR** | `tab.open` = true o sección activa | `<EurMapTab>` | Renderiza mapa EUR con escenarios P50/P90 |
| **Datos** | `tab.open` = true o sección activa | `<DataTab>` | Renderiza tabla de datos filtrados y exports |

**Comportamiento crítico:**
- **Comentario histórico** (línea ~L85 en `Inventario_y_plan_modularizacion_app.md`): "afirman que todas las subpestañas se renderizan al inicio"
- **Comportamiento real** (validado en relevamiento): El código condiciona su contenido por `tab.open` — **no todas se renderizan al inicio**
- **Pendiente de pruebas:** Validar los tiempos de primera apertura y los reruns con las fuentes reales
- **Sugerencia:** Los comentarios y la explicación histórica deben mantenerse alineados con el comportamiento de la versión instalada y probarse antes de cualquier cambio

**Reglas de renderizado:**
```javascript
// Pseudo-código del comportamiento actual
if (tab.index === 0 && tab.open) renderMapa();
if (tab.index === 1 && tab.open) renderGunBarrel();
if (tab.index === 2 && tab.open) renderEurMap();
if (tab.index === 3 && tab.open) renderDatos();
```

**Deep linking / URL synchronization:**
- **Actual:** No hay sincronización con URL browser (`history.pushState` no está implementado)
- **React equivalent:** `<Nav>` component con `useLocation()` para active tab tracking, posibilidad de deep linking por URL

### 2.3 Flujo de Navegación Completo

```
usuario interactúa
       │
       ├──▶ st.segmented_control → change section
       │       │
       │       └──▶ on_change="rerun" → full script rerun
       │               │
       │               └──▶ st.tabs(on_change="rerun") → change tab within section
       │                       │
       │                       └──▶ tab.open determina qué se renderiza
       │
       └──▶ React equivalent:
               │
               ├──▶ useNavigationState hook → setSection()
               │        │
               │        └──▶ useLocation() → synchronize with browser URL
               │              │
               │              └──▶ useTabState hook → setTab()
               │                    │
               │                    └──▶ fetch data for selected section/tab
               │
       └──▶ Loading state durante fetch (igual que indicator "Actualizando tablero...")
```

---

## 3. Arquitectura de Estado en Navegación

### 3.1 Estado de Navegación en Streamlit

| Key | Tipo | Default | Origen | Descripción |
|-----|------|---------|--------|-------------|
| `section` | `str` | `"Cargar versión"` | `app.py` radio (línea 224-228) | Sección principal actual |
| `tab_index` | `int` | `0` | `app.py` tabs (línea ~L94) | Índice de subpestaña activa (dentro de Mapeo) |
| `tab_open` | `bool` | `True` | `app.py` guards (línea ~L95) | Flag para condicionar renderizado de subpestañas |

### 3.2 Estado de Navegación en React (propuesto)

```javascript
// src/react/useNavigationState.ts
import { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';

export const useNavigationState = () => {
  const [section, setSection] = useState<'cargar' | 'promover' | 'historial' | 'inventario' | 'diagnostico'>(
    'cargar'
  );
  const [tabIndex, setTabIndex] = useState(0);
  const location = useLocation();

  // Sincronización con URL browser
  useEffect(() => {
    // Parsear section y tabIndex de la URL query params
    const urlParams = new URLSearchParams(location.search);
    const urlSection = urlParams.get('section');
    const urlTab = urlParams.get('tab');
    
    if (urlSection) setSection(urlSection);
    if (urlTab !== null) setTabIndex(parseInt(urlTab, 10));
  }, [location]);

  // Persistencia en localStorage para survive navegue away
  useEffect(() => {
    localStorage.setItem('navigation_section', section);
    localStorage.setItem('navigation_tab', tabIndex);
  }, [section, tabIndex]);

  return { section, setSection, tabIndex, setTabIndex };
};
```

---

## 4. Consideraciones Críticas para Migración

### 4.1 `st.segmented_control` → Nav Component

| Aspecto Streamlit | React equivalent | Comentarios |
|-------------------|------------------|-------------|
| 5 opciones principales | `<Nav>` component con `<NavItem>` 5 | Mismo orden: Cargar → Promover → Historial → Inventario → Diagnóstico |
| `on_change="rerun"` | `onClick` + `setSection()` + manual `rerun` (React no tiene auto-rerun) | **Importante:** React requiere trigger explícito |
| Bloqueo visual durante rerun | `<StaleIndicator>` component under nav | Mismo indicador: "Actualizando tablero..." |
| Estado stale oculto contenido anterior | CSS transition `opacity 0.08s ease-in-out` (ver `app.py` línea 514-518) | Mismo estilo en React con useState |

### 4.2 `st.tabs(on_change="rerun")` → Tab Panel

| Aspecto Streamlit | React equivalent | Comentarios |
|-------------------|------------------|-------------|
| 4 subpestañas dentro de Mapeo | `<TabPanel>` component con 4 `<Tab>` | Mismo orden: Mapa → Gun Barrel → EUR → Datos |
| `on_change="rerun"` | `onChange` handler + `setTabIndex()` | React: explicit state update |
| `tab.open` → condicionar renderizado | `useEffect` dependiendo `tabIndex` + loading state | **Crítico:** Validar que `tab.open` behavior se mapea correctamente |
| Comentario histórico (render all at start) | Probar antes de cambiar | *Ver sección 2.2* |
| Deep linking | `<Nav>` con `useLocation()` + query params `section` & `tab` | **Falta implementar** en versión actual |

### 4.3 Indicador Stale

| Elemento | Streamlit | React equivalent |
|----------|-----------|-----------------|
| `div[data-testid="stStatusWidget"]` | Indicador nativo en esquina superior derecha | `<StaleIndicator>` componente reusable |
| Estilo: `background:#EAF4F7`, `color:#156082` | Mismos colores del design system | Mapear variables CSS o tema |
| Texto: "Actualizando tablero..." | Fijo | `content: "Actualizando tablero..."` en pseudo-elemento |
| Media query `max-width: 900px` | `min-width: 2.35rem` adaptive | Mismo breakpoint en React |

---

## 5. Checklist de Implementación React

### 5.1 State Initialization (Archivo: `src/react/initialState.ts`)

```
□ Mapear los 5 sections a interfaces TypeScript
□ Setear default "cargar" exacto de Streamlit
□ Integrar con localStorage para persistencia
□ Probar en modo incógnito (sin storage previo)
□ Integrar con useLocation() para deep linking
```

### 6.2 Component Integration (Archivo: `src/react/components/Nav.tsx`)

```
□ <Nav> component con 5 <NavItem>
□ <NavItem> onClick llama setSection() + setTabIndex(0)
□ <StaleIndicator> bajo el nav
□ useLocation() sync con query params section/tab
□ Animación de transición entre sections
```

### 6.3 Testing (Archivo: `src/react/tests/`)

```
□ Unit test para useNavigationState hook
□ Integration test navegación principal (5 sections)
□ Snapshot tests <Nav> component
□ Test localStorage persistence
□ Test deep linking (URL section/tab parameters)
```

---

## 7. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 224-228 | Definición de `section` radio | 224-228 |
| `app.py` lines ~L94-95 | Definición de tabs y `tab.open` | ~L94-95 |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, 9 rangos, 12 módulos extraídos | Ver sección 4 |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys mapeadas, stale indicator | Ver sección 5.1 |
| `Resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones rendimiento | Calidad |

---

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Navegación y Routing  
**Keys mapeadas:** 3 states de navegación (section, tab_index, tab_open)  
**Próximo documento:** RELEVAMIENTO_componentes.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*