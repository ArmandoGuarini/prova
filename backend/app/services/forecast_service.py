from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models import CashSetting, CashflowEvent, Direction


def _get_starting_cash(session: Session) -> CashSetting:
    setting = session.query(CashSetting).order_by(CashSetting.updated_at.desc()).first()
    if setting:
        return setting
    setting = CashSetting(starting_cash=Decimal("0"))
    session.add(setting)
    session.commit()
    return setting


def build_forecast(
    session: Session,
    granularity: str = "daily",
    delay_days: int = 0,
    default_rate: float = 0.0,
    payment_shift: int = 0,
) -> Dict:
    setting = _get_starting_cash(session)
    events = session.query(CashflowEvent).order_by(CashflowEvent.event_date.asc()).all()
    if not events:
        return {
            "starting_cash": setting.starting_cash,
            "granularity": granularity,
            "scenario": {
                "delay_days": delay_days,
                "default_rate": default_rate,
                "payment_shift": payment_shift,
            },
            "entries": [],
        }

    adjusted = []
    for event in events:
        event_date = event.event_date + timedelta(days=delay_days)
        amount = Decimal(event.amount)
        if event.direction == Direction.inbound:
            amount = amount * Decimal(1 - default_rate)
        if event.direction == Direction.outbound:
            event_date = event_date + timedelta(days=payment_shift)
        adjusted.append((event_date, event.direction, amount))

    grouped: Dict[date, Dict[str, Decimal]] = defaultdict(lambda: {"in": Decimal("0"), "out": Decimal("0")})
    for event_date, direction, amount in adjusted:
        if direction == Direction.inbound:
            grouped[event_date]["in"] += amount
        else:
            grouped[event_date]["out"] += amount

    dates = sorted(grouped.keys())
    start = dates[0]
    end = dates[-1]

    entries = []
    balance = Decimal(setting.starting_cash)

    current = start
    while current <= end:
        inflow = grouped[current]["in"] if current in grouped else Decimal("0")
        outflow = grouped[current]["out"] if current in grouped else Decimal("0")
        net = inflow - outflow
        balance += net
        entries.append({"date": current, "inflow": inflow, "outflow": outflow, "net": net, "balance": balance})
        current += timedelta(days=1)

    if granularity != "daily":
        return _aggregate(entries, granularity, setting, delay_days, default_rate, payment_shift)

    return {
        "starting_cash": setting.starting_cash,
        "granularity": granularity,
        "scenario": {
            "delay_days": delay_days,
            "default_rate": default_rate,
            "payment_shift": payment_shift,
        },
        "entries": entries,
    }


def _aggregate(entries: List[Dict], granularity: str, setting: CashSetting, delay_days: int, default_rate: float, payment_shift: int) -> Dict:
    buckets: Dict[str, Dict[str, Decimal]] = defaultdict(lambda: {"in": Decimal("0"), "out": Decimal("0"), "balance": Decimal("0")})
    last_balance = Decimal(setting.starting_cash)
    for entry in entries:
        current_date: date = entry["date"]
        if granularity == "weekly":
            key = f"{current_date.isocalendar().year}-W{current_date.isocalendar().week:02d}"
        else:
            key = f"{current_date.year}-{current_date.month:02d}"
        buckets[key]["in"] += entry["inflow"]
        buckets[key]["out"] += entry["outflow"]
        last_balance = entry["balance"]
        buckets[key]["balance"] = last_balance

    aggregated_entries = []
    for key, values in buckets.items():
        aggregated_entries.append(
            {
                "date": key,
                "inflow": values["in"],
                "outflow": values["out"],
                "net": values["in"] - values["out"],
                "balance": values["balance"],
            }
        )

    return {
        "starting_cash": setting.starting_cash,
        "granularity": granularity,
        "scenario": {
            "delay_days": delay_days,
            "default_rate": default_rate,
            "payment_shift": payment_shift,
        },
        "entries": aggregated_entries,
    }
