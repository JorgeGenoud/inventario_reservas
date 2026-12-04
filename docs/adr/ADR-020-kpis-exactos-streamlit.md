# ADR-020 — KPIs Exactos del Layout Streamlit: 4 Métricas con Mediana de Long por Pozo Único

- **Binds:** `InventoryKpiDomainService`, `masters_pipeline.py` (UC-03), `MapeoTab.tsx` (KpiRow)
- **Prevents:** KPIs genéricos que no coinciden con layout Streamlit; conteo duplicado de pozos repetidos; longitud promedio sesgada por outliers
- **Rule:** Los **4 KPIs del header principal** deben replicar **exactamente** las fórmulas del layout Streamlit original (`_render_mapeo_inventario_header`):

| KPI | Fórmula Exacta | Exclusión UPS |
|-----|----------------|---------------|
| **Pozos** | `COUNT(DISTINCT pozo_dbu)` | ✅ Sí (categoría nueva ≠ "UPS" ni regex `^(OIL\|GAS) \|\s*UPS$`) |
| **Pads** | `COUNT(DISTINCT pad_code)` | ✅ Sí |
| **Landings** | `COUNT(DISTINCT nivel_valido)` | ✅ Sí |
| **Longitud Promedio Ponderada** | `AVG(MEDIAN(Long) GROUP BY pozo_dbu_norm WHERE Long > 0)` | ✅ Sí |

**Paso crítico:** Primero agrupar por `Pozo DBU` normalizado y calcular **mediana** de `Long` por pozo único (para que pozos repetidos en múltiples archivos aporten una sola vez). Luego calcular la **media aritmética** de esas medianas. No usar promedio simple sobre todas las filas.
- **Status:** [ADOPTED] — verificado en `backend/src/domain/services/join_engines.py` (`InventoryKpiDomainService`), `backend/src/application/use_cases/masters_pipeline.py` (UC-03), `frontend/mapeo-frontend/src/components/tabs/MapeoTab.tsx`

## Consecuencias

- **Pro:** Paridad 1:1 con Streamlit. KPIs estables ante duplicados. Mediana robusta vs outliers de Long.
- **Con:** Requiere dos agregaciones (mediana + media). Ligeramente más costoso que `AVG(Long)`.
- **Adopción:** 100% implementado. UC-03 devuelve `total_pozos`, `total_pads`, `total_landings`, `longitud_promedio_ponderada`. Verificado: 616 pozos → Long Promedio = 3144 m.
