"""Pruebas unitarias para extracción MultiGeometry (LineString) y fallback de Fluidos KMZ."""
from __future__ import annotations

from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.infrastructure.loaders.kmz_polygon_loader import KmzPolygonLoaderAdapter


def test_fluidos_jul_26_kmz_extracts_all_546_linestrings_in_memory():
    kmz_path = (
        Path(__file__).resolve().parents[2]
        / "04-Poligonos KMZ"
        / "FLUIDOS_Jul-26.kmz"
    )
    assert kmz_path.exists(), f"Archivo KMZ esperado no encontrado: {kmz_path}"

    loader = KmzPolygonLoaderAdapter()
    placemarks = loader.load_kmz_geometries(kmz_path, target_epsg="EPSG:22182", max_points=1000)

    assert len(placemarks) == 546
    assert all(pm.geometry_type == "LineString" for pm in placemarks)

    faja = [pm for pm in placemarks if pm.name == "Faja Plegada"]
    oil = [pm for pm in placemarks if pm.name == "OIL Play VM"]
    gas = [pm for pm in placemarks if pm.name.startswith("GAS Play VM #")]
    gas_cond = [pm for pm in placemarks if pm.name.startswith("GAS & COND Play VM #")]

    assert len(faja) == 1
    assert len(oil) == 1
    assert len(gas) == 300
    assert len(gas_cond) == 244

    # Paleta legacy `_fluidos_color_by_name` de la app original
    assert faja[0].line_color == "#E31A1C"
    assert faja[0].line_width == 2.2
    assert oil[0].line_color == "#2CA02C"
    assert oil[0].line_width == 2.0
    assert gas[0].line_color == "#D62728"
    assert gas[0].line_width == 2.0
    assert gas_cond[0].line_color == "#FF7F00"
    assert gas_cond[0].line_width == 2.2


def test_fluidos_color_fallback_and_mixed_multigeometry(tmp_path: Path):
    kml_content = """<?xml version="1.0" encoding="UTF-8"?>
    <kml xmlns="http://www.opengis.net/kml/2.2">
      <Document>
        <Placemark>
          <name>GAS &amp; COND Zona Mixta</name>
          <MultiGeometry>
            <Polygon>
              <outerBoundaryIs>
                <LinearRing>
                  <coordinates>-69.0,-38.0,0 -68.9,-38.0,0 -68.9,-37.9,0 -69.0,-38.0,0</coordinates>
                </LinearRing>
              </outerBoundaryIs>
            </Polygon>
            <LineString>
              <coordinates>-69.0,-38.0,0 -68.95,-37.95,0</coordinates>
            </LineString>
            <LineString>
              <coordinates>-68.95,-37.95,0 -68.9,-37.9,0</coordinates>
            </LineString>
          </MultiGeometry>
        </Placemark>
        <Placemark>
          <name>OIL Sur</name>
          <LineString>
            <coordinates>-69.1,-38.1,0 -69.0,-38.0,0</coordinates>
          </LineString>
        </Placemark>
      </Document>
    </kml>
    """
    kmz_file = tmp_path / "FLUIDOS_test.kmz"
    with zipfile.ZipFile(kmz_file, "w") as zf:
        zf.writestr("doc.kml", kml_content)

    loader = KmzPolygonLoaderAdapter()
    placemarks = loader.load_kmz_geometries(kmz_file, target_epsg="EPSG:22182", max_points=500)

    assert len(placemarks) == 4
    polys = [pm for pm in placemarks if pm.geometry_type == "Polygon"]
    lines = [pm for pm in placemarks if pm.geometry_type == "LineString"]
    assert len(polys) == 1
    assert len(lines) == 3

    # Fallback semántico por nombre al no existir Style en el KML
    assert polys[0].name == "GAS & COND Zona Mixta"
    assert polys[0].line_color == "#FF7F00"
    oil_lines = [pm for pm in lines if pm.name == "OIL Sur"]
    assert len(oil_lines) == 1
    assert oil_lines[0].line_color == "#2CA02C"
    assert oil_lines[0].line_width == 2.0
