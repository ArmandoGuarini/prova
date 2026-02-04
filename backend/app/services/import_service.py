import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    CashflowEvent,
    Counterparty,
    Direction,
    ImportEvent,
    Invoice,
    InvoiceLine,
    SourceFile,
)
from app.parsers.csv_bank import parse_bank_csv
from app.parsers.xml_fattura import parse_fatturapa
from app.parsers.pdf_table import parse_pdf_tables


def _ensure_storage() -> Path:
    storage = Path(settings.storage_path)
    storage.mkdir(parents=True, exist_ok=True)
    return storage


def _hash_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _upsert_counterparty(session: Session, name: Optional[str], vat_id: Optional[str]) -> Counterparty:
    name = name or "Sconosciuto"
    existing = (
        session.query(Counterparty)
        .filter(Counterparty.name == name, Counterparty.vat_id == vat_id)
        .one_or_none()
    )
    if existing:
        return existing
    counterparty = Counterparty(name=name, vat_id=vat_id)
    session.add(counterparty)
    session.flush()
    return counterparty


def handle_import(session: Session, filename: str, content_type: str, content: bytes) -> ImportEvent:
    source_hash = _hash_bytes(content)
    existing_file = session.query(SourceFile).filter_by(source_hash=source_hash).one_or_none()
    if existing_file:
        existing_event = (
            session.query(ImportEvent)
            .filter_by(source_file_id=existing_file.id)
            .order_by(ImportEvent.import_timestamp.desc())
            .first()
        )
        if existing_event:
            return existing_event
        duplicate_event = ImportEvent(
            source_file_id=existing_file.id,
            status="duplicate",
            import_timestamp=datetime.utcnow(),
        )
        session.add(duplicate_event)
        session.commit()
        session.refresh(duplicate_event)
        return duplicate_event

    storage = _ensure_storage()
    stored_path = storage / f"{source_hash}_{filename}"
    stored_path.write_bytes(content)

    source_file = SourceFile(
        filename=filename,
        content_type=content_type,
        source_hash=source_hash,
    )
    session.add(source_file)
    session.flush()

    technical_log = {}
    business_log = {}
    status = "processed"

    suffix = Path(filename).suffix.lower()
    if suffix == ".xml":
        invoice, lines, errors = parse_fatturapa(content)
        business_log["errors"] = errors
        if invoice:
            counterparty = _upsert_counterparty(
                session,
                invoice["customer"]["name"],
                invoice["customer"]["vat_id"],
            )
            direction = Direction.inbound
            invoice_record = Invoice(
                counterparty_id=counterparty.id,
                invoice_number=invoice["invoice_number"],
                issue_date=invoice["issue_date"],
                due_date=invoice["due_date"],
                currency=invoice["currency"],
                total_amount=invoice["total_amount"],
                direction=direction,
                source_file_id=source_file.id,
            )
            session.add(invoice_record)
            session.flush()
            for line in lines:
                session.add(
                    InvoiceLine(
                        invoice_id=invoice_record.id,
                        description=line["description"],
                        quantity=line["quantity"],
                        unit_price=line["unit_price"],
                        line_total=line["line_total"],
                        source_file_id=source_file.id,
                    )
                )
            if invoice_record.due_date:
                session.add(
                    CashflowEvent(
                        event_date=invoice_record.due_date,
                        amount=invoice_record.total_amount,
                        direction=direction,
                        description=f"Fattura {invoice_record.invoice_number}",
                        event_type="invoice",
                        counterparty_id=counterparty.id,
                        source_file_id=source_file.id,
                    )
                )
        else:
            status = "error"
    elif suffix in {".csv"}:
        events, errors = parse_bank_csv(content)
        business_log["errors"] = errors
        for event in events:
            counterparty = None
            if event.get("counterparty"):
                counterparty = _upsert_counterparty(session, event["counterparty"], None)
            session.add(
                CashflowEvent(
                    event_date=event["event_date"],
                    amount=event["amount"],
                    direction=Direction(event["direction"]),
                    description=event.get("description"),
                    event_type="bank",
                    counterparty_id=counterparty.id if counterparty else None,
                    source_file_id=source_file.id,
                )
            )
    elif suffix == ".pdf":
        rows, errors = parse_pdf_tables(content)
        business_log["errors"] = errors
        technical_log["rows_detected"] = len(rows)
        status = "needs_mapping"
    else:
        status = "unsupported"
        business_log["errors"] = ["Unsupported file type"]

    import_event = ImportEvent(
        source_file_id=source_file.id,
        status=status,
        import_timestamp=datetime.utcnow(),
        technical_log=technical_log or None,
        business_log=business_log or None,
    )
    session.add(import_event)
    session.commit()
    session.refresh(import_event)
    return import_event
