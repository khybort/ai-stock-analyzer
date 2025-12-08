"""add_risk_profile_table

Revision ID: 02_risk_profile
Revises: 01c8f277a7a6
Create Date: 2025-12-08

"""
from alembic import op
import sqlalchemy as sa


revision = '02_risk_profile'
down_revision = '01c8f277a7a6'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'risk_profiles',
        sa.Column('id', sa.Integer(), primary_key=True, index=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), unique=True, nullable=False, index=True),
        
        # Risk Assessment
        sa.Column('risk_tolerance', sa.String(50), nullable=False, server_default='moderate'),
        sa.Column('investment_goal', sa.String(50), nullable=False, server_default='growth'),
        sa.Column('time_horizon', sa.String(50), nullable=False, server_default='medium'),
        sa.Column('experience_level', sa.String(50), nullable=False, server_default='beginner'),
        
        # Financial Situation
        sa.Column('annual_income', sa.Numeric(20, 2), nullable=True),
        sa.Column('net_worth', sa.Numeric(20, 2), nullable=True),
        sa.Column('liquid_assets', sa.Numeric(20, 2), nullable=True),
        sa.Column('monthly_savings', sa.Numeric(20, 2), nullable=True),
        
        # Investment Preferences
        sa.Column('preferred_sectors', sa.String(500), nullable=True),
        sa.Column('avoid_sectors', sa.String(500), nullable=True),
        sa.Column('esg_preference', sa.Boolean(), server_default='false'),
        sa.Column('dividend_preference', sa.Boolean(), server_default='false'),
        
        # Risk Scenarios
        sa.Column('max_loss_tolerance', sa.Numeric(5, 2), nullable=True),
        sa.Column('volatility_comfort', sa.Integer(), nullable=True),
        
        # AI Analysis Results
        sa.Column('ai_risk_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('ai_recommendation', sa.Text(), nullable=True),
        sa.Column('ai_portfolio_suggestion', sa.Text(), nullable=True),
        
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('risk_profiles')

