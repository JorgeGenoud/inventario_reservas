import os
import pickle

import pytest

from src.cache import pickle_store
from src.cache.paths import resolve_cache_dir
from src.cache.source_signatures import build_source_signature


def test_resolve_cache_dir_keeps_existing_default_when_unset(tmp_path) -> None:
    assert resolve_cache_dir(tmp_path, None) == (
        tmp_path.resolve() / ".cache_mapa_inventario"
    )


def test_resolve_cache_dir_uses_absolute_override(tmp_path) -> None:
    cache_dir = tmp_path / "service-cache"

    assert resolve_cache_dir(tmp_path, str(cache_dir)) == cache_dir.resolve()


def test_resolve_cache_dir_rejects_relative_override() -> None:
    with pytest.raises(ValueError, match="ruta absoluta"):
        resolve_cache_dir(".", "relative-cache")


def test_source_signature_ignores_office_lock_files_and_unrelated_files(tmp_path) -> None:
    source = tmp_path / "inventory"
    source.mkdir()
    workbook = source / "wells.xlsx"
    workbook.write_bytes(b"excel-data")
    lock_file = source / "~$wells.xlsx"
    lock_file.write_bytes(b"temporary")
    unrelated_file = source / "notes.txt"
    unrelated_file.write_text("not an inventory source", encoding="utf-8")

    signature = build_source_signature(source)

    assert signature["exists"]
    assert signature["files"] == ("wells.xlsx",)
    assert signature["n_files"] == 1


def test_source_signature_detects_same_size_updates_within_one_second(tmp_path) -> None:
    source = tmp_path / "wells.xlsx"
    source.write_bytes(b"one")
    first_timestamp = 1_700_000_000_000_000_000
    os.utime(source, ns=(first_timestamp, first_timestamp))

    first_signature = build_source_signature(source)

    source.write_bytes(b"two")
    second_timestamp = first_timestamp + 500_000_000
    os.utime(source, ns=(second_timestamp, second_timestamp))
    second_signature = build_source_signature(source)

    assert source.stat().st_size == 3
    assert first_timestamp // 1_000_000_000 == second_timestamp // 1_000_000_000
    assert first_signature["digest"] != second_signature["digest"]


def test_directory_signature_detects_same_size_timestamp_change(tmp_path) -> None:
    source_dir = tmp_path / "inventory"
    source_dir.mkdir()
    workbook = source_dir / "wells.xlsx"
    workbook.write_bytes(b"one")
    first_timestamp = 1_700_000_000_000_000_000
    os.utime(workbook, ns=(first_timestamp, first_timestamp))

    first_signature = build_source_signature(source_dir)

    workbook.write_bytes(b"two")
    second_timestamp = first_timestamp + 500_000_000
    os.utime(workbook, ns=(second_timestamp, second_timestamp))
    second_signature = build_source_signature(source_dir)

    assert first_signature["digest"] != second_signature["digest"]


def test_source_signature_reports_missing_required_source(tmp_path) -> None:
    missing_source = tmp_path / "missing.xlsx"

    with pytest.raises(FileNotFoundError):
        build_source_signature(missing_source)


def test_source_signature_can_represent_an_absent_optional_source(tmp_path) -> None:
    missing_source = tmp_path / "optional"

    signature = build_source_signature(missing_source, missing_ok=True)

    assert not signature["exists"]
    assert signature["n_files"] == 0
    assert signature["files"] == ()


def test_pickle_cache_round_trips_payload_atomically(tmp_path) -> None:
    cache_path = tmp_path / "cache" / "inventory.pkl"

    pickle_store.save_pickle_cache({"version": "new"}, cache_path)

    assert pickle_store.load_pickle_cache(cache_path) == {"version": "new"}
    assert list(cache_path.parent.iterdir()) == [cache_path]


def test_corrupt_pickle_cache_raises_for_caller_to_handle(tmp_path) -> None:
    cache_path = tmp_path / "corrupt.pkl"
    cache_path.write_bytes(b"not a pickle")

    with pytest.raises(pickle.UnpicklingError):
        pickle_store.load_pickle_cache(cache_path)


def test_failed_pickle_write_preserves_previous_cache(tmp_path, monkeypatch) -> None:
    cache_path = tmp_path / "inventory.pkl"
    previous_payload = {"version": "previous"}
    cache_path.write_bytes(pickle.dumps(previous_payload))

    def fail_dump(*_args, **_kwargs):
        raise OSError("simulated cache write failure")

    monkeypatch.setattr(pickle_store.pickle, "dump", fail_dump)

    with pytest.raises(OSError, match="simulated cache write failure"):
        pickle_store.save_pickle_cache({"version": "replacement"}, cache_path)

    assert pickle.loads(cache_path.read_bytes()) == previous_payload
    assert list(tmp_path.iterdir()) == [cache_path]
