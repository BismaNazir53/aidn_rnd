from fastapi import APIRouter, Request, Query
from .get_onboarding_details import get_onboarding_details_function
from utils.decorators import verify_jwt_token


router = APIRouter()


@router.get("")
@verify_jwt_token
async def onboarding_details(request: Request, user_id: str = Query(default="", description="user id")):
    return await get_onboarding_details_function(user_id)


