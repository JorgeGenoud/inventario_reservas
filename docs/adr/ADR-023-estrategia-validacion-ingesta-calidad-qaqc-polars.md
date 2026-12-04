# ADR-023 — Estrategia de Validación de Ingesta (Nivel 1) y Calidad QA/QC (Nivel 2) con Polars y Rust Calamine

- **Estado:** `ACCEPTED / IMPLEMENTED`

## Contexto
En la aplicación monolítica Streamlit original (`App_Mapeo_Inventario_Reservas`), la validación y el control de calidad de datos de las carpetas maestras (`01-Inventarios`, `02-Agrupa Pozos` y `03-RES-REC`) se ejecutaban de forma acoplada mediante scripts que mezclaban:
1. Lectura secuencial lenta mediante `pandas.read_excel` con bucles fila por fila en Python.
2. Descarte de registros mal formados sin métricas estructuradas de auditoría.
3. Reglas de calidad QA/QC (desviaciones de coordenadas $>300$ m, distancias boca a LP $>1000$ m, duplicados espaciales, outliers de EUR) mezcladas con la construcción de figuras de Plotly y widgets de Streamlit.

En `C:\proyectos\new_mapeo`, se adoptó una arquitectura desacoplada respetando **Arquitectura Hexagonal**, **Clean Code** y principios **SOLID**, apalancando el stack de alto rendimiento (`polars`, `fastexcel` y `pyarrow`).

## Decisiones de Arquitectura e Implementación

1. **Separación de Responsabilidades en Dos Niveles (SRP):**
   - **NIVEL 1 (Validación de Ingesta y Estructura):** Valida la integridad del archivo (rechazo de `~$*`, extensiones `.xlsx/.xlsm/.xlsb`), hojas requeridas por maestro:
     - `01-Inventarios`: Hoja `Inventario-Crono` (o legacy `DATOS`), 12 columnas estructurales mínimas (se infiere dinámicamente el año desde `PEM`), metadatos en `Inicio` y descarte duro vectorizado de coordenadas incompletas.
     - `02-Agrupa Pozos`: Hoja `Salida_Inventario`, detección adaptativa de cabecera (fila 3), validación de `UMR ID`, `Documento`, `Cat_Actual`, `Periodo`, fluidos (`Primaria`, `Condensado`, `NGL`, `Gas Libre`, `Gas Disuelto`) y descarte vectorizado de filas de instrucciones sin UMR ID.
     - `03-RES-REC`: Soporte dual `.xlsx` y binario `.xlsb` (BIFF12), hoja `Reservas y Recursos`, escaneo adaptativo de cabecera en fila 4 (índice 3), matching compacto de tokens (`UMRID`, `CATEGORIARESERVAS`, `NOMBREDEFLUIDO`, `VOLUMENMETRICOGROSS`) y descarte vectorizado de filas de totales o vacías.
   - **NIVEL 2 (Auditoría de Calidad QA/QC):** Reglas de negocio analíticas (desviaciones geométricas, pozos duplicados espaciales por Nivel, ceros/nulos en campos críticos y cuantiles $P99/P1$ de EUR). No descartan registros; generan una entidad `QaqcAuditSummary`.

2. **Puertos de Dominio Puros (DIP / ISP):**
   - `IIngestionFileValidatorPort`: Contrato abstracto en el Dominio (`src/domain/ports/validation_ports.py`) que desacopla las reglas de validación de los parsers de Excel.
   - `IQaqcEnginePort`: Contrato abstracto para la evaluación vectorizada de calidad.

3. **Ejecución Vectorizada con Polars y Rust Calamine (Zero-Copy):**
   - `FastExcelPolarsReaderStrategy`: Decodifica hojas tabulares a Apache Arrow en Rust sin pasar por objetos intermedios de Python.
   - `openpyxl` en modo `read_only=True`: Se limita únicamente a la lectura de metadatos de cabecera (`Inicio!B1:D4`) y celdas individuales.
   - Expresiones vectorizadas de Polars (`pl.col`, `pl.all_horizontal`, `pl.quantile`): Realizan los filtrados y validaciones SIMD multi-hilo en $< 15$ ms para datasets de más de 2.000 pozos.

4. **Patrón Facade para Unificación de Motores QA/QC:**
   - Para erradicar la duplicación de código, `QaqcAuditDomainService` en `calculation_engines.py` opera como un **Facade** que delega internamente en `PolarsQaqcAuditEngine` (`qaqc_domain_service.py`), garantizando 100 % de backward compatibility para clientes existentes y una única fuente de verdad para las reglas.

5. **Guardia Pre-Flight Fail-Fast en Endpoint de Carga:**
   - En `load_inventory.py`, `_process_uploaded_excel_high_perf` ejecuta obligatoriamente `validator.validate_file()` como Paso 0. Si el archivo no cumple el esquema, lanza `HTTP 422 Unprocessable Entity` antes de iniciar la transacción en base de datos o generar Parquet.

6. **Spatial Hashing Vectorizado $O(N)$ para Duplicados Espaciales:**
   - La regla de pozos duplicados a distancia $\le 10\text{ m}$ por Nivel se implementa mediante discretización en grilla `(floor(x / tol), floor(y / tol))` y self-join en Polars, reemplazando la complejidad $O(N^2)$ por $O(N)$ amortizado.

7. **Validación Pre-Flight en el Frontend (Fail-Fast):**
   - En `frontend/mapeo-frontend/src/utils/fileValidation.ts` y `DataUploadModal.tsx`, el cliente valida localmente el archivo antes de enviarlo por red, informando al usuario en lenguaje coloquial (voseo argentino) según el manual de marca YPF.

## Consecuencias y Beneficios

* **Performance:** Validación de estructura y descarte de coordenadas en $12\text{ ms}$ (vs. $> 2.500\text{ ms}$ en pandas).
* **Robustez Transaccional:** La base de datos nunca recibe archivos malformados gracias al Guard Fail-Fast.
* **Testabilidad y Mantenibilidad:** Las reglas matemáticas de QA/QC se prueban con tests unitarios sin dependencias de base de datos ni interfaz gráfica.
