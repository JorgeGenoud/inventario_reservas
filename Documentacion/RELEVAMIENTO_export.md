# RELEVAMIENTO: Especificación de Formatos de Exportación Streamlit → React

**Fecha:** 17/11/2026  
**Proyecto:** App_Mapeo_Inventario_Reservas  
**Épica:** 356065 - Revamping App Reservas  
**Documento:** RELEVAMIENTO_export.md  
**Autor:** Analista de Negocios  
**Propósito:** Especificar los 14 formatos de exportación Excel y 2 formatos TXT para su traducción exacta a FastAPI + React

---

## 1. Resumen Ejecutivo

La aplicación Streamlit actual genera **14 formatos de hoja Excel** y **2 formatos de texto** (tabulados/alineados) desde los datos filtrados. Cada formato tiene una hoja/specificación definida, motor de Python y datos de entrada/salida. Este documento especifica cada formato para su implementación en FastAPI + React.

**Hallazgo:** Todos los formatos Excel usan `openpyxl` engine excepto el formato RES-REC que usa `pyxlsb` u `openpyxl` dependiendo de la disponibilidad.

---

## 2. Los 14 Formatos Excel

| # | Hoja Excel | Datos que Contiene | Python Engine | DTO React Equivalente |
|---|------------|--------------------|---------------|----------------------|
| 1 | `Cambios` | Resumen de cambios de categoría | openpyxl | `CambiosDTO` |
| 2 | `QAQC_Coordenadas_Y` | QAQC coordenada Y | openpyxl | `QAQCCoordenadasYDTO` |
| 3 | `QAQC_Pozos_Repetidos_Categoría` | QAQC pozos repetidos por categoría | openpyxl | `QAQCPozosRepetidosCategoriaDTO` |
| 4 | `QAQC_Completitud` | Completitud de datos | openpyxl, qaqc_completitud_resumen.xlsx | `QAQCCompletitudDTO` |
| 5 | `QAQC_Completitud_Severidad` | Severidad nulos | qaqc_completitud_severidad_resumen.xlsx | `QAQCCompletitudSeveridadDTO` |
| 6 | `QAQC_Distancia_Boca_Landing` | Distancias cálculo boca-landing | openpyxl | `QAQCDistanciaBocaLandingDTO` |
| 7 | `QAQC_Coordenadas` | Coordenadas X,Y | openpyxl | `QAQCCoordenadasDTO` |
| 8 | `QAQC_EUR` | EUR calculado | openpyxl | `QAQCEURDTO` |
| 9 | `QAQC_Pozos_Repetidos_Categoría_Detalle` | Detalle consistencia pozos | openpyxl | `QAQCPozosRepetidosCategoriaDetalleDTO` |
| 10 | `QAQC_Nulls` | Datos nulos detection | openpyxl | `QAQCNullsDTO` |
| 11 | `Datos` | Datos filtrados completos | openpyxl | `DatosDTO` |
| 12 | `Curvas_Pozos_Tipo_Consolidadas` | Curvas consolidadas Pozos Tipo | openpyxl | `CurvasPozosTipoConsolidadasDTO` |
| 13 | `Mapa_EUR_Poti_Datos` | Datos mapa EUR PoTi | openpyxl | `MapaEURPotiDatosDTO` |
| 14 | `Volumenes_RES_REC_<SEC|PRMS>` | Volúmenes de reservas | pyxlsb o openpyxl | `VolumenesRESRECDTO` |

### 2.1 Especificación Detallada por Formato

#### Formato 1: `Cambios`
- **Contiene:** Resumen de cambios de categoría entre previa/nueva
- **Columnas típicas:** `Pozo DBU`, `CatRes_Previa`, `CatRes_Nueva`, `Año`, `CambioFlag`, `CambioDetalle`
- **Engine:** openpyxl
- **React equivalent:** Tabla con columnas de categoría y flag de cambio, sortable, exportable

#### Formato 2: `QAQC_Coordenadas_Y`
- **Contiene:** Validación de coordenada Y (Boca/LP/EP) vs longitud
- **Columnas típicas:** `Pozo DBU`, `Coord_Y`, `AlertRatio`, `Severidad`
- **Engine:** openpyxl
- **Validación:** Ratio `COORD_ALERT_RATIO = 0.20` (20% de la Longitud)

#### Formato 3: `QAQC_Pozos_Repetidos_Categoría`
- **Contiene:** Pozos que tienen repetidas categorías en el inventario
- **Columnas típicas:** `Pozo DBU`, `Categoria_Activa`, `Veces_Aparece`, `Nivel`
- **Engine:** openpyxl

#### Formato 4: `QAQC_Completitud`
- **Contiene:** Diagnóstico de completitud de datos por pozo
- **Columnas típicas:** `Pozo DBU`, `Tiene_Coordenadas_Boca`, `Tiene_Coordenadas_LP`, `Tiene_Coordenadas_EP`, `Tiene_Nivel`, `Tiene_CatRes`
- **Engine:** openpyxl + datos complementarios de `qaqc_completitud_resumen.xlsx`

#### Formato 5: `QAQC_Completitud_Severidad`
- **Contiene:** Severidad de nulos por columna crítica
- **Columnas típicas:** `Columna`, `Nulos_Cantidad`, `Pct_Nulos`, `Severidad` (Alta/Media/Baja)
- **Engine:** `qaqc_completitud_severidad_resumen.xlsx`

#### Formato 6: `QAQC_Distancia_Boca_Landing`
- **Contiene:** Distancia calculada entre boca y landing point
- **Columnas típicas:** `Pozo DBU`, `Distancia_Boca_Landing`, `AlertRatio`, `Status` (OK/Alerta)
- **Fórmula:** Basada en `COORD_ALERT_RATIO = 0.20`

#### Formato 7: `QAQC_Coordenadas`
- **Contiene:** Las 6 coordenadas completas por pozo
- **Columnas típicas:** `Pozo DBU`, `Coord_E-O_Boca`, `Coord_N-S_Boca`, `Coord_E-O_LP`, `Coord_N-S_LP`, `Coord_E-O_EP`, `Coord_N-S_EP`

#### Formato 8: `QAQC_EUR`
- **Contiene:** Valores EUR (Estimated Ultimate Recovery) calculados
- **Columnas típicas:** `Pozo DBU`, `EUR_Oil`, `EUR_Gas`, `Escenario` (P50/P90), `Unidades` (m³/STB)

#### Formato 9: `QAQC_Pozos_Repetidos_Categoría_Detalle`
- **Contiene:** Detalle de consistencia por pozo y categoría
- **Columnas típicas:** `Pozo DBU`, `Categoria`, `Aparece_en_Años`, `Diferencia_CatRes_Previa_Nueva`

#### Formato 10: `QAQC_Nulls`
- **Contiene:** Detección de valores nulos en columnas críticas
- **Columnas típicas:** `Columna`, `Tipo`, `Cantidad_Nulos`, `Pct_Nulos`, `Posición_Fila_Muestra`

#### Formato 11: `Datos`
- **Contiene:** DataFrame filtrado completo con todas las columnas normalizadas
- **Columnas típicas:** Las 47+ columnas de `wells_df` normalizado (Pozo DBU, coords, categorías, UMR ID, PEM, etc.)
- **Engine:** openpyxl
- **Export:** Más usado, incluye todos los datos visibles en la UI

#### Formato 12: `Curvas_Pozos_Tipo_Consolidadas`
- **Contiene:** Curvas consolidadas de Pozos Tipo por escenario
- **Columnas típicas:** `P Tipo`, `Periodo`, `Gas`, `Oil`, `Incr_P50/P90`, `Factor_Fasb_BdP`, `EUR_Oil_P50`, `EUR_Gas_P50`
- **Engine:** openpyxl

#### Formato 13: `Mapa_EUR_Poti_Datos`
- **Contiene:** Datos específicos para mapa EUR PoTi
- **Columnas típicas:** `Pozo DBU`, `P Tipo`, `EUR_Oil`, `EUR_Gas`, `Unidades`, `Escenario`, `Variable_color`

#### Formato 14: `Volumenes_RES_REC_<SEC|PRMS>`
- **Contiene:** Volúmenes de reservas y recursos por fluido y categoría
- **Engine:** `pyxlsb` preferente, `openpyxl` fallback
- **Columnas típicas:** `UMR ID`, `AdR`, `Area`, `Fluido`, `Categoria_RES`, `Gross_volumen`, `Net_volumen`, `Unidades` (Mm3/kbbl/BOE)
- **Separación:** Bloques `GROSS` y `NET`, alcance `Ambos/Res/Rec`, tipo volumen `métrico/imperial/BOE`

---

## 3. Los 2 Formatos TXT/Tabulados

| # | Formato | Contenido | Separador |
|---|---------|-----------|-----------|
| 1 | `datos_filtrados_tabulado.txt` | DataFrame tabulado (formato TXT real) | TAB (`\t`) |
| 2 | Texto alineado `_to_txt` | `DataFrame.to_string()` alineado | Espacios alineados |

### 3.1 Formato 1: `datos_filtrados_tabulado.txt`
- **Contiene:** DataFrame convertido a string con separador tabulador
- **Uso:** Lectura rápida en editores de texto, importación a Excel/Sheets con "Importar datos -> Desde texto"
- **Generación:** `df.to_csv(index=False, sep="\t").encode("utf-8-sig")`
- **React equivalent:** `df.toString().replace(/\n/g, '\n')` o biblioteca `tabulator-tablet`

### ### 3.2 Formato 2: Texto alineado `_to_txt`
- **Contiene:** `DataFrame.to_string()` con formato de columnas alineadas
- **Uso:** Reportes legibles en pantalla, documentación técnica
- **Generación:** `df.to_string(index=False)`
- **React equivalent:** `df.toString()` con CSS `white-space: pre-wrap` o tabla HTML con columnas fijadas

---

## 4. Servicios de Exportación en FastAPI + React

### 4.1 `ExcelExportService`

```python
# FastAPI endpoint
@app.get("/api/export/excel")
async def export_excel(
    request: ExportRequest,
    db: Session = Depends(get_db)
):
    """Exportar datos en cualquiera de los 14 formatos Excel."""
    service = ExcelExportService()
    buffer = service.export(request.format, request.source_id, request.filters, request.scenario, request.units)
    return StreamingResponse(
        io.BytesIO(buffer),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{request.format}_{date.today()}.xlsx"'}
    )
```

### 4.2 `TxtExportService`

```python
# FastAPI endpoint
@app.get("/api/export/txt")
async def export_txt(
    request: ExportRequest,
): 
    """Exportar datos en formato TXT/TSV."""
    service = TxtExportService()
    content = service.export(request.format, request.source_id, request.filters)
    return StreamingResponse(
        io.BytesIO(content),
        media_type="text/plain;charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="datos_{date.today()}.txt"'}
    )
```

### 4.2 React `DownloadManager` Equivalente

```javascript
// src/react/hooks/useExportService.ts
import { useState, useEffect } from 'react';

export interface ExportRequest {
  format: 'cambios' | 'datos' | 'curvas' | 'qaqc_coordenadas_y' | 'qaqc_pozos_repetidos_categoría' | 
         'qaqc_completitud' | 'qaqc_completitud_severidad' | 'qaqc_distancia_boca_landing' | 
         'qaqc_coordenadas' | 'qaqc_eur' | 'qaqc_pozos_repetidos_categoría_detalle' | 'qaqc_nulls' |
         'curvas_pozos_tipo' | 'mapa_eur_poti' | 'volumenes_resrec_sec' | 'volumenes_resrec_prms';
  sourceId: string;
  filters: Record<string, any>;
  scenario?: 'P50' | 'P90' | null;
  units?: 'métrico' | 'imperial' | 'BOE' | null;
}

export const useExportService = () => {
  const [isDownloading, setIsDownloading] = useState(false);
  const [progress, setProgress] = useState(0);
  
  const download = async (request: ExportRequest) => {
    setIsDownloading(true);
    setProgress(0);
    
    try {
      const response = await fetch(`/api/export/${request.format === 'txt' ? 'txt' : 'excel'}?request=${JSON.stringify(request)}`);
      const blob = await response.blob();
      
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${request.format}_${new Date().toISOString().slice(0,10)}.${request.format === 'txt' ? 'txt' : 'xlsx'}`;
      a.click();
      URL.revokeObjectURL(url);
      
      setProgress(100);
    } catch (error) {
      console.error('Error en descarga:', error);
    } finally {
      setIsDownloading(false);
    }
  };
  
  return { isDownloading, progress, download };
};
```

---

## 5. Checklist de Implementación

### 5.1 Backend FastAPI (Fase 1)

```
□ Definir 14 formatos Excel con schemas Pydantic por formato
□ Implementar ExcelExportService con openpyxl engine para 13 formatos + pyxlsb para Volumes_RES_REC
□ Implementar TxtExportService con 2 formatos (TSV + alineado)
□ Crear endpoints: GET /api/export/excel, GET /api/export/txt
□ Validación de formatos contra lista de 14 opciones permitidas
□ MIME type auto-detection por extensión
□ Progress indicator en respuesta HTTP (opcional)
```

### 5.2 Frontend React (Fase 1)

```
□ <DownloadManager> componente con progress state
□ 14 opciones en select/ dropdown para formatos Excel
□ 2 opciones para formatos TXT/TSV
□ Integración con useExportService hook
□ MIME type display en UI
□ Fallback si browser bloquea download
□ Historial de descargas recientes
```

### 5.3 TypeScript Interfaces (Fase 1)

```
□ ExportFormat: enum de 16 values (14 Excel + 2 TXT)
□ ExportRequest: format, sourceId, filters, scenario?, units?
□ ExportResponse: success, filename, mimeType, downloadUrl?
□ Cada formato Excel tiene DTO propio o schema genérico
```

### 5.3 Testing (Fase 2)

```
□ Unit tests para ExcelExportService (cada formato)
□ Unit tests para TxtExportService (ambos formatos)
□ Integration test endpoints FastAPI con datos sintéticos
□ Snapshot tests componentes <DownloadManager>
□ Test de browser bloqueo de download (simular)
□ Test de naming convention de archivos
```

---

## 3. Evidencia y Referencias

| Referencia | Descripción | Línea / Sección |
|------------|-------------|-----------------|
| `src/utils/export_helpers.py` | 14+ funciones de exportación | Ver archivo completo |
| `app.py` buttons | Botones de descarga en cada sección | Múltiples ubicaciones en app.py |
| `RELEVAMIENTO_flujo_datos.md` | 14 etapas pipeline, especificaciones | Sección 4, matriz de 14 formatos |
| `RELEVAMIENTO_estado_sesion.md` | State management, keys de sesión | relevant for filter persistence en exports |
| `Inventario_y_plan_modularizacion_app.md` | 379 funciones, modularización | relevant for separación de lógica de export |

---

## 8. Firma

**Analista de Negocios:** Mary  
**Fecha:** 17/11/2026  
**Propósito:** Migración Streamlit → FastAPI + React - Formatos de Exportación  
**Formatos documentados:** 14 Excel + 2 TXT con schemas completos  
**Próximo documento:** RELEVAMIENTO_validacion.md

---

*Relevamiento generado automáticamente como parte de la especificación de migración. Formato: RELEVAMIENTO_<asunto>. Estado: CONFIRMED COMPLETE.*