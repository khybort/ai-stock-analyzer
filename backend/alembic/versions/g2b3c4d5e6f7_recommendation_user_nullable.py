"""make recommendations.user_id nullable for system signals

Revision ID: g2b3c4d5e6f7
Revises: f1a2b3c4d5e6
Create Date: 2026-05-19 10:35:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = 'g2b3c4d5e6f7'
down_revision = 'f1a2b3c4d5e6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # System recommendations (e.g. from market-wide scans) have no owning user.
    op.alter_column('recommendations', 'user_id',
                    existing_type=sa.Integer(),
                    nullable=True)


def downgrade() -> None:
    op.alter_column('recommendations', 'user_id',
                    existing_type=sa.Integer(),
                    nullable=False)
