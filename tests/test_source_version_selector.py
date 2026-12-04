from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.loaders.source_versions import CURRENT_VERSION_LABEL, HISTORY_FOLDER_NAME


def test_source_version_selector_preserves_current_and_history_state(
    tmp_path: Path,
) -> None:
    current_root = tmp_path / "current"
    history_root = tmp_path / "history"
    version_path = history_root / "2025" / "rev2"
    version_path.mkdir(parents=True)
    (version_path / "inventory.xlsx").touch()

    script = f"""
import streamlit as st
from pathlib import Path
from src.ui.components.source_version_selector import render_source_version_selector

selected_path, metadata = render_source_version_selector(
    "Inventario",
    "inventory",
    Path({str(current_root)!r}),
    Path({str(history_root)!r}),
)
st.session_state["selected_source_path"] = str(selected_path)
st.session_state["selected_source_metadata"] = metadata
"""
    app = AppTest.from_string(script).run()

    assert not app.exception
    assert app.session_state["selected_source_path"] == str(current_root)
    assert app.session_state["source_mode_inventory"] == CURRENT_VERSION_LABEL

    app.session_state["source_mode_inventory"] = HISTORY_FOLDER_NAME
    app.run()

    assert not app.exception
    assert app.session_state["selected_source_path"] == str(version_path)
    assert app.session_state["source_mode_inventory"] == HISTORY_FOLDER_NAME
    assert app.session_state["source_year_inventory"] == "2025"
    assert app.session_state["source_version_inventory"] == "rev2"
