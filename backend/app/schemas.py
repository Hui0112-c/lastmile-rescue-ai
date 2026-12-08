from pydantic import BaseModel, Field
from typing import Optional

class CaseCreate(BaseModel):
    parcel_id: str
    original_driver_code: str
    alternative_driver_code: str = ""
    delivery_location: str
    failed_reason: str
    failure_time: str
    customer_window_start: str
    customer_window_end: str
    delivery_deadline: str
    reference_time: str = ""
    original_driver_location: str
    original_remaining_stops: int = Field(ge=0)
    original_parcels_remaining: int = Field(ge=0)
    original_travel_minutes: int = Field(ge=0)
    original_available_until: str = "18:00"
    original_other_deadlines: str = "None supplied"
    alternative_driver_location: str = ""
    alternative_remaining_stops: int = 0
    alternative_parcels_remaining: int = 0
    alternative_travel_minutes: int = 0
    alternative_available_until: str = ""
    alternative_other_deadlines: str = ""

class ApprovalCreate(BaseModel):
    decision: str
    note: str = ""

class AssistantQuestion(BaseModel):
    question: str
