"""parent link pending nullable

Revision ID: 5cd3c83920b8
Revises: 0e3a2ea59ecf
Create Date: 2026-11-30

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '5cd3c83920b8'
down_revision = '0e3a2ea59ecf'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        'parent_learner_relationships',
        'parent_id',
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        'parent_learner_relationships',
        'parent_id',
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )
