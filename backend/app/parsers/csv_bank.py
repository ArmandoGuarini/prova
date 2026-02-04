import csv
from datetime import date
from decimal import Decimal
from typing import List, Tuple


def parse_bank_csv(content: bytes) -> Tuple[List[dict], List[str]]:
    text = content.decode("utf-8", errors="ignore")
    reader = csv.DictReader(text.splitlines())
    events = []
    errors = []

    for idx, row in enumerate(reader, start=1):
        try:
            event_date = date.fromisoformat(row.get("date", ""))
            amount = Decimal(row.get("amount", "0"))
            direction = row.get("direction", "inbound").strip().lower()
            if direction not in ("inbound", "outbound"):
                raise ValueError("direction must be inbound or outbound")
            events.append(
                {
                    "event_date": event_date,
                    "amount": amount,
                    "direction": direction,
                    "counterparty": row.get("counterparty"),
                    "description": row.get("description"),
                }
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Row {idx}: {exc}")

    return events, errors
