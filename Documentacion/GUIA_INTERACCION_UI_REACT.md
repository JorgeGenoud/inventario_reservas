# GUÍA: Interacción de Componentes UI y Lógica de Negocio en React

Esta guía detalla el comportamiento interactivo de los componentes más complejos de la aplicación, asegurando la paridad funcional con la versión Streamlit original.

## 1. Componente de Mapa (`MapFigure`)

### Comportamiento de Renderizado
- **Lazy Loading**: Solo se renderizan los pozos y polígonos que están dentro del viewport del usuario o que han sido filtrados.
- **Transiciones**: Al cambiar un filtro (ej. HUB), el mapa debe realizar una transición suave (0.3s) para reflejar los nuevos datos.
- **Tooltips**: Deben mostrar: Pozo DBU, Categoría actual, Escenario P50 y Coordenadas Boca/LP/EP.

### Lógica de Color y Etiqueta
- Consumir variables `color_by_variable` y `label_by_variable` desde el `ConfigState`.
- Si `color_by_variable === 'categoría'`, usar la paleta dual Oil/Gas definida en `Legend`.

## 2. Lógica de Tabs y Persistencia (`tab.open`)

### Patrón 1: Persistente (Recomendado)
Para evitar reruns innecesarios y mejorar la UX:
1. El estado de la pestaña activa se guarda en `sessionStorage` bajo la clave `active_tab_index`.
2. Al cargar la aplicación, se lee este valor. Si no existe, se inicializa en `0` (Mapa).
3. **Lazy Rendering**: Aunque la tab esté "abierta" en el estado, su contenido pesado (como el mapa Plotly) no se monta en el DOM hasta que el usuario la visita por primera vez.

## 3. Gráficas Especializadas

### Gun Barrel
- **Eje X**: Coordenada `Coord_E-O_LP`.
- **Eje Y**: Banda de aterrizaje (Landing).
- **Orden de Bandas**: Determinado por `DEFAULT_GUN_LANDING_ORDER` (BerrS -> COC -> COC_2 -> OS1).
- **Cálculo de Banda**: `banda = orden * 15 + 15 * (orden - 1)`.

### Mapa EUR
- **Escenarios**: P50 (Círculo sólido) vs P90 (Círculo con borde).
- **Unidades**: Conversión dinámica entre métrico (m³) e imperial (STB) usando el factor `30.4167` para tasas mensuales.

## 4. Gestión de Errores y Estados de Carga
- **StaleIndicator**: Debe aparecer en la esquina superior derecha cada vez que una petición a la API esté en curso, con el mensaje "Actualizando tablero...".
- **QAQC Alerts**: Si el backend retorna `structure_valid: false`, el componente `QAQCPanel` debe bloquear las acciones de exportación y mostrar una lista de las columnas faltantes.
