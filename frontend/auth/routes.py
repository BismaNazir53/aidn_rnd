from fastapi import APIRouter
from fastapi.responses import JSONResponse
from .generate_otp import generate_otp_function
from .verify_otp import verify_otp_function
from models.auth_user import OtpLogin


router = APIRouter()


@router.post("/get/otp")
async def generate_otp(payload: OtpLogin) -> JSONResponse:
    return await generate_otp_function(payload)


@router.post("/verify/otp")
async def verify_otp(payload: OtpLogin) -> JSONResponse:
    return await verify_otp_function(payload)
