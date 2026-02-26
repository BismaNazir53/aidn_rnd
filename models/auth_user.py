from pydantic import BaseModel, Field


# # user with admin access
# class AuthUser(BaseModel):
#     mobile_number: str = ""
#     first_name: str = ""
#     last_name: str = ""
#     password: str = ""
#     curr_session: str = ""
#     role: str = ""


class OtpLogin(BaseModel):
    mobile_number: str = Field(..., example="+1234567890")
    otp: str | None = Field(None, example="123456")