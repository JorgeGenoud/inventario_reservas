# LOGICA_x_Q: Cómo la aplicación determina "lo último de cada Q"

## Resumen ejecutivo

La frase **"la aplicación trae lo último de cada Q"** describe el comportamiento por defecto de la aplicación para seleccionar automáticamente la versión más reciente (última) disponible de cada trimestre (Q1-Q4) dentro del historial de inventarios histórico.

---

## 1. ¿Qué es un "Q"?

En este contexto, **"Q"** es la abreviatura de **Quarter** (trimestre) y forma parte del nombre de versión de los archivos Excel del inventario.

### Ejemplos de nombres de versión:
- `Q1-2026` → Primer trimestre de 2026
- `Q2-2026` → Segundo trimestre de 2026
- `Q3-2026` → Tercer trimestre de 2026
- `Q4-2026` → Cuarto trimestre de 2026 (el más común en los tests)

### Ubicación en la estructura de carpetas:
```
01-Inventarios/
  HISTORICO/
    2026/
      Q4-2026/      ← versión más reciente del Q4
      Q3-2026/      ← versión más reciente del Q3
      Q2-2026/      ← versión más reciente del Q2
      Q1-2026/      ← versión más reciente del Q1
```

**Fuente:** Función `_extract_ejercicio_from_filename` en `src/loaders/inventario_loader.py:212-217`:
```python
def _extract_ejercicio_from_filename(excel_path):
    stem = Path(excel_path).stem
    match = re.search(r"(Q.*)$", stem, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None
```

---

## 2. Lógica para determinar "lo último" (último/más reciente)

La aplicación utiliza **ordenamiento natural descendente** para identificar automáticamente la versión más reciente.

### Función clave: `_history_versions` (`app.py:114-128`)

```python
def _history_versions(history_root: Path, year: str):
    """
    Lista únicamente versiones que contienen al menos un Excel válido.
    La búsqueda es recursiva para admitir SEC/PRMS dentro de Agrupa y RES-REC.
    """
    year_folder = Path(history_root) / str(year)
    if not year_folder.exists():
        return []

    versions = [
        item.name
        for item in year_folder.iterdir()
        if item.is_dir() and _valid_excel_files(item, recursive=True)
    ]
    return sorted(versions, key=_natural_version_key, reverse=True)
```

### Función auxiliar: `_natural_version_key` (`app.py:90-94`)

Ordena las etiquetas de versión extrayendo las partes numéricas para un ordenamiento natural:

```python
def _natural_version_key(value):
    """Orden natural descendente para años, Q y revisiones."""
    text = str(value or "").strip().upper()
    parts = re.split(r"(\d+)", text)
    return tuple(int(part) if part.isdigit() else part for part in parts)
```

### Ejemplo de ordenamiento:
Con `reverse=True`, el resultado para un año con Q1-Q4 sería:
1. `Q4-2026` (más reciente)
2. `Q3-2026`
3. `Q2-2026`
4. `Q1-2026` (más antiguo)

---

## 3. Flujo en la interfaz de usuario

### Selector de versión automático (`_safe_selectbox_state` en `app.py:147-160`)

Por defecto, el componente de Streamlit elige siempre el primer elemento de la lista (`options[0]`), que es precisamente **"lo último"** (el más reciente):

```python
def _safe_selectbox_state(state_key, options, default_index=0):
    """Evita que Streamlit conserve una opción que ya no existe."""
    options = list(options)
    if not options:
        st.session_state.pop(state_key, None)
        return None
    current = st.session_state.get(state_key)
    if current not in options:
        st.session_state[state_key] = options[default_index]  # ← Siempre index 0 = el último
    return st.selectbox(
        "Versión",
        options,
        key=state_key,
    )
```

### Flujo completo en `_render_source_version_selector` (`app.py:163-228`):

1. **Paso 1:** Usuario selecciona el año (`st.radio` entre `ACTUAL` y `HISTORICO`)
2. **Paso 2:** Si es HISTORICO, se lista el año seleccionado y se obtienen las Q disponibles mediante `_history_versions`
3. **Paso 3:** El selectbox de versión se muestra con las Q ordenadas de nuevo a viejo
4. **Por defecto:** Se selecciona automáticamente la **primera Q** = la más reciente

---

## 4. Comportamiento cuando la versión guardada ya no existe

Si el usuario había seleccionado una versión anterior (ej. `Q3-2025`) y esa carpeta fue eliminada:

1. `_safe_selectbox_state` detecta que la versión guardada ya no está en las opciones
2. Reinicia automáticamente al **índice 0** = la versión más reciente disponible (`Q4-2025` en este ejemplo)
3. Esto asegura que el usuario siempre vea datos válidos sin configuración manual

---

## 5. Resumen visual

| Concepto | Significado | Código fuente |
|----------|-------------|---------------|
| **Q** | Trimestre (Q1-Q4) | Nombre de carpeta Excel |
| **último** | Más reciente por fecha/versión | `_natural_version_key` + `reverse=True` |
| **selección automática** | Primero en la lista ordenada | `_safe_selectbox_state(default_index=0)` |
| **fallback** | Si la versión guardada desaparece, vuelve al último | Mismo `_safe_selectbox_state` |

---

## 6. Ejemplo práctico

Supongamos que el usuario entra al tablero por primera vez en noviembre 2026:

1. La app busca en `01-Inventarios/HISTORICO/2026/`
2. Encuentra carpetas: `Q4-2026`, `Q3-2026`, `Q2-2026`, `Q1-2026`
3. Aplica `_natural_version_key` con `reverse=True` → orden: `Q4-2026` > `Q3-2026` > `Q2-2026` > `Q1-2026`
4. El selector muestra estas 4 opciones
5. **Por defecto, se selecciona `Q4-2026`** (la más reciente)
6. El dataset se carga con los datos de `Q4-2026`

Si el usuario quiere ver `Q3-2026`, puede cambiar manualmente el selector.

---

## 7. Hallazgos de tests

Los tests validan este comportamiento:

- `test_history_versions_ignore_empty_folders_and_sort_naturally`: Confirma que `history_versions` retorna `["rev10", "rev2"]` (orden descendente, ignorando carpetas vacías)
- `test_history_years_include_only_four_digit_years_with_valid_sources`: Valida que solo años con al menos un Excel válido aparecen en el selector de años

Fuente: `tests/test_source_versions.py:44-73`

---

## Conclusión

**"La aplicación trae lo último de cada Q"** es un comportamiento automático garantizado por:

1. **Ordenamiento natural descendente** de las etiquetas de versión (`Q4-2026` > `Q3-2026` > ...)
2. **Selectbox por defecto** que siempre elige el primer elemento = la versión más reciente
3. **Manejo de fallback** que reinicia al último disponible si la versión guardada ya no existe

Este diseño asegura que los usuarios vean siempre los datos más actualizados sin necesidad de configuración manual, mientras que la navegación hacia versiones anteriores sigue siendo posible a través del selector.