from fastapi import APIRouter, Request
from .get_intake_data import get_user_profile
from utils.decorators import verify_jwt_token

router = APIRouter()

@router.get("/{user_id}")
@verify_jwt_token
async def get_admin_user_profile(request: Request, user_id: str):
    return await get_user_profile(user_id)
