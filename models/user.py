from pydantic import BaseModel, Field
from time import time as curr_time
from typing import List

class LastMessage(BaseModel):
    message: str = ""
    message_type: str = ""
    message_category: str = ""
    media_type: str = "text"
    timestamp: int  = Field(default_factory=lambda: int(curr_time() * 1000))


class User(BaseModel):
    # role_id: str = ""
    full_name: str = ""
    mobile_number: str = ""
    profile_score: int = 0
    # consent = False  # accepted terms and conditions, does not present in the start of new user
    on_boarded: bool = False
    last_message: LastMessage | None = None
    created_at: int = Field(default_factory=lambda: int(curr_time() * 1000))
    updated_at: int = Field(default_factory=lambda: int(curr_time() * 1000))
    role: List[str] = Field(default_factory=lambda: ["user"])


