"""add_transaction_enums

Revision ID: bef30599c8df
Revises: e4d470306292
Create Date: 2025-12-10 01:14:05.190023

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'bef30599c8df'
down_revision = 'e4d470306292'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Keep as strings - enum types already exist but we'll use strings
    # This migration is a no-op since we're using native_enum=False
    pass


def downgrade() -> None:
    # No-op since we're using strings
    pass
