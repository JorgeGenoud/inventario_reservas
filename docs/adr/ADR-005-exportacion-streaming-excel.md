# ADR-005 — Exportación Streaming en Memoria con XlsxWriter + BytesIO + StreamingResponse

- **Binds:** `UC-16`, `UC-19`, `UC-UPLOAD` (exportaciones Excel y TXT)
- **Prevents:** escribir archivos temporales de 2 MB+ en disco del servidor; latencia de escritura en disco ralentizando respuestas HTTP; consumo de memoria al generar el archivo completo antes de enviar
- **Rule:** Toda exportación Excel se genera con **`xlsxwriter 3.2.9`** dentro de un `BytesIO` en memoria (`in_memory=True`), sin escribir ningún archivo temporal en disco. La respuesta HTTP se envía mediante **`fastapi.responses.StreamingResponse`** con `media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"`. La exportación TSV usa `export_dataframe_to_tsv_bytes` con tabuladores (`\t`) y `StreamingResponse` de `text/tab-separated-values`.
- **Status:** [ADOPTED] — verificado en `backend/src/infrastructure/loaders/polars_excel_adapters.py` y `backend/src/application/use_cases/masters_pipeline.py`

## Métricas Verificadas

| Exportación | Tamaño | Tiempo |
|-------------|--------|--------|
| Excel multi-report (UC-16) | 1.959.074 bytes | **117.88 ms** |
| TSV multi-report (UC-19) | 247 KB | **6.91 ms** |

## Alternativas Consideradas

1. **openpyxl a disco:** Escritura síncrona en disco, latencia de I/O, riesgo de archivos huérfanos si falla la respuesta.
2. **Pandas `to_excel` en memoria:** Más lento que XlsxWriter y sin control fino de formato.
3. **Generación en frontend:** Requiere transferir todos los datos al navegador, consumiendo ancho de banda y memoria del cliente.

## Consecuencias

- **Pro:** Velocidad de exportación 30x superior a Pandas+openpyxl. Sin footprint en disco. Streaming progresivo al cliente.
- **Con:** XlsxWriter no soporta lectura/edición (solo escritura). Formateo avanzado requiere learning curve.
- **Adopción:** `PolarsXlsxWriterStreamingExporter` implementado y conectado a `UC-16` y `UC-19`. Soporta 5 reportes: `inventory`, `qaqc`, `classification`, `balance`, `pa_compare`.
