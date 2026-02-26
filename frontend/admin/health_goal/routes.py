from fastapi import APIRouter, Request, Query
from .get_health_goals import get_health_goals_function
from utils.decorators import verify_jwt_token


router = APIRouter()


@router.get("")
@verify_jwt_token
async def get_health_goals_detail(request: Request, user_id: str = Query(default="", description="user id")):
    return await get_health_goals_function(user_id)


