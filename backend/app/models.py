import enum
from datetime import datetime, date

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    JSON,
)
from sqlalchemy.orm import relationship

from app.db import Base


class Direction(str, enum.Enum):
    inbound = "inbound"
    outbound = "outbound"


class SourceFile(Base):
    __tablename__ = "source_files"

    id = Column(Integer, primary_key=True)
    filename = Column(String, nullable=False)
    content_type = Column(String, nullable=True)
    source_hash = Column(String, nullable=False, unique=True, index=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    imports = relationship("ImportEvent", back_populates="source_file")


class ImportEvent(Base):
    __tablename__ = "import_events"

    id = Column(Integer, primary_key=True)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=False)
    status = Column(String, nullable=False)
    import_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    technical_log = Column(JSON, nullable=True)
    business_log = Column(JSON, nullable=True)

    source_file = relationship("SourceFile", back_populates="imports")


class Counterparty(Base):
    __tablename__ = "counterparties"
    __table_args__ = (UniqueConstraint("name", "vat_id", name="uq_counterparty"),)

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    vat_id = Column(String, nullable=True)
    tax_code = Column(String, nullable=True)
    kind = Column(String, nullable=True)

    invoices = relationship("Invoice", back_populates="counterparty")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True)
    counterparty_id = Column(Integer, ForeignKey("counterparties.id"), nullable=False)
    invoice_number = Column(String, nullable=True)
    issue_date = Column(Date, nullable=True)
    due_date = Column(Date, nullable=True)
    currency = Column(String, default="EUR", nullable=False)
    total_amount = Column(Numeric(12, 2), nullable=False)
    direction = Column(Enum(Direction), nullable=False)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=False)
    import_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    counterparty = relationship("Counterparty", back_populates="invoices")
    lines = relationship("InvoiceLine", back_populates="invoice")


class InvoiceLine(Base):
    __tablename__ = "invoice_lines"

    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    description = Column(Text, nullable=True)
    quantity = Column(Numeric(12, 3), nullable=True)
    unit_price = Column(Numeric(12, 4), nullable=True)
    line_total = Column(Numeric(12, 2), nullable=False)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=False)
    import_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    invoice = relationship("Invoice", back_populates="lines")


class CashflowEvent(Base):
    __tablename__ = "cashflow_events"

    id = Column(Integer, primary_key=True)
    event_date = Column(Date, nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    direction = Column(Enum(Direction), nullable=False)
    description = Column(Text, nullable=True)
    event_type = Column(String, nullable=False, default="adjustment")
    counterparty_id = Column(Integer, ForeignKey("counterparties.id"), nullable=True)
    source_file_id = Column(Integer, ForeignKey("source_files.id"), nullable=True)
    import_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)


class CashSetting(Base):
    __tablename__ = "cash_settings"

    id = Column(Integer, primary_key=True)
    starting_cash = Column(Numeric(14, 2), nullable=False, default=0)
    as_of_date = Column(Date, default=date.today, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
