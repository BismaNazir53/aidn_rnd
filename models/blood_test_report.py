from datetime import datetime
from typing import Literal
from pydantic import BaseModel

class BloodReport(BaseModel):
    user_id: str = ""
    status: Literal["success", "in_progress", "failed", "awaiting_valid_file"]
    source: str = "blood_test"
    metric: str = ""
    # attached_media: list[dict]
    media_url: str = ""
    media_type: str = ""
    date_time: datetime = datetime.now()
