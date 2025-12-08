"""add_wallet_transaction_position_tables

Revision ID: 01c8f277a7a6
Revises: 3dab5b37f0b1
Create Date: 2025-12-08 16:29:12.203400

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '01c8f277a7a6'
down_revision = '3dab5b37f0b1'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create wallets table
    op.create_table(
        'wallets',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), unique=True, nullable=False, index=True),
        sa.Column('balance', sa.Numeric(20, 2), default=0.00, nullable=False),
        sa.Column('total_deposited', sa.Numeric(20, 2), default=0.00, nullable=False),
        sa.Column('total_withdrawn', sa.Numeric(20, 2), default=0.00, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # Create transactions table
    op.create_table(
        'transactions',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('wallet_id', sa.Integer(), sa.ForeignKey('wallets.id'), nullable=False, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('transaction_type', sa.String(50), nullable=False),
        sa.Column('amount', sa.Numeric(20, 2), nullable=False),
        sa.Column('stock_id', sa.Integer(), sa.ForeignKey('stocks.id'), nullable=True, index=True),
        sa.Column('stock_symbol', sa.String(20), nullable=True),
        sa.Column('shares', sa.Numeric(20, 8), nullable=True),
        sa.Column('price_per_share', sa.Numeric(20, 4), nullable=True),
        sa.Column('status', sa.String(50), default='completed', nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('reference_id', sa.String(100), nullable=True, unique=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # Create positions table
    op.create_table(
        'positions',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('stock_id', sa.Integer(), sa.ForeignKey('stocks.id'), nullable=False, index=True),
        sa.Column('stock_symbol', sa.String(20), nullable=False),
        sa.Column('stock_name', sa.String(255), nullable=False),
        sa.Column('shares', sa.Numeric(20, 8), nullable=False),
        sa.Column('average_cost', sa.Numeric(20, 4), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # Create portfolio_snapshots table
    op.create_table(
        'portfolio_snapshots',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, index=True),
        sa.Column('date', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('total_value', sa.Numeric(20, 2), nullable=False),
        sa.Column('cash_balance', sa.Numeric(20, 2), nullable=False),
        sa.Column('positions_value', sa.Numeric(20, 2), nullable=False),
        sa.Column('daily_pnl', sa.Numeric(20, 2), default=0.00),
        sa.Column('daily_pnl_percent', sa.Numeric(10, 4), default=0.00),
        sa.Column('total_pnl', sa.Numeric(20, 2), default=0.00),
        sa.Column('total_pnl_percent', sa.Numeric(10, 4), default=0.00),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('portfolio_snapshots')
    op.drop_table('positions')
    op.drop_table('transactions')
    op.drop_table('wallets')
