import csv
from io import StringIO

from sqlalchemy.orm import Session

from app.models import CashflowEvent, Counterparty, InvoiceLine


def export_fact_cashflow(session: Session) -> str:
    rows = session.query(CashflowEvent).order_by(CashflowEvent.event_date.asc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["event_date", "amount", "direction", "description", "event_type", "counterparty_id"])
    for row in rows:
        writer.writerow(
            [
                row.event_date,
                row.amount,
                row.direction.value,
                row.description,
                row.event_type,
                row.counterparty_id,
            ]
        )
    return output.getvalue()


def export_dim_date(session: Session) -> str:
    dates = session.query(CashflowEvent.event_date).distinct().order_by(CashflowEvent.event_date.asc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["date"])
    for row in dates:
        writer.writerow([row[0]])
    return output.getvalue()


def export_dim_counterparty(session: Session) -> str:
    rows = session.query(Counterparty).order_by(Counterparty.name.asc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["id", "name", "vat_id", "tax_code", "kind"])
    for row in rows:
        writer.writerow([row.id, row.name, row.vat_id, row.tax_code, row.kind])
    return output.getvalue()


def export_fact_invoice_lines(session: Session) -> str:
    rows = session.query(InvoiceLine).order_by(InvoiceLine.id.asc()).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["invoice_id", "description", "quantity", "unit_price", "line_total"])
    for row in rows:
        writer.writerow([row.invoice_id, row.description, row.quantity, row.unit_price, row.line_total])
    return output.getvalue()
