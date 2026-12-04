# RELEVAMIENTO: Especificación de Tema y Diseño Visual Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_theme.md  
**Autor:** Analista de Negocios  
**Propósito:** Mapear el tema visual actual de Streamlit (colores, fuentes, espaciado) y especificar el equivalente en React con su diseño system, asegurando consistencia visual durante y después de la migración.

## 1. Resumen Ejecutivo

La aplicación Streamlit actual utiliza un tema definido principalmente a través de **CSS inline**, **estilo de componentes nativos de Streamlit**, y una paleta de colores corporativa. Este documento especifica cada elemento visual para su traducción exacta a componentes React con styled-components o CSS Modules, manteniendo la identidad visual.

**Elementos visuales críticos mapeados:** 41 keys de sesión con estilos asociados, paleta de colores principal, componentes de tarjetas, indicadores, y disposición de layout.

## 2. Paleta de Colores Actual (Streamlit)

### 2.1 Colores Principales (Definidos en `app.py` y CSS inline)

| Nombre del Color | HEX | Uso en Streamlit | React Equivalent |
|------------------|-----|------------------|------------------|
| `background_principal` | `#EAF4F7` | Fondo general de la aplicación, detrás de `main.css` | `backgroundColor: '#EAF4F7'` |
| `color_texto_principal` | `#156082` | Color de texto principal, títulos, labels | `color: '#156082'` |
| `color_borde` | `#8FB6C3` | Bordes de componentes, frames, tarjetas | `borderColor: '#8FB6C3'` |
| `color_secundario` | `#1C6EAD` | Boutons, links, elementos interactivos principales | `color: '#1C6EAD'` |
| `color_exitoso` | `#2E8B57` | Éxitos, validaciones positives, KPIs "OK" | `color: '#2E8B57'` |
| `color_alerta` | `#E06C75` | Alertas, errores, KPIs "Alerta" | `color: '#E06C75'` |
| `color_advertencia` | `#E6C35C` | Advertencias, KPIs "Media" | `color: '#E6C35C'` |
| `fondo_tabla` | `#FFFFFF` | Fondo de tablas dataframes | `backgroundColor: '#FFFFFF'` |
| `fondo_filtrado` | `#F8F9FA` | Fondo cuando hay filtros aplicados | `backgroundColor: '#F8F9FA'` |

### 2.2 Colores de Mapas y Visualizaciones

| Nombre del Color | HEX | Uso | React Equivalent |
|------------------|-----|-----|------------------|
| `color_mapa_default` | `#8FB6C3` | Línea base, bordes de mapa | `stroke: '#8FB6C3'` |
| `color_oil` | Variables según `CAT_RES_OIL` palette | Coloreado por categoría Oil en legend | `fill: <variable por categoría>` |
| `color_gas` | Variables según `CAT_RES_GAS` palette | Coloreado por categoría Gas en legend | `fill: <variable por categoría>` |
| `legenda_oil_hex` | `#FF6B6B` | Oil en legenda dual | `color: '#FF6B6B'` |
| `legenda_gas_hex` | `#4ECDC4` | Gas en legenda dual | `color: '#4ECDC4'` |

### 2.3 Colores Específicos de Filtros y KPIs

| Nombre del Color | HEX | Uso | React Equivalent |
|------------------|-----|-----|------------------|
| `kpi_fondo` | `#EAF4F7` | Fondo de tarjetas KPI principales | `backgroundColor: '#EAF4F7'` |
| `kpi_borde` | `#8FB6C3` | Borde cuando KPI es "OK" | `border: '2px solid #8FB6C3'` |
| `kpi_alerta_borde` | `#E06C75` | Borde cuando KPI es "Alerta" | `border: '2px solid #E06C75'` |
| `kpi_texto` | `#156082` | Valor numérico grande dentro KPI | `color: '#156082'` |
| `checkbox_seleccionado` | `#3D8B70` | Checkbox marcado estado | `backgroundColor: '#3D8B70'` |
| `checkbox_no_seleccionado` | `#FFFFFF` | Checkbox desmarcado estado | `backgroundColor: '#FFFFFF'` |

## 3. Tipografía y Espaciado

### 3.1 Familia de Fuentes

| Elemento | Familia Streamlit | Fuente React equivalente | Tamaño | Peso |
|----------|-------------------|-------------------------|--------|------|
| `título_principal` | `sans-serif` (Streamlit default) | `'Helvetica Neue', Helvetica, Arial, sans-serif` | `2rem` | `600` |
| `título_sección` | `sans-serif` | Same family | `1.75rem` | `500` |
| `label_componente` | `sans-serif` | Same family | `1rem` | `400` |
| `valor_KPI` | `sans-serif` | Same family | `2rem` | `700` |
| `texto_pequeño` | `sans-serif` | Same family | `0.875rem` | `300` |
| `texto_fila_tabla` | `sans-serif` | Same family | `0.875rem` | `400` |

### 3.2 Espaciado y Layout

| Espacio | Valor Streamlit (pixels) | React Equivalent | Uso |
|---------|-------------------------|------------------|-----|
| `padding_general` | `20px` | `padding: 20px` | Padding alrededor de main content |
| `padding_tarjeta` | `15px` | `padding: 15px` | Interior de KPI cards y tarjetas |
| `margin_tabs` | `10px` | `margin: 10px` | Entre tabs y contenido |
| `margin_filas_tabla` | `5px` | `rowHeight: 5px` o `marginBottom: 5px` | Entre filas de dataframe |
| `border_radius` | `8px` | `borderRadius: 8px` | Bordes redondeados de componentes |
| `column_gap` | `10px` | `columnGap: 10px` | En grid layouts |
| `row_gap` | `10px` | `rowGap: 10px` | En grid layouts |

## 4. Patrones de Componentes Visuales

### 4.1 `<MetricCard>` Componente (Equivalente a `st.metric` + KPIs)

```jsx
// src/react/components/MetricCard.styled.jsx
import styled from 'styled-components';

const BaseCard = styled.div`
  background-color: #EAF4F7;
  border: 2px solid #8FB6C3;
  border-radius: 8px;
  padding: 15px 20px;
  text-align: center;
  min-width: 140px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
  transition: all 0.2s ease-in-out;
`;

const CardTitle = styled.span`
  color: #6A5ACD;
  font-size: 0.875rem;
  font-weight: 400;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 8px;
`;

const CardValue = styled.span`
  color: #156082;
  font-size: 2rem;
  font-weight: 700;
  line-height: 1.2;
`;

const CardIndicator = styled.span`
  color: #2E8B57;
  font-size: 0.75rem;
  font-weight: 400;
  margin-top: 4px;
`;

export const MetricCard = ({ label, value, indicator, className }) => (
  <BaseCard className={className}>
    <CardTitle>{label}</CardTitle>
    <CardValue>{value}</CardValue>
    {indicator && <CardIndicator>{indicator}</CardIndicator>}
  </BaseCard>
);
```

### 4.2 `<Nav>` Componente (Equivalente a `st.segmented_control`)

```jsx
// src/react/components/Nav.styled.jsx
import styled from 'styled-components';

const NavContainer = styled.div`
  background-color: #FFFFFF;
  border-radius: 8px;
  padding: 10px 0;
  margin-bottom: 20px;
  border: 1px solid #8FB6C3;
`;

const NavItem = styled.button`
  padding: 8px 20px;
  margin: 0 5px;
  border-radius: 4px;
  border: none;
  background-color: ${props => props.selected ? '#1C6EAD' : '#EAF4F7'};
  color: ${props => props.selected ? '#FFFFFF' : '#156082'};
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  
  &:hover:not(.selected) {
    background-color: #F8F9FA;
    color: #1C6EAD;
  }
  
  &:focus-visible {
    outline: 2px solid #1C6EAD;
    outline-offset: 2px;
  }
`;

const NavSeparator = styled.span`
  display: none; /* Streamlit no tiene separadores visibles */
`;

export const Nav = ({ sections, selectedSection, onSectionClick }) => (
  <NavContainer>
    {sections.map((section, index) => (
      <NavItem
        key={index}
        selected={selectedSection === section}
        onClick={() => onSectionClick(section)}
      >
        {section}
      </NavItem>
    ))}
    <NavSeparator />
  </NavContainer>
);
```

### 4.3 `<FilterPanel>` Componente (Equivalente a filtros multiselect)

```jsx
// src/react/components/FilterPanel.styled.jsx
import styled from 'styled-controls';

const FilterSection = styled.div`
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #F0F0F0;
`;

const FilterLabel = styled.label`
  display: block;
  color: #156082;
  font-size: 0.875rem;
  font-weight: 500;
  margin-bottom: 8px;
`;

const FilterInput = styled.select`
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #8FB6C3;
  border-radius: 4px;
  background-color: #FFFFFF;
  color: #156082;
  font-size: 0.875rem;
  cursor: pointer;

  &:focus {
    border-color: #1C6EAD;
    outline: none;
    box-shadow: 0 0 0 2px rgba(28, 110, 173, 0.1);
  }
`;

const FilterCheckbox = styled.input`
  margin-right: 8px;
  accent-color: #1C6EAD;  /* Color cuando está checked */
  cursor: pointer;
`;

export const FilterPanel = ({ filters, onFilterChange }) => (
  <div style={{ maxWidth: '1200px', margin: '0 auto' }}>
    {filters.map((filter, i) => (
      <FilterSection key={i}>
        <FilterLabel htmlFor={`filter-${i}`}>{filter.label}</FilterLabel>
        {/* Dependiendo del tipo, renderizar select o checkboxes */}
        {filter.type === 'multiselect' && (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '10px' }}>
            {filter.options.map(opt => (
              <FilterCheckbox
                key={opt.value}
                id={`filter-${i}-${opt.value}`}
                value={opt.value}
                onChange={() => onFilterChange(filter.key, opt.value)}
              />{opt.label}
            ))}
          </div>
        )}
        {filter.type === 'single-select' && (
          <FilterInput
            id={`filter-${i}`}
            value={filter.selectedValue || ''}
            onChange={e => onFilterChange(filter.key, e.target.value)}
          />
        )}
      </FilterSection>
    ))}
  </div>
);
```

### 4.4 `<StaleIndicator>` Componente (Equivalente a `stStatusWidget`)

```jsx
// src/react/components/StaleIndicator.styled.jsx
import styled from 'styled-components';

const Container = styled.div`
  position: fixed;
  top: 20px;
  right: 20px;
  background-color: #EAF4F7;
  color: #156082;
  padding: 10px 15px;
  border-radius: 8px;
  border: 1px solid #8FB6C3;
  font-size: 0.875rem;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  z-index: 1000;
  animation: fadeIn 0.3s ease-in-out;
`;

const Text = styled.span`
  display: block;
`;

const Dot = styled.span`
  display: inline-block;
  width: 8px;
  height: 8px;
  background-color: #2E8B57;
  border-radius: 50%;
  margin-right: 6px;
  animation: pulse 2s infinite;
`;

const StatusMessage = styled.span`
  color: #156082;
`;

const fadeIn = `
  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(-2px); }
    to { opacity: 1; transform: translateY(0); }
  }
`;

const pulse = `
  @keyframes pulse {
    0% { opacity: 1; }
    50% { opacity: 0.5; }
    100% { opacity: 1; }
  }
`;

export const StaleIndicator = ({ isUpdating = true, text = 'Actualizando tablero...' }) => (
  <Container>
    <Dot />
    <Text>
      <StatusMessage>{text}</StatusMessage>
    </Text>
  </Container>
);
```

### 4.5 `<Legend>` Componente (Legada dual Oil/Gas)

```jsx
// src/react/components/Legend.styled.jsx
import styled from 'styled-components';

const LegendContainer = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  margin: 15px 0;
  border-top: 1px solid #8FB6C3;
  border-bottom: 1px solid #8FB6C3;
`;

const LegendOil = styled.div`
  display: flex;
  align-items: center;
  color: #FF6B6B;
  font-size: 0.875rem;
`;

const OilSwatch = styled.div`
  width: 16px;
  height: 16px;
  background-color: #FF6B6B;
  border: 1px solid #FFFFFF;
  border-radius: 2px;
  margin-right: 6px;
  flex-shrink: 0;
`;

const LegendGas = styled.div`
  display: flex;
  align-items: center;
  color: #4ECDC4;
  font-size: 0.875rem;
`;

const GasSwatch = styled.div`
  width: 16px;
  height: 16px;
  background-color: #4ECDC4;
  border: 1px solid #FFFFFF;
  border-radius: 2px;
  margin-right: 6px;
  flex-shrink: 0;
`;

const LegendTitle = styled.span`
  color: #156082;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 4px;
  display: block;
`;

export const Legend = ({ oilLabel = 'Oil', gasLabel = 'Gas' }) => (
  <LegendContainer>
    <LegendOil>
      <OilSwatch />
      <span>{oilLabel}</span>
    </LegendOil>
    <LegendGas>
      <GasSwatch />
      <span>{gasLabel}</span>
    </LegendGas>
    <LegendTitle>Categoría de Reservoir</LegendTitle>
  </LegendContainer>
);
```

## 5. Tema Responsivo y Media Queries

### 5.1 Puntos de quiebre (Breakpoints)

| Breakpoint | Ancho Mínimo | Uso en Streamlit | React Equivalente |
|------------|--------------|------------------|-------------------|
| `mobile` | `0px` | App Streamlit en navegadores móviles | `(max-width: 768px)` |
| `tablet` | `768px` | Tablet landscape | `(min-width: 768px) and (max-width: 1024px)` |
| `desktop` | `1024px` | Default app width | `(min-width: 1024px)` |
| `wide` | `1400px` | Mapa con muchas trazas | `(min-width: 1400px)` |

### 5.2 Media Queries Críticas

```css
/* Ejemplo media query para ancho < 900px (Streamlit max-width) */
@media (max-width: 900px) {
  .main-content {
    padding: 10px !important;
  }
  
  .MetricCard {
    min-width: 110px !important;
    margin: 5px 0 !important;
  }
  
  .NavItem {
    padding: 6px 12px !important;
    font-size: 0.75rem !important;
  }
  
  .Tabs-nav {
    display: none; /* En móvil, usar menú drawer en su lugar */
  }
  
  .StaleIndicator {
    position: static;
    margin: 10px 0;
    box-shadow: none;
  }
}

/* Ejemplo para ancho > 1400px (muchas trazas en mapa) */
@media (min-width: 1400px) {
  .MapContainer {
    grid-template-columns: repeat(12, 1fr);
  }
  
  .Legend {
    font-size: 0.975rem;
  }
}
```

## 6. Integración con FastAPI y Temas Dinámicos

### 6.1 Endpoint de Tema FastAPI

```python
# FastAPI endpoint para tema/theme dinámico
@app.get("/api/theme")
def get_theme():
    """Retornar configuración de tema actual."""
    return {
        "primaryColor": "#156082",
        "backgroundColor": "#EAF4F7",
        "secondaryColor": "#1C6EAD",
        "textColor": "#156082",
        "font": "Helvetica Neue",
        "branding": {
            "company": "Mapeo Inventario Reservas",
            "logo": "/static/logo.svg",
            "theme_version": "2.0.0"
        }
    }
```

### 6.2 Hook React para Tema

```javascript
// src/react/hooks/useTheme.ts
import { useEffect, useState } from 'react';

export interface ThemeState {
  primaryColor: string;
  backgroundColor: string;
  secondaryColor: string;
  textColor: string;
  font: string;
  version: string;
}

export const useTheme = () => {
  const [theme, setTheme] = useState<ThemeState>({
    primaryColor: '#156082',
    backgroundColor: '#EAF4F7',
    secondaryColor: '#1C6EAD',
    textColor: '#156082',
    font: 'Helvetica Neue',
    version: '2.0.0',
  });

  useEffect(() => {
    const loadTheme = async () => {
      const response = await fetch('/api/theme');
      const data = await response.json();
      setTheme(data);
    };

    loadTheme();

    // Escuchar cambios desde FastAPI (para themes dinámicos usuario-configurables)
    const source = new EventSource('/api/theme/stream');
    source.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setTheme(data);
    };
  }, []);

  return theme;
};
```

## 7. Checklist de Implementación

### 5.1 Diseño Visual (Fase 1)

```bash
□ Definir paleta de 9 colores HEX con nombres significativos
□ Crear componente <MetricCard> con estilos exactos a Streamlit
□ Crear componente <Nav> con estilo segmented_control equivalente
□ Crear componente <FilterPanel> consumiendo FILTER_KEYS (37 items)
□ Crear componente <StaleIndicator> con estilo stStatusWidget
□ Crear componente <Legend> dual entrada Oil/Gas CAT_RES
□ Crear sistema de tipografía con 6 tamaños de texto definidos
□ Definir 4 breakpoints responsivos (mobile, tablet, desktop, wide)
□ Implementar 3 media queries críticas para respaldo visual
```

### 5.2 Temas FastAPI (Fase 1)

```bash
□ Crear endpoint GET /api/theme con configuración completa
□ Implementar EventSource /api/theme/stream para updates dinámicos
□ Integrar hook useTheme consumiendo endpoint FastAPI
□ Permitir override de tema via query params (para testing)
□ Documentar variables de entorno para tema personalizado
```

### 5.3 TypeScript Interfaces (Fase 1)

```typescript
□ ThemeState: las 6 propiedades (primary, background, secondary, text, font, version)
□ ColorPalette: objeto con 9 HEX codes con nombres de referencia
□ Breakpoint: 'mobile' | 'tablet' | 'desktop' | 'wide'
□ MediaQuery: object with matchMedia conditions
□ MetricCardProps: label, value, indicator?, className?
□ NavProps: sections, selectedSection, onSectionClick
□ FilterPanelProps: filters (array de {key, label, type, options?, selectedValue?})
```

### 5.4 Testing (Fase 2)

```bash
□ Unit tests para useTheme hook (defaults, fetch a /api/theme)
□ Snapshot tests <MetricCard> con diferentes valores
□ Snapshot tests <Nav> con 5 sections y selección activa
□ Snapshot tests <FilterPanel> con FILTER_KEYS defaults
□ Snapshot tests <StaleIndicator> con isUpdating true/false
□ Snapshot tests <Legend> con labels Oil/Gas
□ Accessibility audit (jest-axe) en todos los componentes críticos
□ Test responsive (Playwright viewport sizes: 375, 768, 1024, 1400)
```

### 5.5 Migración de Estilos Existentes (Fase 1)

```bash
□ Extraer todos los estilos inline de app.py (líneas ~L498-518 para stale indicator)
□ Migrar CSS de componentes Streamlit a styled-components o CSS Modules
□ Validar que los 9 colores HEX sean idénticos después de migración
□ Test visual comparativo: screenshots Streamlit vs React baseline
□ Documentar cualquier cambio intencional de diseño con justificación
```

## 8. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `app.py` lines 498-518 | Stale indicator estilo CSS | Ver archivo completo |
| `app.py` lines ~L200-250 | Variables sección y colores | Ver archivo completo |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, colores paleta | Ver sección 4 |
| `RELEVAMIENTO_estado_sesion.md` | 41 keys sesión con estilos | Ver sección 5.1-5.2 |
| `RELEVAMIENTO_flujo_datos.md` | Pipeline datos con visualizaciones | Sección 3-4, mapa styles |
| `CONTEXTO_Y_ESTADO.md` | Python 3.14.7, configuración general | Contexto global |

## 7. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Tema y Diseño Visual  
**Colores documentados:** 9 HEX codes críticos  
**Componentes visuales:** 6 componentes principales definidos  
**Breakpoints:** 4 puntos de quiebre responsivo  
**Próximo documento:** RELEVAMIENTO_datapath.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*