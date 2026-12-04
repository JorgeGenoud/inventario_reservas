from pathlib import Path

from openpyxl import Workbook

from src.pozos_tipo_consolidador import consolidar_pozos_tipo_from_folder


def _write_curve(path: Path, name: str, gas: float) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "PozosTipo"
    sheet["J1"] = name
    sheet["I2"] = 1
    sheet["J2"] = gas
    sheet["K2"] = 10
    workbook.save(path)
    workbook.close()


def test_current_source_excludes_historical_workbooks(tmp_path: Path) -> None:
    current = tmp_path / "01-Inventarios"
    historical = current / "HISTORICO" / "2025" / "Q4-2025"
    current_nested = current / "subcarpeta"
    historical.mkdir(parents=True)
    current_nested.mkdir()
    _write_curve(current / "actual.xlsx", "CURVA_ACTUAL", 100)
    _write_curve(current_nested / "adicional.xlsx", "CURVA_ADICIONAL", 150)
    _write_curve(historical / "historico.xlsx", "CURVA_HISTORICA", 200)

    current_curves = consolidar_pozos_tipo_from_folder(current)
    historical_curves = consolidar_pozos_tipo_from_folder(historical)

    assert set(current_curves["P Tipo"]) == {"CURVA_ACTUAL", "CURVA_ADICIONAL"}
    assert set(historical_curves["P Tipo"]) == {"CURVA_HISTORICA"}
