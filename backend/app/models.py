from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field

def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Driver(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    driver_code: str = Field(index=True, unique=True)
    name: str
    current_location: str
    remaining_stops: int = 0
    parcels_remaining: int = 0
    estimated_travel_minutes: int = 0
    available_until: str = "18:00"
    other_deadlines: str = "None supplied"
    status: str = "Available"

class DeliveryCase(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    parcel_id: str = Field(index=True, unique=True)
    original_driver_code: str
    alternative_driver_code: str = ""
    delivery_location: str
    failed_reason: str
    failure_time: str
    customer_window_start: str
    customer_window_end: str
    delivery_deadline: str
    reference_time: str
    original_driver_location: str
    original_remaining_stops: int = 0
    original_parcels_remaining: int = 0
    original_travel_minutes: int = 0
    original_available_until: str = "18:00"
    original_other_deadlines: str = "None supplied"
    alternative_driver_location: str = ""
    alternative_remaining_stops: int = 0
    alternative_parcels_remaining: int = 0
    alternative_travel_minutes: int = 0
    alternative_available_until: str = ""
    alternative_other_deadlines: str = ""
    status: str = "Open"
    urgency: str = "Provisional"
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

class CaseEvent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    case_id: int = Field(index=True)
    event_type: str
    description: str
    created_at: datetime = Field(default_factory=utcnow)
