# Optimización de una app Streamlit que lee Excel grandes

> Documento de trabajo. El análisis está **inferido** a partir del comportamiento observado (arranque lento, archivos `.pkl` intermedios, secciones que tardan en cargar) sin haber visto el código. Conviene confirmarlo con el checklist del final.

**Contenido**

1. Resumen
2. Cómo funciona hoy (inferido)
3. Qué son los archivos `.pkl`
4. Por qué la app sigue lenta aunque exista el `.pkl`
5. Comparación de formatos
6. ¿Por qué una base de datos? (incluye SQLite vs DuckDB)
7. Separar el ETL de la app
8. Arquitectura recomendada para este caso
9. Página "Actualizar datos"
10. Plan de migración por etapas
11. Checklist para revisar el código actual

---

## 1. Resumen

- Los `.pkl` son un **caché**: guardan el resultado de leer y procesar el Excel para no repetir la parte más lenta. Pero la app sigue cargando **el dataset completo** en memoria.
- La lentitud por sección muy probablemente viene del **modelo de ejecución de Streamlit**: cada interacción y cada cambio de sección vuelve a ejecutar el script. Si la carga no está cacheada, o está cacheada con `st.cache_data` devolviendo un DataFrame enorme, se vuelve a deserializar todo cada vez.
- Como los Excel se actualizan **mensual o trimestralmente**, el trabajo pesado puede hacerse una sola vez por actualización. Arquitectura recomendada: **ETL → Parquet (+ tablas pre-agregadas) → DuckDB → Streamlit**, con una página "Actualizar datos" que corre el ETL y limpia el caché.
- Una **base de datos con servidor** conviene cuando hay varias apps o equipos consumiendo, escrituras concurrentes o necesidad de permisos y auditoría. Antes de eso, vale la pena averiguar si el Excel es una exportación de otro sistema al que se pueda conectar directamente.
- **SQLite** sería una mejora frente al `.pkl`, pero para vistas que agregan muchos datos rinde mejor DuckDB. SQLite encaja bien para guardar el estado de la propia app (registro de cargas, configuración, comentarios).

---

## 2. Cómo funciona hoy (inferido)

1. Streamlit ejecuta el script de arriba a abajo, y lo vuelve a ejecutar en cada interacción del usuario.
2. El código se fija si existe el `.pkl` (y a veces si es más nuevo que el Excel).
3. **Si no existe:** `pd.read_excel(...)`. Es la parte lenta: un `.xlsx` es un ZIP de archivos XML que hay que descomprimir y parsear celda por celda. Después limpia, transforma y guarda con `df.to_pickle(...)`.
4. **Si existe:** `pd.read_pickle(...)`, que es mucho más rápido.

```mermaid
flowchart TD
    A["Usuario abre la app"] --> B["Streamlit ejecuta el script de arriba a abajo"]
    B --> C{"¿Existe el .pkl y es más nuevo que el Excel?"}
    C -- "No" --> D["pd.read_excel: descomprime ZIP y parsea XML (lento)"]
    D --> E["Limpieza y transformaciones"]
    E --> F["df.to_pickle"]
    F --> G["DataFrame completo en memoria"]
    C -- "Sí" --> H["pd.read_pickle (rápido)"]
    H --> G
    G --> I["Renderiza la sección"]
```

---

## 3. Qué son los archivos `.pkl`

*Pickle* es la serialización nativa de Python: una "foto" binaria de un objeto tal como está en memoria (un DataFrame con sus tipos, índice, etc.). Para restaurarlo no hay que parsear nada, solo reconstruir el objeto.

- **Formatos parecidos:** es como un JSON, pero binario y exclusivo de Python. En el mundo de datos sus parientes son **Parquet** y **Feather** (columnares y multiplataforma), y `joblib` o `.npy` (objetos y arrays de Python/NumPy).
- **Analogía:** es como guardar el resultado de un cálculo largo para no volver a correrlo desde cero. Se congela la salida de un paso caro y la próxima vez se parte de ahí.
- **Limitaciones:**
  - Depende de las versiones de Python y pandas: después de una actualización puede no abrir.
  - Solo lo lee Python. Power BI, Excel o un motor SQL no.
  - Cargar un pickle de origen no confiable puede ejecutar código arbitrario.
  - Se carga entero: no se puede leer solo una columna o un subconjunto de filas.

---

## 4. Por qué la app sigue lenta aunque exista el `.pkl`

**Respuesta corta:** muy probablemente sí, se está cargando (o copiando) el `.pkl` completo en cada ejecución del script, y cada interacción o cambio de sección es una ejecución nueva. A eso se suma todo lo que se recalcula después de cargarlo.

### 4.1 El modelo de ejecución de Streamlit

Comparación con Flask: en Flask, lo que está fuera de las rutas corre una sola vez al arrancar el servidor, y cada request ejecuta solo su función. En Streamlit no existe esa separación: **el script entero es la "ruta"**. Todo lo que no esté dentro de una función cacheada se ejecuta de nuevo:

- al abrir la app,
- al tocar cualquier widget (filtro, selector, slider, botón),
- al cambiar de sección o página (en apps multipágina, cada página es un script que se ejecuta al entrar).

Los cachés (`st.cache_data`, `st.cache_resource`) viven en el proceso del servidor y se comparten entre usuarios y páginas. `st.session_state` es por usuario.

```mermaid
sequenceDiagram
    actor U as Usuario
    participant S as Script Streamlit
    participant P as datos.pkl
    U->>S: Abre la app
    S->>P: read_pickle completo
    P-->>S: DataFrame (varios GB)
    S-->>U: Sección 1
    U->>S: Cambia un filtro
    S->>P: read_pickle completo otra vez
    P-->>S: DataFrame (varios GB)
    S-->>U: Sección 1 filtrada
    U->>S: Va a la sección 2
    S->>P: read_pickle completo otra vez
    P-->>S: DataFrame (varios GB)
    S-->>U: Sección 2
```

### 4.2 Causas probables

1. **Sin caché:** `pd.read_pickle` está a nivel de script o en una función sin decorar, y se ejecuta en cada rerun.
2. **Una lectura por sección:** cada página lee su propio `.pkl` (o el mismo) sin compartir caché.
3. **`st.cache_data` con un DataFrame enorme:** `st.cache_data` guarda el resultado serializado y **entrega una copia nueva en cada llamada**, es decir, vuelve a deserializar el DataFrame entero en cada rerun. Evita el disco, pero no el costo de copiar varios GB.
4. **Transformaciones fuera del caché:** el `.pkl` carga rápido, pero después hay `merge`, `groupby`, pivots o conversiones de fechas que se recalculan cada vez.
5. **DataFrame como argumento de una función cacheada:** Streamlit tiene que *hashear* los argumentos para saber si cambiaron. Hashear un DataFrame grande en cada llamada cuesta tiempo.
6. **El Excel se sigue tocando:** por ejemplo, se abre para listar hojas o comparar contenido antes de decidir si usar el `.pkl`. Comparar la fecha de modificación (`os.path.getmtime`) es instantáneo; abrir el Excel no.
7. **Reruns innecesarios:** cada widget dispara una ejecución completa. Con varios filtros encadenados, son varias ejecuciones seguidas.

### 4.3 `st.cache_data` vs `st.cache_resource`

| | `st.cache_data` | `st.cache_resource` |
|---|---|---|
| Qué entrega en cada llamada | Una copia nueva (deserializa) | El mismo objeto en memoria |
| Costo por llamada con un DataFrame de varios GB | Alto | Casi nulo |
| Memoria | Una copia por sesión que lo usa | Una sola instancia |
| Ideal para | Resultados de consultas, tablas chicas o medianas | Conexiones, modelos, datasets grandes de solo lectura |
| Riesgo | Lentitud con objetos enormes | Si alguien lo modifica, cambia para todos |

```mermaid
flowchart LR
    subgraph SC["Sin caché"]
        A1["Cada rerun"] --> A2["Lee el .pkl del disco"] --> A3["Deserializa todo"]
    end
    subgraph CD["st.cache_data"]
        B1["Cada rerun"] --> B2["Deserializa una copia desde memoria"]
    end
    subgraph CR["st.cache_resource"]
        C1["Cada rerun"] --> C2["Devuelve el mismo objeto"]
    end
```

### 4.4 Cómo diagnosticar

Antes de cambiar nada, medir dónde se va el tiempo:

```python
import time
from contextlib import contextmanager

import pandas as pd
import streamlit as st


@contextmanager
def cronometro(etiqueta):
    t0 = time.perf_counter()
    yield
    st.caption(f"{etiqueta}: {time.perf_counter() - t0:.2f} s")


with cronometro("Carga del pkl"):
    df = pd.read_pickle("datos.pkl")

with cronometro("Transformaciones"):
    resumen = df.groupby("pozo").sum(numeric_only=True)
```

También conviene mirar la RAM del proceso en el administrador de tareas mientras se navega entre secciones: si sube varios GB por sesión, hay copias de más.

### 4.5 Arreglos rápidos sin cambiar de formato

**1. Cargar una sola vez y compartir el objeto:**

```python
import os

import pandas as pd
import streamlit as st


@st.cache_resource(max_entries=1)
def cargar_datos(ruta: str, mtime: float) -> pd.DataFrame:
    # mtime cambia cuando se regenera el archivo, y eso invalida el caché.
    # max_entries=1 descarta la versión anterior en lugar de acumularla.
    return pd.read_pickle(ruta)


RUTA = "datos.pkl"
df = cargar_datos(RUTA, os.path.getmtime(RUTA))
```

> **Cuidado:** con `st.cache_resource` todas las sesiones comparten el mismo objeto. No hay que modificarlo en el lugar (`df["col"] = ...`, `inplace=True`). Filtrar con `df[mascara]` o `df.query(...)` devuelve un DataFrame nuevo y es seguro.

**2. Cachear también los cálculos pesados, con argumentos chicos:**

```python
@st.cache_data
def resumen_por_pozo(_df: pd.DataFrame, version: float) -> pd.DataFrame:
    # El guion bajo en _df le indica a Streamlit que no lo hashee.
    # "version" (el mtime del archivo) invalida el caché cuando cambian los datos.
    return _df.groupby("pozo", as_index=False)[["petroleo_m3", "gas_mm3"]].sum()


resumen = resumen_por_pozo(df, os.path.getmtime(RUTA))
```

**3. Limitar los reruns con `st.form` y `st.fragment`:**

```python
# Los filtros dentro de un form solo disparan un rerun al apretar el botón
with st.form("filtros"):
    pozo = st.selectbox("Pozo", pozos)
    desde = st.date_input("Desde")
    st.form_submit_button("Aplicar")


# Al interactuar con un widget dentro de un fragment, solo se re-ejecuta el fragment
@st.fragment
def seccion_grafico(df, pozos):
    pozo = st.selectbox("Pozo para el gráfico", pozos)
    st.line_chart(df[df["pozo"] == pozo], x="fecha", y="petroleo_m3")
```

---

## 5. Comparación de formatos

| Formato | Lectura | Guarda tipos | Tamaño en disco | Quién lo lee | Lectura parcial | Observaciones |
|---|---|---|---|---|---|---|
| `.xlsx` / `.xlsm` | Muy lenta (ZIP + XML) | Parcial | Medio | Personas, casi cualquier herramienta | Por hoja (igual parsea) | Bueno para humanos, malo como fuente de una app |
| `.csv` | Media | No | Grande | Todo | No | Cuidado con separador, decimal y encoding |
| `.pkl` | Rápida | Sí | Grande | Solo Python (misma versión) | No | Riesgo de seguridad con archivos ajenos |
| `.parquet` | Rápida | Sí | Chico (comprimido) | pandas, Polars, DuckDB, Spark, Power BI | Por columnas y filtros | Estándar para datos analíticos |
| Base de datos | Trae solo lo pedido | Sí, con restricciones | — | Cualquier herramienta con SQL | Sí (SQL, índices) | Requiere infraestructura |

**Ranking como fuente de la app:** xlsx < csv < Parquet ≈ base de datos.

### 5.1 ¿CSV en lugar de Excel?

**Es mejor que Excel, pero peor que Parquet.**

**A favor**

- Es texto plano, sin ZIP ni XML, así que se lee mucho más rápido.
- Lo leen directo pandas (`engine="pyarrow"`), Polars y DuckDB (`SELECT * FROM 'datos.csv'`).

**En contra**

- **No guarda tipos.** Todo se infiere: las fechas pueden salir mal y los códigos pierden los ceros a la izquierda (`00123` → `123`).
- **Formato regional.** Excel en español exporta con `;` como separador y `,` como decimal. Si no se indica, los números se leen como texto.
- **Encoding.** "CSV UTF-8" guarda con BOM (`utf-8-sig`); el "CSV delimitado" clásico de Windows en español suele salir en `cp1252`.
- **Solo valores.** Pierde fórmulas y macros. Si el `.xlsm` calcula algo con macros, hay que confirmar que el valor final ya esté en las celdas.
- **Una hoja por archivo**, y pesa más que el xlsx porque no está comprimido.

Lectura con tipos explícitos:

```python
df = pd.read_csv(
    "datos.csv",
    sep=";",
    decimal=",",
    encoding="utf-8-sig",   # probar "cp1252" si aparecen caracteres raros
    dtype={"pozo": "string"},   # conserva ceros a la izquierda
    parse_dates=["fecha"],
    dayfirst=True,
)
```

**Recomendación:** CSV está bien como archivo de **entrada**, pero hay que convertirlo a Parquet o a la base de datos en el ETL, con los tipos definidos. La app no debería leer ni Excel ni CSV.

---

## 6. ¿Por qué una base de datos?

Hoy la app carga **todo** el dataset en memoria para mostrar una parte. Con una base de datos se pide solo lo que necesita cada pantalla, mediante una consulta filtrada, en lugar de traer la tabla entera para mirar unas pocas filas.

**Argumentos**

- **Memoria y velocidad.** La base filtra, agrega y usa índices del lado del servidor. Streamlit recibe 5.000 filas en lugar de 5 millones.
- **Varios usuarios.** Si 10 personas abren la app, cada sesión puede terminar con su propia copia del DataFrame. La base está pensada para atender muchas consultas a la vez.
- **Cargas incrementales.** Con Excel o pickle, si cambia un dato se reprocesa todo. En una base se agrega o actualiza solo lo nuevo.
- **Fuente única de verdad.** Power BI, notebooks y otras apps leen lo mismo, sin copias de Excel dando vueltas.
- **Integridad.** La base fuerza tipos, claves y restricciones. En Excel alguien renombra una columna o combina celdas y la app se rompe.
- **Seguridad y auditoría.** Permisos por usuario o tabla, y registro de qué se cargó y cuándo.

**Cuándo no hace falta:** con un solo escritor, datos mayormente de lectura y actualización mensual o trimestral, **Parquet + DuckDB** alcanza. DuckDB también puede guardar todo en un único archivo `.duckdb` con tablas y SQL, sin servidor. Es un buen punto intermedio, y el SQL se reutiliza si más adelante se migra a una base con servidor. La comparación con SQLite está en la sección 6.1.

**Antes de decidir:** muchas veces el Excel es una exportación de otro sistema (una base corporativa, un sistema de producción, un data warehouse). Si es así, conectarse al origen elimina el Excel del circuito.

```mermaid
flowchart TD
    A{"¿Los datos ya existen en un sistema corporativo?"} -- "Sí" --> B["Conectarse al origen y sacar el Excel del circuito"]
    A -- "No" --> C{"¿Varias apps, equipos o escrituras concurrentes?"}
    C -- "Sí" --> D["Base de datos con servidor (PostgreSQL, SQL Server, etc.)"]
    C -- "No" --> E{"¿Actualización mensual o trimestral y mayormente lectura?"}
    E -- "No" --> D
    E -- "Sí" --> G{"¿Qué hacen las vistas?"}
    G -- "Totales, agrupaciones, tendencias" --> F["Parquet + DuckDB"]
    G -- "Búsquedas puntuales o edición registro por registro" --> H["SQLite"]
```

### 6.1 ¿SQLite o DuckDB?

SQLite sería una mejora clara frente al `.pkl`, pero para este caso DuckDB encaja mejor. Los dos son bases de datos **embebidas**: un solo archivo, sin servidor, dentro del mismo proceso de la app. La diferencia está en para qué están optimizados:

- **SQLite** es transaccional (OLTP): leer y escribir registros sueltos, uno por vez.
- **DuckDB** es analítico (OLAP): recorrer y agregar columnas enteras, que es lo que hace una app de reportes.

```mermaid
flowchart LR
    Q["SUM(petroleo_m3)"]
    subgraph FILAS["SQLite: guarda por filas"]
        F1["001 · 2026-09-01 · 51.4 · 3.4"]
        F2["001 · 2026-09-02 · 7.3 · 4.4"]
        F3["002 · 2026-09-01 · 38.5 · 0.9"]
    end
    subgraph COLUMNAS["DuckDB: guarda por columnas"]
        C1["pozo: 001, 001, 002"]
        C2["fecha: 09-01, 09-02, 09-01"]
        C3["petroleo_m3: 51.4, 7.3, 38.5"]
        C4["gas_mm3: 3.4, 4.4, 0.9"]
    end
    Q -->|"recorre todas las filas completas"| FILAS
    Q -->|"lee solo una columna"| C3
```

| | SQLite | DuckDB |
|---|---|---|
| Pensado para | Transacciones: leer y escribir registros sueltos | Análisis: recorrer y agregar columnas enteras |
| Almacenamiento | Por filas | Por columnas, comprimido |
| Búsqueda puntual (un pozo) | Muy rápida con índice | Rápida |
| Agregaciones sobre millones de filas | Lenta en comparación | Muy rápida |
| Tipos | Débiles, sin tipo fecha real | Estrictos, con `DATE` y `TIMESTAMP` |
| Instalación | Incluido en Python | `pip install duckdb` |
| Lee Parquet y CSV directo | No | Sí |
| Escrituras | Transacciones; varios procesos con bloqueo | Transacciones; un solo proceso escritor a la vez |
| Desde Streamlit (varios hilos) | Conexión por operación o `check_same_thread=False` | `.cursor()` por hilo |

**Ventajas de SQLite frente al `.pkl`**

- Viene con Python (`sqlite3`), sin instalar nada.
- Se consulta solo lo necesario, y con índices (por ejemplo, en `pozo` y `fecha`) buscar un pozo es instantáneo.
- Transacciones: si una actualización falla a mitad de camino, se revierte sola. Reemplaza el truco del archivo temporal.
- Varios lectores a la vez, y en modo WAL pueden seguir leyendo mientras alguien escribe.

**Desventajas frente a DuckDB**

- **Agregaciones lentas** sobre millones de filas, porque recorre fila por fila.
- **Tipos débiles:** no tiene tipo fecha. Las fechas se guardan como texto o número y hay que convertirlas al leer.
- **Archivo más pesado** que Parquet, y `to_sql` con millones de filas es lento si no se carga por lotes (`chunksize`).
- **Menos portable:** Power BI o Polars leen Parquet directo; SQLite necesita un driver.

**Cuándo elegir cada uno**

- **DuckDB:** secciones con totales, agrupaciones y tendencias; datos que llegan como archivos; uso mayormente de lectura. Es este caso.
- **SQLite:** secciones que buscan registros puntuales y casi no agregan; datos que se editan registro por registro desde la app; proyectos donde no se pueden sumar dependencias.

**Combinación recomendada:** DuckDB sobre Parquet para los datos analíticos, y SQLite para el **estado de la propia app**: registro de cargas, configuración, usuarios, comentarios o correcciones. El `cargas.csv` del ETL de la sección 8 podría vivir ahí.

```mermaid
flowchart LR
    APP["App Streamlit"] -->|"consultas analíticas"| DUCK["DuckDB"]
    DUCK --> PQ[("data/*.parquet")]
    APP -->|"lee y escribe estado"| LITE[("app.db (SQLite)")]
    LITE --- L1["Registro de cargas"]
    LITE --- L2["Configuración y usuarios"]
    LITE --- L3["Comentarios o correcciones"]
```

**SQLite desde Streamlit**

Una conexión `sqlite3` por defecto no se puede usar desde otro hilo, y Streamlit atiende cada sesión en un hilo distinto. Lo más simple y seguro es abrir una conexión por operación, que en SQLite es barato:

```python
# app_db.py: estado de la app en SQLite
import sqlite3
from contextlib import closing

RUTA = "app.db"


def ejecutar(sql: str, params=()):
    # closing() cierra la conexión; el segundo "con" hace commit o rollback.
    # Ojo: "with sqlite3.connect(...)" solo hace commit, no cierra la conexión.
    with closing(sqlite3.connect(RUTA)) as con, con:
        return con.execute(sql, params).fetchall()


ejecutar("PRAGMA journal_mode=WAL")  # queda guardado en el archivo
ejecutar("""
    CREATE TABLE IF NOT EXISTS cargas (
        fecha_carga TEXT, archivo TEXT, periodo TEXT, filas INTEGER
    )
""")
ejecutar(
    "INSERT INTO cargas VALUES (datetime('now', 'localtime'), ?, ?, ?)",
    ("sep.xlsx", "2026-09", 84),
)
```

Alternativa con SQLAlchemy (hay que instalarlo), que maneja las conexiones solo:

```python
conn = st.connection("app", type="sql", url="sqlite:///app.db")
df = conn.query("SELECT * FROM cargas ORDER BY fecha_carga DESC", ttl=0)
```

**Cómo compararlos con los datos reales**

Conviene medir con el mismo DataFrame que usa la app hoy y con las consultas reales de cada sección. Con pocos miles de filas cualquier motor responde al instante y la comparación no dice nada.

```python
# comparar_motores.py
import sqlite3
import time

import duckdb
import pandas as pd

df = pd.read_pickle("datos.pkl")  # el mismo DataFrame que usa la app hoy

lite = sqlite3.connect("prueba.db")
df.to_sql("produccion", lite, if_exists="replace", index=False, chunksize=50_000)
lite.execute("CREATE INDEX IF NOT EXISTS ix_pozo_fecha ON produccion (pozo, fecha)")

duck = duckdb.connect("prueba.duckdb")
duck.register("origen", df)
duck.execute("CREATE OR REPLACE TABLE produccion AS SELECT * FROM origen")

# Reemplazar por las consultas reales de cada sección.
# Ojo con las fechas, la sintaxis cambia entre motores:
#   SQLite: strftime('%Y-%m', fecha)   DuckDB: strftime(fecha, '%Y-%m')
CONSULTAS = {
    "un pozo": "SELECT * FROM produccion WHERE pozo = '001'",
    "total por pozo": "SELECT pozo, SUM(petroleo_m3) FROM produccion GROUP BY pozo",
}


def medir(con, sql, repeticiones=5):
    tiempos = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        con.execute(sql).fetchall()
        tiempos.append(time.perf_counter() - t0)
    return min(tiempos)


for nombre, sql in CONSULTAS.items():
    for motor, con in [("SQLite", lite), ("DuckDB", duck)]:
        print(f"{nombre:16} {motor:7} {medir(con, sql):.4f} s")
```

---

## 7. Separar el ETL de la app

ETL significa *Extract, Transform, Load*: leer el origen, dejarlo limpio y tipado, y guardarlo en un formato rápido. La idea es que la app **solo consuma** datos ya preparados y nunca toque el Excel.

```mermaid
flowchart LR
    subgraph ORIGEN["Origen"]
        X["Excel / CSV en carpeta compartida"]
    end
    subgraph PROCESO["ETL (proceso aparte)"]
        E1["Extract: calamine o Polars"] --> E2["Transform: limpiar, tipar, validar"] --> E3["Load: upsert + registro de la corrida"]
    end
    subgraph ALMACEN["Almacenamiento"]
        DB[("Base de datos o Parquet")]
    end
    subgraph APP["App Streamlit"]
        Q["SQL filtrado por sección"] --> V["Vista"]
    end
    X --> E1
    E3 --> DB
    DB --> Q
```

**Secuencia**

1. **Origen:** los Excel o CSV llegan a una carpeta compartida o SharePoint.
2. **ETL** (programado, disparado a mano o desde la app):
   - *Extract:* lee el archivo con `engine="calamine"` (pandas 2.2+) o Polars.
   - *Transform:* limpia, tipa, valida y elimina duplicados.
   - *Load:* guarda en la base o en Parquet y registra la corrida (fecha, filas, errores).
3. **App:** arma una consulta con los filtros que elige el usuario.
4. **Resultado:** la app arranca en segundos, porque el trabajo pesado se hizo antes.

Ejemplo de consulta desde Streamlit contra una base de datos (requiere configurar `[connections.sql]` en `secrets.toml` y tener SQLAlchemy instalado):

```python
conn = st.connection("sql")
df = conn.query(
    "SELECT * FROM produccion WHERE pozo = :p AND fecha >= :f",
    params={"p": pozo, "f": desde},
    ttl=600,
)
```

---

## 8. Arquitectura recomendada para este caso

Datos que cambian una vez por mes o trimestre, una sola persona que los actualiza y muchas lecturas. Para ese perfil, **Parquet + DuckDB** da casi todos los beneficios de una base de datos sin servidor que mantener:

- DuckDB consulta los Parquet con SQL y **lee solo las columnas y filas necesarias**.
- Cada sección pide lo suyo, en lugar de cargar el dataset entero.
- El ETL corre una vez por actualización y deja listas **tablas pre-agregadas** para las vistas pesadas.

```mermaid
flowchart TD
    subgraph APP["App Streamlit"]
        UP["Página Actualizar datos"]
        S1["Sección 1"]
        S2["Sección 2"]
        S3["Sección N"]
    end
    UP -->|"sube Excel o CSV"| ETL["etl.py: leer, validar, limpiar, agregar"]
    ETL -->|"escritura atómica"| PQ[("data/*.parquet")]
    ETL -->|"respalda la versión anterior"| HIST[("data/historico/")]
    UP -->|"st.cache_data.clear()"| CACHE["Caché de Streamlit"]
    S1 & S2 & S3 --> CACHE
    CACHE -->|"si no está en caché"| DUCK["DuckDB: SQL sobre Parquet"]
    DUCK --> PQ
```

### 8.1 Estructura del proyecto

```text
app/
├── app.py                      # entrada y navegación
├── etl.py                      # lógica de carga, sin Streamlit
├── data.py                     # consultas cacheadas con DuckDB
├── pages/
│   ├── 1_Produccion.py
│   ├── 2_Resumen.py
│   └── 9_Actualizar_datos.py
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml
└── data/
    ├── produccion/
    │   ├── periodo=2026-08/datos.parquet
    │   └── periodo=2026-09/datos.parquet
    ├── agregados/
    │   └── resumen_mensual.parquet
    ├── historico/
    └── cargas.csv              # registro de cada actualización
```

Clave: `etl.py` **no importa Streamlit**. Se puede ejecutar desde la página de actualización o desde la terminal o un programador de tareas (`python etl.py archivo.xlsx 2026-09`).

Dependencias: `pip install pandas pyarrow python-calamine duckdb streamlit`.

### 8.2 `etl.py`

Las columnas son de ejemplo; hay que ajustarlas al Excel real.

```python
# etl.py: no depende de Streamlit
import csv
import shutil
import sys
from pathlib import Path

import duckdb
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"

# Ejemplo: ajustar a las columnas reales
ESQUEMA = {
    "pozo": "string",
    "fecha": "datetime64[ns]",
    "petroleo_m3": "float64",
    "gas_mm3": "float64",
}


def leer(ruta: Path) -> pd.DataFrame:
    # dtype en "pozo" evita que "001" se convierta en 1 (pasa también con Excel)
    if ruta.suffix.lower() == ".csv":
        return pd.read_csv(ruta, sep=";", decimal=",", encoding="utf-8-sig",
                           dtype={"pozo": "string"})
    return pd.read_excel(ruta, sheet_name="Datos", engine="calamine",
                         dtype={"pozo": "string"})


def validar(df: pd.DataFrame) -> None:
    faltantes = set(ESQUEMA) - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas: {sorted(faltantes)}")
    if df["pozo"].isna().any():
        raise ValueError("Hay filas sin pozo")


def transformar(df: pd.DataFrame) -> pd.DataFrame:
    df = df[list(ESQUEMA)].copy()
    df["fecha"] = pd.to_datetime(df["fecha"], dayfirst=True)
    return df.astype(ESQUEMA).drop_duplicates()


def escribir_atomico(df: pd.DataFrame, destino: Path) -> None:
    # Escribe a un temporal y renombra: la app nunca ve un archivo a medio escribir
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + ".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(destino)


def respaldar(destino: Path, periodo: str) -> None:
    if destino.exists():
        sello = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
        copia = DATA / "historico" / f"produccion_{periodo}_{sello}.parquet"
        copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(destino, copia)


def recalcular_agregados() -> None:
    # Tablas chicas, listas para mostrar en las secciones pesadas
    fuente = (DATA / "produccion").as_posix()
    df = duckdb.connect().execute(f"""
        SELECT pozo,
               date_trunc('month', fecha) AS mes,
               sum(petroleo_m3) AS petroleo_m3,
               sum(gas_mm3) AS gas_mm3
        FROM read_parquet('{fuente}/*/*.parquet', hive_partitioning = true)
        GROUP BY ALL
        ORDER BY pozo, mes
    """).df()
    escribir_atomico(df, DATA / "agregados" / "resumen_mensual.parquet")


def registrar(archivo: str, periodo: str, filas: int) -> None:
    log = DATA / "cargas.csv"
    nuevo = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha_carga", "archivo", "periodo", "filas"])
        w.writerow([pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), archivo, periodo, filas])


def procesar_archivo(ruta, periodo: str) -> int:
    ruta = Path(ruta)
    df = leer(ruta)
    validar(df)              # si falla, no se toca nada
    df = transformar(df)
    destino = DATA / "produccion" / f"periodo={periodo}" / "datos.parquet"
    respaldar(destino, periodo)
    escribir_atomico(df, destino)
    recalcular_agregados()
    registrar(ruta.name, periodo, len(df))
    return len(df)


if __name__ == "__main__":
    # Uso: python etl.py archivo.xlsx 2026-09
    print(procesar_archivo(sys.argv[1], sys.argv[2]), "filas")
```

### 8.3 `data.py`

```python
# data.py: consultas cacheadas
from pathlib import Path

import duckdb
import streamlit as st

DATA = (Path(__file__).resolve().parent / "data").as_posix()
PRODUCCION = f"read_parquet('{DATA}/produccion/*/*.parquet', hive_partitioning = true)"
RESUMEN = f"read_parquet('{DATA}/agregados/resumen_mensual.parquet')"


@st.cache_resource
def _con() -> duckdb.DuckDBPyConnection:
    # En memoria: los Parquet se leen en cada consulta, no se copian
    return duckdb.connect()


def consultar(sql: str, params=None):
    # Streamlit atiende cada sesión en su propio hilo y una conexión DuckDB
    # no es thread-safe: .cursor() crea una conexión hija para el hilo
    return _con().cursor().execute(sql, params or []).df()


@st.cache_data(ttl="7d")
def lista_pozos() -> list:
    return consultar(f"SELECT DISTINCT pozo FROM {RESUMEN} ORDER BY pozo")["pozo"].tolist()


@st.cache_data(ttl="7d", show_spinner="Consultando...")
def produccion_pozo(pozo: str, desde):
    return consultar(f"""
        SELECT fecha, petroleo_m3, gas_mm3
        FROM {PRODUCCION}
        WHERE pozo = ? AND fecha >= ?
        ORDER BY fecha
    """, [pozo, desde])


@st.cache_data(ttl="7d")
def resumen_mensual():
    return consultar(f"SELECT * FROM {RESUMEN}")
```

### 8.4 Uso en una sección

```python
# pages/1_Produccion.py
import streamlit as st

from data import lista_pozos, produccion_pozo

st.title("Producción por pozo")
pozo = st.selectbox("Pozo", lista_pozos())
desde = st.date_input("Desde")
df = produccion_pozo(pozo, desde)
st.line_chart(df, x="fecha", y=["petroleo_m3", "gas_mm3"])
```

Cada sección trae solo sus filas y columnas: arranca rápido y usa poca RAM. Las vistas que muestran totales leen `resumen_mensual()`, que tiene cientos de filas en lugar de millones.

---

## 9. Página "Actualizar datos"

Con actualizaciones mensuales o trimestrales, correr el ETL desde la propia app es razonable: tarda lo que tarde, pero una sola vez por período.

```mermaid
sequenceDiagram
    actor A as Responsable de datos
    participant UI as Página Actualizar
    participant ETL as etl.py
    participant FS as data/
    participant C as Caché Streamlit
    A->>UI: Sube el archivo y elige el período
    UI->>ETL: procesar_archivo(ruta, periodo)
    ETL->>ETL: Leer con calamine
    ETL->>ETL: Validar columnas y datos
    alt Validación falla
        ETL-->>UI: Error con detalle
        UI-->>A: Muestra qué falló, no se modificó nada
    else Validación OK
        ETL->>ETL: Limpiar y tipar
        ETL->>FS: Copia la versión actual a historico/
        ETL->>FS: Escribe el temporal y lo renombra
        ETL->>FS: Recalcula agregados y registra la carga
        ETL-->>UI: Cantidad de filas cargadas
        UI->>C: st.cache_data.clear()
        UI-->>A: Datos actualizados
    end
```

```python
# pages/9_Actualizar_datos.py
import re
import tempfile
from pathlib import Path

import streamlit as st

from etl import procesar_archivo

st.title("Actualizar datos")

if st.text_input("Clave", type="password") != st.secrets["clave_admin"]:
    st.stop()

archivo = st.file_uploader("Archivo de origen", type=["xlsx", "xlsm", "csv"])
periodo = st.text_input("Período (AAAA-MM)", placeholder="2026-09")
periodo_ok = re.fullmatch(r"\d{4}-\d{2}", periodo) is not None

if st.button("Procesar", disabled=not (archivo and periodo_ok)):
    with st.status("Procesando archivo...", expanded=True) as estado:
        try:
            with tempfile.TemporaryDirectory() as tmp:
                ruta = Path(tmp) / archivo.name
                ruta.write_bytes(archivo.getbuffer())
                st.write("Leyendo, validando y guardando...")
                filas = procesar_archivo(ruta, periodo)
            st.cache_data.clear()
            estado.update(label=f"Listo: {filas:,} filas para {periodo}", state="complete")
        except ValueError as e:
            estado.update(label="El archivo no pasó la validación", state="error")
            st.error(str(e))
```

**Buenas prácticas**

- **Validar antes de escribir:** columnas, tipos, nulos, rangos razonables y que las fechas correspondan al período elegido. Si algo falla, no se toca nada.
- **Escritura atómica:** temporal + renombrado, para que ningún usuario lea un archivo a medio escribir. En Windows el renombrado falla si otro proceso tiene el archivo abierto.
- **Respaldo:** la versión anterior queda en `historico/`. Volver atrás es copiarla de nuevo a su lugar.
- **Particionar por período** si cada archivo corresponde a un mes o trimestre (como en el ejemplo). Si cada Excel es una foto completa, se reemplaza un solo Parquet, también con respaldo.
- **Limpiar el caché** después de cargar: `st.cache_data.clear()` limpia todo; `produccion_pozo.clear()` limpia una función puntual. Si la app corre en varios procesos o servidores, cada uno tiene su caché: el `ttl` funciona como red de seguridad.
- **Restringir el acceso:** una clave en `st.secrets` (como en el ejemplo) o la autenticación que ya use la app.
- **Tamaño de subida:** el límite por defecto de Streamlit es 200 MB. Se cambia en `.streamlit/config.toml`:

  ```toml
  [server]
  maxUploadSize = 1000  # MB
  ```

- **ETL largos:** si tarda varios minutos, conviene lanzarlo como proceso aparte (`subprocess.Popen(["python", "etl.py", ruta, periodo])`) y que la página muestre el estado leyendo `cargas.csv` o un log, para no depender de que la pestaña quede abierta.

---

## 10. Plan de migración por etapas

Ordenado de mayor impacto y menor esfuerzo a menor impacto y mayor esfuerzo. Los esfuerzos son orientativos.

| Etapa | Cambio | Impacto esperado | Esfuerzo |
|---|---|---|---|
| 0 | Medir con el cronómetro (sección 4.4) | Saber dónde se va el tiempo | Minutos |
| 1 | Carga con `st.cache_resource(max_entries=1)` | Las secciones dejan de recargar el `.pkl` | Una función |
| 2 | Cachear cálculos pesados, usar `st.form` y `st.fragment` | Menos reruns y menos recálculo | Horas |
| 3 | Reemplazar `.pkl` por Parquet con tipos explícitos y motor calamine | Archivos portables y ETL más rápido | Horas |
| 4 | Extraer `etl.py` y crear la página "Actualizar datos" | La app nunca toca el Excel | 1 a 2 días |
| 5 | DuckDB por sección y tablas pre-agregadas | Arranque en segundos y RAM baja | 1 a 2 días |
| 6 | Evaluar base de datos o conexión directa al origen | Fuente única y multiusuario | Depende del entorno |

Las etapas 1 y 2 solas probablemente resuelvan buena parte de la lentitud por sección. Las 3 a 5 eliminan el problema de raíz.

---

## 11. Checklist para revisar el código actual

- [ ] ¿Dónde se llaman `read_pickle` y `read_excel`? ¿Cuántas veces y en qué páginas?
- [ ] ¿Se usa `@st.cache_data` o `@st.cache_resource`? ¿Qué devuelve cada función cacheada y cuánto pesa?
- [ ] ¿Se pasa el DataFrame completo como argumento a funciones cacheadas?
- [ ] ¿Hay `merge`, `groupby`, pivots o conversiones fuera de funciones cacheadas?
- [ ] ¿Algo abre el Excel en cada arranque aunque exista el `.pkl` (listar hojas, comparar contenido)?
- [ ] ¿Las macros del `.xlsm` calculan algo que la app necesita, o los valores ya están en las celdas?
- [ ] ¿Cuánto pesa el `.pkl` y cuánta RAM usa el proceso al navegar entre secciones?
- [ ] ¿Cuántas personas usan la app a la vez?
- [ ] ¿Las secciones muestran totales y tendencias, o buscan registros puntuales? Eso define DuckDB o SQLite.
- [ ] ¿El Excel se genera a mano o es una exportación de otro sistema?
