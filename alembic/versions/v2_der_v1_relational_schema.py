"""DER_v1 relational schema replacing legacy inventory_records JSON model.

Revision ID: v2_der_v1
Revises: initial
Create Date: 2026-11-19 08:15:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "v2_der_v1"
down_revision: Union[str, Sequence[str], None] = "initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Drop legacy 4 tables and create the 16 DER_v1 tables in MariaDB InnoDB."""
    for legacy in ("inventory_records", "inventory_sources", "promotion_locks", "promotion_plans"):
        op.execute(sa.text(f"DROP TABLE IF EXISTS `{legacy}`"))

    import sys
    from pathlib import Path
    backend_dir = str(Path(__file__).resolve().parents[2] / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    from src.config.database import Base
    from src.infrastructure.persistence import models  # noqa: F401

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Drop DER_v1 tables."""
    for tbl in (
        "kmz_layer_vertices",
        "kmz_spatial_layers",
        "annual_plan_wells",
        "resrec_umr_balances",
        "technical_volume_profiles",
        "type_well_monthly_points",
        "type_well_headers",
        "inventory_workbook_polygons",
        "inventory_well_records",
        "inventory_workbooks",
        "dim_gor_poti",
        "dim_reference_pd_wells",
        "dim_nivel_equivalence",
        "dim_hub_adr_umr",
        "dataset_promotion_audit",
        "dataset_releases",
    ):
        op.execute(sa.text(f"DROP TABLE IF EXISTS `{tbl}`"))
