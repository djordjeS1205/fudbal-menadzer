"""cleanup for v2

Revision ID: 79725181e0ee
Revises: a3a1d2142906
Create Date: 2026-12-26 21:33:45.267208

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '79725181e0ee'
down_revision: Union[str, Sequence[str], None] = 'a3a1d2142906'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


match_event = sa.table(
    "match_event",
    sa.column("type", sa.String),
    sa.column("second", sa.Integer),
    sa.column("time", sa.Integer),
)


def upgrade() -> None:
    op.execute(match_event.delete().where(match_event.c.type.in_(["chance", "goal"])))

    op.add_column("match_event", sa.Column("time", sa.Integer(), nullable=True))
    op.execute(match_event.update().values(time=match_event.c.second * 10))
    op.alter_column("match_event", "time", existing_type=sa.Integer(), nullable=False)
    op.drop_column("match_event", "second")

    op.drop_column("club", "budget")
    op.drop_column("league", "level")


def downgrade() -> None:
    op.add_column("league", sa.Column("level", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("club", sa.Column("budget", sa.Integer(), nullable=False, server_default="1000000"))

    op.add_column("match_event", sa.Column("second", sa.Integer(), nullable=True))
    op.execute(match_event.update().values(second=match_event.c.time // 10))
    op.alter_column("match_event", "second", existing_type=sa.Integer(), nullable=False)
    op.drop_column("match_event", "time")