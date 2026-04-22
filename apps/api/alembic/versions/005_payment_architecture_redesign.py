"""Payment architecture redesign

Revision ID: 005
Revises: 004
Create Date: 2026-04-22 00:00:00.000000

Changes:
- Create venue_payment_accounts table
- Create payment_intent_claims table (with unique constraint)
- payment_intents: rename columns, add new columns, drop claim_ids_json
- webhook_events: rename provider → provider_name
- payments: widen amount precision Numeric(10,2) → Numeric(12,2)

Notes:
- check_id is intentionally NULLABLE. Some legacy sessions may not have
  a matching check. NOT NULL constraint will be added in a future migration
  after data cleanup. Application layer enforces check_id presence.
- method is backfilled as 'online_card' for all existing rows.
  Future POS terminal payments will use 'pos_terminal'.
- PaymentIntentClaim.amount is a snapshot of SplitClaim.amount at the time
  of payment intent creation. It is never updated afterwards.
- This migration targets PostgreSQL (alembic.ini). It will NOT work on
  SQLite due to ALTER TABLE limitations. For local dev with SQLite,
  reset the database and re-run all migrations from scratch.

Safe for: empty DB and populated DB (no data-dependent NOT NULL constraints).
"""
from alembic import op
import sqlalchemy as sa

revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── 1. Yeni tablo: venue_payment_accounts ──────────────────────────
    op.create_table(
        'venue_payment_accounts',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('venue_id', sa.String(), nullable=False),
        sa.Column('provider_name', sa.String(50), nullable=False),
        sa.Column('display_name', sa.String(200), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('environment', sa.String(20), nullable=False, server_default='sandbox'),
        sa.Column('credentials_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['venue_id'], ['venues.id']),
        sa.PrimaryKeyConstraint('id'),
    )

    # ── 2. payment_intents: kolon yeniden adlandırmaları ───────────────
    op.alter_column('payment_intents', 'table_session_id', new_column_name='session_id')
    op.alter_column('payment_intents', 'provider', new_column_name='provider_name')
    op.alter_column('payment_intents', 'provider_intent_ref', new_column_name='provider_payment_id')

    # ── 3. payment_intents: yeni kolonlar (önce nullable olarak ekle) ──
    op.add_column('payment_intents', sa.Column('venue_id', sa.String(), nullable=True))
    op.add_column('payment_intents', sa.Column('check_id', sa.String(), nullable=True))
    op.add_column('payment_intents', sa.Column('method', sa.String(20), nullable=True))
    op.add_column('payment_intents', sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))

    # ── 4. payment_intents: mevcut veriyi geri doldur ──────────────────
    # venue_id → table_sessions.venue_id (her session'ın venue'su vardır)
    # method → mevcut tüm kayıtlar 'online_card' (tek online ödeme yöntemi)
    # NOT: check_id ayrı adımda doldurulur — check olmayan sessionlar olabilir
    op.execute("""
        UPDATE payment_intents
        SET venue_id = (SELECT ts.venue_id FROM table_sessions ts WHERE ts.id = payment_intents.session_id),
            method = 'online_card'
    """)

    # check_id → sadece eşleşen check varsa doldur, yoksa NULL kalır (kasıtlı)
    op.execute("""
        UPDATE payment_intents
        SET check_id = (SELECT c.id FROM checks c WHERE c.table_session_id = payment_intents.session_id LIMIT 1)
        WHERE EXISTS (SELECT 1 FROM checks c WHERE c.table_session_id = payment_intents.session_id)
    """)

    # ── 5. payment_intents: nullable → NOT NULL ────────────────────────
    # venue_id ve method: her zaman dolu olmalı (backfill garanti)
    op.alter_column('payment_intents', 'venue_id', nullable=False)
    op.alter_column('payment_intents', 'method', nullable=False)
    # check_id: NULLABLE olarak kalır — bazı session'larda check olmayabilir
    # NOT NULL constraint ileride ayrı migration ile eklenecek

    # ── 6. payment_intents: foreign key constraint'leri ─────────────────
    op.create_foreign_key(
        'fk_payment_intents_venue_id', 'payment_intents', 'venues', ['venue_id'], ['id'],
    )
    op.create_foreign_key(
        'fk_payment_intents_check_id', 'payment_intents', 'checks', ['check_id'], ['id'],
    )

    # ── 7. payment_intents: eski kolonları kaldır ──────────────────────
    op.drop_column('payment_intents', 'claim_ids_json')

    # ── 8. payment_intents: amount precision güncelle ──────────────────
    op.alter_column(
        'payment_intents', 'amount',
        type_=sa.Numeric(12, 2),
        existing_type=sa.Numeric(10, 2),
    )

    # ── 9. payment_intents: status default güncelle ────────────────────
    op.alter_column(
        'payment_intents', 'status',
        server_default='pending',
        existing_server_default='created',
    )

    # ── 10. payments: amount precision güncelle ─────────────────────────
    op.alter_column(
        'payments', 'amount',
        type_=sa.Numeric(12, 2),
        existing_type=sa.Numeric(10, 2),
    )

    # ── 11. webhook_events: kolon yeniden adlandırma ───────────────────
    op.alter_column('webhook_events', 'provider', new_column_name='provider_name')

    # ── 12. Yeni tablo: payment_intent_claims ──────────────────────────
    op.create_table(
        'payment_intent_claims',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('payment_intent_id', sa.String(), nullable=False),
        sa.Column('split_claim_id', sa.String(), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.ForeignKeyConstraint(
            ['payment_intent_id'], ['payment_intents.id'], ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['split_claim_id'], ['split_claims.id'], ondelete='RESTRICT',
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint(
            'payment_intent_id', 'split_claim_id', name='uq_pic_intent_claim',
        ),
    )


def downgrade() -> None:
    # Ters sırayla geri al
    op.drop_table('payment_intent_claims')

    op.alter_column('webhook_events', 'provider_name', new_column_name='provider')

    op.alter_column(
        'payments', 'amount',
        type_=sa.Numeric(10, 2),
        existing_type=sa.Numeric(12, 2),
    )

    op.alter_column(
        'payment_intents', 'status',
        server_default='created',
        existing_server_default='pending',
    )

    op.alter_column(
        'payment_intents', 'amount',
        type_=sa.Numeric(10, 2),
        existing_type=sa.Numeric(12, 2),
    )

    op.add_column(
        'payment_intents',
        sa.Column('claim_ids_json', sa.Text(), nullable=False, server_default='[]'),
    )

    op.drop_constraint('fk_payment_intents_check_id', 'payment_intents', type_='foreignkey')
    op.drop_constraint('fk_payment_intents_venue_id', 'payment_intents', type_='foreignkey')

    op.drop_column('payment_intents', 'expires_at')
    op.drop_column('payment_intents', 'method')
    op.drop_column('payment_intents', 'check_id')
    op.drop_column('payment_intents', 'venue_id')

    op.alter_column('payment_intents', 'provider_payment_id', new_column_name='provider_intent_ref')
    op.alter_column('payment_intents', 'provider_name', new_column_name='provider')
    op.alter_column('payment_intents', 'session_id', new_column_name='table_session_id')

    op.drop_table('venue_payment_accounts')
