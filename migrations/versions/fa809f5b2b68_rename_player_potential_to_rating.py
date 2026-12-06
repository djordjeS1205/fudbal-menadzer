"""rename player potential to rating

Revision ID: fa809f5b2b68
Revises: 3048513fd53b
Create Date: 2026-12-06 14:26:28.888219

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fa809f5b2b68'
down_revision: Union[str, Sequence[str], None] = '3048513fd53b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "player", "potential",
        new_column_name="rating",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "player", "rating",
        new_column_name="potential",
        existing_type=sa.Integer(),
        existing_nullable=False,
    )
