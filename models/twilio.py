from pydantic import BaseModel


class TwilioMessage(BaseModel):
    message: str
    mobile_number: str
    media_url: str | None = None
    media_type: str | None = None
