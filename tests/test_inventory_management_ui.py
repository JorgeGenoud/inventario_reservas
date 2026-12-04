from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd

from src.loaders.inventory_promotion import PromotionPlan
from src.ui.sections import inventory_management


def _mock_ui() -> MagicMock:
    st = MagicMock()
    st.session_state = {}
    st.selectbox.side_effect = [
        "2026", "Q4-2026", "AreaA_Q3.xlsx", "Agregar como archivo nuevo",
    ]
    st.checkbox.side_effect = [True, False, False]
    st.text_input.return_value = "Operador"
    st.form_submit_button.side_effect = [True, False]
    return st


def test_mapping_preview_shows_replaced_added_and_retired(
    tmp_path: Path, monkeypatch
) -> None:
    st = _mock_ui()
    monkeypatch.setattr(inventory_management, "st", st)
    monkeypatch.setattr(inventory_management, "pending_publication", lambda _: None)
    monkeypatch.setattr(inventory_management, "history_years", lambda _: ["2026"])
    monkeypatch.setattr(inventory_management, "history_versions", lambda *_: ["Q4-2026"])
    monkeypatch.setattr(
        inventory_management, "inventory_files",
        lambda *_: (["AreaA_Q3.xlsx", "AreaB_Q3.xlsx"], ["AreaA_Q4.xlsx", "AreaD_Q4.xlsx"]),
    )
    plan = PromotionPlan(
        "2026", "Q4-2026", {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None},
        (), {"AreaA_Q3.xlsx": "old-a", "AreaB_Q3.xlsx": "old-b"},
        {"AreaA_Q4.xlsx": "new-a", "AreaD_Q4.xlsx": "new-d"},
    )
    build = MagicMock(return_value=plan)
    monkeypatch.setattr(inventory_management, "build_promotion_plan", build)

    inventory_management._render_promotions(tmp_path, pd.DataFrame(), lambda name: name, MagicMock())

    build.assert_called_once_with(
        tmp_path, "2026", "Q4-2026",
        {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None}, [],
    )
    table = st.dataframe.call_args.args[0]
    assert table["Acción"].tolist() == ["Reemplazar", "Agregar", "Retirar de ACTUAL"]
    st.warning.assert_called()


def test_confirmation_is_required_before_promotion(tmp_path: Path, monkeypatch) -> None:
    st = _mock_ui()
    st.checkbox.side_effect = [True, True, False]
    st.form_submit_button.side_effect = [True, True]
    monkeypatch.setattr(inventory_management, "st", st)
    monkeypatch.setattr(inventory_management, "pending_publication", lambda _: None)
    monkeypatch.setattr(inventory_management, "history_years", lambda _: ["2026"])
    monkeypatch.setattr(inventory_management, "history_versions", lambda *_: ["Q4-2026"])
    monkeypatch.setattr(
        inventory_management, "inventory_files",
        lambda *_: (["AreaA_Q3.xlsx", "AreaB_Q3.xlsx"], ["AreaA_Q4.xlsx", "AreaD_Q4.xlsx"]),
    )
    plan = PromotionPlan(
        "2026", "Q4-2026", {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None},
        ("AreaB_Q3.xlsx",), {"AreaA_Q3.xlsx": "old-a", "AreaB_Q3.xlsx": "old-b"},
        {"AreaA_Q4.xlsx": "new-a", "AreaD_Q4.xlsx": "new-d"},
    )
    monkeypatch.setattr(inventory_management, "build_promotion_plan", lambda *_: plan)
    promote = MagicMock()
    monkeypatch.setattr(inventory_management, "promote_inventory", promote)

    inventory_management._render_promotions(tmp_path, pd.DataFrame(), lambda name: name, MagicMock())

    promote.assert_not_called()
    st.error.assert_called_once()


def test_confirmed_promotion_invalidates_session_and_notifies_user(
    tmp_path: Path, monkeypatch
) -> None:
    st = _mock_ui()
    st.checkbox.side_effect = [True, True, True]
    st.form_submit_button.side_effect = [True, True]
    monkeypatch.setattr(inventory_management, "st", st)
    monkeypatch.setattr(inventory_management, "pending_publication", lambda _: None)
    monkeypatch.setattr(inventory_management, "history_years", lambda _: ["2026"])
    monkeypatch.setattr(inventory_management, "history_versions", lambda *_: ["Q4-2026"])
    monkeypatch.setattr(
        inventory_management, "inventory_files",
        lambda *_: (["AreaA_Q3.xlsx", "AreaB_Q3.xlsx"], ["AreaA_Q4.xlsx", "AreaD_Q4.xlsx"]),
    )
    plan = PromotionPlan(
        "2026", "Q4-2026", {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None},
        ("AreaB_Q3.xlsx",), {"AreaA_Q3.xlsx": "old-a", "AreaB_Q3.xlsx": "old-b"},
        {"AreaA_Q4.xlsx": "new-a", "AreaD_Q4.xlsx": "new-d"},
    )
    monkeypatch.setattr(inventory_management, "build_promotion_plan", lambda *_: plan)
    promote = MagicMock(return_value="promotion-id")
    monkeypatch.setattr(inventory_management, "promote_inventory", promote)
    on_change = MagicMock()

    inventory_management._render_promotions(tmp_path, pd.DataFrame(), lambda name: name, on_change)

    promote.assert_called_once_with(tmp_path, plan, "Operador")
    on_change.assert_called_once()
    assert "promotion-id" in st.session_state["inventory_management_success"]
    assert "no es necesario presionar 'Actualizar Inventario'" in (
        st.session_state["inventory_management_success"]
    )
    st.rerun.assert_called_once()


def test_promotion_refresh_failure_does_not_claim_automatic_reload(
    tmp_path: Path, monkeypatch
) -> None:
    st = _mock_ui()
    st.checkbox.side_effect = [True, True, True]
    st.form_submit_button.side_effect = [True, True]
    monkeypatch.setattr(inventory_management, "st", st)
    monkeypatch.setattr(inventory_management, "pending_publication", lambda _: None)
    monkeypatch.setattr(inventory_management, "history_years", lambda _: ["2026"])
    monkeypatch.setattr(inventory_management, "history_versions", lambda *_: ["Q4-2026"])
    monkeypatch.setattr(
        inventory_management, "inventory_files",
        lambda *_: (["AreaA_Q3.xlsx", "AreaB_Q3.xlsx"], ["AreaA_Q4.xlsx", "AreaD_Q4.xlsx"]),
    )
    plan = PromotionPlan(
        "2026", "Q4-2026", {"AreaA_Q4.xlsx": "AreaA_Q3.xlsx", "AreaD_Q4.xlsx": None},
        ("AreaB_Q3.xlsx",), {"AreaA_Q3.xlsx": "old-a", "AreaB_Q3.xlsx": "old-b"},
        {"AreaA_Q4.xlsx": "new-a", "AreaD_Q4.xlsx": "new-d"},
    )
    monkeypatch.setattr(inventory_management, "build_promotion_plan", lambda *_: plan)
    monkeypatch.setattr(inventory_management, "promote_inventory", lambda *_: "promotion-id")
    on_change = MagicMock(side_effect=RuntimeError("falló el refresco"))

    inventory_management._render_promotions(tmp_path, pd.DataFrame(), lambda name: name, on_change)

    assert "no es necesario" not in st.session_state["inventory_management_success"]
    assert "no se pudo actualizar la sesión" in st.session_state["inventory_management_warning"]
    st.rerun.assert_called_once()
