"""Extend documents table and add document_chunks table for Phase 2 ingestion.

Revision ID: 20261217_0002
Revises: 20261217_0001
Create Date: 2026-12-17 15:20:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "20261217_0002"
down_revision: Union[str, Sequence[str], None] = "20261217_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade documents schema and create document_chunks table."""
    op.drop_index(op.f("ix_documents_source_hash"), table_name="documents")
    op.drop_index(op.f("ix_documents_status"), table_name="documents")

    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(sa.Column("original_filename", sa.String(length=255), nullable=False))
        batch_op.add_column(sa.Column("file_hash", sa.String(length=64), nullable=False))
        batch_op.add_column(sa.Column("file_size", sa.Integer(), nullable=False))
        batch_op.add_column(sa.Column("authors", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("publication_year", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("abstract", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("total_pages", sa.Integer(), nullable=False))
        batch_op.add_column(sa.Column("total_chunks", sa.Integer(), nullable=False))
        batch_op.add_column(
            sa.Column(
                "processing_status",
                sa.Enum(
                    "UPLOADED",
                    "PROCESSING",
                    "COMPLETED",
                    "FAILED",
                    "NEEDS_OCR",
                    name="processingstatus",
                    native_enum=False,
                    length=32,
                ),
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("processing_error", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("storage_path", sa.String(length=512), nullable=False))
        batch_op.alter_column("title", existing_type=sa.String(length=500), nullable=True)
        batch_op.create_unique_constraint(op.f("uq_documents_filename"), ["filename"])
        batch_op.drop_column("file_size_bytes")
        batch_op.drop_column("page_count")
        batch_op.drop_column("status")
        batch_op.drop_column("source_hash")

    op.create_index(op.f("ix_documents_file_hash"), "documents", ["file_hash"], unique=True)
    op.create_index(
        op.f("ix_documents_processing_status"), "documents", ["processing_status"], unique=False
    )
    op.create_index(
        op.f("ix_documents_publication_year"), "documents", ["publication_year"], unique=False
    )

    op.create_table(
        "document_chunks",
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("section_name", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("character_count", sa.Integer(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["documents.id"],
            name=op.f("fk_document_chunks_document_id_documents"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_chunks")),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_document_chunks_doc_chunk_idx"),
    )
    op.create_index(
        op.f("ix_document_chunks_document_id"), "document_chunks", ["document_id"], unique=False
    )
    op.create_index(
        "ix_document_chunks_document_id_page_number",
        "document_chunks",
        ["document_id", "page_number"],
        unique=False,
    )
    op.create_index(
        op.f("ix_document_chunks_page_number"), "document_chunks", ["page_number"], unique=False
    )


def downgrade() -> None:
    """Revert document_chunks table and Phase 2 documents columns."""
    op.drop_index(op.f("ix_document_chunks_page_number"), table_name="document_chunks")
    op.drop_index("ix_document_chunks_document_id_page_number", table_name="document_chunks")
    op.drop_index(op.f("ix_document_chunks_document_id"), table_name="document_chunks")
    op.drop_table("document_chunks")

    op.drop_index(op.f("ix_documents_publication_year"), table_name="documents")
    op.drop_index(op.f("ix_documents_processing_status"), table_name="documents")
    op.drop_index(op.f("ix_documents_file_hash"), table_name="documents")

    with op.batch_alter_table("documents", schema=None) as batch_op:
        batch_op.add_column(sa.Column("source_hash", sa.String(length=128), nullable=True))
        batch_op.add_column(
            sa.Column(
                "status",
                sa.Enum(
                    "PENDING",
                    "PROCESSING",
                    "INDEXED",
                    "FAILED",
                    name="documentstatus",
                    native_enum=False,
                    length=32,
                ),
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("page_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("file_size_bytes", sa.Integer(), nullable=False))
        batch_op.drop_constraint(op.f("uq_documents_filename"), type_="unique")
        batch_op.alter_column("title", existing_type=sa.String(length=500), nullable=False)
        batch_op.drop_column("storage_path")
        batch_op.drop_column("processing_error")
        batch_op.drop_column("processing_status")
        batch_op.drop_column("total_chunks")
        batch_op.drop_column("total_pages")
        batch_op.drop_column("abstract")
        batch_op.drop_column("publication_year")
        batch_op.drop_column("authors")
        batch_op.drop_column("file_size")
        batch_op.drop_column("file_hash")
        batch_op.drop_column("original_filename")

    op.create_index(op.f("ix_documents_status"), "documents", ["status"], unique=False)
    op.create_index(op.f("ix_documents_source_hash"), "documents", ["source_hash"], unique=False)
