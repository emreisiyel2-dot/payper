"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('venues',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False, server_default='TRY'),
        sa.Column('timezone', sa.String(50), nullable=False, server_default='Europe/Istanbul'),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('slug'),
    )

    op.create_table('tables',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('pos_table_ref', sa.String(100), nullable=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('qr_token', sa.String(64), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('qr_token'),
    )
    op.create_index('ix_tables_qr_token', 'tables', ['qr_token'])

    op.create_table('merchant_accounts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('email', sa.String(200), nullable=False),
        sa.Column('hashed_password', sa.String(200), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
    )

    op.create_table('pos_integrations',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('provider_name', sa.String(50), nullable=False),
        sa.Column('config_json', sa.Text(), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('last_sync_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('menu_categories',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('pos_category_ref', sa.String(100), nullable=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('active', sa.Boolean(), nullable=False, server_default='true'),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('menu_items',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('category_id', sa.String(), nullable=False),
        sa.Column('pos_item_ref', sa.String(100), nullable=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('price', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False, server_default='TRY'),
        sa.Column('image_url', sa.String(500), nullable=True),
        sa.Column('active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('metadata_json', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['category_id'], ['menu_categories.id']),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('table_sessions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('table_id', sa.String(), nullable=False),
        sa.Column('pos_check_ref', sa.String(100), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='open'),
        sa.Column('opened_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('closed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['table_id'], ['tables.id']),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('customer_sessions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('table_session_id', sa.String(), nullable=False),
        sa.Column('anonymous_token', sa.String(64), nullable=False),
        sa.Column('display_name', sa.String(100), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['table_session_id'], ['table_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('anonymous_token'),
    )
    op.create_index('ix_customer_sessions_anonymous_token', 'customer_sessions', ['anonymous_token'])

    op.create_table('orders',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('table_session_id', sa.String(), nullable=False),
        sa.Column('customer_session_id', sa.String(), nullable=False),
        sa.Column('source', sa.String(30), nullable=False, server_default='customer_qr'),
        sa.Column('status', sa.String(30), nullable=False, server_default='draft'),
        sa.Column('pos_order_ref', sa.String(100), nullable=True),
        sa.Column('subtotal_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['customer_session_id'], ['customer_sessions.id']),
        sa.ForeignKeyConstraint(['table_session_id'], ['table_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('order_items',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('order_id', sa.String(), nullable=False),
        sa.Column('menu_item_id', sa.String(), nullable=True),
        sa.Column('pos_item_ref', sa.String(100), nullable=True),
        sa.Column('name_snapshot', sa.String(200), nullable=False),
        sa.Column('unit_price_snapshot', sa.Numeric(10, 2), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('status', sa.String(30), nullable=False, server_default='pending'),
        sa.ForeignKeyConstraint(['menu_item_id'], ['menu_items.id']),
        sa.ForeignKeyConstraint(['order_id'], ['orders.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('checks',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('table_session_id', sa.String(), nullable=False),
        sa.Column('pos_check_ref', sa.String(100), nullable=True),
        sa.Column('subtotal_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('service_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('tip_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('total_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('remaining_amount', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('status', sa.String(20), nullable=False, server_default='open'),
        sa.Column('synced_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['table_session_id'], ['table_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('table_session_id'),
    )

    op.create_table('check_line_items',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('check_id', sa.String(), nullable=False),
        sa.Column('pos_line_ref', sa.String(100), nullable=True),
        sa.Column('source_order_item_id', sa.String(), nullable=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('unit_price', sa.Numeric(10, 2), nullable=False),
        sa.Column('quantity_total', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('quantity_unclaimed', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('quantity_paid', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('status', sa.String(30), nullable=False, server_default='open'),
        sa.Column('metadata_json', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['check_id'], ['checks.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('split_claims',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('check_line_item_id', sa.String(), nullable=True),
        sa.Column('customer_session_id', sa.String(), nullable=False),
        sa.Column('claim_type', sa.String(30), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('status', sa.String(30), nullable=False, server_default='reserved'),
        sa.Column('reservation_expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['check_line_item_id'], ['check_line_items.id']),
        sa.ForeignKeyConstraint(['customer_session_id'], ['customer_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('payment_intents',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('table_session_id', sa.String(), nullable=False),
        sa.Column('customer_session_id', sa.String(), nullable=False),
        sa.Column('claim_ids_json', sa.Text(), nullable=False, server_default='[]'),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('provider_intent_ref', sa.String(200), nullable=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False, server_default='TRY'),
        sa.Column('status', sa.String(30), nullable=False, server_default='created'),
        sa.Column('return_url', sa.String(500), nullable=True),
        sa.Column('payment_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['customer_session_id'], ['customer_sessions.id']),
        sa.ForeignKeyConstraint(['table_session_id'], ['table_sessions.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('payments',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('payment_intent_id', sa.String(), nullable=False),
        sa.Column('provider_payment_ref', sa.String(200), nullable=True),
        sa.Column('amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(10), nullable=False, server_default='TRY'),
        sa.Column('status', sa.String(30), nullable=False),
        sa.Column('raw_payload_json', sa.Text(), nullable=True),
        sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['payment_intent_id'], ['payment_intents.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('webhook_events',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('event_type', sa.String(100), nullable=False),
        sa.Column('event_ref', sa.String(200), nullable=True),
        sa.Column('payload_json', sa.Text(), nullable=False),
        sa.Column('processed', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table('audit_logs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('entity_type', sa.String(100), nullable=False),
        sa.Column('entity_id', sa.String(), nullable=False),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('actor_type', sa.String(50), nullable=False, server_default='system'),
        sa.Column('actor_id', sa.String(), nullable=True),
        sa.Column('payload_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('webhook_events')
    op.drop_table('payments')
    op.drop_table('payment_intents')
    op.drop_table('split_claims')
    op.drop_table('check_line_items')
    op.drop_table('checks')
    op.drop_table('order_items')
    op.drop_table('orders')
    op.drop_table('customer_sessions')
    op.drop_table('table_sessions')
    op.drop_table('menu_items')
    op.drop_table('menu_categories')
    op.drop_table('pos_integrations')
    op.drop_table('merchant_accounts')
    op.drop_table('tables')
    op.drop_table('venues')
