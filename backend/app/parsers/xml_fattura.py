from datetime import date
from decimal import Decimal
from typing import Dict, List, Tuple
from xml.etree import ElementTree


def _find_text(root, path, default=None):
    node = root.find(path)
    if node is not None and node.text:
        return node.text.strip()
    return default


def parse_fatturapa(xml_bytes: bytes) -> Tuple[Dict, List[Dict], List[str]]:
    tree = ElementTree.fromstring(xml_bytes)
    ns = {
        "p": "http://ivaservizi.agenziaentrate.gov.it/docs/xsd/fatture/v1.2",
        "ds": "http://www.w3.org/2000/09/xmldsig#",
    }

    header = tree.find("p:FatturaElettronicaHeader", ns)
    body = tree.find("p:FatturaElettronicaBody", ns)
    errors = []

    if header is None or body is None:
        return {}, [], ["FatturaPA header/body not found"]

    supplier = header.find("p:CedentePrestatore", ns)
    customer = header.find("p:CessionarioCommittente", ns)

    supplier_name = _find_text(supplier, "p:DatiAnagrafici/p:Anagrafica/p:Denominazione", "")
    customer_name = _find_text(customer, "p:DatiAnagrafici/p:Anagrafica/p:Denominazione", "")
    supplier_vat = _find_text(supplier, "p:DatiAnagrafici/p:IdFiscaleIVA/p:IdCodice", None)
    customer_vat = _find_text(customer, "p:DatiAnagrafici/p:IdFiscaleIVA/p:IdCodice", None)

    general = body.find("p:DatiGenerali/p:DatiGeneraliDocumento", ns)
    invoice_number = _find_text(general, "p:Numero", None)
    issue_date_text = _find_text(general, "p:Data", None)
    currency = _find_text(general, "p:Divisa", "EUR")
    total_text = _find_text(general, "p:ImportoTotaleDocumento", "0")

    due_date_text = _find_text(body, "p:DatiPagamento/p:DettaglioPagamento/p:DataScadenzaPagamento", None)

    def parse_date(value):
        if not value:
            return None
        return date.fromisoformat(value)

    invoice = {
        "invoice_number": invoice_number,
        "issue_date": parse_date(issue_date_text),
        "due_date": parse_date(due_date_text) or parse_date(issue_date_text),
        "currency": currency,
        "total_amount": Decimal(total_text),
        "supplier": {
            "name": supplier_name,
            "vat_id": supplier_vat,
        },
        "customer": {
            "name": customer_name,
            "vat_id": customer_vat,
        },
    }

    lines = []
    for line in body.findall("p:DatiBeniServizi/p:DettaglioLinee", ns):
        line_total = _find_text(line, "p:PrezzoTotale", "0")
        lines.append(
            {
                "description": _find_text(line, "p:Descrizione", None),
                "quantity": _find_text(line, "p:Quantita", None),
                "unit_price": _find_text(line, "p:PrezzoUnitario", None),
                "line_total": Decimal(line_total),
            }
        )

    return invoice, lines, errors
