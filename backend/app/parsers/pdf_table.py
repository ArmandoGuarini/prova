from io import BytesIO
from importlib.util import find_spec
from typing import List, Tuple


def parse_pdf_tables(content: bytes) -> Tuple[List[dict], List[str]]:
    if find_spec("pdfplumber") is None:
        return [], ["pdfplumber not installed; cannot parse PDF tables"]

    import pdfplumber  # type: ignore

    rows = []
    errors = []
    try:
        with pdfplumber.open(BytesIO(content)) as pdf:
            for page in pdf.pages:
                table = page.extract_table()
                if not table:
                    continue
                headers = table[0]
                for raw in table[1:]:
                    row = dict(zip(headers, raw))
                    rows.append(row)
    except Exception as exc:  # noqa: BLE001
        errors.append(str(exc))

    return rows, errors
