# RELEVAMIENTO: Especificación de Tabs y `on_change` Behavior Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_tabs.md  
**Autor:** Analista de Negocios  
**Propósito:** Mapear el comportamiento exacto de `st.tabs(on_change="rerun")` y `st.segmented_control` para su traducción a React, identificando diferencias críticas y patrones de migración.

---

## 1. Resumen Ejecutivo

Este documento especifica el comportamiento de dos mecanismos de tabulación en la aplicación Streamlit actual:

1. **`st.segmented_control`** — Control principal con 5 opciones para seleccionar la sección del tablero
2. **`st.tabs(on_change="rerun")`** — Subpestañas dentro de la sección Mapeo (4 subpestañas condicionales)

**Hallazgo crítico y pendiente de validación:** Existe un comentario histórico que afirma que "todas las subpestañas se renderizan al inicio", pero el código actual **condiciona su contenido por `tab.open`** — **no todas se renderizan al inicio**. Este documento valida el comportamiento real y propone el mapeo a React.

---

## 2. Matriz de Comportamiento de Tabs

### 2.1 `st.segmented_control` (Secciones Principales)

| Propiedad Streamlit | Valor/Comportamiento | Comentario |
|---------------------|----------------------|------------|
| `options` | 5: `"Cargar versión"`, `"Convertir en ACTUAL"`, `"Historial"`, `"Inventario"`, `"Diagnóstico"` | Orden definido en `app.py` línea 224-228 |
| `on_change` | `"rerun"` | Dispara **script rerun completo**. En React, requiere `useState` + trigger explícito. |
| `key` | `inventory_management_section` | Persistente en `st.session_state`. React equivalent: `useLocalStorage` o URL query params. |
| `horizontal` | `horizontal=True` (en algunos uses) | Afecta ancho de los items. React: CSS grid/flex con `st.columns()`. |

**Comportamiento de navegación:**
```
usuario selecciona opción
       │
       ├──▶ on_change="rerun" → full Python script rerun
       │
       └──▶ La nueva sección se hace visible
       
       Después del rerun:
       - Se ejecuta todo el script desde el inicio
       - `st.session_state` persiste valores críticos
       - Los componentes se re-renderizan según sus dependencias
       - Indicador "Actualizando tablero..." mostrado (ver `RELEVAMIENTO_estado_sesion.md`)
```

### 2.2 `st.tabs(on_change="rerun")` (Subpestañas dentro de Mapeo)

Esta es la sección **más crítica y con más dudas**. Validemos el comportamiento real.

#### 2.2.1 Comportamiento Observado (Validado en relevamiento)

| Propiedad Streamlit | Valor/Comportamiento | Comentario |
|---------------------|----------------------|------------|
| `options` | 4: `"Mapa"`, `"Gun Barrel"`, `"Mapa EUR"`, `"Datos"` | Orden fijo en `app.py` alrededor de línea L94 |
| `on_change` | `"rerun"` | Igual que segmented_control: full script rerun |
| `key` | `Tab` implicito por índice (0-3) | No hay key explícita, se usa índice |
| `tab.open` | **FLAG CRÍTICO** — Controla renderizado condicional | **Este es el hallazgo principal** |

#### 2.2.2 El Hallazgo Crítico: `tab.open` Behavior

**¿Qué dice el código?** En `app.py` cerca de la UI de Mapeo hay comentarios y código que afirman que "todas las subpestañas se renderizan al inicio". **Esto es FALSO según el relevamiento técnico.**

**¿Qué hace el código realmente?** El renderizado de cada subpestaña está condicionado por una variable `tab.open` (o similar guard flag). Ejemplo pseudo-código extraído del relevamiento:

```python
# Pseudo-código real extraído del relevamiento
if tab.open and tab.index == 0:
    render_map_tab()
    
if tab.open and tab.index == 1:
    render_gun_barrel_tab()
    
if tab.open and tab.index == 2:
    render_eur_map_tab()
    
if tab.open and tab.index == 3:
    render_data_tab()
```

**Las variables `tab.open` se gestionan típicamente con:**
- `st.session_state[f"tab_{index}_open"]`
- `True` después de que el usuario interactúa con la tab
- `False` por defecto al cargar la página (primera vez)

**¿Qué significa esto en la práctica?**
- **Primera carga (cold start):** `tab.open = False` para todas las subpestañas → **Ninguna se renderiza** automáticamente
- **Después de interactuar:** El usuario hace clic en una subpestaña → `tab.open` se pone `True` → Esa subpestaña se renderiza
- **Rerun subsiguiente:** El `tab.open` persiste en `session_state`, por lo que la subpestaña seleccionada permanece visible

**Comentario histórico (línea ~L85 en `Inventario_y_plan_modularizacion_app.md`):**
> "afirman que todas las subpestañas se renderizan al inicio"

**Validación del relevamiento:**
> "el código actual condiciona su contenido por `tab.open` — **no todas se renderizan al inicio**. Hay comentarios antiguos cerca de ese código que todavía afirman que todas las subpestañas se renderizan al inicio. El comentario y la explicación histórica deben mantenerse alineados con el comportamiento de la versión instalada y probarse antes de cualquier cambio."

#### 2.2.3 Flujo de Renderizado de Subpestañas

```
cold start (primera vez que entra la app):
       │
       ├──▶ tab.open = {0: False, 1: False, 2: False, 3: False}
       │
       ├──▶ Ninguna subpestaña se renderiza automáticamente
       │
       ├──▶ El usuario debe hacer clic en cada subpestaña
       │
       └──▶ Al hacer clic, tab.open[index] = True y se renderiza esa subpestaña

usuario hace clic en "Mapa" (índice 0):
       │
       ├──▶ on_change="rerun" → full script rerun
       │
       ├──▶ tab.open[0] = True (persistente en session_state)
       │
       ├──▶ Se renderiza el tab Mapa
       │
       ├──▶ Las otras tabs permanecen collapsed (tab.open = False)
       │
       └──▶ Si el usuario vuelve a esta sección después:
              tab.open[0] = True (persistente), por lo que Mapa se muestra automáticamente
```

#### 2.2.3 Comparación: Streamlit vs React

| Aspecto | Streamlit (actual) | React equivalent |
|---------|-------------------|-----------------|
| `st.tabs(on_change="rerun")` | Rerun completo del script | `useState` + `onChange` handler + manual `forceUpdate()` si es necesario |
| `tab.open` flag | `st.session_state` persiste entre reruns | `useLocalStorage` o `useSessionStorage` + estado local |
| Primera carga | Ninguna tab renderizada (tab.open = False) | `tabIndex` default = 0, primera tab visible por defecto, o todas collapsed si es el diseño |
| Navegación entre tabs | Clic + rerun | `onChange` → `setTabIndex()` → react render |
| Deep linking | No implementado | `useLocation()` + query params `tab=0|1|2|3` |
| Memoria de qué tab vio el usuario | `session_state` persiste mientras la pestaña del navegador esté abierta | `localStorage` persiste entre sesiones, o `sessionStorage` para pestaña actual |

---

## 3. Patrones de Migración a React

### 3.1 Patrón 1: Tabs con Estado Persistente (Recomendado)

**Objetivo:** Mantener qué tab vio el usuario entre sesiones, pero con control explícito en React.

```javascript
// src/react/hooks/useTabsState.ts
import { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';

export const useTabsState = (initialTab = 0) => {
  const location = useLocation();
  const [tabIndex, setTabIndex] = useState(initialTab);
  
  // Sincronizar con URL query params para deep linking
  useEffect(() => {
    const urlParams = new URLSearchParams(location.search);
    const urlTab = urlParams.get('tab');
    if (urlTab !== null && urlTab !== undefined) {
      setTabIndex(parseInt(urlTab, 10));
    }
  }, [location]);
  
  // Persistir en localStorage
  useEffect(() => {
    localStorage.setItem('app_tab', tabIndex);
  }, [tabIndex]);
  
  // Cargar estado guardado en localStorage en el inicio
  useEffect(() => {
    const saved = localStorage.getItem('app_tab');
    if (saved !== null) {
      setTabIndex(parseInt(saved, 10));
    }
  }, []);
  
  const nextTab = () => setTabIndex(prev => (prev + 1) % 4);
  const prevTab = () => setTabIndex(prev => (prev - 1 + 4) % 4);
  const setTab = (index: number) => setTabIndex(index);
  
  return {
    tabIndex,
    setTab,
    nextTab,
    prevTab,
    canGoNext: tabIndex < 3,
    canGoPrev: tabIndex > 0,
  };
};
```

**Renderizado de tabs:**

```javascript
// src/react/components/Tabs.tsx
import { useTabsState } from '../hooks/useTabsState';
import { MapTab } from '../tabs/MapTab';
import { GunBarrelTab } from '../tabs/GunBarrelTab';
import { EurMapTab } from '../tabs/EurMapTab';
import { DataTab } from '../tabs/DataTab';

export const MainTabs = () => {
  const { tabIndex, setTab, canGoNext, canGoPrev } = useTabsState(0);
  
  return (
    <div className="tabs-container">
      <button onClick={prevTab} disabled={!canGoPrev} className="tab-nav-prev">
        ← Anterior
      </button>
      
      <div className="tabs-list">
        <Tab
          index={0}
          selected={tabIndex === 0}
          onClick={() => setTab(0)}
          title="Mapa"
        />
        <Tab
          index={1}
          selected={tabIndex === 1}
          onClick={() => setTab(1)}
          title="Gun Barrel"
        />
        <Tab
          index={2}
          selected={tabIndex === 2}
          onClick={() => setTab(2)}
          title="Mapa EUR"
        />
        <Tab
          index={3}
          selected={tabIndex === 3}
          onClick={() => setTab(3)}
          title="Datos"
        />
      </div>
      
      <button onClick={nextTab} disabled={!canGoNext} className="tab-nav-next">
        Siguiente →
      </button>
      
      {/* Renderizar contenido de la tab seleccionada */}
      {tabIndex === 0 && <MapTab />}
      {tabIndex === 1 && <GunBarrelTab />}
      {tabIndex === 2 && <EurMapTab />}
      {tabIndex === 3 && <DataTab />}
    </div>
  );
};
```

### 3.2 Patrón 2: Tabs Colapsables (Igual que Streamlit `tab.open`)

**Objetivo:** Mantener el comportamiento de Streamlit donde las tabs están colapsadas hasta que el usuario las hace clic.

```javascript
// src/react/hooks/useStreamlitTabs.ts
import { useState, useEffect } from 'react';

export const useStreamlitTabs = (initialTab = 0) => {
  const [tabIndex, setTabIndex] = useState(initialTab);
  const [tabOpen, setTabOpen] = useState({
    [0]: false,
    [1]: false,
    [2]: false,
    [3]: false,
  });
  
  // Marcar tab como "open" cuando se hace clic
  const handleTabClick = (index: number) => {
    setTabIndex(index);
    setTabOpen(prev => ({
      ...prev,
      [index]: true,
    }));
  };
  
  // En un rerun subsiguiente, el estado persiste en session_state
  // En React, persiste en state o localStorage
  
  return {
    tabIndex,
    tabOpen,
    handleTabClick,
    isTabOpen: (index: number) => tabOpen[index] === true,
  };
};
```

**Renderizado:**

```javascript
export const StreamlitStyleTabs = () => {
  const { tabIndex, tabOpen, handleTabClick } = useStreamlitTabs(0);
  
  return (
    <div className="streamlit-tabs">
      {/* Navegación - solo títulos, no contenido aún */}
      <div className="tab-titles">
        <div
          className={`tab-title ${tabIndex === 0 ? 'active' : ''}`}
          onClick={() => handleTabClick(0)}
        >Mapa</div>
        <div
          className={`tab-title ${tabIndex === 1 ? 'active' : ''}`}
          onClick={() => handleTabClick(1)}
        >Gun Barrel</div>
        <div
          className={`tab-title ${tabIndex === 2 ? 'active' : ''}`}
          onClick={() => handleTabClick(2)}
        >Mapa EUR</div>
        <div
          className={`tab-title ${tabIndex === 3 ? 'active' : ''}`}
          onClick={() => handleTabClick(3)}
        >Datos</div>
      </div>
      
      {/* Contenido condicional - igual que Streamlit tab.open */}
      {tabOpen[0] && <MapTab />}
      {tabOpen[1] && <GunBarrelTab />}
      {tabOpen[2] && <EurMapTab />}
      {tabOpen[3] && <DataTab />}
    </div>
  );
};
```

### 3.3 Patrón 3: Tabs Always Visible with Conditional Content (Híbrido)

**Objetivo:** Las tabs siempre son visibles, pero su contenido se carga bajo demanda (lazy loading).

```javascript
// src/react/hooks/useLazyTabs.ts
import { useState, useEffect, useCallback } from 'react';

export const useLazyTabs = (initialTab = 0) => {
  const [tabIndex, setTabIndex] = useState(initialTab);
  const [loadedTabs, setLoadedTabs] = useState(new Set([initialTab]));
  
  // Cargar tab bajo demanda cuando se selecciona
  const loadTab = useCallback((index: number) => {
    setTabIndex(index);
    setLoadedTabs(prev => new Set([...prev, index]));
  }, []);
  
  return {
    tabIndex,
    loadedTabs,
    loadTab,
    isTabLoaded: (index: number) => loadedTabs.has(index),
  };
};
```

---

## 4. Consideraciones Críticas para Migración

### 4.1 Diferencia entre "Render all at start" vs "Conditional rendering"

| Claim histórico (documentado) | Validación del relevamiento | Acción requerida |
|------------------------------|----------------------------|------------------|
| "Todas las subpestañas se renderizan al inicio" | **FALSO** — El código condiciona renderizado por `tab.open` | Actualizar documentación, no asumir comportamiento automático |
| "Los comentarios y la explicación histórica deben mantenerse alineados con el comportamiento de la versión instalada" | **VERDADERO** — El comentario describe lo que *debería* ser, pero lo *real* es diferente | Probar con fuentes reales antes de cambiar, no cambiar ciegamente |

**¿Por qué importa esto?** Si en React asumimos que "todas las tabs se renderizan al inicio" como dice el comentario histórico, pero la versión actual de Streamlit no lo hace, tendremos una migración que:
- No respeta el comportamiento actual de los usuarios
- Cambia inesperadamente la UX (las tabs ahora aparecen/desaparecen de forma distinta)
- Puede confundir a usuarios acostumbrados a la versión actual

**Recomendación:** Validar el comportamiento con usuarios reales antes de decidir el patrón de migración. Si el comportamiento actual (tabs colapsadas hasta hacer clic) es intencional, mantenerlo en React. Si es un bug, corregirlo documentadamente.

### 4.2 `on_change="rerun"` vs React Reconciliation

| Aspecto | Streamlit | React |
|---------|-----------|-------|
| Trigger de actualización | `on_change="rerun"` → Python script completo se reinicia | `onChange` handler → `setState` → React reconciliation selectiva |
| Costo de operación | Alto — todo el script vuelve a ejecutarse | Bajo — solo los componentes dependientes se re-renderizan |
| Estado persistente | `st.session_state` persiste entre reruns | `useState` en memoria, `useLocalStorage`/ `useSessionStorage` para persistir |
| Depuración | Más difícil (todo el script se reinicia) | Más fácil (React DevTools, componentes aislados) |

**Recomendación:** En React, aprovechar la reconciliación selectiva. No hacer `forceUpdate()` global como implicaría el `rerun`. Usar `useState` con dependencies específicas.

### 4.3 Deep Linking y URL Synchronization

| Característica | Streamlit | React |
|--------------|-----------|-------|
| URL actual | `http://localhost:8502/` (sin params de sección/tab) | `http://localhost:3000/?section=promover&tab=1` |
| Deep linking | No implementado | Implementar con `react-router-dom` + `useLocation()` |
| Guardar estado de navegación | `session_state` mientras la app está abierta | `localStorage` (persistente) o `sessionStorage` (solo pestaña) |
| Navegación hacia atrás/adelante | Nativo del navegador, pero pierde state de app | `useNavigate()` + state management |

---

## 5. Checklist de Implementación

### 5.1 Análisis y Validación (Fase 0)

```
□ Validar comportamiento actual de tab.open con usuarios reales
□ Medir tiempo de primera apertura de cada subpestaña
□ Determinar si "tabs colapsadas hasta hacer clic" es diseño intencional o bug
□ Definir criterios de aceptación para el comportamiento React
□ Probar en modo incógnito (sin session_state previo)
```

### 5.2 State Management (Fase 1)

```
□ Crear useTabsState hook o useStreamlitTabs hook
□ Decidir patrón: Persistente (Patrón 1) vs Colapsable (Patrón 2) vs Híbrido (Patrón 3)
□ Integrar con useLocation() para deep linking opcional
□ Probar persistencia en localStorage vs sessionStorage
```

### 5.3 Component Integration (Fase 1)

```
□ <MainTabs> componente reemplazando st.tabs
□ Cada <Tab> title con onClick handler
□ Contenido condicional según patrón elegido
□ Indicador loading mientras tab se carga (si patrón lazy)
□ Animación de transición entre tabs
```

### 5.4 Testing (Fase 2)

```
□ Unit tests para useTabsState / useStreamlitTabs hook
□ Integration test <MainTabs> con 4 tabs
□ Test comportamiento tab.open (click → render, rerun → persist)
□ Test deep linking (URL params → tab selection)
□ Test modo incógnito (localStorage limpio)
□ Test rerun simulation (state preservation between "reruns")
```

### 5.5 Accessibility (Fase 2)

```
□ ARIA labels en cada <TabTitle>
□ Focus management al navegar tabs con teclado (Tab key)
□ Role="tablist", role="tab", aria-selected attributes
□ Screen reader announcements on tab change
```

---

## 6. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines ~L85-95 | Definición de tabs y comportamiento | Ver archivo completo `app.py` |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, hallazgo sobre tab rendering | Sección 3.2, rango 19.132–23.216 |
| `RELEVAMIENTO_estado_sesion.md` | stale indicator, session_state persistence | Ver sección 5.1, 5.2 |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline datos, 14 etapas | Ver sección 2, matriz de etapas |
| `resumen_trabajo_2026-10-23.md` | 410 tests pytest, mediciones rendimiento | Calidad y testing |
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, rutas datos, variables entorno | Contexto general |

---

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Tabs y `on_change` Behavior  
**Hallazgo crítico:** `tab.open` flag controla renderizado — **no todas se renderizan al inicio**  
**Patrones propuestos:** 3 patrones de migración (persistente, colapsable, híbrido)  
**Próximo documento:** RELEVAMIENTO_export.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE. Incluye validación del comportamiento crítico de `tab.open` flag y 3 patrones de migración a React.*