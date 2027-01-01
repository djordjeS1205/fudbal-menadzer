"""remove birth date

Revision ID: c9a2d4b70e85
Revises: b6e4f1a87c23
Create Date: 2027-01-05 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c9a2d4b70e85'
down_revision: Union[str, Sequence[str], None] = 'b6e4f1a87c23'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("player", "birth_date")


def downgrade() -> None:
    op.add_column("player", sa.Column("birth_date", sa.Date(), nullable=False, server_default="2000-01-01"))
