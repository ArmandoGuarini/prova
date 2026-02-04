from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional, Union

from pydantic import BaseModel


class ImportResponse(BaseModel):
    id: int
    status: str
    source_hash: str
    filename: str
    import_timestamp: datetime
    business_log: Optional[dict]
    technical_log: Optional[dict]


class CashflowEntry(BaseModel):
    date: Union[date, str]
    inflow: Decimal
    outflow: Decimal
    net: Decimal
    balance: Decimal


class ForecastResponse(BaseModel):
    starting_cash: Decimal
    granularity: str
    scenario: dict
    entries: List[CashflowEntry]


class ExportListResponse(BaseModel):
    exports: List[str]
