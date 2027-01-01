"""add club color

Revision ID: d2a6f84c1b37
Revises: c7f3a9e41b62
Create Date: 2027-01-01 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd2a6f84c1b37'
down_revision: Union[str, Sequence[str], None] = 'c7f3a9e41b62'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


CLUB_COLORS = {
    "LEO": "red",
    "MOR": "blue",
    "PAR": "gold",
    "ALB": "white",
    "CUD": "orange",
    "BAC": "maroon",
    "GIE": "sky",
    "SHI": "gray",
    "DIN": "black",
    "REI": "purple",
}


def upgrade() -> None:
    op.add_column("club", sa.Column("color", sa.String(length=10), nullable=False, server_default="white"))
    club = sa.table("club", sa.column("short_name", sa.String), sa.column("color", sa.String))
    for short_name, color in CLUB_COLORS.items():
        op.execute(club.update().where(club.c.short_name == short_name).values(color=color))


def downgrade() -> None:
    op.drop_column("club", "color")
