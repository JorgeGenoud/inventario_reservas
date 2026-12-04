from __future__ import annotations

import json
import sqlite3
import threading
from io import BytesIO
from pathlib import Path

import pytest
from openpyxl import Workbook

from src.loaders import inventory_promotion
from src.loaders.inventory_promotion import (
    PromotionError,
    build_promotion_plan,
    inventory_files,
    inventory_publication_lock,
    list_promotions,
    pending_publication,
    promote_inventory,
    recover_interrupted_promotion,
)


def _book(well: str) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventario-Crono"
    sheet.append(["fixture"])
    sheet.append([
        "Pozo DBU", "Coord_E-O_Boca", "Coord_N-S_Boca",
        "Coord_E-O_LP", "Coord_N-S_LP", "Coord_E-O_EP", "Coord_N-S_EP",
    ])
    sheet.append([well, 1, 2, 3, 4, 5, 6])
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


@pytest.fixture
def inventory(tmp_path: Path) -> Path:
    current = tmp_path / "01-Inventarios"
    history = current / "HISTORICO" / "2026" / "Q4-2026"
    history.mkdir(parents=True)
    (current / "AreaA_Q3.xlsx").write_bytes(_book("A-old"))
    (current / "AreaB_Q3.xlsx").write_bytes(_book("B-old"))
    (current / "AreaC_Q3.xlsx").write_bytes(_book("C-old"))
    (history / "AreaA_Q4.xlsx").write_bytes(_book("A-new"))
    (history / "AreaD_Q4.xlsx").write_bytes(_book("D-new"))
    return tmp_path


def _plan(inventory: Path):
    return build_promotion_plan(
        inventory, "2026", "Q4-2026",
        {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None},
        ["AreaB_Q3.xlsx"],
    )


def test_promotion_replaces_adds_retains_and_removes_with_verified_backup(inventory: Path) -> None:
    root = inventory / "01-Inventarios"
    old = {file.name: file.read_bytes() for file in root.glob("*.xlsx")}
    history = root / "HISTORICO" / "2026" / "Q4-2026"
    original_history = {file.name: file.read_bytes() for file in history.glob("*.xlsx")}

    promotion_id = promote_inventory(inventory, _plan(inventory), "Operador")

    assert {file.name for file in root.glob("*.xlsx")} == {
        "AreaA_Q4.xlsx", "AreaB_Q3.xlsx", "AreaD_Q4.xlsx",
    }
    assert (root / "AreaB_Q3.xlsx").read_bytes() == old["AreaB_Q3.xlsx"]
    assert {file.name: file.read_bytes() for file in history.glob("*.xlsx")} == original_history
    record = list_promotions(inventory)[0]
    assert record["id"] == promotion_id
    assert record["status"] == "completada"
    assert {file.name: file.read_bytes() for file in Path(record["backup"]).glob("*.xlsx")} == old
    assert pending_publication(inventory) is None


def test_mapping_requires_explicit_one_to_one_choices(inventory: Path) -> None:
    with pytest.raises(PromotionError, match="cada archivo"):
        build_promotion_plan(inventory, "2026", "Q4-2026", {"AreaA_Q4.xlsx": None}, [])
    with pytest.raises(PromotionError, match="una sola vez"):
        build_promotion_plan(
            inventory, "2026", "Q4-2026",
            {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": "AreaA_Q3.xlsx"}, [],
        )


def test_stale_review_does_not_change_current_files(inventory: Path) -> None:
    plan = _plan(inventory)
    root = inventory / "01-Inventarios"
    (root / "AreaA_Q3.xlsx").write_bytes(_book("changed"))
    expected = {file.name: file.read_bytes() for file in root.glob("*.xlsx")}

    with pytest.raises(PromotionError, match="cambiaron"):
        promote_inventory(inventory, plan, "Operador")

    assert {file.name: file.read_bytes() for file in root.glob("*.xlsx")} == expected


def test_stale_historical_source_is_rejected(inventory: Path) -> None:
    plan = _plan(inventory)
    historical = inventory / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026"
    (historical / "AreaA_Q4.xlsx").write_bytes(_book("different"))

    with pytest.raises(PromotionError, match="cambiaron"):
        promote_inventory(inventory, plan, "Operador")

    assert (inventory / "01-Inventarios" / "AreaA_Q3.xlsx").exists()
    assert not (inventory / "01-Inventarios" / "AreaA_Q4.xlsx").exists()


def test_same_name_addition_cannot_overwrite_a_retained_file(inventory: Path) -> None:
    historical = inventory / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026"
    (historical / "AreaB_Q3.xlsx").write_bytes(_book("collision"))

    with pytest.raises(PromotionError, match="nombres repetidos"):
        build_promotion_plan(
            inventory, "2026", "Q4-2026",
            {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None, "AreaB_Q3.xlsx": None},
            ["AreaB_Q3.xlsx", "AreaC_Q3.xlsx"],
        )


def test_copy_failure_restores_previous_current_and_records_failure(
    inventory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = inventory / "01-Inventarios"
    before = {file.name: file.read_bytes() for file in root.glob("*.xlsx")}
    real_replace = inventory_promotion.os.replace

    def fail_publish(source, destination):
        if Path(destination) == root / "AreaD_Q4.xlsx":
            raise OSError("fallo simulado")
        return real_replace(source, destination)

    monkeypatch.setattr(inventory_promotion.os, "replace", fail_publish)

    with pytest.raises(PromotionError, match="fallo simulado"):
        promote_inventory(inventory, _plan(inventory), "Operador")

    assert {file.name: file.read_bytes() for file in root.glob("*.xlsx")} == before
    assert list_promotions(inventory)[0]["status"] == "revertida"
    assert pending_publication(inventory) is None


def test_interrupted_promotion_is_recoverable_from_backup(inventory: Path) -> None:
    root = inventory / "01-Inventarios"
    before = {file.name: file.read_bytes() for file in root.glob("*.xlsx")}
    promotion_id = promote_inventory(inventory, _plan(inventory), "Operador")
    record = list_promotions(inventory)[0]
    marker = inventory / ".mapeo_ingesta" / inventory_promotion.PROMOTION_MARKER
    marker.write_text(record["plan"], encoding="utf-8")

    result = recover_interrupted_promotion(inventory)

    assert result == promotion_id
    assert {file.name: file.read_bytes() for file in root.glob("*.xlsx")} == before
    assert pending_publication(inventory) is None
    assert list_promotions(inventory)[0]["status"] == "revertida"


def test_failed_rollback_keeps_marker_and_allows_later_recovery(
    inventory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = inventory / "01-Inventarios"
    before = {file.name: file.read_bytes() for file in root.glob("*.xlsx")}
    real_replace = inventory_promotion.os.replace
    real_restore = inventory_promotion._restore_backup

    def fail_publish(source, destination):
        if Path(destination) == root / "AreaD_Q4.xlsx":
            raise OSError("fallo de publicación")
        return real_replace(source, destination)

    def fail_restore(*args):
        raise OSError("fallo de recuperación")

    monkeypatch.setattr(inventory_promotion.os, "replace", fail_publish)
    monkeypatch.setattr(inventory_promotion, "_restore_backup", fail_restore)

    with pytest.raises(PromotionError, match="permanece bloqueado"):
        promote_inventory(inventory, _plan(inventory), "Operador")

    assert pending_publication(inventory) is not None
    monkeypatch.setattr(inventory_promotion.os, "replace", real_replace)
    monkeypatch.setattr(inventory_promotion, "_restore_backup", real_restore)
    recover_interrupted_promotion(inventory)
    assert {file.name: file.read_bytes() for file in root.glob("*.xlsx")} == before
    assert pending_publication(inventory) is None


def test_recovery_refuses_to_delete_externally_changed_files(inventory: Path) -> None:
    promotion_id = promote_inventory(inventory, _plan(inventory), "Operador")
    record = list_promotions(inventory)[0]
    marker = inventory / ".mapeo_ingesta" / inventory_promotion.PROMOTION_MARKER
    marker.write_text(record["plan"], encoding="utf-8")
    extra = inventory / "01-Inventarios" / "externo.xlsx"
    extra.write_bytes(_book("external"))

    with pytest.raises(PromotionError, match="cambió externamente"):
        recover_interrupted_promotion(inventory)

    assert extra.exists()
    assert marker.exists()
    assert promotion_id == json.loads(marker.read_text(encoding="utf-8"))["id"]


def test_publication_lock_serializes_access(inventory: Path) -> None:
    acquired = threading.Event()
    with inventory_publication_lock(inventory):
        def acquire() -> None:
            with inventory_publication_lock(inventory):
                acquired.set()

        worker = threading.Thread(target=acquire)
        worker.start()
        assert not acquired.wait(.1)
    worker.join(timeout=3)
    assert acquired.is_set()


def test_invalid_historical_version_is_not_promoted(inventory: Path) -> None:
    plan = _plan(inventory)
    source = inventory / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026"
    (source / "AreaD_Q4.xlsx").write_bytes(b"bad")
    plan = _plan(inventory)
    before = inventory_files(inventory, "2026", "Q4-2026")[0]
    with pytest.raises(PromotionError):
        promote_inventory(inventory, plan, "Operador")
    assert inventory_files(inventory, "2026", "Q4-2026")[0] == before
    assert list_promotions(inventory)[0]["status"] == "fallida"
