"""Add amount_reserved and amount_paid to check_line_items

Revision ID: 003
Revises: 002
Create Date: 2026-04-20 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        'check_line_items',
        sa.Column('amount_reserved', sa.Numeric(12, 2), nullable=False, server_default='0'),
    )
    op.add_column(
        'check_line_items',
        sa.Column('amount_paid', sa.Numeric(12, 2), nullable=False, server_default='0'),
    )


def downgrade() -> None:
    op.drop_column('check_line_items', 'amount_paid')
    op.drop_column('check_line_items', 'amount_reserved')
