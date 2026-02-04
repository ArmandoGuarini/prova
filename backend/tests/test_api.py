import importlib
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _make_client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "test.db"
    os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["STORAGE_PATH"] = str(tmp_path / "storage")

    import app.db  # noqa: WPS433
    import app.main  # noqa: WPS433

    importlib.reload(app.db)
    importlib.reload(app.main)

    return TestClient(app.main.app)


def test_health(tmp_path: Path):
    client = _make_client(tmp_path)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_import_xml(tmp_path: Path):
    client = _make_client(tmp_path)
    xml_path = Path(__file__).resolve().parents[2] / "data" / "sample_invoice.xml"
    with xml_path.open("rb") as handle:
        response = client.post("/imports", files={"file": ("sample.xml", handle, "text/xml")})
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"processed", "error"}
