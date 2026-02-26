from pydantic import BaseModel, Field
from time import time as curr_time
from typing import Literal


class Conversation(BaseModel):
    user_id: str = ""
    conversation_type: Literal["server_user", "doctor_user"]
    timestamp: int = Field(default_factory=lambda: int(curr_time() * 1000))



    
