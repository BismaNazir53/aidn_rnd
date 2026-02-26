"""
Manage thread ids of openai
"""

from pydantic import BaseModel, Field
from typing import Literal
from time import time as curr_time


class UserThread(BaseModel):
    user_id: str = ""
    thread_id: str = ""
    thread_type: Literal["blood_test", "health_goal", "onboarding", "health_question", "simple"]
    created_at: int = Field(default_factory=lambda: int(curr_time() * 1000))
    # threshold for expiring the thread
    updated_at: int = Field(default_factory=lambda: int(curr_time() * 1000))


