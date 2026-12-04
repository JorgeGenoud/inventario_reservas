# Mockup React — Mapa de Inventario y Reservas

Mockup interactivo en **React + TypeScript + Vite** que reproduce exactamente el **layout, la jerarquía visual, la paleta y los controles** de la aplicación actual en Streamlit (`app.py`, `map_enhancements.py`, `.streamlit/config.toml` y `assets/app.css`).

> Este proyecto es un prototipo visual independiente ubicado en `mockup-react/`. No modifica ni requiere ejecutar el backend Python/Streamlit.

---

## Manual de Arranque Rápido

### 1. Requisitos previos
- **Node.js** `v18+` (verificado con `v24.13.0`)
- **npm** `v9+` (verificado con `11.12.1`)

### 2. Instalación de dependencias
Si aún no se instalaron las dependencias en `node_modules/`, ejecutar desde la raíz del proyecto:

```powershell
cd mockup-react
npm install
```

### 3. Levantar el servidor de desarrollo
```powershell
npm run dev
```
Vite iniciará el servidor local (por defecto en `http://localhost:5173`). Abrí esa URL en tu navegador para interactuar con el mockup.

### 4. Compilar para producción / verificar tipos
```powershell
npm run build
```
Para previsualizar el build de producción localmente:
```powershell
npm run preview
```

---

## Estructura de Archivos

```text
mockup-react/
├── ESTRATEGIA_MIGRACION_LAYOUT.md   # Plan de migración 1:1 de Streamlit a React
├── DOCUMENTACION_UI.md              # Detalle técnico de componentes, estado y CSS
├── README.md                        # Este manual de arranque
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
└── src/
    ├── main.tsx                     # Punto de entrada React
    ├── App.tsx                      # Orquestador de layout, estado global y tabs principales
    ├── styles/
    │   └── streamlit.css            # Tokens visuales y estilos fieles a Streamlit
    ├── data/
    │   └── mockData.ts              # Pozos simulados (Vaca Muerta), polígonos KMZ y curvas PoTi
    └── components/
        ├── Sidebar.tsx              # Barra lateral con los 7 expanders y 17 filtros
        ├── ui/
        │   └── StreamlitWidgets.tsx # Primitivas UI (Expander, KpiRow, MultiSelect, Toggle, DataTable)
        └── tabs/
            ├── MapeoTab.tsx         # Tab 1: Mapeo de Inventario (Mapa, Gun Barrel, Mapa EUR, Datos)
            ├── PozosTipoTab.tsx     # Tab 2: Pozos Tipo (Curvas, Mapa GOR PoTi, EUR por Pozo Tipo)
            ├── ResRecTab.tsx        # Tab 3: Volumenes RES-REC
            └── TecnicosTab.tsx      # Tab 4: Volumenes TÉCNICOS
```

---

## Qué se puede probar en el Mockup

1. **Selector 2×2 (`🎛️ Selector`)**: cambiar `Marco` (`SEC` / `PRMS`), `Ver categoría` (`NUEVA` / `PREVIA`), `Color por` (`CAT_RES`, `LANDING`, `AREA`, `POTI`, `AÑO`) y `Etiqueta por` (`PAD`, `POZO`, `NINGUNA`).
2. **Filtros (`🧰 Filtros`)**: seleccionar valores en cualquiera de los 17 multiselects y confirmar con **Aplicar filtros** (o restablecer con **Limpiar filtros**).
3. **Barra de Capas Rápidas**: activar/desactivar `Áreas KMZ`, `AdR vecinas`, `Fluidos KMZ`, `Etiquetas AdR`, `Landing points` y `Sólo rama` sincronizados con `⚙️ Configuración MAPA`.
4. **Leyenda Lateral y Animación**: ocultar/mostrar la leyenda lateral desde `⚙️ Configuración MAPA` y reproducir la evolución por año con el toggle **Generar animación**.
5. **Sub-pestañas y Módulos**: navegar por `Gun Barrel` (activando *Calcular Gun Barrel*), `Mapa de EUR`, `Datos`, `Pozos Tipo`, `Volumenes RES-REC` y `Volumenes TÉCNICOS`.
