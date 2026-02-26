from pydantic import BaseModel, Field
from typing import Literal
from time import time as curr_time


class HealthData(BaseModel):
    user_id: str = ""
    question: str = ""
    answer: str = ""
    metric: str = ""
    source: Literal["blood_test", "health_goal", "onboarding", "health_question"]
    
    timestamp: int = Field(default_factory=lambda: int(curr_time() * 1000))

