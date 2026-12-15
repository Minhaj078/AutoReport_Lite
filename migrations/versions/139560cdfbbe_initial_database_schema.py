
"""Initial database schema."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# Revision identifiers
revision = "139560cdfbbe"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:

    op.create_table(
        "clients",
        sa.Column(
            "client_id",
            sa.BigInteger(),
            sa.Identity(always=True),
            primary_key=True
        ),
        sa.Column("client_name", sa.String(100), nullable=False, unique=True),
        sa.Column("api_key_hash", sa.String(255), nullable=False, unique=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP")
        )
    )

    op.create_table(
        "datasets",
        sa.Column(
            "dataset_id",
            sa.BigInteger(),
            sa.Identity(always=True),
            primary_key=True
        ),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("valid_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("invalid_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True)),

        sa.ForeignKeyConstraint(
            ["client_id"], ["clients.client_id"],
            name="fk_datasets_client"
        ),

        sa.UniqueConstraint(
            "client_id", "file_hash",
            name="unique_client_file"
        ),

        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="valid_dataset_status"
        ),

        sa.CheckConstraint(
            "valid_rows >= 0 AND invalid_rows >= 0",
            name="valid_row_counts"
        ),

        sa.UniqueConstraint(
            "dataset_id", "client_id",
            name="unique_dataset_client"
        )
    )

    op.create_table(
        "sales",
        sa.Column(
            "sale_id",
            sa.BigInteger(),
            sa.Identity(always=True),
            primary_key=True
        ),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("dataset_id", sa.BigInteger(), nullable=False),
        sa.Column("order_id", sa.String(50), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("sku", sa.String(50), nullable=False),
        sa.Column("product", sa.String(150), nullable=False),
        sa.Column("region", sa.String(100), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),

        sa.ForeignKeyConstraint(
            ["dataset_id", "client_id"],
            ["datasets.dataset_id", "datasets.client_id"],
            name="fk_sales_dataset_client"
        ),

        sa.CheckConstraint(
            "quantity > 0",
            name="sales_quantity_check"
        ),

        sa.CheckConstraint(
            "unit_price > 0",
            name="sales_unit_price_check"
        )
    )

    op.create_table(
        "report_runs",
        sa.Column(
            "report_id",
            sa.BigInteger(),
            sa.Identity(always=True),
            primary_key=True
        ),
        sa.Column("client_id", sa.BigInteger(), nullable=False),
        sa.Column("report_type", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column(
            "parameters",
            postgresql.JSONB(),
            nullable=False,
            server_default=sa.text("'{}'::jsonb")
        ),
        sa.Column("output_file", sa.String(255)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True)),

        sa.ForeignKeyConstraint(
            ["client_id"], ["clients.client_id"],
            name="fk_report_client"
        ),

        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="valid_report_status"
        )
    )


def downgrade() -> None:

    op.drop_table("report_runs")
    op.drop_table("sales")
    op.drop_table("datasets")
    op.drop_table("clients")
