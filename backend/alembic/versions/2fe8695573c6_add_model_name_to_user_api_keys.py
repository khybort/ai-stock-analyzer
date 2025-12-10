"""add_model_name_to_user_api_keys

Revision ID: 2fe8695573c6
Revises: 02_risk_profile
Create Date: 2025-12-09 00:14:58.611848

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2fe8695573c6'
down_revision = '02_risk_profile'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add model_name column to user_api_keys table
    op.add_column('user_api_keys', sa.Column('model_name', sa.String(100), nullable=True))


def downgrade() -> None:
    # Remove model_name column
    op.drop_column('user_api_keys', 'model_name')

