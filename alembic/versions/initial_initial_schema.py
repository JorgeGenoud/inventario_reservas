"""Initial schema - MariaDB (NOT PostgreSQL)

Revision ID: initial
Revises: 
Create Date: 2026-11-17 16:31:07.123249

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = 'initial'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables for MariaDB with InnoDB and utf8mb4."""

    # ============================================================
    # inventory_sources - Archivos Excel de inventario
    # ============================================================
    op.create_table(
        'inventory_sources',
        sa.Column('id', sa.String(64), nullable=False, comment='Unique source identifier'),
        sa.Column('filename', sa.String(255), nullable=False, comment='Original Excel filename'),
        sa.Column('fingerprint', sa.String(64), nullable=False, unique=True, comment='SHA-256 of file content'),
        sa.Column('fluid', sa.String(50), nullable=False, default='petroleo', comment='Fluid type: petroleo, gas, agua'),
        sa.Column('year', sa.Integer(), nullable=True, comment='Reference year'),
        sa.Column('quarter', sa.Integer(), nullable=True, comment='Reference quarter (1-4)'),
        sa.Column('record_count', sa.Integer(), nullable=False, default=0, comment='Number of records in this source'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True, comment='Active flag for soft filtering'),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        mysql_engine='InnoDB',
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_unicode_ci',
    )

    # Indexes for inventory_sources
    op.create_index('ix_inventory_sources_fingerprint', 'inventory_sources', ['fingerprint'], unique=True)
    op.create_index('ix_inventory_sources_fluid_year', 'inventory_sources', ['fluid', 'year'])
    op.create_index('ix_inventory_sources_active_created', 'inventory_sources', ['is_active', 'created_at'])

    # ============================================================
    # inventory_records - Registros individuales del inventario
    # ============================================================
    op.create_table(
        'inventory_records',
        sa.Column('id', sa.Integer(), nullable=False, autoincrement=True),
        sa.Column('source_id', sa.String(64), nullable=False, index=True),
        # Identity fields
        sa.Column('umr_id', sa.String(100), nullable=True, index=True, comment='UMR identifier'),
        sa.Column('pozu_db', sa.String(100), nullable=True, comment='Pozo DBU identifier'),
        sa.Column('categoria', sa.String(100), nullable=True, comment='Category'),
        sa.Column('descripcion', sa.String(255), nullable=True, comment='Description'),
        # Temporal
        sa.Column('year', sa.Integer(), nullable=True, comment='Year'),
        sa.Column('quarter', sa.Integer(), nullable=True, comment='Quarter (1-4)'),
        # State
        sa.Column('has_changes', sa.Boolean(), nullable=False, default=False, comment='Has pending changes'),
        sa.Column('is_active', sa.Boolean(), nullable=False, default=True, comment='Active flag'),
        sa.Column('is_expired', sa.Boolean(), nullable=False, default=False),
        sa.Column('is_archived', sa.Boolean(), nullable=False, default=False),
        # Fluid
        sa.Column('fluid', sa.String(50), nullable=False, default='petroleo', comment='Fluid'),
        # RESREC fields
        sa.Column('framework', sa.String(100), nullable=True, comment='Reserves framework: PRMS, SEC, etc.'),
        sa.Column('vol_type', sa.String(50), nullable=True, comment='Volume type: 1P, 2P, 3P, 2C, etc.'),
        sa.Column('unit', sa.String(20), nullable=True, comment='Unit: MMbbl, Bcf, etc.'),
        sa.Column('horizon', sa.String(100), nullable=True, comment='Horizon/scenario'),
        # POTI fields
        sa.Column('poti_scenario', sa.String(100), nullable=True, comment='POTI scenario'),
        sa.Column('poti_units', sa.String(20), nullable=True, comment='POTI units'),
        # Category
        sa.Column('category_type', sa.String(50), nullable=True, comment='Category type'),
        # Raw data (JSON)
        sa.Column('raw_data', sa.JSON(), nullable=True, comment='Complete row data as JSON'),
        # Timestamp
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        # Foreign key
        sa.ForeignKeyConstraint(['source_id'], ['inventory_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        mysql_engine='InnoDB',
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_unicode_ci',
    )

    # Composite indexes for filter performance (37 FILTER_KEYS)
    # VARCHAR(100) with utf8mb4: max 400 bytes/col. Composite 2-col index: ~800 bytes < 3072 limit
    op.create_index('ix_inventory_records_source_year', 'inventory_records', ['source_id', 'year'])
    op.create_index('ix_inventory_records_source_fluid', 'inventory_records', ['source_id', 'fluid'])
    # Composite search index - without prefix since VARCHAR(100)*4*2 = 800 < 3072 bytes
    op.create_index('ix_inventory_records_search', 'inventory_records', ['pozu_db', 'categoria'])
    op.create_index('ix_inventory_records_resrec', 'inventory_records', ['framework', 'vol_type', 'unit'])
    op.create_index('ix_inventory_records_state', 'inventory_records', ['is_active', 'is_expired', 'is_archived'])
    op.create_index('ix_inventory_records_changes', 'inventory_records', ['has_changes', 'source_id'])

    # ============================================================
    # promotion_plans - Planes de promoción (historical -> actual)
    # ============================================================
    op.create_table(
        'promotion_plans',
        sa.Column('id', sa.String(64), nullable=False, comment='Source identifier'),
        sa.Column('mapping', sa.JSON(), nullable=False, comment='Historical -> Actual file mapping'),
        sa.Column('keep', sa.JSON(), nullable=False, default=list, comment='Files to keep unchanged'),
        sa.Column('conflicts', sa.JSON(), nullable=False, default=list, comment='Validation conflicts'),
        sa.Column('is_valid', sa.Boolean(), nullable=False, default=False, index=True),
        sa.Column('expected_hashes', sa.JSON(), nullable=False, default=dict, comment='Pre-execution SHA-256 hashes'),
        sa.Column('status', sa.String(20), nullable=False, default='pending', index=True, comment='pending, executing, completed, failed, rolled_back'),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('executed_at', sa.DateTime(), nullable=True, comment='When promotion was executed'),
        sa.PrimaryKeyConstraint('id'),
        mysql_engine='InnoDB',
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_unicode_ci',
    )

    op.create_index('ix_promotion_plans_status_created', 'promotion_plans', ['status', 'created_at'])

    # ============================================================
    # promotion_locks - Locks para recuperación de interrupciones
    # ============================================================
    op.create_table(
        'promotion_locks',
        sa.Column('source_id', sa.String(64), nullable=False),
        sa.Column('lock_file', sa.String(255), nullable=True, comment='Path to .carga_inventario_en_curso file'),
        sa.Column('pid', sa.Integer(), nullable=True, comment='Process ID that created the lock'),
        sa.Column('created_at', sa.DateTime(), nullable=False, default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(), nullable=True, index=True, comment='Auto-expiry for stale locks'),
        sa.PrimaryKeyConstraint('source_id'),
        mysql_engine='InnoDB',
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_unicode_ci',
    )

    op.create_index('ix_promotion_locks_expires', 'promotion_locks', ['expires_at'])


def downgrade() -> None:
    """Drop all tables in reverse order."""
    op.drop_index('ix_promotion_locks_expires', table_name='promotion_locks')
    op.drop_table('promotion_locks')

    op.drop_index('ix_promotion_plans_status_created', table_name='promotion_plans')
    op.drop_table('promotion_plans')

    op.drop_index('ix_inventory_records_changes', table_name='inventory_records')
    op.drop_index('ix_inventory_records_state', table_name='inventory_records')
    op.drop_index('ix_inventory_records_resrec', table_name='inventory_records')
    op.drop_index('ix_inventory_records_search', table_name='inventory_records')
    op.drop_index('ix_inventory_records_source_fluid', table_name='inventory_records')
    op.drop_index('ix_inventory_records_source_year', table_name='inventory_records')

    op.drop_table('inventory_records')

    op.drop_index('ix_inventory_sources_active_created', table_name='inventory_sources')
    op.drop_index('ix_inventory_sources_fluid_year', table_name='inventory_sources')
    op.drop_index('ix_inventory_sources_fingerprint', table_name='inventory_sources')

    op.drop_table('inventory_sources')