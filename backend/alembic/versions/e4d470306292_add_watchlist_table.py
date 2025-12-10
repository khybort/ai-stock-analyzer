"""add_watchlist_table

Revision ID: e4d470306292
Revises: 2fe8695573c6
Create Date: 2025-12-10 00:42:04.889356

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'e4d470306292'
down_revision = '2fe8695573c6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create watchlist table
    op.create_table('watchlists',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('stock_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['stock_id'], ['stocks.id'], ),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('user_id', 'stock_id', name='uq_watchlist_user_stock')
    )
    op.create_index('idx_watchlist_created', 'watchlists', ['created_at'], unique=False)
    op.create_index('idx_watchlist_stock', 'watchlists', ['stock_id'], unique=False)
    op.create_index('idx_watchlist_user', 'watchlists', ['user_id'], unique=False)
    op.create_index(op.f('ix_watchlists_id'), 'watchlists', ['id'], unique=False)
    op.create_index(op.f('ix_watchlists_stock_id'), 'watchlists', ['stock_id'], unique=False)
    op.create_index(op.f('ix_watchlists_user_id'), 'watchlists', ['user_id'], unique=False)


def downgrade() -> None:
    # Drop watchlist table and indexes
    op.drop_index(op.f('ix_watchlists_user_id'), table_name='watchlists')
    op.drop_index(op.f('ix_watchlists_stock_id'), table_name='watchlists')
    op.drop_index(op.f('ix_watchlists_id'), table_name='watchlists')
    op.drop_index('idx_watchlist_user', table_name='watchlists')
    op.drop_index('idx_watchlist_stock', table_name='watchlists')
    op.drop_index('idx_watchlist_created', table_name='watchlists')
    op.drop_table('watchlists')
