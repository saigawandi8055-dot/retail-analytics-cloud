import io
import os
import sys
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite:///./test_retail_analytics.db"
os.environ["STORAGE_MODE"] = "local"
os.environ["LOCAL_STORAGE_PATH"] = "./test_storage"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402
from app.services.storage import sanitize_csv_cell, validate_magic_bytes  # noqa: E402


@pytest.fixture(scope="module")
def client():
    db_file = Path("./test_retail_analytics.db")
    if db_file.exists():
        db_file.unlink()
    from app.core.database import Base, engine
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def _sample_csv_bytes() -> bytes:
    rows = []
    for i in range(1, 45):
        rows.append({
            "Order ID": f"ORD-{i:03d}",
            "Order Date": f"2025-{(i % 12) + 1:02d}-{(i % 27) + 1:02d}",
            "Customer ID": f"CUST-{(i % 10) + 1:02d}",
            "Product Name": f"Product {(i % 5) + 1}",
            "Category": "Technology" if i % 2 == 0 else "Furniture",
            "Region": "West" if i % 2 == 0 else "East",
            "Sales": 100.0 + i * 10,
            "Quantity": (i % 4) + 1,
            "Profit": 20.0 + i * 2,
            "Discount": 0.1 if i % 3 == 0 else 0.0,
        })
    # Add 1 duplicate row to test quality/cleaning
    rows.append(rows[0])
    df = pd.DataFrame(rows)
    return df.to_csv(index=False).encode("utf-8")


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_csv_formula_sanitization():
    assert sanitize_csv_cell("=CMD|'/C calc'!A0") == "'=CMD|'/C calc'!A0"
    assert sanitize_csv_cell("+1234") == "'+1234"
    assert sanitize_csv_cell("Normal Text") == "Normal Text"


def test_guest_workflow_end_to_end(client):
    # 1. Create guest session
    r = client.post("/api/auth/guest")
    assert r.status_code == 201 or r.status_code == 200
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Upload CSV
    csv_bytes = _sample_csv_bytes()
    r = client.post(
        "/api/datasets/upload",
        headers=headers,
        files={"file": ("sales_test.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert r.status_code == 201
    ds_id = r.json()["id"]
    assert r.json()["row_count"] == 45

    # 3. Preview & Mapping
    r = client.get(f"/api/datasets/{ds_id}", headers=headers)
    assert r.status_code == 200
    assert len(r.json()["preview"]["rows"]) > 0

    # 4. Data Quality & Cleaning
    r = client.get(f"/api/datasets/{ds_id}/quality", headers=headers)
    assert r.status_code == 200
    assert r.json()["duplicate_rows"] == 1

    r = client.post(
        f"/api/datasets/{ds_id}/clean",
        headers=headers,
        json={"operations": ["remove_duplicates", "trim_whitespace"], "preview_only": False},
    )
    assert r.status_code == 200
    assert r.json()["rows_after"] == 44

    # 5. Analytics
    r = client.get(f"/api/analytics/{ds_id}/overview", headers=headers)
    assert r.status_code == 200
    assert r.json()["kpis"]["total_revenue"] > 0

    # 6. Segmentation
    r = client.post(f"/api/ml/{ds_id}/segmentation", headers=headers)
    assert r.status_code == 200
    assert r.json()["supported"] is True

    # 7. Forecasting
    r = client.post(f"/api/ml/{ds_id}/forecast?granularity=monthly&horizon_days=30", headers=headers)
    assert r.status_code == 200

    # 8. AI Assistant: general question without dataset & dataset question with dataset
    r_gen = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"question": "Explain what K-Means clustering is."},
    )
    assert r_gen.status_code == 200
    assert r_gen.json()["used_dataset_context"] is False
    assert r_gen.json()["mode"] in ("gemini", "no_provider_configured", "provider_unavailable")

    r = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"dataset_id": ds_id, "question": "Which category generates the highest revenue?"},
    )
    assert r.status_code == 200
    assert r.json()["used_dataset_context"] is True
    assert "Technology" in r.json()["answer"] or "Furniture" in r.json()["answer"]

    # 9. PDF & Excel Reports
    r_pdf = client.post(f"/api/reports/{ds_id}/generate?report_format=pdf", headers=headers)
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF")

    r_xlsx = client.post(f"/api/reports/{ds_id}/generate?report_format=xlsx", headers=headers)
    assert r_xlsx.status_code == 200
    assert r_xlsx.content.startswith(b"PK")


def test_workspace_isolation(client):
    import uuid
    suffix = uuid.uuid4().hex[:8]
    r1 = client.post("/api/auth/register", json={
        "email": f"user1_{suffix}@example.com",
        "password": "Password123!",
        "full_name": "User One",
    })
    assert r1.status_code == 201
    t1 = r1.json()["access_token"]

    r2 = client.post("/api/auth/register", json={
        "email": f"user2_{suffix}@example.com",
        "password": "Password123!",
        "full_name": "User Two",
    })
    assert r2.status_code == 201
    t2 = r2.json()["access_token"]

    up = client.post(
        "/api/datasets/upload",
        headers={"Authorization": f"Bearer {t1}"},
        files={"file": ("private.csv", io.BytesIO(_sample_csv_bytes()), "text/csv")},
    )
    ds_id = up.json()["id"]

    # User 2 must not see User 1's dataset
    r_iso = client.get(f"/api/datasets/{ds_id}", headers={"Authorization": f"Bearer {t2}"})
    assert r_iso.status_code == 404
