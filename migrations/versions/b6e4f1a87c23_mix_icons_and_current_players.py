"""mix icons and current players

Revision ID: b6e4f1a87c23
Revises: a3d7e5c92f16
Create Date: 2027-01-04 12:00:00.000000

"""
import random
from datetime import date, timedelta
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.squads import SQUADS


revision: str = 'b6e4f1a87c23'
down_revision: Union[str, Sequence[str], None] = 'a3d7e5c92f16'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


club = sa.table("club", sa.column("id", sa.Integer), sa.column("name", sa.String), sa.column("short_name", sa.String))
player = sa.table(
    "player",
    sa.column("id", sa.Integer),
    sa.column("club_id", sa.Integer),
    sa.column("first_name", sa.String),
    sa.column("last_name", sa.String),
    sa.column("birth_date", sa.Date),
    sa.column("position", sa.String),
    sa.column("rating", sa.Integer),
)


def random_birth_date(rng):
    return date(2026, 7, 1) - timedelta(days=rng.randint(18 * 365, 35 * 365))


def upgrade() -> None:
    bind = op.get_bind()
    rng = random.Random(42)
    bind.execute(club.update().where(club.c.short_name == "RAD").values(name="AS Rocamadour", short_name="ROC"))
    for club_id, short_name in bind.execute(sa.select(club.c.id, club.c.short_name)).all():
        for position, squad in SQUADS.get(short_name, {}).items():
            ids = bind.execute(
                sa.select(player.c.id)
                .where(player.c.club_id == club_id, player.c.position == position)
                .order_by(player.c.rating.desc(), player.c.id)
            ).scalars().all()
            for index, (first_name, last_name, rating) in enumerate(squad):
                values = {"first_name": first_name, "last_name": last_name, "rating": rating}
                if index < len(ids):
                    bind.execute(player.update().where(player.c.id == ids[index]).values(**values))
                else:
                    bind.execute(player.insert().values(
                        club_id=club_id, position=position, birth_date=random_birth_date(rng), **values
                    ))


def downgrade() -> None:
    op.get_bind().execute(
        club.update().where(club.c.short_name == "ROC").values(name="FK Radnicki", short_name="RAD")
    )
