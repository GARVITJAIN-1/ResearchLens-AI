"""Add document embedding tracking columns and embedding_experiments table.

Revision ID: 20261217_0003
Revises: 20261217_0002
Create Date: 2026-12-17 15:35:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261217_0003"
down_revision: Union[str, Sequence[str], None] = "20261217_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add Phase 3 embedding state columns on documents and embedding_experiments table."""
    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "embedding_status",
                sa.Enum(
                    "NOT_STARTED",
                    "PROCESSING",
                    "COMPLETED",
                    "FAILED",
                    name="embeddingstatus",
                    native_enum=False,
                    length=32,
                ),
                nullable=False,
                server_default="NOT_STARTED",
            )
        )
        batch_op.add_column(sa.Column("embedding_model", sa.String(length=255), nullable=True))
        batch_op.add_column(
            sa.Column("embedding_collection", sa.String(length=255), nullable=True)
        )
        batch_op.add_column(
            sa.Column("embedded_chunks_count", sa.Integer(), nullable=False, server_default="0")
        )
        batch_op.add_column(sa.Column("embedding_error", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("embedded_at", sa.DateTime(timezone=True), nullable=True))

    op.create_index(
        op.f("ix_documents_embedding_status"), "documents", ["embedding_status"], unique=False
    )

    op.create_table(
        "embedding_experiments",
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("embedding_model", sa.String(length=255), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("collection_name", sa.String(length=255), nullable=False),
        sa.Column("chunking_config", sa.JSON(), nullable=False),
        sa.Column("num_documents", sa.Integer(), nullable=False),
        sa.Column("num_chunks", sa.Integer(), nullable=False),
        sa.Column("embedding_time_seconds", sa.Float(), nullable=False),
        sa.Column("total_vector_count", sa.Integer(), nullable=False),
        sa.Column("hardware_info", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name=op.f("fk_embedding_experiments_document_id_documents"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_embedding_experiments")),
    )
    op.create_index(
        op.f("ix_embedding_experiments_created_at"),
        "embedding_experiments",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_embedding_experiments_document_id"),
        "embedding_experiments",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_embedding_experiments_embedding_model"),
        "embedding_experiments",
        ["embedding_model"],
        unique=False,
    )


def downgrade() -> None:
    """Drop embedding_experiments table and Phase 3 embedding columns."""
    op.drop_index(
        op.f("ix_embedding_experiments_embedding_model"), table_name="embedding_experiments"
    )
    op.drop_index(op.f("ix_embedding_experiments_document_id"), table_name="embedding_experiments")
    op.drop_index(op.f("ix_embedding_experiments_created_at"), table_name="embedding_experiments")
    op.drop_table("embedding_experiments")

    op.drop_index(op.f("ix_documents_embedding_status"), table_name="documents")
    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.drop_column("embedded_at")
        batch_op.drop_column("embedding_error")
        batch_op.drop_column("embedded_chunks_count")
        batch_op.drop_column("embedding_collection")
        batch_op.drop_column("embedding_model")
        batch_op.drop_column("embedding_status")
