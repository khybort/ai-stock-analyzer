"""add news_articles table

Revision ID: f1a2b3c4d5e6
Revises: a421a17e485c
Create Date: 2026-05-19 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


revision = 'f1a2b3c4d5e6'
down_revision = 'a421a17e485c'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'news_articles',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('stock_id', sa.Integer(), nullable=False),
        sa.Column('external_id', sa.String(length=512), nullable=False),
        sa.Column('title', sa.String(length=512), nullable=False),
        sa.Column('url', sa.String(length=1024), nullable=False),
        sa.Column('source', sa.String(length=128), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('sentiment', sa.String(length=16), nullable=False, server_default='neutral'),
        sa.Column('sentiment_score', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('relevance_score', sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column('raw_provider', sa.String(length=32), nullable=False, server_default='unknown'),
        sa.Column('fetched_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['stock_id'], ['stocks.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('stock_id', 'external_id', name='uq_news_stock_external_id'),
    )
    op.create_index('idx_news_stock_published', 'news_articles', ['stock_id', 'published_at'], unique=False)
    op.create_index('idx_news_published', 'news_articles', ['published_at'], unique=False)
    op.create_index(op.f('ix_news_articles_id'), 'news_articles', ['id'], unique=False)
    op.create_index(op.f('ix_news_articles_stock_id'), 'news_articles', ['stock_id'], unique=False)
    op.create_index(op.f('ix_news_articles_published_at'), 'news_articles', ['published_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_news_articles_published_at'), table_name='news_articles')
    op.drop_index(op.f('ix_news_articles_stock_id'), table_name='news_articles')
    op.drop_index(op.f('ix_news_articles_id'), table_name='news_articles')
    op.drop_index('idx_news_published', table_name='news_articles')
    op.drop_index('idx_news_stock_published', table_name='news_articles')
    op.drop_table('news_articles')
