"""add lineup position

Revision ID: e5b9d3a7f204
Revises: d2a6f84c1b37
Create Date: 2027-01-01 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e5b9d3a7f204'
down_revision: Union[str, Sequence[str], None] = 'd2a6f84c1b37'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


player = sa.table(
    "player",
    sa.column("id", sa.Integer),
    sa.column("position", sa.String),
    sa.column("is_starter", sa.Boolean),
    sa.column("lineup_position", sa.String),
)
fixture_lineup = sa.table(
    "fixture_lineup",
    sa.column("player_id", sa.Integer),
    sa.column("position", sa.String),
)


def upgrade() -> None:
    op.add_column("player", sa.Column("lineup_position", sa.String(length=2), nullable=True))
    op.execute(
        player.update().where(player.c.is_starter.is_(sa.true())).values(lineup_position=player.c.position)
    )
    with op.batch_alter_table("player") as batch:
        batch.drop_column("is_starter")

    op.add_column("fixture_lineup", sa.Column("position", sa.String(length=2), nullable=True))
    place = sa.select(player.c.position).where(player.c.id == fixture_lineup.c.player_id).scalar_subquery()
    op.execute(fixture_lineup.update().values(position=place))
    with op.batch_alter_table("fixture_lineup") as batch:
        batch.alter_column("position", existing_type=sa.String(length=2), nullable=False)


def downgrade() -> None:
    op.drop_column("fixture_lineup", "position")
    op.add_column("player", sa.Column("is_starter", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.execute(
        player.update().where(player.c.lineup_position.is_not(None)).values(is_starter=sa.true())
    )
    op.drop_column("player", "lineup_position")
