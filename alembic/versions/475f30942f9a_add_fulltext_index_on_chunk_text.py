"""add fulltext index on chunk text

Revision ID: 475f30942f9a
Revises: 925a3d8241e5
Create Date: 2026-12-05 18:54:24.929312

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '475f30942f9a'
down_revision: Union[str, Sequence[str], None] = '925a3d8241e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
