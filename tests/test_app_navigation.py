import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(
    not os.environ.get("MAPEO_DATA_DIR"),
    reason=(
        "Set MAPEO_DATA_DIR to the repository root to opt in to AppTest "
        "with the large local business sources"
    ),
)
def test_main_navigation_switches_sections_without_exceptions() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app_test_script = """
from streamlit.testing.v1 import AppTest

sections = (
    "Mapeo de Inventario",
    "Pozos Tipo",
    "Volumenes RES-REC",
    "Volumenes T\\u00c9CNICOS",
    "Mapeo de Inventario",
)
app = AppTest.from_file("app.py", default_timeout=240)

for section in sections:
    app.session_state["main_sections"] = section
    app.run()
    assert not app.exception, [exception.message for exception in app.exception]
    assert app.get("segmented_control")[0].value == section
"""
    environment = os.environ.copy()
    environment["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [sys.executable, "-c", app_test_script],
        cwd=app_path.parent,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=360,
        check=False,
    )

    assert result.returncode == 0, (
        f"AppTest stdout:\n{result.stdout}\nAppTest stderr:\n{result.stderr}"
    )
