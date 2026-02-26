from pydantic import BaseModel

class HealthTip(BaseModel):
    day_number: int
    category: str
    message: str