from __future__ import annotations

import hashlib
import sqlite3
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from openpyxl import Workbook

from src.loaders import inventory_upload
from src.loaders.inventory_upload import (
    InventoryUploadError,
    InventoryUploadValidationError,
    list_inventory_uploads,
    save_inventory_upload,
)
from src.loaders.source_versions import (
    INCOMPLETE_UPLOAD_MARKER,
    history_versions,
    history_years,
)
from src.loaders.inventario_loader import load_inventory_data
from src.pozos_tipo_consolidador import consolidar_pozos_tipo_from_folder


class UploadedBook(BytesIO):
    def __init__(self, name: str, content: bytes) -> None:
        super().__init__(content)
        self.name = name


def _book(
    *,
    sheet: str = "Inventario-Crono",
    valid_headers: bool = True,
    well: str = "W-1",
    curve: str | None = None,
) -> bytes:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet
    worksheet.append(["Inventario de prueba"])
    headers = sorted(inventory_upload.REQUIRED_INVENTORY_HEADERS)
    if not valid_headers:
        headers.remove("Pozo DBU")
    worksheet.append(headers)
    worksheet.append([well if header == "Pozo DBU" else 1 for header in headers])
    if curve is not None:
        curves = workbook.create_sheet("PozosTipo")
        curves["J1"] = curve
        curves["I2"] = 1
        curves["J2"] = 100
        curves["K2"] = 10
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def _macro_enabled_book() -> bytes:
    source = BytesIO(_book(well="W-2"))
    output = BytesIO()
    with ZipFile(source) as source_zip, ZipFile(output, "w") as target_zip:
        for item in source_zip.infolist():
            content = source_zip.read(item.filename)
            if item.filename == "[Content_Types].xml":
                content = content.replace(
                    inventory_upload._WORKBOOK_CONTENT_TYPES[".xlsx"].encode(),
                    inventory_upload._WORKBOOK_CONTENT_TYPES[".xlsm"].encode(),
                )
            target_zip.writestr(item, content)
    return output.getvalue()


def _broken_workbook_xml() -> bytes:
    source = BytesIO(_book())
    output = BytesIO()
    with ZipFile(source) as source_zip, ZipFile(output, "w") as target_zip:
        for item in source_zip.infolist():
            content = source_zip.read(item.filename)
            if item.filename == "xl/workbook.xml":
                content = b"<workbook"
            target_zip.writestr(item, content)
    return output.getvalue()


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    (tmp_path / "01-Inventarios").mkdir()
    return tmp_path


def _save(data_dir: Path, files: list[UploadedBook], **kwargs):
    return save_inventory_upload(
        data_dir,
        files,
        actor=kwargs.get("actor", "Operador"),
        year=kwargs.get("year", "2026"),
        version=kwargs.get("version", "Q4-2026"),
        complete_confirmed=kwargs.get("confirmed", True),
    )


def test_saves_complete_batch_preserves_bytes_and_records_history(data_dir: Path) -> None:
    first = _book()
    second = _macro_enabled_book()
    current_source = data_dir / "01-Inventarios" / "actual.xlsx"
    current_source.write_bytes(b"existing source")
    cache_dir = data_dir / ".cache_mapa_inventario"
    cache_dir.mkdir()
    existing_cache = cache_dir / "existing.pkl"
    existing_cache.write_bytes(b"existing cache")

    result = _save(
        data_dir,
        [UploadedBook("area A.xlsx", first), UploadedBook("area B.xlsm", second)],
    )

    assert result.file_count == 2
    assert (result.destination / "area A.xlsx").read_bytes() == first
    assert (result.destination / "area B.xlsm").read_bytes() == second
    assert current_source.read_bytes() == b"existing source"
    assert existing_cache.read_bytes() == b"existing cache"
    assert not (result.destination / INCOMPLETE_UPLOAD_MARKER).exists()
    assert history_years(result.destination.parent.parent) == ["2026"]
    assert history_versions(result.destination.parent.parent, "2026") == ["Q4-2026"]
    records = list_inventory_uploads(data_dir)
    assert len(records) == 1
    assert records[0]["actor"] == "Operador"
    assert records[0]["status"] == "guardada"
    assert records[0]["files"][0]["name"] == "area A.xlsx"
    assert records[0]["files"][0]["sha256"] == hashlib.sha256(first).hexdigest()


def test_saved_version_integrates_with_existing_readers_without_mixing_current(
    data_dir: Path,
) -> None:
    current = data_dir / "01-Inventarios"
    (current / "actual.xlsx").write_bytes(_book(well="ACTUAL", curve="CURVA_ACTUAL"))

    result = _save(
        data_dir,
        [UploadedBook("historico.xlsx", _book(well="HISTORICO", curve="CURVA_HISTORICA"))],
    )

    current_wells, _ = load_inventory_data(current)
    history_wells, _ = load_inventory_data(result.destination)
    current_curves = consolidar_pozos_tipo_from_folder(current)
    historical_curves = consolidar_pozos_tipo_from_folder(result.destination)

    assert current_wells["Pozo DBU"].tolist() == ["ACTUAL"]
    assert history_wells["Pozo DBU"].tolist() == ["HISTORICO"]
    assert set(current_curves["P Tipo"]) == {"CURVA_ACTUAL"}
    assert set(historical_curves["P Tipo"]) == {"CURVA_HISTORICA"}


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("bad.txt", b"test", ".xlsx o .xlsm"),
        ("bad.xlsx", b"not an excel workbook", "No se pudo leer"),
        ("bad_xml.xlsx", _broken_workbook_xml(), "No se pudo leer"),
        ("wrong_extension.xlsm", _book(), "no coincide con la extensión"),
        ("wrong_sheet.xlsx", _book(sheet="Otra"), "falta la hoja"),
        ("missing_header.xlsx", _book(valid_headers=False), "Pozo DBU"),
        ("..\\outside.xlsx", _book(), "nombre"),
    ],
)
def test_invalid_files_are_rejected_and_recorded(
    data_dir: Path, name: str, content: bytes, message: str
) -> None:
    with pytest.raises(InventoryUploadError, match=message):
        _save(data_dir, [UploadedBook(name, content)])

    history = data_dir / "01-Inventarios" / "HISTORICO"
    assert not (history / "2026" / "Q4-2026").exists()
    records = list_inventory_uploads(data_dir)
    assert records[0]["status"] == "fallida"
    assert records[0]["files"][0]["name"] == name


def test_duplicate_names_do_not_create_version(data_dir: Path) -> None:
    with pytest.raises(InventoryUploadError, match="repetidos"):
        _save(data_dir, [UploadedBook("a.xlsx", _book()), UploadedBook("A.xlsx", _book())])

    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"
    assert not (data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026").exists()


def test_identical_contents_in_batch_are_rejected(data_dir: Path) -> None:
    content = _book()
    with pytest.raises(InventoryUploadError, match="mismo contenido"):
        _save(data_dir, [UploadedBook("a.xlsx", content), UploadedBook("b.xlsx", content)])

    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"
    assert not (data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026").exists()


def test_invalid_file_rejects_entire_batch(data_dir: Path) -> None:
    with pytest.raises(InventoryUploadError, match="falta la hoja"):
        _save(
            data_dir,
            [
                UploadedBook("valid.xlsx", _book()),
                UploadedBook("invalid.xlsx", _book(sheet="Otra")),
            ],
        )

    assert not (data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026").exists()
    assert len(list_inventory_uploads(data_dir)[0]["files"]) == 2


def test_failed_attempt_can_be_retried_without_overwriting(data_dir: Path) -> None:
    with pytest.raises(InventoryUploadError):
        _save(data_dir, [UploadedBook("invalid.xlsx", b"invalid")])

    _save(data_dir, [UploadedBook("valid.xlsx", _book())])

    assert {row["status"] for row in list_inventory_uploads(data_dir)} == {
        "fallida",
        "guardada",
    }


def test_existing_version_is_not_overwritten(data_dir: Path) -> None:
    existing = data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026"
    existing.mkdir(parents=True)
    (existing / "original.xlsx").write_bytes(b"existing")

    with pytest.raises(InventoryUploadError, match="ya existe"):
        _save(data_dir, [UploadedBook("new.xlsx", _book())])

    assert (existing / "original.xlsx").read_bytes() == b"existing"
    assert not (existing / "new.xlsx").exists()
    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"


def test_concurrent_existing_version_is_not_overwritten(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    destination = data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026"
    original_mkdir = Path.mkdir

    def create_concurrent_version(path, *args, **kwargs):
        if path == destination:
            original_mkdir(path)
            (path / "external.xlsx").write_bytes(b"other process")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", create_concurrent_version)

    with pytest.raises(InventoryUploadError):
        _save(data_dir, [UploadedBook("new.xlsx", _book())])

    assert (destination / "external.xlsx").read_bytes() == b"other process"
    assert not (destination / "new.xlsx").exists()
    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"


def test_repeated_recorded_version_is_rejected_and_traced(data_dir: Path) -> None:
    _save(data_dir, [UploadedBook("first.xlsx", _book())])

    with pytest.raises(InventoryUploadValidationError, match="ya fue cargada"):
        _save(data_dir, [UploadedBook("second.xlsx", _book())])

    statuses = {record["status"] for record in list_inventory_uploads(data_dir)}
    assert statuses == {"guardada", "rechazada"}


def test_same_file_can_be_included_in_distinct_versions(data_dir: Path) -> None:
    content = _book()
    _save(data_dir, [UploadedBook("area.xlsx", content)], version="Q3-2026")

    _save(data_dir, [UploadedBook("area.xlsx", content)], version="Q4-2026")

    assert history_versions(data_dir / "01-Inventarios" / "HISTORICO", "2026") == [
        "Q4-2026",
        "Q3-2026",
    ]


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"actor": ""}, "usuario"),
        ({"year": "2026/27"}, "cuatro dígitos"),
        ({"version": "../outside"}, "versión"),
        ({"confirmed": False}, "Confirmá"),
    ],
)
def test_requires_safe_metadata_and_confirmation(
    data_dir: Path, kwargs: dict, message: str
) -> None:
    with pytest.raises(InventoryUploadValidationError, match=message):
        _save(data_dir, [UploadedBook("a.xlsx", _book())], **kwargs)

    assert list_inventory_uploads(data_dir) == []
    assert not (data_dir / "01-Inventarios" / "HISTORICO").exists()


def test_logging_failure_keeps_new_version_hidden(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_update = inventory_upload._update_attempt

    def fail_success_record(database, upload_id, status, detail, file_info=()):
        if status == "guardada":
            raise sqlite3.OperationalError("simulated database failure")
        return original_update(database, upload_id, status, detail, file_info)

    monkeypatch.setattr(inventory_upload, "_update_attempt", fail_success_record)

    with pytest.raises(InventoryUploadError, match="simulated database failure"):
        _save(data_dir, [UploadedBook("a.xlsx", _book())])

    history = data_dir / "01-Inventarios" / "HISTORICO"
    assert (history / "2026" / "Q4-2026" / INCOMPLETE_UPLOAD_MARKER).exists()
    assert history_versions(history, "2026") == []
    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"


def test_read_failure_is_reported_without_publishing_version(data_dir: Path) -> None:
    class BrokenUpload(UploadedBook):
        def read(self, size: int = -1) -> bytes:
            raise OSError("simulated upload read failure")

    with pytest.raises(InventoryUploadError, match="simulated upload read failure"):
        _save(data_dir, [BrokenUpload("a.xlsx", _book())])

    assert list_inventory_uploads(data_dir)[0]["status"] == "fallida"
    assert not (data_dir / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026").exists()


def test_version_stays_hidden_until_batch_and_history_are_ready(
    data_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original_update = inventory_upload._update_attempt
    history = data_dir / "01-Inventarios" / "HISTORICO"
    observed_during_publication = []

    def observe_update(database, upload_id, status, detail, file_info=()):
        if status == "guardada":
            destination = history / "2026" / "Q4-2026"
            observed_during_publication.append(
                (
                    (destination / "a.xlsx").exists(),
                    (destination / "b.xlsx").exists(),
                    history_versions(history, "2026"),
                )
            )
        return original_update(database, upload_id, status, detail, file_info)

    monkeypatch.setattr(inventory_upload, "_update_attempt", observe_update)

    _save(
        data_dir,
        [UploadedBook("a.xlsx", _book()), UploadedBook("b.xlsx", _book(well="W-2"))],
    )

    assert observed_during_publication == [(True, True, [])]
    assert history_versions(history, "2026") == ["Q4-2026"]


def test_reading_absent_history_does_not_create_database(data_dir: Path) -> None:
    assert list_inventory_uploads(data_dir) == []
    assert not (data_dir / ".mapeo_ingesta").exists()
