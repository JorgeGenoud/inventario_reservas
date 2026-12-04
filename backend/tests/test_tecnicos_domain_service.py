import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.domain.entities.masters import (
    InventoryWellEntity,
    TechnicalVolumeRecord,
    WellTrajectory,
)
from src.domain.services.tecnicos_domain_service import (
    TECNICOS_KM3_TO_KBBL,
    TECNICOS_MM3_TO_KBOE,
    TecnicosDomainService,
    TecnicosQueryCriteria,
)


def _well(umr_id: str, adr: str = "Loma Campana", fin_concesion: str = "31/12/2030") -> InventoryWellEntity:
    return InventoryWellEntity(
        pozo_dbu=f"P-{umr_id}",
        trajectory=WellTrajectory(1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
        umr_id=umr_id,
        adr=adr,
        fin_concesion=fin_concesion,
    )


def _rec(
    umr_id: str,
    documento: str,
    categoria: str,
    fecha_ym: str,
    primaria_km3: float = 10.0,
    gas_libre_mm3: float = 2.0,
    archivo: str = "Agrupa_A.xlsx",
) -> TechnicalVolumeRecord:
    return TechnicalVolumeRecord(
        marco="SEC",
        archivo=archivo,
        umr_id=umr_id,
        categoria=categoria,
        anio=int(fecha_ym[:4]),
        oil_m3_d=primaria_km3,
        gas_km3_d=gas_libre_mm3,
        documento=documento,
        fecha_ym=fecha_ym,
        primaria_km3=primaria_km3,
        gas_libre_mm3=gas_libre_mm3,
    )


def test_tecnicos_boe_and_concession_horizon_split():
    wells = [_well("U1", adr="LC", fin_concesion="31/12/2026")]
    records = [
        _rec("U1", "DOC-1", "PDP", "2026-06", primaria_km3=10.0, gas_libre_mm3=2.0),
        _rec("U1", "DOC-1", "PDP", "2027-06", primaria_km3=5.0, gas_libre_mm3=1.0),
    ]

    res = TecnicosDomainService.evaluate(
        records,
        wells,
        TecnicosQueryCriteria(
            marco="SEC",
            sistema_unidades="Volumen BOE",
            horizonte_tecnico="FIN DE CONCESION",
            include_post_fc_profiles=True,
        ),
    )

    assert res["unit_meta"]["include_total_boe"] is True
    assert len(res["summary_principal"]) == 2  # 1 detail row + Total general
    total_row = res["summary_principal"][-1]
    assert total_row["is_total"] is True
    expected_prim = round(10.0 * TECNICOS_KM3_TO_KBBL, 2)
    expected_gas = round(2.0 * TECNICOS_MM3_TO_KBOE, 2)
    assert total_row["Primaria [KBOE]"] == expected_prim
    assert total_row["Gas Libre [KBOE]"] == expected_gas
    assert len(res["summary_post_fc"]) == 2
    assert res["summary_post_fc"][-1]["Primaria [KBOE]"] == round(5.0 * TECNICOS_KM3_TO_KBBL, 2)


def test_tecnicos_cross_filter_and_daily_rate_leap_year():
    wells = [_well("U1", adr="LC")]
    records = [
        _rec("U1", "DOC-A", "PDP", "2024-02", primaria_km3=29.0, gas_libre_mm3=0.0, archivo="A.xlsx"),
        _rec("U1", "DOC-B", "PUD", "2024-03", primaria_km3=31.0, gas_libre_mm3=0.0, archivo="B.xlsx"),
    ]

    res = TecnicosDomainService.evaluate(
        records,
        wells,
        TecnicosQueryCriteria(
            marco="SEC",
            sistema_unidades="Volumen Métrico",
            horizonte_tecnico="FIN DE VIDA UTIL",
            documentos=("DOC-A",),
            profile_rate_mode="Producción diaria",
        ),
    )

    assert res["options"]["categorias"] == ["PDP"]
    assert res["total_records_aggregated"] == 1
    assert len(res["monthly_profiles"]) == 1
    assert res["monthly_profiles"][0]["Primaria"] == 1000.0
