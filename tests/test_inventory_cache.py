import logging
from pathlib import Path

import pandas as pd
import pytest

from src.cache import inventory_cache
from src.cache.inventory_cache import (
    clear_inventory_disk_cache,
    inventory_disk_cache_file,
    load_inventory_disk_cache,
    load_pozos_tipo_disk_cache,
    pozos_tipo_disk_cache_file,
    save_inventory_disk_cache,
    save_pozos_tipo_disk_cache,
)
from src.cache.pickle_store import save_pickle_cache


@pytest.fixture
def inventory_source(tmp_path: Path) -> Path:
    source = tmp_path / "inventory"
    source.mkdir()
    (source / "inventory.xlsx").write_bytes(b"source-version-one")
    return source


@pytest.fixture
def cache_dir(tmp_path: Path) -> Path:
    return tmp_path / "cache"


def test_inventory_cache_path_tracks_source_signature(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    first_path = inventory_disk_cache_file(inventory_source, cache_dir)
    unchanged_path = inventory_disk_cache_file(inventory_source, cache_dir)

    (inventory_source / "inventory.xlsx").write_bytes(
        b"source-version-two-with-new-size"
    )
    changed_path = inventory_disk_cache_file(inventory_source, cache_dir)

    assert first_path == unchanged_path
    assert first_path != changed_path
    assert first_path.name.startswith("inventory_v2_umr_id_")


def test_inventory_disk_cache_round_trips_dataframes(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    wells = pd.DataFrame({"Pozo DBU": ["W-1"], "Nivel": ["BerrS"]})
    polygons = pd.DataFrame({"X": [10.0], "Y": [20.0]})

    saved_path = save_inventory_disk_cache(
        inventory_source,
        cache_dir,
        wells,
        polygons,
    )
    loaded_wells, loaded_polygons, hit, loaded_path = load_inventory_disk_cache(
        inventory_source,
        cache_dir,
    )

    assert saved_path == loaded_path
    assert hit is True
    pd.testing.assert_frame_equal(loaded_wells, wells)
    pd.testing.assert_frame_equal(loaded_polygons, polygons)


def test_pozos_tipo_disk_cache_round_trips_dataframe(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    pozos_tipo = pd.DataFrame({"Pozo": ["W-1"], "Mes": [1]})

    saved_path = save_pozos_tipo_disk_cache(
        inventory_source,
        cache_dir,
        pozos_tipo,
    )
    loaded_data, hit, loaded_path = load_pozos_tipo_disk_cache(
        inventory_source,
        cache_dir,
    )

    assert saved_path == loaded_path
    assert hit is True
    pd.testing.assert_frame_equal(loaded_data, pozos_tipo)
    assert Path(loaded_path) == pozos_tipo_disk_cache_file(
        inventory_source,
        cache_dir,
    )


def test_pozos_tipo_ignores_cache_from_previous_loader_version(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    new_path = pozos_tipo_disk_cache_file(inventory_source, cache_dir)
    old_path = new_path.with_name(
        new_path.name.replace("pozos_tipo_v2_", "pozos_tipo_", 1)
    )
    save_pickle_cache({"pozos_tipo_df": pd.DataFrame({"Pozo": ["W-1"]})}, old_path)

    dataframe, hit, loaded_path = load_pozos_tipo_disk_cache(
        inventory_source,
        cache_dir,
    )

    assert dataframe is None
    assert not hit
    assert Path(loaded_path) == new_path
    assert old_path.exists()


def test_pozos_tipo_cache_tracks_nested_sources_but_not_historical_versions(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    initial = pozos_tipo_disk_cache_file(inventory_source, cache_dir)
    historical = inventory_source / "HISTORICO" / "2025" / "Q4"
    historical.mkdir(parents=True)
    (historical / "historical.xlsx").write_bytes(b"history")
    assert pozos_tipo_disk_cache_file(inventory_source, cache_dir) == initial

    nested = inventory_source / "curves"
    nested.mkdir()
    (nested / "nested.xlsm").write_bytes(b"curves")
    assert pozos_tipo_disk_cache_file(inventory_source, cache_dir) != initial


def test_corrupt_inventory_cache_is_reported_as_a_miss(
    inventory_source: Path,
    cache_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    cache_file = inventory_disk_cache_file(inventory_source, cache_dir)
    cache_file.write_bytes(b"not a pickle")

    with caplog.at_level(logging.WARNING, logger="src.cache.inventory_cache"):
        wells, polygons, hit, returned_path = load_inventory_disk_cache(
            inventory_source,
            cache_dir,
        )

    assert (wells, polygons, hit) == (None, None, False)
    assert returned_path == str(cache_file)
    assert "No se pudo leer la caché de inventario" in caplog.text


def test_inventory_cache_rejects_payload_with_invalid_dataframe_types(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    cache_file = inventory_disk_cache_file(inventory_source, cache_dir)
    save_pickle_cache(
        {"wells_df": "not a dataframe", "polygon_df": pd.DataFrame()},
        cache_file,
    )

    wells, polygons, hit, returned_path = load_inventory_disk_cache(
        inventory_source,
        cache_dir,
    )

    assert (wells, polygons, hit) == (None, None, False)
    assert returned_path == str(cache_file)


def test_corrupt_pozos_tipo_cache_is_reported_as_a_miss(
    inventory_source: Path,
    cache_dir: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    cache_file = pozos_tipo_disk_cache_file(inventory_source, cache_dir)
    cache_file.write_bytes(b"not a pickle")

    with caplog.at_level(logging.WARNING, logger="src.cache.inventory_cache"):
        data, hit, returned_path = load_pozos_tipo_disk_cache(
            inventory_source,
            cache_dir,
        )

    assert (data, hit) == (None, False)
    assert returned_path == str(cache_file)
    assert "No se pudo leer la caché de Pozos Tipo" in caplog.text


def test_pozos_tipo_cache_rejects_payload_with_invalid_dataframe_type(
    inventory_source: Path,
    cache_dir: Path,
) -> None:
    cache_file = pozos_tipo_disk_cache_file(inventory_source, cache_dir)
    save_pickle_cache({"pozos_tipo_df": []}, cache_file)

    data, hit, returned_path = load_pozos_tipo_disk_cache(
        inventory_source,
        cache_dir,
    )

    assert (data, hit) == (None, False)
    assert returned_path == str(cache_file)


def test_inventory_cache_save_failure_is_logged_and_returns_none(
    inventory_source: Path,
    cache_dir: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_save(payload: object, cache_path: str | Path) -> None:
        raise OSError("cache directory is read-only")

    monkeypatch.setattr(inventory_cache, "save_pickle_cache", fail_save)

    with caplog.at_level(logging.WARNING, logger="src.cache.inventory_cache"):
        result = save_inventory_disk_cache(
            inventory_source,
            cache_dir,
            pd.DataFrame({"Pozo DBU": ["W-1"]}),
            pd.DataFrame(columns=["X", "Y"]),
        )

    assert result is None
    assert "No se pudo guardar la caché de inventario" in caplog.text


def test_pozos_tipo_cache_save_failure_is_logged_and_returns_none(
    inventory_source: Path,
    cache_dir: Path,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_save(payload: object, cache_path: str | Path) -> None:
        raise OSError("cache directory is read-only")

    monkeypatch.setattr(inventory_cache, "save_pickle_cache", fail_save)

    with caplog.at_level(logging.WARNING, logger="src.cache.inventory_cache"):
        result = save_pozos_tipo_disk_cache(
            inventory_source,
            cache_dir,
            pd.DataFrame({"Pozo": ["W-1"]}),
        )

    assert result is None
    assert "No se pudo guardar la caché de Pozos Tipo" in caplog.text


def test_inventory_cache_does_not_hide_missing_source_errors(
    tmp_path: Path,
    cache_dir: Path,
) -> None:
    missing_source = tmp_path / "missing-inventory"

    with pytest.raises(FileNotFoundError):
        load_inventory_disk_cache(missing_source, cache_dir)


def test_clear_inventory_disk_cache_preserves_other_cache_files(
    cache_dir: Path,
) -> None:
    cache_dir.mkdir()
    inventory_cache = cache_dir / "inventory_example.pkl"
    pozos_tipo_cache = cache_dir / "pozos_tipo_example.pkl"
    other_cache = cache_dir / "agrupa_pozos_example.pkl"
    visual_cache = cache_dir / "visual_example.pkl"
    for cache_file in (
        inventory_cache,
        pozos_tipo_cache,
        other_cache,
        visual_cache,
    ):
        cache_file.touch()

    clear_inventory_disk_cache(cache_dir)

    assert not inventory_cache.exists()
    assert not pozos_tipo_cache.exists()
    assert other_cache.exists()
    assert visual_cache.exists()
