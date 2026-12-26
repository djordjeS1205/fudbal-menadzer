"""add ball_to to match_event

Revision ID: b4e1c7d20f58
Revises: 79725181e0ee
Create Date: 2026-12-26 23:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b4e1c7d20f58'
down_revision: Union[str, Sequence[str], None] = '79725181e0ee'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("match_event", sa.Column("ball_to", sa.String(length=10), nullable=True))


def downgrade() -> None:
    op.drop_column("match_event", "ball_to")
