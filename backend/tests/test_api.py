import pytest

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine

from app.main import app
from app.db import get_session
from app.models import DeliveryCase, CaseEvent


@pytest.fixture
def client():
    # Create an isolated in-memory test database.
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    SQLModel.metadata.create_all(test_engine)

    def override_get_session():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    # Insert one fictional test case.
    with Session(test_engine) as session:
        case = DeliveryCase(
            parcel_id="TEST-PKG-001",
            original_driver_code="TEST-DRV-001",
            alternative_driver_code="",
            delivery_location="Test Location",
            failed_reason="Recipient Not Available",
            failure_time="13:10",
            customer_window_start="14:00",
            customer_window_end="16:00",
            delivery_deadline="17:00",
            reference_time="13:30",
            original_driver_location="Test Starting Point",
            original_remaining_stops=5,
            original_parcels_remaining=8,
            original_travel_minutes=60,
            original_available_until="18:00",
            original_other_deadlines="None supplied",
        )
        session.add(case)
        session.commit()

    # Do not use the TestClient context manager here.
    # This prevents the real application's startup seeding function
    # from running against the original database.
    test_client = TestClient(app)

    yield test_client

    app.dependency_overrides.clear()
    test_engine.dispose()


def test_health_endpoint(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_dashboard_endpoint(client):
    response = client.get("/api/dashboard")

    assert response.status_code == 200

    data = response.json()

    assert data["total_cases"] == 1
    assert data["open_cases"] == 1
    assert data["recent_cases"][0]["parcel_id"] == "TEST-PKG-001"


def test_list_cases(client):
    response = client.get("/api/cases")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["parcel_id"] == "TEST-PKG-001"


def test_get_case(client):
    response = client.get("/api/cases/1")

    assert response.status_code == 200
    assert response.json()["parcel_id"] == "TEST-PKG-001"


def test_get_missing_case_returns_404(client):
    response = client.get("/api/cases/999")

    assert response.status_code == 404


def test_analysis_endpoint(client, monkeypatch):
    from app import main

    monkeypatch.setattr(
        main,
        "analyse_case",
        lambda case: {
            "ai_mode": "DEMO",
            "urgency": {"level": "Medium"},
            "problem_summary": "Test analysis",
        },
    )

    response = client.get("/api/cases/1/analysis")

    assert response.status_code == 200
    assert response.json()["ai_mode"] == "DEMO"
    assert response.json()["urgency"]["level"] == "Medium"


def test_explanation_endpoint(client, monkeypatch):
    from app import main

    monkeypatch.setattr(
        main,
        "analyse_case",
        lambda case: {"ai_mode": "DEMO"},
    )

    monkeypatch.setattr(
        main,
        "explain_case",
        lambda case, analysis: {
            "ai_mode": "DEMO",
            "explanation": "Test explanation",
        },
    )

    response = client.get("/api/cases/1/explanation")

    assert response.status_code == 200
    assert response.json()["explanation"] == "Test explanation"


def test_customer_message_endpoint(client, monkeypatch):
    from app import main

    monkeypatch.setattr(
        main,
        "customer_draft",
        lambda case, channel: {
            "ai_mode": "DEMO",
            "channel": channel,
            "message": "Test customer message. Draft only.",
        },
    )

    response = client.get(
        "/api/cases/1/message",
        params={"channel": "WhatsApp"},
    )

    assert response.status_code == 200
    assert response.json()["channel"] == "WhatsApp"
    assert "Draft only" in response.json()["message"]


def test_dispatcher_assistant_endpoint(client, monkeypatch):
    from app import main

    monkeypatch.setattr(
        main,
        "analyse_case",
        lambda case: {"ai_mode": "DEMO"},
    )

    monkeypatch.setattr(
        main,
        "ask_assistant",
        lambda case, analysis, question: {
            "ai_mode": "DEMO",
            "answer": "Test assistant response.",
        },
    )

    response = client.post(
        "/api/cases/1/assistant",
        json={"question": "Should we reattempt delivery?"},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Test assistant response."


def test_approval_records_decision_without_operational_action(client):
    response = client.post(
        "/api/cases/1/approval",
        json={
            "decision": "Approved",
            "note": "Automated test approval",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"
    assert "No driver was reassigned" in response.json()["message"]
    assert "no customer message was sent" in response.json()["message"].lower()

    history = client.get("/api/cases/1/history")

    assert history.status_code == 200
    assert any(
        item["event_type"] == "Dispatcher Decision"
        for item in history.json()
    )


def test_invalid_approval_decision_returns_400(client):
    response = client.post(
        "/api/cases/1/approval",
        json={
            "decision": "Automatically Reassign",
            "note": "Invalid test decision",
        },
    )

    assert response.status_code == 400


def test_create_case(client):
    payload = {
        "parcel_id": "TEST-PKG-002",
        "original_driver_code": "TEST-DRV-002",
        "delivery_location": "Test Destination",
        "failed_reason": "Access Restricted",
        "failure_time": "10:00",
        "customer_window_start": "12:00",
        "customer_window_end": "16:00",
        "delivery_deadline": "17:00",
        "reference_time": "11:00",
        "original_driver_location": "Test Starting Point",
        "original_remaining_stops": 3,
        "original_parcels_remaining": 5,
        "original_travel_minutes": 30,
        "original_available_until": "18:00",
    }

    response = client.post("/api/cases", json=payload)

    assert response.status_code == 200
    print("CREATE RESPONSE:", response.text)
    assert response.json()["parcel_id"] == "TEST-PKG-002"


def test_duplicate_parcel_id_returns_409(client):
    payload = {
        "parcel_id": "TEST-PKG-001",
        "original_driver_code": "TEST-DRV-002",
        "delivery_location": "Test Destination",
        "failed_reason": "Access Restricted",
        "failure_time": "10:00",
        "customer_window_start": "12:00",
        "customer_window_end": "16:00",
        "delivery_deadline": "17:00",
        "reference_time": "11:00",
        "original_driver_location": "Test Starting Point",
        "original_remaining_stops": 3,
        "original_parcels_remaining": 5,
        "original_travel_minutes": 30,
    }

    response = client.post("/api/cases", json=payload)

    assert response.status_code == 409





def test_customer_draft_does_not_expose_internal_driver_information():
    from types import SimpleNamespace
    from app.ai import customer_draft

    case = SimpleNamespace(
        parcel_id="TEST-PKG-001",
    )

    result = customer_draft(case)
    message = result["message"].lower()

    assert "test-pkg-001" in message
    assert "drv-021" not in message
    assert "drv-025" not in message
    assert "kampar town centre" not in message
    assert "ipoh town centre" not in message
    assert "draft only" in message
    assert "dispatcher approval required" in message


def test_customer_draft_is_not_marked_as_sent():
    from types import SimpleNamespace
    from app.ai import customer_draft

    case = SimpleNamespace(parcel_id="TEST-PKG-001")

    result = customer_draft(case)

    assert result["ai_mode"] == "DEMO"
    assert result["channel"] == "WhatsApp"
    assert "sent" not in result["message"].lower()
