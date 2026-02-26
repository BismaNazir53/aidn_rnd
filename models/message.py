from pydantic import BaseModel, Field
from typing import Literal
from time import time as curr_time


class Message(BaseModel):
    sender_id: str = ""
    sender_role: Literal["patient", "server", "doctor"]
    
    receiver_id: str = ""
    media_type: Literal["text", "image", "voice_note", "video"] = "text"
    # group messages into conversations
    # lets you fetch the full chat between a user and server/doctor in one query.
    conversation_id: str = ""
    text: str = ""
    message_type: Literal["menu", "question", "answer"]
    message_category: Literal["blood_test", "health_goal", "onboarding", "health_question", "menu", "daily_tips", "health_conversation_companion", "doctor_outbound", "blood_test_alert", "profile_reminder", "report_bug"]
    timestamp: int = Field(default_factory=lambda: int(curr_time() * 1000))
    