from pydantic import BaseModel, Field, EmailStr
from time import time as curr_time


class Role(BaseModel):
    name: str = ""
    level: int = Field(default=0, ge=0, le=4)
    access: str = ""
