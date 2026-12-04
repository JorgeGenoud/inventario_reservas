from pathlib import Path

from src.loaders.source_versions import (
    history_versions,
    history_years,
    natural_version_key,
    valid_excel_files,
)


def test_natural_version_key_sorts_numeric_parts_descending() -> None:
    versions = ["rev2", "rev10", "rev1"]

    assert sorted(versions, key=natural_version_key, reverse=True) == [
        "rev10",
        "rev2",
        "rev1",
    ]


def test_valid_excel_files_excludes_lock_files_and_honors_recursion(
    tmp_path: Path,
) -> None:
    source = tmp_path / "sources"
    nested = source / "nested"
    nested.mkdir(parents=True)
    (source / "valid.xlsx").touch()
    (source / "valid.XLSM").touch()
    (source / "~$locked.xlsx").touch()
    (source / "notes.txt").touch()
    (nested / "nested.xlsb").touch()

    top_level = valid_excel_files(source, recursive=False)
    recursive = valid_excel_files(source)

    assert sorted(path.name for path in top_level) == ["valid.XLSM", "valid.xlsx"]
    assert sorted(path.name for path in recursive) == [
        "nested.xlsb",
        "valid.XLSM",
        "valid.xlsx",
    ]


def test_history_versions_ignore_empty_folders_and_sort_naturally(
    tmp_path: Path,
) -> None:
    year_folder = tmp_path / "history" / "2025"
    (year_folder / "rev2" / "SEC").mkdir(parents=True)
    (year_folder / "rev10").mkdir()
    (year_folder / "empty").mkdir()
    (year_folder / "rev2" / "SEC" / "source.xlsx").touch()
    (year_folder / "rev10" / "source.xlsm").touch()
    (year_folder / "empty" / "notes.txt").touch()

    assert history_versions(tmp_path / "history", "2025") == [
        "rev10",
        "rev2",
    ]
    assert history_versions(tmp_path / "history", "missing") == []


def test_history_years_include_only_four_digit_years_with_valid_sources(
    tmp_path: Path,
) -> None:
    history_root = tmp_path / "history"
    for year in ("2024", "2025", "2026", "current"):
        (history_root / year / "v1").mkdir(parents=True)
    (history_root / "2024" / "v1" / "source.xlsx").touch()
    (history_root / "2025" / "v1" / "source.xls").touch()
    (history_root / "current" / "v1" / "source.xlsx").touch()
    (history_root / "2026" / "v1" / "notes.txt").touch()

    assert history_years(history_root) == ["2025", "2024"]
