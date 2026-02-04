from pathlib import Path
from fastapi import FastAPI, File, UploadFile, Depends, Query
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app.db import SessionLocal, Base, engine
from app.models import ImportEvent
from app.schemas import ExportListResponse, ForecastResponse, ImportResponse
from app.services.export_service import (
    export_dim_counterparty,
    export_dim_date,
    export_fact_cashflow,
    export_fact_invoice_lines,
)
from app.services.forecast_service import build_forecast
from app.services.import_service import handle_import

app = FastAPI(title="Budget di Tesoreria")


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index():
    template = Path(__file__).parent / "templates" / "index.html"
    return HTMLResponse(template.read_text())


@app.post("/imports", response_model=ImportResponse)
async def import_file(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    content = await file.read()
    import_event = handle_import(
        session=session,
        filename=file.filename,
        content_type=file.content_type,
        content=content,
    )
    return ImportResponse(
        id=import_event.id,
        status=import_event.status,
        source_hash=import_event.source_file.source_hash,
        filename=import_event.source_file.filename,
        import_timestamp=import_event.import_timestamp,
        business_log=import_event.business_log,
        technical_log=import_event.technical_log,
    )


@app.get("/imports", response_model=list[ImportResponse])
def list_imports(session: Session = Depends(get_session)):
    events = session.query(ImportEvent).order_by(ImportEvent.import_timestamp.desc()).all()
    return [
        ImportResponse(
            id=event.id,
            status=event.status,
            source_hash=event.source_file.source_hash,
            filename=event.source_file.filename,
            import_timestamp=event.import_timestamp,
            business_log=event.business_log,
            technical_log=event.technical_log,
        )
        for event in events
    ]


@app.get("/forecast", response_model=ForecastResponse)
def forecast(
    granularity: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
    delay_days: int = 0,
    default_rate: float = 0.0,
    payment_shift: int = 0,
    session: Session = Depends(get_session),
):
    data = build_forecast(
        session=session,
        granularity=granularity,
        delay_days=delay_days,
        default_rate=default_rate,
        payment_shift=payment_shift,
    )
    return data


@app.get("/exports", response_model=ExportListResponse)
def export_list():
    return ExportListResponse(
        exports=[
            "fact_cashflow.csv",
            "dim_date.csv",
            "dim_counterparty.csv",
            "fact_invoice_lines.csv",
        ]
    )


@app.get("/exports/{name}")
def export_csv(name: str, session: Session = Depends(get_session)):
    if name == "fact_cashflow.csv":
        content = export_fact_cashflow(session)
    elif name == "dim_date.csv":
        content = export_dim_date(session)
    elif name == "dim_counterparty.csv":
        content = export_dim_counterparty(session)
    elif name == "fact_invoice_lines.csv":
        content = export_fact_invoice_lines(session)
    else:
        return Response(status_code=404)
    return Response(content=content, media_type="text/csv")
