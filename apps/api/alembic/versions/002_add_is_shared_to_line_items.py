"""Add is_shared to check_line_items

Revision ID: 002
Revises: 001
Create Date: 2026-04-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'check_line_items',
        sa.Column('is_shared', sa.Boolean(), nullable=False, server_default='false'),
    )


def downgrade() -> None:
    op.drop_column('check_line_items', 'is_shared')
