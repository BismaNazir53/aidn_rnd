from pydantic import BaseModel, Field
from typing import Literal, List


class ValidationResult(BaseModel):
    is_valid: bool = Field(..., description="Whether the answer correctly addresses the question")
    explanation: str = Field(..., description="Short explanation of why the answer is valid or not")
    selected_answer: str = Field(..., description="If the user replied with a number, this is the matching option text; otherwise it echoes the user’s free-text answer")


class ActionStep(BaseModel):
    step: str
    priority: Literal["high", "medium", "low"]


class ReplyQuestion(BaseModel):
    summary: str 
    action_steps: List[ActionStep] = []
    follow_up_question: str = ""
    follow_up_type: Literal["symptom_clarification", "lifestyle_context", "encouragement", ""]
    priority_flag: Literal["suggest_provider_followup", "urgent_medical_attention", "none", ""]
    disclaimer: str
