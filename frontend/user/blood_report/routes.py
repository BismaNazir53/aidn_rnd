# frontend/user/blood_report/routes.py
from fastapi import APIRouter, Request, Query
from .get_blood_report import get_blood_report_details_function
from utils.decorators import verify_jwt_token

router = APIRouter()

@router.get("")
@verify_jwt_token
async def get_blood_report_detail(request: Request, user_id: str = Query(default="", description="user id")):
    return await get_blood_report_details_function(user_id)
