"""add fulltext index on chunk text

Revision ID: a073af144e48
Revises: 475f30942f9a
Create Date: 2026-12-05 18:56:58.482130

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


# revision identifiers, used by Alembic.
revision: str = 'a073af144e48'
down_revision: Union[str, Sequence[str], None] = '925a3d8241e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index_exists() -> bool:
    indexes = inspect(op.get_bind()).get_indexes("document_chunks")
    return any(index["name"] == "ft_chunk_text" for index in indexes)


def upgrade() -> None:
    if not _index_exists():
        op.execute("ALTER TABLE document_chunks ADD FULLTEXT INDEX ft_chunk_text (chunk_text)")


def downgrade() -> None:
    if _index_exists():
        op.execute("ALTER TABLE document_chunks DROP INDEX ft_chunk_text")