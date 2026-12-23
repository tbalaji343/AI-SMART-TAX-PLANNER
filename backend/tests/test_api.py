from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Use isolated temp SQLite database for API tests
_TMP_DIR = tempfile.mkdtemp(prefix="taxplanner_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR, 'test.db').as_posix()}"
os.environ["ENABLE_DEMO_USER"] = "true"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from app.main import app  # noqa: E402
from app.seed import DEMO_EMAIL, DEMO_PASSWORD  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_and_rules(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    rules = client.get("/api/tax/rules")
    assert rules.status_code == 200
    assert "2026-27" in rules.json()["financial_years"]
    assert "2025-26" in rules.json()["financial_years"]
    assert "2024-25" in rules.json()["financial_years"]


def test_register_login_profile_and_validation(client: TestClient):
    # Invalid weak password
    bad = client.post(
        "/api/auth/register",
        json={"full_name": "Test User", "email": "weak@example.com", "password": "password"},
    )
    assert bad.status_code == 422

    # Valid registration
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Nair",
            "email": "priya@example.com",
            "password": "Password123",
            "city": "Mumbai",
            "employment_type": "salaried_private",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"full_name": "Priya Nair", "email": "priya@example.com", "password": "Password123"},
    )
    assert dup.status_code == 409

    # Login works
    login = client.post(
        "/api/auth/login",
        json={"email": "priya@example.com", "password": "Password123"},
    )
    assert login.status_code == 200

    # Profile update masks full PAN
    prof = client.put(
        "/api/profile",
        headers=headers,
        json={
            "full_name": "Priya Nair",
            "age": 29,
            "residential_status": "resident",
            "employment_type": "salaried_private",
            "city": "Mumbai",
            "financial_year": "2026-27",
            "preferred_regime": "auto",
            "pan_masked": "ABCDE1234F",
            "phone": "+91 90000 00000",
            "theme": "dark",
            "email_reminders": True,
            "auto_save_calcs": True,
        },
    )
    assert prof.status_code == 200
    assert prof.json()["pan_masked"] == "XXXXXX234F"


def test_demo_dashboard_calc_optimization_pdf_and_chat(client: TestClient):
    login = client.post(
        "/api/auth/login",
        json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Dashboard
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["annual_income"] > 0

    # Calculate and save
    calc = client.post(
        "/api/tax/calculate",
        headers=headers,
        json={
            "financial_year": "2026-27",
            "age": 31,
            "residential_status": "resident",
            "employment_type": "salaried_private",
            "city": "Bengaluru",
            "selected_regime": "auto",
            "save_to_history": True,
            "save_inputs": False,
            "income": {"annual_salary": 1_800_000, "basic_salary": 900_000},
            "deductions": {"sec_80c_epf_ppf": 150_000},
        },
    )
    assert calc.status_code == 200
    assert calc.json()["calculation_id"] is not None

    # Optimization
    opt = client.get("/api/optimization", headers=headers)
    assert opt.status_code == 200
    assert "recommendations" in opt.json()

    # PDF Report generation & download
    rep = client.post(
        "/api/reports/generate",
        headers=headers,
        json={"financial_year": "2026-27", "title": "API Test Report"},
    )
    assert rep.status_code == 201
    rep_id = rep.json()["id"]

    pdf = client.get(f"/api/reports/{rep_id}/download", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content[:4] == b"%PDF"

    # Cleanup generated report
    del_rep = client.delete(f"/api/reports/{rep_id}", headers=headers)
    assert del_rep.status_code == 200

    # AI Assistant chat
    chat = client.post(
        "/api/assistant/chat",
        headers=headers,
        json={"message": "Which tax regime is better for me?"},
    )
    assert chat.status_code == 200
    assert "Disclaimer" in chat.json()["assistant_message"]["content"]
    assert chat.json()["assistant_message"]["provider"] == "builtin"
