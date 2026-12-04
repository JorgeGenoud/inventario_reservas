# ADR-002 — Motor de Cómputo Vectorial Polars + DuckDB (Reemplazo de Pandas)

- **Binds:** `UC-03`, `UC-05`, `UC-06`, `UC-12`, `UC-14`, `UC-15`, `UC-16`, `UC-19`, `UC-UPLOAD` (todos los casos de uso con cómputo pesado)
- **Prevents:** degradación de performance al procesar 6.009+ registros RES-REC, 3.639.688 registros técnicos, 15.592 pozos, o exportaciones Excel de 1.959.074 bytes; dependencia del GIL de Python que limita concurrencia
- **Rule:** Todo el cómputo vectorizado, joins, aggregaciones y transformaciones sobre DataFrames grandes debe realizarse con **Polars 2.0+** (`pl.DataFrame`/`pl.LazyFrame`, expressions Rust SIMD, sin GIL). DuckDB se usa como motor SQL embebido para hash-joins O(1) y staging intermedio cuando sea necesario. La transición entre motores se hace vía **Apache Arrow zero-copy** (`pyarrow 26.0+`). No se permite usar Pandas para operaciones sobre datasets con más de ~1.000 filas en endpoints de producción.
- **Status:** [ADOPTED] — verificado en `backend/src/domain/services/polars_vector_engines.py` y `backend/src/infrastructure/loaders/polars_excel_adapters.py`

## Métricas Verificadas

| Operación | Pandas Legacy | Polars | Mejora |
|-----------|--------------|--------|--------|
| KPIs + Join EUR + Centroides + Agregación RES-REC (54 ms) | ~2.800 ms | **54.69 ms** | ~51x |
| Exportación Excel (UC-16, 117 ms) | ~3.500 ms | **117.88 ms** | ~30x |
| Upload 616 pozos (UC-UPLOAD) | ~12.000 ms | **789.05 ms** | ~15x |
| Exportación TSV (UC-19) | ~800 ms | **6.91 ms** | ~116x |

## Alternativas Consideradas

1. **Pandas + openpyxl (legacy):** Funcional pero extremadamente lento para datasets grandes. El GIL limita la concurrencia en FastAPI.
2. **Dask:** Buen paralelismo pero mayor complejidad y overhead para datasets de este tamaño.
3. **Polars solo (sin DuckDB):** Polars es suficiente para la mayoría de operaciones. DuckDB se añade para hash-joins complejos y consultas SQL ad-hoc cuando la sintaxis de Polars es menos natural.

## Consecuencias

- **Pro:** Performance 30-100x superior, cómputo multihilo automático, sintaxis chainable similar a Pandas pero más segura (lazy evaluation opcional).
- **Con:** Curva de aprendizaje (API de Polars difiere de Pandas en detalles). Necesita `polars>=1.0.0` y `pyarrow>=16.0.0` en requirements.
- **Adopción:** 100% de los motores vectorizados migrados. `polars_vector_engines.py` contiene `compute_kpis_vectorized`, `compute_well_eur_join_vectorized`, `compute_group_centroids_vectorized`, `aggregate_resrec_vectorized`, `aggregate_tecnicos_vectorized`.
