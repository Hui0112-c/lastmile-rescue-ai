from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session, select
from .config import settings
from .db import create_db_and_tables, get_session, engine
from .models import DeliveryCase, Driver, CaseEvent, utcnow
from .schemas import CaseCreate, ApprovalCreate, AssistantQuestion
from .logic import assess_urgency
from .ai import analyse_case, explain_case, customer_draft, ask_assistant

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin, "http://localhost:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

def event(session, case_id, kind, description):
    session.add(CaseEvent(case_id=case_id, event_type=kind, description=description))
    session.commit()

def serialize_case(case: DeliveryCase):
    data = case.model_dump()
    data["urgency"] = assess_urgency(case)["level"]
    return data

def seed(session):
    if session.exec(select(DeliveryCase)).first():
        return
    drivers = [
        Driver(driver_code="DRV-021", name="Amir Rahman", current_location="Kampar Town Centre", remaining_stops=8, parcels_remaining=12, estimated_travel_minutes=60, available_until="18:00", other_deadlines="Two priority deliveries before 16:00"),
        Driver(driver_code="DRV-025", name="Siti Aminah", current_location="Ipoh Town Centre", remaining_stops=2, parcels_remaining=3, estimated_travel_minutes=15, available_until="17:30", other_deadlines="One delivery commitment at 16:30"),
        Driver(driver_code="DRV-018", name="Daniel Lim", current_location="Batu Gajah", remaining_stops=5, parcels_remaining=7, estimated_travel_minutes=35, available_until="18:00", other_deadlines="None supplied"),
    ]
    session.add_all(drivers)
    session.commit()
    demo = [
        DeliveryCase(parcel_id="PKG-2026-002", original_driver_code="DRV-021", alternative_driver_code="DRV-025", delivery_location="Ipoh Garden, Perak", failed_reason="Recipient Not Available", failure_time="13:10", customer_window_start="14:00", customer_window_end="16:00", delivery_deadline="17:00", reference_time="13:30", original_driver_location="Kampar Town Centre", original_remaining_stops=8, original_parcels_remaining=12, original_travel_minutes=60, original_available_until="18:00", original_other_deadlines="Two priority deliveries before 16:00", alternative_driver_location="Ipoh Town Centre", alternative_remaining_stops=2, alternative_parcels_remaining=3, alternative_travel_minutes=15, alternative_available_until="17:30", alternative_other_deadlines="One delivery commitment at 16:30", urgency="High"),
        DeliveryCase(parcel_id="PKG-2026-014", original_driver_code="DRV-018", delivery_location="Batu Gajah, Perak", failed_reason="Incorrect or Incomplete Address", failure_time="10:20", customer_window_start="12:00", customer_window_end="17:00", delivery_deadline="18:00", reference_time="11:00", original_driver_location="Batu Gajah", original_remaining_stops=5, original_parcels_remaining=7, original_travel_minutes=35, original_available_until="18:00", original_other_deadlines="None supplied", urgency="Low"),
        DeliveryCase(parcel_id="PKG-2026-031", original_driver_code="DRV-021", delivery_location="Bercham, Ipoh", failed_reason="Access Restricted", failure_time="14:00", customer_window_start="14:30", customer_window_end="15:30", delivery_deadline="16:00", reference_time="15:00", original_driver_location="Kampar Town Centre", original_remaining_stops=8, original_parcels_remaining=12, original_travel_minutes=75, original_available_until="18:00", original_other_deadlines="Two priority deliveries before 16:00", status="Awaiting Approval", urgency="Critical"),
    ]
    session.add_all(demo)
    session.commit()
    for c in demo:
        session.refresh(c)
        event(session, c.id, "Created", "Fictional demonstration case seeded into the local database.")

@app.on_event("startup")
def startup():
    create_db_and_tables()
    with Session(engine) as session:
        seed(session)

@app.get("/api/health")
def health():
    return {"status":"ok","app":settings.app_name,"ai_mode":settings.ai_mode.upper(),"environment":"local development"}

@app.get("/api/dashboard")
def dashboard(session: Session = Depends(get_session)):
    cases = session.exec(select(DeliveryCase)).all()

    calculated_urgencies = {
        c.id: assess_urgency(c)["level"]
        for c in cases
    }

    return {
        "total_cases": len(cases),
        "open_cases": sum(c.status == "Open" for c in cases),
        "awaiting_approval": sum(c.status == "Awaiting Approval" for c in cases),
        "resolved": sum(c.status == "Resolved" for c in cases),
        "critical_or_high": sum(
            urgency in ("Critical", "High")
            for urgency in calculated_urgencies.values()
        ),
        "recent_cases": [
            serialize_case(c)
            for c in sorted(cases, key=lambda x: x.updated_at, reverse=True)[:8]
        ],
        "ai_mode": settings.ai_mode.upper()
    }

@app.get("/api/cases")
def list_cases(session: Session = Depends(get_session)):
    cases = session.exec(
        select(DeliveryCase).order_by(DeliveryCase.updated_at.desc())
    ).all()

    return [serialize_case(c) for c in cases]

@app.post("/api/cases")
def create_case(payload: CaseCreate, session: Session = Depends(get_session)):
    if session.exec(select(DeliveryCase).where(DeliveryCase.parcel_id==payload.parcel_id)).first():
        raise HTTPException(409, "Parcel ID already exists.")
    case = DeliveryCase(**payload.model_dump())
    case.urgency = assess_urgency(case)["level"]
    session.add(case); session.commit(); session.refresh(case)
    response_data = serialize_case(case)
    event(session, case.id, "Created", "Dispatcher created a delivery exception case.")
    return response_data

@app.get("/api/cases/{case_id}")
def get_case(case_id: int, session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)

    if not case:
        raise HTTPException(404, "Case not found.")

    return serialize_case(case)

@app.get("/api/drivers")
def list_drivers(session: Session = Depends(get_session)):
    return session.exec(select(Driver).order_by(Driver.driver_code)).all()

@app.get("/api/cases/{case_id}/analysis")
def case_analysis(case_id: int, session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)
    if not case: raise HTTPException(404, "Case not found.")
    result = analyse_case(case)
    return result

@app.get("/api/cases/{case_id}/explanation")
def case_explanation(case_id: int, session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)
    if not case: raise HTTPException(404, "Case not found.")
    analysis = analyse_case(case)
    try:
        return explain_case(case, analysis)
    except Exception as exc:
        return {"ai_mode":"BEDROCK_ERROR","explanation":f"Explanation could not be generated: {exc}","analysis":analysis}

@app.get("/api/cases/{case_id}/message")
def case_message(case_id: int, channel: str = "WhatsApp", session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)
    if not case: raise HTTPException(404, "Case not found.")
    return customer_draft(case, channel)

@app.post("/api/cases/{case_id}/assistant")
def case_assistant(case_id: int, payload: AssistantQuestion, session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)
    if not case: raise HTTPException(404, "Case not found.")
    return ask_assistant(case, analyse_case(case), payload.question)

@app.post("/api/cases/{case_id}/approval")
def approve_case(case_id: int, payload: ApprovalCreate, session: Session = Depends(get_session)):
    case = session.get(DeliveryCase, case_id)
    if not case: raise HTTPException(404, "Case not found.")
    if payload.decision not in ("Approved", "Rejected", "Needs Review"):
        raise HTTPException(400, "Decision must be Approved, Rejected, or Needs Review.")
    case.status = "Awaiting Approval" if payload.decision=="Needs Review" else ("Resolved" if payload.decision=="Approved" else "Open")
    case.updated_at = utcnow()
    session.add(case); session.commit()
    event(session, case.id, "Dispatcher Decision", f"{payload.decision}: {payload.note or 'No note provided.'} This records a decision only; it does not trigger an operational action.")
    return {"status":case.status,"message":"Decision recorded. No driver was reassigned and no customer message was sent."}

@app.get("/api/cases/{case_id}/history")
def case_history(case_id: int, session: Session = Depends(get_session)):
    if not session.get(DeliveryCase, case_id): raise HTTPException(404, "Case not found.")
    return session.exec(select(CaseEvent).where(CaseEvent.case_id==case_id).order_by(CaseEvent.created_at.desc())).all()

