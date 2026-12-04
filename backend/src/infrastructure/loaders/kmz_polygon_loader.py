"""Infrastructure Adapters for the 6 Local Folder Masters + Signature Cache Decorator.

Implements the 7 Ports defined in `src.domain.ports.master_loaders`:
1. ExcelInventoryLoaderAdapter       -> 01-Inventarios (7 full stages, Inicio B1:D4 & cols V,X,Y, dropna coords, Grosor, t_Nivel)
2. ExcelPivotLoaderAdapter           -> 00-Archivos_Pivot (01_Hub y AdR.xlsx & 00_GOR_PoTi.xlsx)
3. ExcelAgrupaPozosLoaderAdapter     -> 02-Agrupa Pozos (Curvas Pozos Tipo + Volúmenes Técnicos)
4. ExcelResRecLoaderAdapter          -> 03-RES-REC (Balances Volumétricos SEC / PRMS)
5. KmzPolygonLoaderAdapter           -> 04-Poligonos KMZ (Descompresión KMZ/KML + Reproyección Gauss-Krüger EPSG:22182)
6. ExcelAnnualPlanLoaderAdapter      -> 05-PA (DATOS PA.xlsx hoja PA)
7. FileSignatureCacheDecorator       -> Patrón Decorator para cachear por firma (path, size, mtime_ns)
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
import html as html_lib
from io import BytesIO
import math
from pathlib import Path
import re
import sys
from typing import Any, Callable, Dict, List, Optional, Tuple, TypeVar
import zipfile

import openpyxl

from src.domain.entities.masters import (
    AnnualPlanWellEntity,
    ArpsDeclineParameters,
    GorPotiLookupRecord,
    HubAdrLookupRecord,
    InventoryWellEntity,
    KmzPlacemarkEntity,
    ResRecVolumeRecord,
    TechnicalVolumeRecord,
    TypeWellCurveEntity,
    TypeWellMonthlyPoint,
    WellTrajectory,
    WorkbookInicioMetadata,
)
from src.domain.services.join_engines import (
    normalize_file_key,
    normalize_key,
    unify_nivel_value,
)

T = TypeVar("T")


# ============================================================================
# DECORATOR PATTERN: CACHÉ EN MEMORIA FIRMADO POR (PATH, SIZE, MTIME_NS)

from src.infrastructure.loaders.file_signature_cache import (
    FileSignatureCacheDecorator,
    _to_clean_str,
    _to_date_or_none,
    _to_float_or_none,
    _to_int_or_none,
    _valid_excel_files_in,
)


class KmzPolygonLoaderAdapter:
    """Implementa IKmzGeometryLoaderPort leyendo archivos .kmz y .kml con huecos (innerBoundaryIs), estilos KML (ABGR->RGBA) y proyección Gauss-Krüger Faja 2."""

    def __init__(self, cache: Optional[FileSignatureCacheDecorator] = None) -> None:
        self._cache = cache or FileSignatureCacheDecorator()

    @staticmethod
    def _kml_color_to_css(kml_hex: Optional[str], as_rgba: bool = False) -> Optional[str]:
        """Convierte color KML AABBGGRR a #RRGGBB o rgba(r,g,b,a)."""
        if not kml_hex:
            return None
        h = re.sub(r"[^0-9A-Fa-f]", "", kml_hex.strip())
        if len(h) == 8:
            aa = int(h[0:2], 16)
            bb = int(h[2:4], 16)
            gg = int(h[4:6], 16)
            rr = int(h[6:8], 16)
            if as_rgba:
                alpha = round(aa / 255.0, 3)
                return f"rgba({rr}, {gg}, {bb}, {alpha})"
            return f"#{rr:02X}{gg:02X}{bb:02X}"
        if len(h) == 6:
            return f"#{h.upper()}"
        return None

    @staticmethod
    def _wgs84_to_gk_faja2(lon_deg: float, lat_deg: float) -> Tuple[float, float]:
        """Proyección analítica Transverse Mercator para Gauss-Krüger Faja 2 (EPSG:22182 / POSGAR, lon0=-69°, FE=2500000)."""
        import math
        a = 6378137.0
        f = 1.0 / 298.257223563
        e2 = 2 * f - f * f
        ep2 = e2 / (1.0 - e2)
        lon0 = math.radians(-69.0)
        lat = math.radians(lat_deg)
        lon = math.radians(lon_deg)
        dlon = lon - lon0

        sin_lat = math.sin(lat)
        cos_lat = math.cos(lat)
        tan_lat = math.tan(lat)

        n_val = a / math.sqrt(1.0 - e2 * sin_lat * sin_lat)
        t_val = tan_lat * tan_lat
        c_val = ep2 * cos_lat * cos_lat
        a_val = cos_lat * dlon

        m_val = a * (
            (1.0 - e2 / 4.0 - 3.0 * e2 * e2 / 64.0 - 5.0 * (e2 ** 3) / 256.0) * lat
            - (3.0 * e2 / 8.0 + 3.0 * e2 * e2 / 32.0 + 45.0 * (e2 ** 3) / 1024.0) * math.sin(2.0 * lat)
            + (15.0 * e2 * e2 / 256.0 + 45.0 * (e2 ** 3) / 1024.0) * math.sin(4.0 * lat)
            - (35.0 * (e2 ** 3) / 3072.0) * math.sin(6.0 * lat)
        )

        x = 2500000.0 + n_val * (
            a_val
            + (1.0 - t_val + c_val) * (a_val ** 3) / 6.0
            + (5.0 - 18.0 * t_val + t_val * t_val + 72.0 * c_val - 58.0 * ep2) * (a_val ** 5) / 120.0
        )
        y = 10001965.7 + m_val + n_val * tan_lat * (
            (a_val * a_val) / 2.0
            + (5.0 - t_val + 9.0 * c_val + 4.0 * c_val * c_val) * (a_val ** 4) / 24.0
            + (61.0 - 58.0 * t_val + t_val * t_val + 600.0 * c_val - 330.0 * ep2) * (a_val ** 6) / 720.0
        )
        return round(x, 1), round(y, 1)

    @classmethod
    def _parse_coord_string(
        cls,
        raw_coord_text: str,
        max_points: int,
        transformer: Any = None,
    ) -> List[Tuple[float, float]]:
        raw_tokens = raw_coord_text.strip().split()
        if not raw_tokens:
            return []
        if max_points <= 0 or len(raw_tokens) <= max_points:
            sampled = raw_tokens
        else:
            step = max(1, len(raw_tokens) // max(10, max_points))
            sampled = raw_tokens[::step]
            if len(raw_tokens) > 2 and sampled[-1] != raw_tokens[-1]:
                sampled.append(raw_tokens[-1])
        xy_list: List[Tuple[float, float]] = []
        for tok in sampled:
            parts = tok.split(",")
            if len(parts) >= 2:
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                    if -85.0 <= lon <= -45.0 and -65.0 <= lat <= -15.0:
                        if transformer is not None:
                            tx, ty = transformer.transform(lon, lat)
                            xy_list.append((round(float(tx), 1), round(float(ty), 1)))
                        else:
                            xy_list.append(cls._wgs84_to_gk_faja2(lon, lat))
                    else:
                        xy_list.append((round(lon, 1), round(lat, 1)))
                except Exception:
                    continue
        return xy_list

    @classmethod
    def _extract_styles(cls, kml: str) -> Dict[str, Dict[str, Any]]:
        styles: Dict[str, Dict[str, Any]] = {}
        for st_m in re.finditer(r'<Style\b[^>]*id="([^"]+)"[^>]*>(.*?)</Style>', kml, flags=re.IGNORECASE | re.DOTALL):
            st_id = st_m.group(1).strip()
            body = st_m.group(2)
            line_m = re.search(r"<LineStyle\b[^>]*>(.*?)</LineStyle>", body, flags=re.IGNORECASE | re.DOTALL)
            poly_m = re.search(r"<PolyStyle\b[^>]*>(.*?)</PolyStyle>", body, flags=re.IGNORECASE | re.DOTALL)
            l_col = None
            l_width = 1.4
            f_col = None
            if line_m:
                c_m = re.search(r"<color>\s*([0-9A-Fa-f]+)\s*</color>", line_m.group(1), flags=re.IGNORECASE)
                w_m = re.search(r"<width>\s*([0-9.]+)\s*</width>", line_m.group(1), flags=re.IGNORECASE)
                if c_m:
                    l_col = cls._kml_color_to_css(c_m.group(1), as_rgba=False)
                if w_m:
                    try:
                        l_width = max(0.6, min(6.0, float(w_m.group(1))))
                    except Exception:
                        l_width = 1.4
            if poly_m:
                c_m = re.search(r"<color>\s*([0-9A-Fa-f]+)\s*</color>", poly_m.group(1), flags=re.IGNORECASE)
                fill_tag = re.search(r"<fill>\s*(\d)\s*</fill>", poly_m.group(1), flags=re.IGNORECASE)
                if fill_tag and fill_tag.group(1) == "0":
                    f_col = "rgba(0, 0, 0, 0)"
                elif c_m:
                    f_col = cls._kml_color_to_css(c_m.group(1), as_rgba=True)
            styles[f"#{st_id}"] = {"line_color": l_col, "line_width": l_width, "fill_color": f_col}

        for sm_m in re.finditer(r'<StyleMap\b[^>]*id="([^"]+)"[^>]*>(.*?)</StyleMap>', kml, flags=re.IGNORECASE | re.DOTALL):
            sm_id = sm_m.group(1).strip()
            sm_body = sm_m.group(2)
            url_m = re.search(r"<styleUrl>\s*(#[^<\s]+)\s*</styleUrl>", sm_body, flags=re.IGNORECASE)
            if url_m and url_m.group(1) in styles:
                styles[f"#{sm_id}"] = styles[url_m.group(1)]
        return styles

    @staticmethod
    def _fluidos_color_by_name(name: str) -> Tuple[str, str, float]:
        """Fallback semántico por nombre de fluido (paridad con Streamlit)."""
        txt = str(name or "").upper()
        if "FAJA" in txt or "PLEGADA" in txt:
            return "#E31A1C", "rgba(227,26,28,0.00)", 2.2
        if "GAS & COND" in txt or "GAS Y COND" in txt or "COND" in txt:
            return "#FF7F00", "rgba(255,127,0,0.00)", 2.2
        if "GAS" in txt:
            return "#D62728", "rgba(214,39,40,0.00)", 2.0
        if "OIL" in txt or "PETROLEO" in txt or "PETRÓLEO" in txt:
            return "#2CA02C", "rgba(44,160,44,0.00)", 2.0
        return "#D55E00", "rgba(213,94,0,0.00)", 1.8

    def load_kmz_geometries(
        self, kmz_path: Path, target_epsg: str = "EPSG:22182", max_points: int = 1000
    ) -> List[KmzPlacemarkEntity]:
        def _load() -> List[KmzPlacemarkEntity]:
            if not kmz_path.exists():
                return []
            kml_texts: List[str] = []
            if kmz_path.suffix.lower() == ".kml":
                kml_texts.append(kmz_path.read_text(encoding="utf-8", errors="ignore"))
            elif kmz_path.suffix.lower() == ".kmz":
                with zipfile.ZipFile(BytesIO(kmz_path.read_bytes()), "r") as zf:
                    for name in sorted(zf.namelist()):
                        if name.lower().endswith(".kml"):
                            kml_texts.append(zf.read(name).decode("utf-8", errors="ignore"))

            transformer = None
            try:
                from pyproj import Transformer
                transformer = Transformer.from_crs("EPSG:4326", target_epsg, always_xy=True)
            except Exception:
                transformer = None

            is_fluidos_kmz = "FLUIDO" in kmz_path.name.upper()
            placemarks: List[KmzPlacemarkEntity] = []
            for kml in kml_texts:
                style_map = self._extract_styles(kml)
                blocks = re.findall(r"<Placemark\b[^>]*>.*?</Placemark>", kml, flags=re.IGNORECASE | re.DOTALL)
                for i, blk in enumerate(blocks, start=1):
                    name_m = re.search(r"<name>\s*(.*?)\s*</name>", blk, flags=re.IGNORECASE | re.DOTALL)
                    raw_name = re.sub(r"<!\[CDATA\[|\]\]>", "", name_m.group(1)).strip() if name_m else f"Polígono {i}"
                    pm_name = html_lib.unescape(raw_name).strip() or f"Polígono {i}"
                    style_url_m = re.search(r"<styleUrl>\s*(#[^<\s]+)\s*</styleUrl>", blk, flags=re.IGNORECASE)
                    st_info = style_map.get(style_url_m.group(1).strip(), {}) if style_url_m else {}

                    # Check inline style inside Placemark
                    inline_l_col = None
                    inline_f_col = None
                    inline_l_w = None
                    inline_line = re.search(r"<LineStyle\b[^>]*>(.*?)</LineStyle>", blk, flags=re.IGNORECASE | re.DOTALL)
                    if inline_line:
                        cm = re.search(r"<color>\s*([0-9A-Fa-f]+)\s*</color>", inline_line.group(1), flags=re.IGNORECASE)
                        wm = re.search(r"<width>\s*([0-9.]+)\s*</width>", inline_line.group(1), flags=re.IGNORECASE)
                        if cm:
                            inline_l_col = self._kml_color_to_css(cm.group(1), as_rgba=False)
                        if wm:
                            try:
                                inline_l_w = float(wm.group(1))
                            except Exception:
                                pass
                    inline_poly = re.search(r"<PolyStyle\b[^>]*>(.*?)</PolyStyle>", blk, flags=re.IGNORECASE | re.DOTALL)
                    if inline_poly:
                        cm = re.search(r"<color>\s*([0-9A-Fa-f]+)\s*</color>", inline_poly.group(1), flags=re.IGNORECASE)
                        if cm:
                            inline_f_col = self._kml_color_to_css(cm.group(1), as_rgba=True)

                    explicit_line_color = inline_l_col or st_info.get("line_color")
                    explicit_fill_color = inline_f_col or st_info.get("fill_color")
                    explicit_line_width = inline_l_w or st_info.get("line_width")

                    if is_fluidos_kmz:
                        fb_col, fb_fill, fb_width = self._fluidos_color_by_name(pm_name)
                        line_color = fb_col
                        fill_color = explicit_fill_color or fb_fill
                        line_width = float(fb_width)
                    else:
                        line_color = explicit_line_color or "#64748B"
                        fill_color = explicit_fill_color or "rgba(21, 96, 130, 0.05)"
                        line_width = float(explicit_line_width or 1.4)

                    poly_blocks = re.findall(r"<Polygon\b[^>]*>.*?</Polygon>", blk, flags=re.IGNORECASE | re.DOTALL)
                    for poly_idx, p_blk in enumerate(poly_blocks, start=1):
                        outer_m = re.search(
                            r"<outerBoundaryIs\b[^>]*>.*?<coordinates>\s*(.*?)\s*</coordinates>.*?</outerBoundaryIs>",
                            p_blk,
                            flags=re.IGNORECASE | re.DOTALL,
                        )
                        if not outer_m:
                            outer_m = re.search(
                                r"<coordinates>\s*(.*?)\s*</coordinates>", p_blk, flags=re.IGNORECASE | re.DOTALL
                            )
                        if not outer_m:
                            continue
                        outer_xy = self._parse_coord_string(outer_m.group(1), max_points, transformer)
                        if not outer_xy:
                            continue
                        inner_matches = re.findall(
                            r"<innerBoundaryIs\b[^>]*>.*?<coordinates>\s*(.*?)\s*</coordinates>.*?</innerBoundaryIs>",
                            p_blk,
                            flags=re.IGNORECASE | re.DOTALL,
                        )
                        holes_xy: List[List[Tuple[float, float]]] = []
                        for in_raw in inner_matches:
                            h_xy = self._parse_coord_string(in_raw, max(100, max_points // 2), transformer)
                            if h_xy:
                                holes_xy.append(h_xy)
                        poly_name = f"{pm_name} #{poly_idx}" if len(poly_blocks) > 1 else pm_name
                        placemarks.append(
                            KmzPlacemarkEntity(
                                source_kmz=kmz_path.name,
                                name=poly_name,
                                geometry_type="Polygon",
                                coordinates_xy=outer_xy,
                                holes_xy=holes_xy,
                                line_color=line_color,
                                fill_color=fill_color,
                                line_width=line_width,
                            )
                        )

                    linestring_blocks = re.findall(
                        r"<LineString\b[^>]*>.*?</LineString>", blk, flags=re.IGNORECASE | re.DOTALL
                    )
                    for line_idx, line_blk in enumerate(linestring_blocks, start=1):
                        coord_matches = re.findall(
                            r"<coordinates[^>]*>\s*(.*?)\s*</coordinates>",
                            line_blk,
                            flags=re.IGNORECASE | re.DOTALL,
                        )
                        for coord_idx, coord_raw in enumerate(coord_matches, start=1):
                            xy_list = self._parse_coord_string(coord_raw, max_points, transformer)
                            if len(xy_list) < 2:
                                continue
                            if len(linestring_blocks) > 1 or len(coord_matches) > 1:
                                line_name = f"{pm_name} #{line_idx}.{coord_idx}"
                            else:
                                line_name = pm_name
                            placemarks.append(
                                KmzPlacemarkEntity(
                                    source_kmz=kmz_path.name,
                                    name=line_name,
                                    geometry_type="LineString",
                                    coordinates_xy=xy_list,
                                    holes_xy=[],
                                    line_color=line_color,
                                    fill_color=None,
                                    line_width=line_width,
                                )
                            )

                    if not poly_blocks and not linestring_blocks:
                        coords_m = re.search(
                            r"<coordinates>\s*(.*?)\s*</coordinates>", blk, flags=re.IGNORECASE | re.DOTALL
                        )
                        if coords_m:
                            xy_list = self._parse_coord_string(coords_m.group(1), max_points, transformer)
                            if len(xy_list) >= 2:
                                placemarks.append(
                                    KmzPlacemarkEntity(
                                        source_kmz=kmz_path.name,
                                        name=pm_name,
                                        geometry_type="LineString",
                                        coordinates_xy=xy_list,
                                        holes_xy=[],
                                        line_color=line_color,
                                        fill_color=None,
                                        line_width=line_width,
                                    )
                                )
            return placemarks

        return self._cache.get_or_load(kmz_path, _load, extra_key=f"kmz_v3_{target_epsg}_{max_points}")
