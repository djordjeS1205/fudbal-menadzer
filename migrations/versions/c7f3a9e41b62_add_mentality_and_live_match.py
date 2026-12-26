"""add mentality and live match

Revision ID: c7f3a9e41b62
Revises: b4e1c7d20f58
Create Date: 2026-12-27 00:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c7f3a9e41b62'
down_revision: Union[str, Sequence[str], None] = 'b4e1c7d20f58'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("club", sa.Column("mentality", sa.String(length=10), nullable=False, server_default="control"))
    op.add_column("fixture", sa.Column("live", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("fixture", sa.Column("seed", sa.Integer(), nullable=True))
    op.add_column("fixture", sa.Column("clock", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("fixture", sa.Column("home_mentality", sa.String(length=10), nullable=True))
    op.add_column("fixture", sa.Column("away_mentality", sa.String(length=10), nullable=True))


def downgrade() -> None:
    op.drop_column("fixture", "away_mentality")
    op.drop_column("fixture", "home_mentality")
    op.drop_column("fixture", "clock")
    op.drop_column("fixture", "seed")
    op.drop_column("fixture", "live")
    op.drop_column("club", "mentality")
