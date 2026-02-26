from time import time as curr_time
from pydantic import BaseModel, Field


class Question(BaseModel):
    question: str = ""
    answer: str = ""


class Onboarding(BaseModel):
    user_id: str = ""
    questions: list[Question] = []
    timestamp: int = Field(default_factory=lambda: int(curr_time() * 1000))


