from pydantic import BaseModel, Field


class Response(BaseModel):
    success: int = Field(0, ge=0, le=1, description="0 for failure, 1 for success")
    data: dict = {}
    message: str = ""
    error_code: str = ""
