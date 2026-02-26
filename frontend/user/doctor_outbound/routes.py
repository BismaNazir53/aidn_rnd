from fastapi import APIRouter, Request
from utils.decorators import verify_jwt_token
from frontend.user.doctor_outbound.post_doctor_outbound import post_doctor_outbound_function
from models.doctor_outbound import DoctorOutboundRequest

router = APIRouter()

@router.post("")
@verify_jwt_token
async def send_doctor_message(request: Request, payload: DoctorOutboundRequest):
    return await post_doctor_outbound_function(payload)
