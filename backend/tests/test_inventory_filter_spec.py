import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.domain.entities.masters import InventoryWellEntity, WellTrajectory
from src.domain.specifications.inventory_filter_spec import (
    InventoryFilterCriteria,
    InventoryFilterEngine,
)


def _well(
    pozo_dbu: str,
    *,
    area: str = "Loma Campana",
    hub: str = "HUB NORTE",
    anio: int = 2026,
    cat_sec_previa: str = "PUD",
    cat_sec_nueva: str = "PUD",
    cat_prms_previa: str = "2P",
    cat_prms_nueva: str = "1P",
    nivel: str = "La Cocina",
) -> InventoryWellEntity:
    return InventoryWellEntity(
        pozo_dbu=pozo_dbu,
        trajectory=WellTrajectory(1.0, 2.0, 3.0, 4.0, 5.0, 6.0),
        area=area,
        hub=hub,
        anio=anio,
        cat_sec_previa=cat_sec_previa,
        cat_sec_nueva=cat_sec_nueva,
        cat_prms_previa=cat_prms_previa,
        cat_prms_nueva=cat_prms_nueva,
        nivel=nivel,
    )


def test_filter_wells_respects_marco_for_cambios_and_solo_con_cambio():
    w1 = _well("P-1", cat_sec_previa="PUD", cat_sec_nueva="PUD", cat_prms_previa="2P", cat_prms_nueva="1P")
    w2 = _well("P-2", cat_sec_previa="PROB", cat_sec_nueva="PUD", cat_prms_previa="2P", cat_prms_nueva="2P")

    res_prms = InventoryFilterEngine.filter_wells(
        [w1, w2],
        InventoryFilterCriteria(marco="PRMS", solo_con_cambio=True, cambios=("2P > 1P",)),
    )
    assert [w.pozo_dbu for w in res_prms] == ["P-1"]

    res_sec = InventoryFilterEngine.filter_wells(
        [w1, w2],
        InventoryFilterCriteria(marco="SEC", solo_con_cambio=True, cambios=("PROB > PUD",)),
    )
    assert [w.pozo_dbu for w in res_sec] == ["P-2"]


def test_filter_wells_respects_category_mode_and_multi_dimensions():
    w1 = _well("P-1", area="Loma Campana", anio=2026, cat_sec_previa="PROB", cat_sec_nueva="PUD")
    w2 = _well("P-2", area="Bandurria Sur", anio=2027, cat_sec_previa="PUD", cat_sec_nueva="PROB")

    res_nueva = InventoryFilterEngine.filter_wells(
        [w1, w2],
        InventoryFilterCriteria(marco="SEC", category_mode="NUEVA", categorias=("PUD",), anios=(2026,)),
    )
    assert [w.pozo_dbu for w in res_nueva] == ["P-1"]

    res_previa = InventoryFilterEngine.filter_wells(
        [w1, w2],
        InventoryFilterCriteria(marco="SEC", category_mode="PREVIA", categorias=("PUD",)),
    )
    assert [w.pozo_dbu for w in res_previa] == ["P-2"]


def test_extract_filter_options_uses_active_marco_and_category_mode():
    w1 = _well("P-1", cat_sec_previa="PROB", cat_sec_nueva="PUD", cat_prms_previa="2P", cat_prms_nueva="1P")
    opts_prms = InventoryFilterEngine.extract_filter_options([w1], marco="PRMS", category_mode="NUEVA")
    assert opts_prms["categoria"] == ["1P"]
    assert opts_prms["cambio"] == ["2P > 1P"]

    opts_sec_prev = InventoryFilterEngine.extract_filter_options([w1], marco="SEC", category_mode="PREVIA")
    assert opts_sec_prev["categoria"] == ["PROB"]
    assert opts_sec_prev["cambio"] == ["PROB > PUD"]
