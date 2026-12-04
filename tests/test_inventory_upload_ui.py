from __future__ import annotations

import ast
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest
from openpyxl import Workbook

from src.loaders.inventory_upload import REQUIRED_INVENTORY_HEADERS
from src.ui.sections import inventory_upload


class UploadedBook(BytesIO):
    name = "inventory.xlsx"


def _upload() -> UploadedBook:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Inventario-Crono"
    sheet.append(["Inventario de prueba"])
    sheet.append(sorted(REQUIRED_INVENTORY_HEADERS))
    stream = UploadedBook()
    workbook.save(stream)
    workbook.close()
    stream.seek(0)
    return stream


def _streamlit_mock() -> MagicMock:
    st = MagicMock()
    st.session_state = {}
    st.text_input.side_effect = ["Operador", "2026", "Q4-2026"]
    st.file_uploader.return_value = [_upload()]
    st.checkbox.return_value = True
    st.form_submit_button.return_value = True
    st.toggle.return_value = False
    return st


def test_upload_form_saves_version_without_selecting_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "01-Inventarios").mkdir()
    st = _streamlit_mock()
    monkeypatch.setattr(inventory_upload, "st", st)

    inventory_upload.render_inventory_upload(tmp_path)

    assert (tmp_path / "01-Inventarios" / "HISTORICO" / "2026" / "Q4-2026" / "inventory.xlsx").exists()
    st.error.assert_not_called()
    st.success.assert_called_once()
    message = st.success.call_args.args[0]
    assert "ni cambió ACTUAL" in message
    assert "seleccioná la versión histórica" in message
    assert "no es necesario presionar 'Actualizar Inventario'" in message
    st.rerun.assert_called_once()
    assert "source_mode_inventory" not in st.session_state


def test_upload_form_reports_failure_without_saving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "01-Inventarios").mkdir()
    st = _streamlit_mock()
    st.checkbox.return_value = False
    monkeypatch.setattr(inventory_upload, "st", st)

    inventory_upload.render_inventory_upload(tmp_path)

    st.error.assert_called_once()
    st.rerun.assert_not_called()
    assert not (tmp_path / "01-Inventarios" / "HISTORICO").exists()


def test_upload_keeps_current_source_when_history_was_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "01-Inventarios").mkdir()
    st = _streamlit_mock()
    st.session_state.update(
        source_mode_inventory="HISTORICO",
        active_source_metadata={"Inventario": {"mode": "ACTUAL"}},
    )
    monkeypatch.setattr(inventory_upload, "st", st)

    inventory_upload.render_inventory_upload(tmp_path)

    assert st.session_state["source_mode_inventory"] == "ACTUAL"


def test_upload_does_not_change_selected_historical_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "01-Inventarios").mkdir()
    st = _streamlit_mock()
    st.session_state.update(
        source_mode_inventory="HISTORICO",
        active_source_metadata={"Inventario": {"mode": "HISTORICO"}},
    )
    monkeypatch.setattr(inventory_upload, "st", st)

    inventory_upload.render_inventory_upload(tmp_path)

    assert st.session_state["source_mode_inventory"] == "HISTORICO"


def test_history_displays_actor_and_file_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "01-Inventarios").mkdir()
    st = _streamlit_mock()
    st.toggle.return_value = True
    monkeypatch.setattr(inventory_upload, "st", st)

    inventory_upload.render_inventory_upload(tmp_path)

    assert st.dataframe.call_count == 2
    records = st.dataframe.call_args_list[0].args[0]
    files = st.dataframe.call_args_list[1].args[0]
    assert isinstance(records, pd.DataFrame)
    assert records.loc[0, "Usuario declarado"] == "Operador"
    assert files.loc[0, "Archivo"] == "inventory.xlsx"
    assert len(files.loc[0, "SHA-256"]) == 64


def test_management_ui_is_accessible_before_loading_inventory() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    tree = ast.parse(app_path.read_text(encoding="utf-8"))
    calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    ]
    management_line = min(
        node.lineno for node in calls if node.func.id == "render_inventory_management"
    )
    load_line = min(node.lineno for node in calls if node.func.id == "_get_loaded_inventory")
    assert management_line < load_line
