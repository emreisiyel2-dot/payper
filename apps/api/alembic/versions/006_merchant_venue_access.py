"""Add merchant_venue_access junction table

Revision ID: 006
Revises: 005
Create Date: 2026-04-22 00:00:00.000000

Creates the MerchantVenueAccess table for merchant → venue ownership.
Many-to-many relationship: one merchant can access many venues,
one venue can be accessed by many merchants.
"""
from alembic import op
import sqlalchemy as sa

revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'merchant_venue_access',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('merchant_id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['merchant_id'], ['merchant_accounts.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('merchant_id', 'venue_id', name='uq_mva_merchant_venue'),
    )
    op.create_index('ix_mva_merchant_id', 'merchant_venue_access', ['merchant_id'])
    op.create_index('ix_mva_venue_id', 'merchant_venue_access', ['venue_id'])


def downgrade() -> None:
    op.drop_table('merchant_venue_access')
