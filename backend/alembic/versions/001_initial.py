"""initial

Revision ID: 001_initial
Revises: 
Create Date: 2024-10-01 00:00:00
"""

from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "source_files",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filename", sa.String(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=True),
        sa.Column("source_hash", sa.String(), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_source_files_source_hash", "source_files", ["source_hash"], unique=True)

    op.create_table(
        "import_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("import_timestamp", sa.DateTime(), nullable=False),
        sa.Column("technical_log", sa.JSON(), nullable=True),
        sa.Column("business_log", sa.JSON(), nullable=True),
    )

    op.create_table(
        "counterparties",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("vat_id", sa.String(), nullable=True),
        sa.Column("tax_code", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=True),
    )
    op.create_unique_constraint("uq_counterparty", "counterparties", ["name", "vat_id"])

    op.create_table(
        "invoices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("counterparty_id", sa.Integer(), sa.ForeignKey("counterparties.id"), nullable=False),
        sa.Column("invoice_number", sa.String(), nullable=True),
        sa.Column("issue_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("currency", sa.String(), nullable=False),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("direction", sa.Enum("inbound", "outbound", name="direction"), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=False),
        sa.Column("import_timestamp", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "invoice_lines",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("invoice_id", sa.Integer(), sa.ForeignKey("invoices.id"), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Numeric(12, 3), nullable=True),
        sa.Column("unit_price", sa.Numeric(12, 4), nullable=True),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=False),
        sa.Column("import_timestamp", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "cashflow_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("direction", sa.Enum("inbound", "outbound", name="direction"), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("counterparty_id", sa.Integer(), sa.ForeignKey("counterparties.id"), nullable=True),
        sa.Column("source_file_id", sa.Integer(), sa.ForeignKey("source_files.id"), nullable=True),
        sa.Column("import_timestamp", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_cashflow_events_event_date", "cashflow_events", ["event_date"], unique=False)

    op.create_table(
        "cash_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("starting_cash", sa.Numeric(14, 2), nullable=False),
        sa.Column("as_of_date", sa.Date(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("cash_settings")
    op.drop_index("ix_cashflow_events_event_date", table_name="cashflow_events")
    op.drop_table("cashflow_events")
    op.drop_table("invoice_lines")
    op.drop_table("invoices")
    op.drop_constraint("uq_counterparty", "counterparties", type_="unique")
    op.drop_table("counterparties")
    op.drop_table("import_events")
    op.drop_index("ix_source_files_source_hash", table_name="source_files")
    op.drop_table("source_files")
    op.execute("DROP TYPE direction")
