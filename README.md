# Budget di Tesoreria

Web-app minimale per importare documenti contabili, normalizzare i dati e generare un cashflow previsionale con export per Power BI.

## Stack
- Backend: FastAPI + SQLAlchemy
- DB: PostgreSQL (docker-compose)
- Migrazioni: Alembic
- Parsing: XML FatturaPA, CSV bancari (PDF con template parser opzionale)

## Avvio rapido (Docker)
```bash
docker-compose up --build
```

App disponibile su `http://localhost:8000`.

## Configurazione
Variabili d’ambiente:
- `DATABASE_URL` (default: `sqlite:///./treasury.db`)
- `STORAGE_PATH` (default: `./storage`)

## Endpoint principali
- `GET /health`
- `POST /imports` (upload file)
- `GET /imports` (stato import)
- `GET /forecast` (cashflow con scenari)
- `GET /exports` (lista dataset)
- `GET /exports/{name}` (CSV per Power BI)

## Dataset export
- `fact_cashflow.csv`
- `dim_date.csv`
- `dim_counterparty.csv`
- `fact_invoice_lines.csv`

## Sample data
- `data/sample_invoice.xml`
- `data/sample_bank.csv`

Esempio import (con `curl`):
```bash
curl -F "file=@data/sample_invoice.xml" http://localhost:8000/imports
```

## Modello dati (sintesi)
- `source_files`: file importati con SHA256 per dedup
- `import_events`: stato import + log tecnico/business
- `counterparties`, `invoices`, `invoice_lines`
- `cashflow_events`: eventi previsti (fatture, banca, adjustment)
- `cash_settings`: cassa iniziale

## Test
```bash
cd backend
pytest
```

## Note su PDF
Se il PDF non è strutturato, il parser restituisce lo stato `needs_mapping` e registra errori di business: è possibile estendere `app/parsers/pdf_table.py` o aggiungere un template mapper via YAML/JSON.
