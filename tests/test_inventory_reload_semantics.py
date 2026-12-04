from __future__ import annotations

import ast
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd


def _app_functions(*names: str) -> dict:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    tree = ast.parse(app_path.read_text(encoding="utf-8"), filename=str(app_path))
    selected = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    assert {node.name for node in selected} == set(names)
    module = ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[]))
    st = MagicMock()
    st.session_state = {}
    st.spinner.return_value = nullcontext()
    namespace = {
        "Path": Path,
        "pd": pd,
        "st": st,
        "CACHE_DIR": Path("unused-cache"),
        "logger": MagicMock(),
        "_try_load_inventory_disk_cache": MagicMock(),
        "_save_inventory_disk_cache": MagicMock(return_value="saved-inventory.pkl"),
        "_cached_load_inventory_data": MagicMock(),
        "_try_load_pozos_tipo_disk_cache": MagicMock(),
        "_save_pozos_tipo_disk_cache": MagicMock(return_value="saved-pt.pkl"),
        "_cached_load_pozos_tipo_data": MagicMock(),
        "clear_inventory_disk_cache": MagicMock(),
        "_clear_tecnicos_runtime_caches": MagicMock(),
        "_inventory_source_signature": MagicMock(return_value={"digest": "inventory-digest"}),
        "build_pozos_tipo_signature": MagicMock(return_value="pt-digest"),
        "_get_workbook_info": MagicMock(),
    }
    exec(compile(module, str(app_path), "exec"), namespace)
    return namespace


def test_loaded_inventory_is_reused_without_checking_disk() -> None:
    ns = _app_functions("_get_loaded_inventory")
    wells = pd.DataFrame({"Pozo DBU": ["W-1"]})
    polygons = pd.DataFrame({"X": [], "Y": []})
    ns["st"].session_state.update(
        loaded_wells_df=wells,
        loaded_polygon_df=polygons,
        loaded_inventory_path="inventory",
        loaded_inventory_source_digest="inventory-digest",
    )

    result = ns["_get_loaded_inventory"](Path("inventory"))

    assert result[0] is wells
    ns["_try_load_inventory_disk_cache"].assert_not_called()
    ns["_cached_load_inventory_data"].assert_not_called()


def test_new_session_can_reuse_inventory_disk_cache() -> None:
    ns = _app_functions("_get_loaded_inventory")
    wells = pd.DataFrame({"Pozo DBU": ["W-1"]})
    polygons = pd.DataFrame({"X": [], "Y": []})
    ns["_try_load_inventory_disk_cache"].return_value = (wells, polygons, True, "cached.pkl")

    ns["_get_loaded_inventory"](Path("inventory"))

    ns["_cached_load_inventory_data"].assert_not_called()
    assert ns["st"].session_state["loaded_inventory_cache_mode"] == "Disco"


def test_changed_source_reloads_existing_session_and_clears_derived_views() -> None:
    ns = _app_functions("_get_loaded_inventory")
    ns["st"].session_state.update(
        loaded_wells_df=pd.DataFrame({"Pozo DBU": ["OLD"]}),
        loaded_polygon_df=pd.DataFrame({"X": [], "Y": []}),
        loaded_inventory_path="inventory",
        loaded_inventory_source_digest="old-digest",
        filtered_df_cache={"old": True},
        view_hub_cache={"old": True},
    )
    ns["_try_load_inventory_disk_cache"].return_value = (None, None, False, "new.pkl")
    ns["_cached_load_inventory_data"].return_value = (
        pd.DataFrame({"Pozo DBU": ["NEW"]}), pd.DataFrame({"X": [], "Y": []})
    )

    wells, _ = ns["_get_loaded_inventory"](Path("inventory"))

    assert wells["Pozo DBU"].tolist() == ["NEW"]
    ns["_cached_load_inventory_data"].assert_called_once_with("inventory", "inventory-digest")
    assert "view_hub_cache" not in ns["st"].session_state
    assert "filtered_df_cache" not in ns["st"].session_state


def test_derived_cache_uses_the_snapshot_loaded_in_session() -> None:
    ns = _app_functions("_inventory_snapshot_digest")
    ns["st"].session_state.update(
        loaded_inventory_path="inventory",
        loaded_inventory_source_digest="snapshot-before-promotion",
    )

    digest = ns["_inventory_snapshot_digest"](Path("inventory"))

    assert digest == "snapshot-before-promotion"
    ns["_inventory_source_signature"].assert_not_called()


def test_inventory_refresh_clears_streamlit_cache_and_skips_disk() -> None:
    ns = _app_functions(
        "_clear_tecnicos_runtime_caches", "_reload_inventory_only", "_get_loaded_inventory"
    )
    ns["_cached_load_inventory_data"].return_value = (
        pd.DataFrame({"Pozo DBU": ["W-2"]}),
        pd.DataFrame({"X": [], "Y": []}),
    )

    ns["_reload_inventory_only"]()
    wells, _ = ns["_get_loaded_inventory"](Path("inventory"))

    assert wells["Pozo DBU"].tolist() == ["W-2"]
    ns["clear_inventory_disk_cache"].assert_called_once()
    ns["_cached_load_inventory_data"].clear.assert_called_once()
    ns["_try_load_inventory_disk_cache"].assert_not_called()


def test_pozos_tipo_refresh_can_reuse_disk_cache() -> None:
    ns = _app_functions("_reload_pozos_tipo_only", "_get_loaded_pozos_tipo")
    cached = pd.DataFrame({"P Tipo": ["CURVA"]})
    ns["st"].session_state.update(
        loaded_pozos_tipo_df=cached,
        loaded_pozos_tipo_path="inventory",
        loaded_pozos_tipo_loader_version="v2",
        loaded_pozos_tipo_source_digest="pt-digest",
    )
    ns["_try_load_pozos_tipo_disk_cache"].return_value = (cached, True, "cached-pt.pkl")

    ns["_reload_pozos_tipo_only"]()
    result = ns["_get_loaded_pozos_tipo"](Path("inventory"))

    assert result is cached
    ns["_cached_load_pozos_tipo_data"].clear.assert_called_once()
    ns["_try_load_pozos_tipo_disk_cache"].assert_called_once()
    ns["_cached_load_pozos_tipo_data"].assert_not_called()
