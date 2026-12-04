"""Renombrado completo de las 16 tablas MariaDB a nomenclatura en castellano.

Revision ID: v3_rename_spanish
Revises: v2_der_v1
Create Date: 2026-11-19 22:55:00.000000
"""
from typing import Sequence, Tuple, Union

from alembic import op

revision: str = "v3_rename_spanish"
down_revision: Union[str, Sequence[str], None] = "v2_der_v1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_RENAMES: Tuple[Tuple[str, str], ...] = (
    ("dataset_releases", "lotes_carga_maestros"),
    ("dataset_promotion_audit", "auditoria_promocion_lotes"),
    ("dim_hub_adr_umr", "archivos_pivot_hub_adr"),
    ("dim_nivel_equivalence", "archivos_pivot_equivalencia_niveles"),
    ("dim_reference_pd_wells", "archivos_pivot_pozos_pd_ref"),
    ("dim_gor_poti", "archivos_pivot_gor_poti"),
    ("inventory_workbooks", "inventarios_libros"),
    ("inventory_well_records", "inventarios_pozos"),
    ("inventory_workbook_polygons", "inventarios_poligonos_libros"),
    ("type_well_headers", "agrupa_pozos_curvas"),
    ("type_well_monthly_points", "agrupa_pozos_curvas_meses"),
    ("technical_volume_profiles", "agrupa_pozos_volumenes_tecnicos"),
    ("resrec_umr_balances", "resrec_balances"),
    ("annual_plan_wells", "pa_pozos"),
    ("kmz_spatial_layers", "poligonos_kmz_capas"),
    ("kmz_layer_vertices", "poligonos_kmz_vertices"),
)


def upgrade() -> None:
    for old_name, new_name in TABLE_RENAMES:
        op.rename_table(old_name, new_name)


def downgrade() -> None:
    for old_name, new_name in reversed(TABLE_RENAMES):
        op.rename_table(new_name, old_name)
