from pydantic import BaseModel, Field
from typing import Optional, Literal

class DoctorOutboundRequest(BaseModel):
    # who to message
    mobile_number: str = Field(..., description="Patient WhatsApp phone, e.g. +123456789")

    # what to send
    message: str = Field(..., description="Text to send to the patient")

    # who is sending
    doctor_id: str = Field(..., description="Internal doctor id (sender_id)")

    # optional context (we’ll resolve if missing)
    conversation_id: Optional[str] = Field(None, description="Existing conversation id")

    # optional category; default stays within your existing set
    message_category: str = "doctor_outbound"