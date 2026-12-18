"""Add abstained and rag_metadata_json columns to messages for Phase 9 RAG turns.

Revision ID: 20261217_0004
Revises: 20261217_0003
Create Date: 2026-12-17 22:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261217_0004"
down_revision: Union[str, Sequence[str], None] = "20261217_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add abstained and rag_metadata_json columns to messages with safe defaults."""
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "abstained",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "rag_metadata_json",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'{}'"),
            )
        )


def downgrade() -> None:
    """Remove Phase 9 RAG columns from messages."""
    with op.batch_alter_table("messages", schema=None) as batch_op:
        batch_op.drop_column("rag_metadata_json")
        batch_op.drop_column("abstained")
