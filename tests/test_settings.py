from pathlib import Path

import pytest

from src.config.settings import AppSettings


def test_from_environment_uses_application_paths_when_overrides_are_unset(
    tmp_path: Path,
) -> None:
    settings = AppSettings.from_environment(tmp_path, {})

    assert settings.app_dir == tmp_path.resolve()
    assert settings.data_dir == tmp_path.resolve()
    assert settings.cache_dir == tmp_path.resolve() / ".cache_mapa_inventario"
    assert settings.data_root_override == ""
    assert settings.pivot_folder == tmp_path.resolve() / "00-Archivos_Pivot"
    assert settings.inventory_folder == tmp_path.resolve() / "01-Inventarios"


def test_from_environment_resolves_data_and_cache_overrides(
    tmp_path: Path,
) -> None:
    data_dir = tmp_path / "business-data"
    cache_dir = tmp_path / "service-cache"

    settings = AppSettings.from_environment(
        tmp_path,
        {
            "MAPEO_DATA_DIR": str(data_dir),
            "MAPEO_CACHE_DIR": str(cache_dir),
        },
    )

    assert settings.data_dir == data_dir.resolve()
    assert settings.data_root_override == str(data_dir)
    assert settings.cache_dir == cache_dir.resolve()
    assert settings.agrupa_pozos_folder == data_dir.resolve() / "02-Agrupa Pozos"


def test_from_environment_ignores_blank_data_root_override(
    tmp_path: Path,
) -> None:
    settings = AppSettings.from_environment(
        tmp_path,
        {"MAPEO_DATA_DIR": "  "},
    )

    assert settings.data_dir == tmp_path.resolve()
    assert settings.data_root_override == ""


def test_from_environment_rejects_relative_cache_override(
    tmp_path: Path,
) -> None:
    with pytest.raises(ValueError, match="ruta absoluta"):
        AppSettings.from_environment(
            tmp_path,
            {"MAPEO_CACHE_DIR": "relative-cache"},
        )
